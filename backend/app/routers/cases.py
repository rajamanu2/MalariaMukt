import math
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.abdm_gateway import push_fhir_bundle_to_abdm
from app.ai_scanner import scan_patient_report
from app.database import get_db
from app.fhir_mapper import build_fhir_r4_bundle
from app.icmr_cdss import compute_icmr_regimen, generate_care_plan_steps
from app.report_analyzer import analyze_medical_document
from app.ihip_connector import dispatch_case_to_ihip
from app.routers.compliance_audit import get_client_ip, record_audit
from app.routers.diseases import DISEASE_BY_NAME
from app.models import (
    CarePlanStep,
    CaseResponse137,
    FollowUpLog,
    IntegrationLog,
    MalariaCase,
    PatientReport,
    RRTAlert,
    ScheduledVisit,
    WeeklyReport,
    utcnow,
)
from app.schemas import (
    AutoBookRequest,
    CarePlanStepCreate,
    CarePlanStepOut,
    CarePlanToggleRequest,
    CaseCreate,
    CaseOut,
    CaseResponse137Out,
    CaseResponse137Update,
    CDSSPreviewRequest,
    CDSSRecommendation,
    ClinicalStateUpdate,
    ConsentUpdate,
    PatientReportOut,
    ScheduledVisitCreate,
    ScheduledVisitOut,
    ScheduledVisitStatusUpdate,
    WeeklyReportCreate,
    WeeklyReportOut,
)

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"

router = APIRouter(prefix="/api/cases", tags=["Cases & ICMR CDSS"])


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_137_status(case: MalariaCase, rec: CaseResponse137) -> None:
    created_utc = _as_utc(case.created_at) or datetime.now(timezone.utc)
    now_utc = datetime.now(timezone.utc)

    d1 = _as_utc(rec.day1_notified_at)
    if d1 is not None:
        rec.day1_within_sla = (d1 - created_utc).total_seconds() <= 24 * 3600
    else:
        rec.day1_within_sla = False

    d3 = _as_utc(rec.day3_investigated_at)
    if d3 is not None:
        rec.day3_within_sla = (d3 - created_utc).total_seconds() <= 72 * 3600
    else:
        rec.day3_within_sla = False

    d7 = _as_utc(rec.day7_completed_at)
    if d7 is not None:
        rec.day7_within_sla = (d7 - created_utc).total_seconds() <= 168 * 3600
    else:
        rec.day7_within_sla = False

    age_hours = (now_utc - created_utc).total_seconds() / 3600.0
    if d7 is not None:
        rec.overall_sla_status = "Completed (1-3-7)" if rec.day7_within_sla else "Overdue"
    elif d3 is not None:
        rec.overall_sla_status = "Overdue" if age_hours > 168.0 else "Day 3 Done"
    elif d1 is not None:
        rec.overall_sla_status = "Overdue" if age_hours > 72.0 else "Day 1 Done"
    else:
        rec.overall_sla_status = "Overdue" if age_hours > 24.0 else "On Track"


def _get_or_init_response_137(db: Session, case: MalariaCase) -> CaseResponse137:
    rec = db.query(CaseResponse137).filter(CaseResponse137.case_id == case.id).first()
    if rec:
        return rec

    rec = CaseResponse137(
        case_id=case.id,
        day1_notified_at=case.created_at or utcnow(),
        day1_notified_by=case.reported_by or "ASHA Worker",
        day1_within_sla=True,
        day1_notes="Auto-initialized Day-1 notification on case record.",
        overall_sla_status="Day 1 Done",
    )
    try:
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec
    except IntegrityError:
        db.rollback()
        existing = db.query(CaseResponse137).filter(CaseResponse137.case_id == case.id).first()
        if existing:
            return existing
        raise


