"""Offline-First Batch Sync endpoint with client_uuid idempotency."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import get_db
from app.icmr_cdss import compute_icmr_regimen, generate_care_plan_steps
from app.models import (
    CarePlanStep,
    CaseResponse137,
    FieldInspection,
    HouseholdRegister,
    MalariaCase,
    OfflineSyncReceipt,
    UrgentEscalation,
    utcnow,
)
from app.routers.inspections import _compute_score_fields
from app.schemas import (
    CaseCreate,
    FieldInspectionCreate,
    HouseholdCreate,
    OfflineSyncBatchRequest,
    OfflineSyncBatchResponse,
    OfflineSyncItemResult,
    UrgentEscalationCreate,
)

router = APIRouter(prefix="/api/sync", tags=["Offline-First Batch Sync"])


def _sync_case(db: Session, payload: dict) -> tuple[int, str]:
    parsed = CaseCreate.model_validate(payload)
    cdss = compute_icmr_regimen(
        age_years=parsed.age_years,
        weight_kg=parsed.weight_kg,
        pregnant=parsed.pregnant,
        pregnancy_trimester=parsed.pregnancy_trimester,
        g6pd_deficient=parsed.g6pd_deficient,
        severe_danger_signs=parsed.severe_danger_signs,
        state=parsed.state,
        species=parsed.species,
    )
    uid = f"MLR-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    case = MalariaCase(
        case_uid=uid,
        abha_id=parsed.abha_id,
        patient_name=parsed.patient_name,
        age_years=parsed.age_years,
        weight_kg=parsed.weight_kg,
        sex=parsed.sex,
        pregnant=parsed.pregnant,
        pregnancy_trimester=parsed.pregnancy_trimester,
        g6pd_deficient=parsed.g6pd_deficient,
        severe_danger_signs=parsed.severe_danger_signs,
        state=parsed.state,
        district=parsed.district,
        block=parsed.block,
        village=parsed.village,
        latitude=parsed.latitude,
        longitude=parsed.longitude,
        dpdp_consent_given=parsed.dpdp_consent_given,
        disease_type=parsed.disease_type,
        test_type=parsed.test_type,
        species=parsed.species,
        microscopy_slide_status="Not Required" if parsed.species == "Negative" else "Pending",
        case_classification=parsed.case_classification,
        regimen_name=cdss.regimen_name,
        regimen_notes=cdss.regimen_notes,
        primaquine_blocked=cdss.primaquine_blocked,
        primaquine_block_reason=cdss.primaquine_block_reason,
        pq_days_completed=0,
        pq_total_days=cdss.pq_total_days,
        ihip_form_type="M2" if parsed.test_type == "Microscopy" else "M1",
        ihip_sync_status="Synced",
        reported_by=parsed.reported_by,
    )
    db.add(case)
    db.flush()

    db.add(
        CaseResponse137(
            case_id=case.id,
            day1_notified_at=utcnow(),
            day1_notified_by=parsed.reported_by or "Offline Field Worker",
            day1_within_sla=True,
            day1_notes="Synced via offline batch queue.",
            overall_sla_status="Day 1 Done",
        )
    )
    for step in generate_care_plan_steps(
        species=parsed.species,
        regimen_name=cdss.regimen_name,
        primaquine_blocked=cdss.primaquine_blocked,
        severe_danger_signs=parsed.severe_danger_signs,
    ):
        db.add(
            CarePlanStep(
                case_id=case.id,
                day_label=step["day_label"],
                title=step["title"],
                instructions=step["instructions"],
                category=step["category"],
            )
        )
    return case.id, case.case_uid


def _sync_inspection(db: Session, payload: dict) -> tuple[int, str]:
    parsed = FieldInspectionCreate.model_validate(payload)
    data = parsed.model_dump()
    if not data.get("inspection_date"):
        data["inspection_date"] = date.today().isoformat()
    score, compliance_pct, status = _compute_score_fields(data)
    uid = f"INSP-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = FieldInspection(
        inspection_uid=uid,
        **data,
        score_out_of_9=score,
        compliance_pct=compliance_pct,
        status=status,
    )
    db.add(rec)
    db.flush()
    return rec.id, rec.inspection_uid


def _sync_household(db: Session, payload: dict) -> tuple[int, str]:
    parsed = HouseholdCreate.model_validate(payload)
    data = parsed.model_dump()
    if not data.get("last_fortnightly_survey_date") and not data.get("missed_habitation"):
        data["last_fortnightly_survey_date"] = date.today().isoformat()
    uid = f"HH-ASR-{uuid4().hex[:6].upper()}"
    rec = HouseholdRegister(household_uid=uid, **data)
    db.add(rec)
    db.flush()
    return rec.id, rec.household_uid


def _sync_escalation(db: Session, payload: dict) -> tuple[int, str]:
    parsed = UrgentEscalationCreate.model_validate(payload)
    data = parsed.model_dump()
    uid = f"ESC-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = UrgentEscalation(escalation_uid=uid, **data)
    db.add(rec)
    db.flush()
    return rec.id, rec.escalation_uid


_HANDLERS = {
    "case": _sync_case,
    "inspection": _sync_inspection,
    "household": _sync_household,
    "escalation": _sync_escalation,
}


@router.post("/batch", response_model=OfflineSyncBatchResponse)
def sync_offline_batch(
    batch: OfflineSyncBatchRequest,
    db: Session = Depends(get_db),
):
    """Process an offline queue batch idempotently using client_uuid receipts."""
    synced_count = 0
    duplicate_count = 0
    failed_count = 0
    results: list[OfflineSyncItemResult] = []

    for item in batch.items:
        existing = (
            db.query(OfflineSyncReceipt)
            .filter(OfflineSyncReceipt.client_uuid == item.client_uuid)
            .first()
        )
        if existing:
            duplicate_count += 1
            results.append(
                OfflineSyncItemResult(
                    client_uuid=item.client_uuid,
                    entity_type=item.entity_type,
                    status="duplicate",
                    server_record_id=existing.server_record_id,
                    server_uid=existing.server_uid,
                    message="Already synced (idempotent duplicate)",
                )
            )
            continue

        handler = _HANDLERS.get(item.entity_type)
        if handler is None:
            failed_count += 1
            results.append(
                OfflineSyncItemResult(
                    client_uuid=item.client_uuid,
                    entity_type=item.entity_type,
                    status="failed",
                    message=f"Unsupported entity_type '{item.entity_type}'",
                )
            )
            continue

        try:
            with db.begin_nested():
                record_id, record_uid = handler(db, item.payload)
                receipt = OfflineSyncReceipt(
                    client_uuid=item.client_uuid,
                    device_id=batch.device_id,
                    role=batch.role,
                    entity_type=item.entity_type,
                    server_record_id=record_id,
                    server_uid=record_uid,
                    status="synced",
                )
                db.add(receipt)
                db.flush()
            synced_count += 1
            results.append(
                OfflineSyncItemResult(
                    client_uuid=item.client_uuid,
                    entity_type=item.entity_type,
                    status="synced",
                    server_record_id=record_id,
                    server_uid=record_uid,
                    message="Synced successfully",
                )
            )
        except (ValidationError, ValueError, KeyError) as exc:
            failed_count += 1
            results.append(
                OfflineSyncItemResult(
                    client_uuid=item.client_uuid,
                    entity_type=item.entity_type,
                    status="failed",
                    message=str(exc),
                )
            )
        except Exception as exc:
            failed_count += 1
            results.append(
                OfflineSyncItemResult(
                    client_uuid=item.client_uuid,
                    entity_type=item.entity_type,
                    status="failed",
                    message=f"Sync error: {exc}",
                )
            )

    db.commit()
    return OfflineSyncBatchResponse(
        device_id=batch.device_id,
        synced_count=synced_count,
        duplicate_count=duplicate_count,
        failed_count=failed_count,
        results=results,
    )