@router.get("", response_model=list[CaseOut])
def list_cases(
    species: str | None = None,
    disease_type: str | None = None,
    classification: str | None = None,
    ihip_form: str | None = None,
    district: str | None = None,
    block: str | None = None,
    abha_id: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(MalariaCase)
    if species:
        q = q.filter(MalariaCase.species == species)
    if disease_type and disease_type.lower() not in {"all", "all diseases"}:
        q = q.filter(MalariaCase.disease_type == disease_type)
    if classification:
        q = q.filter(MalariaCase.case_classification == classification)
    if ihip_form:
        q = q.filter(MalariaCase.ihip_form_type == ihip_form)
    if district:
        q = q.filter(MalariaCase.district == district)
    if block:
        q = q.filter(MalariaCase.block == block)
    if abha_id:
        q = q.filter(MalariaCase.abha_id == abha_id)
    return q.order_by(MalariaCase.created_at.desc()).all()


@router.post("/cdss-preview", response_model=CDSSRecommendation)
def preview_cdss(payload: CDSSPreviewRequest):
    return compute_icmr_regimen(**payload.model_dump())


@router.post("", response_model=CaseOut, status_code=201)
def create_case(payload: CaseCreate, request: Request, db: Session = Depends(get_db)):
    disease_type = (payload.disease_type or "Malaria").strip() or "Malaria"
    if disease_type.lower() == "malaria":
        cdss = compute_icmr_regimen(
            age_years=payload.age_years,
            weight_kg=payload.weight_kg,
            pregnant=payload.pregnant,
            pregnancy_trimester=payload.pregnancy_trimester,
            g6pd_deficient=payload.g6pd_deficient,
            severe_danger_signs=payload.severe_danger_signs,
            state=payload.state,
            species=payload.species,
        )
        regimen_name = cdss.regimen_name
        regimen_notes = cdss.regimen_notes
        primaquine_blocked = cdss.primaquine_blocked
        primaquine_block_reason = cdss.primaquine_block_reason
        pq_total_days = cdss.pq_total_days
    else:
        info = DISEASE_BY_NAME.get(disease_type.lower())
        regimen_name = f"{disease_type} — NCVBDC/IDSP Supportive Protocol"
        regimen_notes = (
            info["primary_treatment"]
            if info
            else f"Follow ICMR/NCVBDC/IDSP standard protocol for {disease_type}."
        )
        primaquine_blocked = False
        primaquine_block_reason = ""
        pq_total_days = 0

    uid = f"MLR-{uuid4().hex[:8].upper()}"
    form_type = "M2" if payload.test_type == "Microscopy" else "M1"
    slide_status = "Confirmed" if payload.test_type == "Microscopy" else (
        "Not Required" if (payload.species == "Negative" or disease_type.lower() != "malaria") else "Pending"
    )
    initial_state = (
        "Referred"
        if payload.severe_danger_signs
        else ("Cured" if (disease_type.lower() == "malaria" and payload.species == "Negative") else "Under Treatment")
    )
    case_data = payload.model_dump()
    case_data["disease_type"] = disease_type
    case = MalariaCase(
        **case_data,
        case_uid=uid,
        microscopy_slide_status=slide_status,
        regimen_name=regimen_name,
        regimen_notes=regimen_notes,
        primaquine_blocked=primaquine_blocked,
        primaquine_block_reason=primaquine_block_reason,
        pq_days_completed=0,
        pq_total_days=pq_total_days,
        ihip_form_type=form_type,
        ihip_sync_status="Synced",
        clinical_state=initial_state,
    )
    db.add(case)
    db.flush()

    for step in generate_care_plan_steps(
        species=payload.species,
        regimen_name=regimen_name,
        primaquine_blocked=primaquine_blocked,
        severe_danger_signs=payload.severe_danger_signs,
    ):
        db.add(CarePlanStep(case_id=case.id, **step))

    db.add(
        CaseResponse137(
            case_id=case.id,
            day1_notified_at=case.created_at or utcnow(),
            day1_notified_by=payload.reported_by,
            day1_within_sla=True,
            day1_notes="Day-1 notification logged upon case registration.",
            overall_sla_status="Day 1 Done",
        )
    )

    # Auto-detect 1km positive cluster for RRT Outbreak Alert
    if payload.species != "Negative":
        positives = (
            db.query(MalariaCase)
            .filter(MalariaCase.species != "Negative", MalariaCase.id != case.id)
            .all()
        )
        nearby_count = 1 + sum(
            1
            for p in positives
            if haversine_km(payload.latitude, payload.longitude, p.latitude, p.longitude) <= 1.0
        )
        if nearby_count >= 2 or payload.severe_danger_signs:
            db.add(
                RRTAlert(
                    alert_uid=f"RRT-{uuid4().hex[:6].upper()}",
                    district=payload.district,
                    block=payload.block,
                    village=payload.village,
                    latitude=payload.latitude,
                    longitude=payload.longitude,
                    case_count_1km=nearby_count,
                    severity="Critical" if payload.severe_danger_signs or nearby_count >= 3 else "High",
                    status="Open",
                )
            )

    db.commit()
    db.refresh(case)
    record_audit(
        db,
        actor_role="field_worker",
        actor_name=payload.reported_by or "ASHA Worker",
        action="CASE_CREATE",
        resource=f"/api/cases/{case.case_uid}",
        details=(
            f"Disease={disease_type} | Species={payload.species} | "
            f"Block={payload.block} | Village={payload.village}"
        ),
        ip_address=get_client_ip(request),
    )
    return case


@router.post("/{case_id}/followup", response_model=CaseOut)
def log_followup(
    case_id: int,
    dose_taken: bool = True,
    fever_present: bool = False,
    db: Session = Depends(get_db),
):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    next_day = case.pq_days_completed + 1
    db.add(
        FollowUpLog(
            case_id=case.id,
            day_number=next_day,
            dose_taken=dose_taken,
            fever_present=fever_present,
        )
    )
    if dose_taken and case.pq_total_days > 0 and case.pq_days_completed < case.pq_total_days:
        case.pq_days_completed = next_day
    if fever_present and next_day >= 3:
        case.treatment_failure_72h = True
    db.commit()
    db.refresh(case)
    return case


@router.get("/{case_id}/fhir")
def get_fhir_bundle(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return build_fhir_r4_bundle(case)


@router.post("/{case_id}/sync-ihip")
def sync_case_to_ihip(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    res = dispatch_case_to_ihip(case)
    case.ihip_sync_status = res["status"]
    ack_id = res["ack_id"]
    log = IntegrationLog(
        case_id=case.id,
        case_uid=case.case_uid,
        target_system="IHIP-NCVBDC",
        ack_id=ack_id,
        status=res["status"],
        payload_summary=(
            f"Form {case.ihip_form_type} | {case.species} | "
            f"{case.case_classification} | {case.district}/{case.block} [{res['mode']}]"
        ),
    )
    db.add(log)
    db.commit()
    db.refresh(case)
    db.refresh(log)

    return {
        "ack_id": ack_id,
        "mode": res["mode"],
        "target_system": log.target_system,
        "status": log.status,
        "created_at": log.created_at,
        "case": CaseOut.model_validate(case),
    }


@router.post("/{case_id}/push-abdm")
def push_case_to_abdm(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    bundle = build_fhir_r4_bundle(case)
    resource_types = [entry["resource"]["resourceType"] for entry in bundle.get("entry", [])]
    gw = push_fhir_bundle_to_abdm(case, bundle)
    ack_id = gw["ack_id"]
    summary_text = (
        f"FHIR R4 {bundle['id']} ({len(resource_types)} resources: "
        f"{', '.join(resource_types)}) | ABHA {case.abha_id} [{gw['mode']}]"
    )

    log = IntegrationLog(
        case_id=case.id,
        case_uid=case.case_uid,
        target_system="ABDM-HIE-CM",
        ack_id=ack_id,
        status=gw["status"],
        payload_summary=summary_text,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return {
        "ack_id": ack_id,
        "mode": gw["mode"],
        "gateway_note": gw["gateway_note"],
        "target_system": log.target_system,
        "status": log.status,
        "case_id": case.id,
        "case_uid": case.case_uid,
        "created_at": log.created_at,
        "bundle_summary": {
            "bundle_id": bundle["id"],
            "resource_count": len(resource_types),
            "resource_types": resource_types,
            "abha_id": case.abha_id,
            "profile": bundle["meta"]["profile"][0],
        },
    }


@router.get("/{case_id}/dossier")
def get_case_dossier(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    care_plan = (
        db.query(CarePlanStep)
        .filter(CarePlanStep.case_id == case.id)
        .order_by(CarePlanStep.id.asc())
        .all()
    )
    reports = (
        db.query(PatientReport)
        .filter(PatientReport.case_id == case.id)
        .order_by(PatientReport.created_at.desc())
        .all()
    )
    weekly = (
        db.query(WeeklyReport)
        .filter(WeeklyReport.case_id == case.id)
        .order_by(WeeklyReport.week_number.desc(), WeeklyReport.created_at.desc())
        .all()
    )
    logs = (
        db.query(IntegrationLog)
        .filter(IntegrationLog.case_id == case.id)
        .order_by(IntegrationLog.created_at.desc())
        .all()
    )
    schedules = (
        db.query(ScheduledVisit)
        .filter(ScheduledVisit.case_id == case.id)
        .order_by(ScheduledVisit.scheduled_date.asc(), ScheduledVisit.id.asc())
        .all()
    )
    resp_137 = _get_or_init_response_137(db, case)
    return {
        "case": CaseOut.model_validate(case),
        "care_plan": [CarePlanStepOut.model_validate(s) for s in care_plan],
        "reports": [PatientReportOut.model_validate(r) for r in reports],
        "weekly_reports": [WeeklyReportOut.model_validate(w) for w in weekly],
        "integration_logs": logs,
        "schedules": [ScheduledVisitOut.model_validate(v) for v in schedules],
        "response_137": CaseResponse137Out.model_validate(resp_137),
    }


@router.get("/{case_id}/response-137", response_model=CaseResponse137Out)
def get_case_response_137(case_id: int, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return _get_or_init_response_137(db, case)


def _apply_137_update(case: MalariaCase, rec: CaseResponse137, payload: CaseResponse137Update) -> None:
    now = utcnow()
    if payload.day1_notified_at is not None:
        rec.day1_notified_at = payload.day1_notified_at
    elif payload.mark_day1_done and rec.day1_notified_at is None:
        rec.day1_notified_at = now
    if payload.day1_notified_by is not None:
        rec.day1_notified_by = payload.day1_notified_by
    if payload.day1_notes is not None:
        rec.day1_notes = payload.day1_notes

    if payload.day3_investigated_at is not None:
        rec.day3_investigated_at = payload.day3_investigated_at
    elif payload.mark_day3_done or (
        rec.day3_investigated_at is None
        and any(
            isinstance(v, str) and v.strip() != ""
            for v in (
                payload.day3_travel_history,
                payload.day3_likely_source,
                payload.day3_classification_confirmed,
            )
        )
    ):
        rec.day3_investigated_at = now
    if payload.day3_investigated_by is not None:
        rec.day3_investigated_by = payload.day3_investigated_by
    if payload.day3_travel_history is not None:
        rec.day3_travel_history = payload.day3_travel_history
    if payload.day3_likely_source is not None:
        rec.day3_likely_source = payload.day3_likely_source
    if payload.day3_classification_confirmed:
        rec.day3_classification_confirmed = payload.day3_classification_confirmed
        case.case_classification = payload.day3_classification_confirmed
    if payload.day3_notes is not None:
        rec.day3_notes = payload.day3_notes

    if payload.day7_completed_at is not None:
        rec.day7_completed_at = payload.day7_completed_at
    elif payload.mark_day7_done or (
        rec.day7_completed_at is None
        and (
            (payload.day7_racd_screened_households or 0) > 0
            or (payload.day7_racd_slides_or_rdts or 0) > 0
        )
    ):
        rec.day7_completed_at = now
    if payload.day7_completed_by is not None:
        rec.day7_completed_by = payload.day7_completed_by
    if payload.day7_racd_screened_households is not None:
        rec.day7_racd_screened_households = payload.day7_racd_screened_households
    if payload.day7_racd_slides_or_rdts is not None:
        rec.day7_racd_slides_or_rdts = payload.day7_racd_slides_or_rdts
    if payload.day7_vector_control_actions is not None:
        rec.day7_vector_control_actions = payload.day7_vector_control_actions
    if payload.day7_notes is not None:
        rec.day7_notes = payload.day7_notes

    _compute_137_status(case, rec)
    rec.updated_at = now


@router.put("/{case_id}/response-137", response_model=CaseResponse137Out)
@router.patch("/{case_id}/response-137", response_model=CaseResponse137Out)
def update_case_response_137(
    case_id: int,
    payload: CaseResponse137Update,
    db: Session = Depends(get_db),
):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    rec = _get_or_init_response_137(db, case)
    _apply_137_update(case, rec, payload)
    db.commit()
    db.refresh(rec)
    return rec


@router.post("/{case_id}/reports", response_model=PatientReportOut, status_code=201)
async def upload_patient_report(
    case_id: int,
    report_type: str = Form(...),
    clinical_findings: str = Form(""),
    uploaded_by: str = Form("ASHA Worker"),
    uploader_role: str = Form("anm"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "report.txt").name
    stored_name = f"{case.case_uid}_{uuid4().hex[:8]}_{safe_name}"
    dest = UPLOAD_DIR / stored_name
    content = await file.read()
    if not content:
        raise HTTPException(status_code=422, detail="Uploaded report file is empty.")
    dest.write_bytes(content)

    analysis = analyze_medical_document(
        file_name=safe_name,
        content_type=file.content_type or "",
        raw_bytes=content,
        notes=clinical_findings,
        report_type=report_type,
        case=case,
    )

    rec = PatientReport(
        case_id=case.id,
        report_type=report_type,
        file_name=safe_name,
        stored_path=str(dest),
        content_type=file.content_type or "application/octet-stream",
        clinical_findings=clinical_findings,
        uploaded_by=uploaded_by,
        uploader_role=uploader_role,
        ai_risk_level=analysis["risk_level"],
        ai_summary=analysis["summary"],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/{case_id}/reports/{report_id}/file")
def download_patient_report(case_id: int, report_id: int, db: Session = Depends(get_db)):
    rec = (
        db.query(PatientReport)
        .filter(PatientReport.id == report_id, PatientReport.case_id == case_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found")
    path = Path(rec.stored_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report file missing on disk")
    return FileResponse(path=str(path), media_type=rec.content_type, filename=rec.file_name)


@router.post("/{case_id}/care-plan", response_model=CarePlanStepOut, status_code=201)
def add_care_plan_step(case_id: int, payload: CarePlanStepCreate, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    step = CarePlanStep(case_id=case.id, **payload.model_dump())
    db.add(step)
    db.commit()
    db.refresh(step)
    return step


@router.patch("/{case_id}/care-plan/{step_id}", response_model=CarePlanStepOut)
def toggle_care_plan_step(
    case_id: int, step_id: int, payload: CarePlanToggleRequest, db: Session = Depends(get_db)
):
    step = (
        db.query(CarePlanStep)
        .filter(CarePlanStep.id == step_id, CarePlanStep.case_id == case_id)
        .first()
    )
    if not step:
        raise HTTPException(status_code=404, detail="Care plan step not found")
    step.completed = payload.completed
    step.completed_by = payload.completed_by if payload.completed else ""
    step.completed_at = datetime.now(timezone.utc) if payload.completed else None
    db.commit()
    db.refresh(step)
    return step


@router.post("/{case_id}/weekly-reports", response_model=WeeklyReportOut, status_code=201)
def add_weekly_report(case_id: int, payload: WeeklyReportCreate, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    wr = WeeklyReport(case_id=case.id, **payload.model_dump())
    db.add(wr)
    case.clinical_state = payload.patient_state
    if payload.patient_state == "Treatment Failure":
        case.treatment_failure_72h = True
    db.commit()
    db.refresh(wr)
    return wr


@router.patch("/{case_id}/clinical-state", response_model=CaseOut)
def update_clinical_state(
    case_id: int, payload: ClinicalStateUpdate, db: Session = Depends(get_db)
):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.clinical_state = payload.clinical_state
    if payload.microscopy_slide_status:
        case.microscopy_slide_status = payload.microscopy_slide_status
    if payload.clinical_state == "Treatment Failure":
        case.treatment_failure_72h = True
    db.commit()
    db.refresh(case)
    return case


@router.patch("/{case_id}/consent", response_model=CaseOut)
def update_dpdp_consent(case_id: int, payload: ConsentUpdate, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.dpdp_consent_given = payload.dpdp_consent_given
    db.commit()
    db.refresh(case)
    return case


@router.post("/{case_id}/reports/{report_id}/ai-scan")
def ai_scan_report(case_id: int, report_id: int, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    rec = (
        db.query(PatientReport)
        .filter(PatientReport.id == report_id, PatientReport.case_id == case_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found")

    result = scan_patient_report(case, rec)
    rec.ai_risk_level = result["risk_level"]
    rec.ai_summary = result["summary"]
    db.commit()
    return result


@router.post("/{case_id}/schedules", response_model=ScheduledVisitOut, status_code=201)
def create_schedule(case_id: int, payload: ScheduledVisitCreate, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    visit = ScheduledVisit(case_id=case.id, **payload.model_dump())
    db.add(visit)
    db.commit()
    db.refresh(visit)
    return visit


@router.post("/{case_id}/schedules/auto-book", response_model=list[ScheduledVisitOut], status_code=201)
def auto_book_schedules(case_id: int, payload: AutoBookRequest, db: Session = Depends(get_db)):
    case = db.query(MalariaCase).filter(MalariaCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    existing = {
        (v.visit_type, v.scheduled_date)
        for v in db.query(ScheduledVisit).filter(ScheduledVisit.case_id == case.id).all()
    }
    created: list[ScheduledVisit] = []
    for item in payload.visits:
        if (item.visit_type, item.scheduled_date) in existing:
            continue
        data = item.model_dump()
        data["booked_by"] = payload.booked_by or data.get("booked_by", "AI Auto-Scheduler")
        v = ScheduledVisit(case_id=case.id, **data)
        db.add(v)
        created.append(v)
        existing.add((item.visit_type, item.scheduled_date))

    if payload.recommended_state in {
        "Under Treatment",
        "Improving",
        "Cured",
        "Treatment Failure",
        "Referred",
    }:
        case.clinical_state = payload.recommended_state

    db.commit()
    for v in created:
        db.refresh(v)
    if created:
        return created
    target_pairs = {(item.visit_type, item.scheduled_date) for item in payload.visits}
    return [
        v
        for v in db.query(ScheduledVisit).filter(ScheduledVisit.case_id == case.id).all()
        if (v.visit_type, v.scheduled_date) in target_pairs
    ]


@router.patch("/{case_id}/schedules/{visit_id}", response_model=ScheduledVisitOut)
def update_schedule_status(
    case_id: int,
    visit_id: int,
    payload: ScheduledVisitStatusUpdate,
    db: Session = Depends(get_db),
):
    visit = (
        db.query(ScheduledVisit)
        .filter(ScheduledVisit.id == visit_id, ScheduledVisit.case_id == case_id)
        .first()
    )
    if not visit:
        raise HTTPException(status_code=404, detail="Scheduled visit not found")
    visit.status = payload.status
    db.commit()
    db.refresh(visit)
    return visit
