from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.icmr_cdss import compute_icmr_regimen, generate_care_plan_steps
from app.models import (
    CarePlanStep,
    CaseResponse137,
    CorrectiveAction,
    CrossNotification,
    EntomologySite,
    FieldInspection,
    HazardReport,
    HouseholdRegister,
    LogisticsIndent,
    MalariaCase,
    PatientReport,
    PhcMicroplan,
    RRTAlert,
    ScheduledVisit,
    StockItem,
    TrainingCompletion,
    TrainingModule,
    UrgentEscalation,
    VectorControlLog,
    WeeklyReport,
    WorkCalendarTask,
)


def seed_database(db: Session) -> None:
    has_asr = db.query(MalariaCase).filter(MalariaCase.district == "Alluri Sitharama Raju").count() > 0
    if db.query(MalariaCase).count() > 0 and has_asr:
        _backfill_dossiers(db)
        return

    asr_cases = [
        {
            "case_uid": "MLR-ASR-2026-001",
            "abha_id": "91-2814-6620-1104",
            "patient_name": "Killo Raju",
            "age_years": 29,
            "weight_kg": 54,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
            "village": "Chintalaveedhi",
            "latitude": 18.083,
            "longitude": 82.662,
            "test_type": "RDT",
            "species": "P. falciparum",
            "microscopy_slide_status": "Confirmed",
            "case_classification": "Indigenous",
            "pq_days_completed": 1,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "ASHA Satyavati (Paderu)",
        },
        {
            "case_uid": "MLR-ASR-2026-002",
            "abha_id": "91-2814-6620-2209",
            "patient_name": "Gemmeli Lakshmi",
            "age_years": 23,
            "weight_kg": 47,
            "sex": "Female",
            "pregnant": True,
            "pregnancy_trimester": 2,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
            "village": "Chintalaveedhi",
            "latitude": 18.086,
            "longitude": 82.666,
            "test_type": "Microscopy",
            "species": "P. falciparum",
            "microscopy_slide_status": "Concordant",
            "case_classification": "Indigenous",
            "pq_days_completed": 0,
            "treatment_failure_72h": False,
            "ihip_form_type": "M2",
            "ihip_sync_status": "Synced",
            "reported_by": "MPW Srinivas Rao (Paderu)",
        },
        {
            "case_uid": "MLR-ASR-2026-003",
            "abha_id": "91-2814-7719-3318",
            "patient_name": "Korra Devudu",
            "age_years": 36,
            "weight_kg": 58,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Chintapalli",
            "village": "Lothugedda",
            "latitude": 17.872,
            "longitude": 82.354,
            "test_type": "RDT",
            "species": "P. vivax",
            "microscopy_slide_status": "Pending",
            "case_classification": "Indigenous",
            "pq_days_completed": 8,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "ASHA Padmavathi (Chintapalli)",
        },
        {
            "case_uid": "MLR-ASR-2026-004",
            "abha_id": "91-2814-8821-4402",
            "patient_name": "Vanthala Somanna",
            "age_years": 44,
            "weight_kg": 56,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Araku Valley",
            "village": "Padmapuram",
            "latitude": 18.327,
            "longitude": 82.877,
            "test_type": "RDT",
            "species": "P. falciparum",
            "microscopy_slide_status": "Confirmed",
            "case_classification": "Imported",
            "pq_days_completed": 1,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "CHO Ramesh (Araku PHC)",
        },
        {
            "case_uid": "MLR-ASR-2026-005",
            "abha_id": "91-2814-9930-5511",
            "patient_name": "Pangi Mangamma",
            "age_years": 16,
            "weight_kg": 44,
            "sex": "Female",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Rampachodavaram",
            "village": "Maredumilli",
            "latitude": 17.598,
            "longitude": 81.714,
            "test_type": "RDT",
            "species": "Negative",
            "microscopy_slide_status": "Not Required",
            "case_classification": "Indigenous",
            "pq_days_completed": 0,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "ASHA Jyothi (Maredumilli)",
        },
    ]

    if not has_asr:
        for row in asr_cases:
            cdss = compute_icmr_regimen(
                age_years=row["age_years"],
                weight_kg=row["weight_kg"],
                pregnant=row["pregnant"],
                pregnancy_trimester=row["pregnancy_trimester"],
                g6pd_deficient=row["g6pd_deficient"],
                severe_danger_signs=row["severe_danger_signs"],
                state=row["state"],
                species=row["species"],
            )
            db.add(
                MalariaCase(
                    **row,
                    regimen_name=cdss.regimen_name,
                    regimen_notes=cdss.regimen_notes,
                    primaquine_blocked=cdss.primaquine_blocked,
                    primaquine_block_reason=cdss.primaquine_block_reason,
                    pq_total_days=cdss.pq_total_days,
                )
            )
        db.add(
            RRTAlert(
                alert_uid="RRT-ASR-01",
                district="Alluri Sitharama Raju",
                block="Paderu",
                village="Chintalaveedhi",
                latitude=18.084,
                longitude=82.664,
                case_count_1km=2,
                severity="Critical",
                status="Open",
                assigned_team="Unassigned",
            )
        )
        db.add_all(
            [
                StockItem(
                    block="Paderu",
                    district="Alluri Sitharama Raju",
                    commodity="Bivalent RDT Kits",
                    category="Diagnostic",
                    quantity_available=110,
                    reorder_threshold=250,
                    unit="Tests",
                    irs_coverage_pct=88.0,
                ),
                StockItem(
                    block="Chintapalli",
                    district="Alluri Sitharama Raju",
                    commodity="ACT (AS-SP) Blister Packs",
                    category="Antimalarial",
                    quantity_available=420,
                    reorder_threshold=200,
                    unit="Packs",
                    irs_coverage_pct=82.5,
                ),
                StockItem(
                    block="Araku Valley",
                    district="Alluri Sitharama Raju",
                    commodity="Primaquine 7.5mg Tablets",
                    category="Antimalarial",
                    quantity_available=950,
                    reorder_threshold=300,
                    unit="Tablets",
                    irs_coverage_pct=90.4,
                ),
                StockItem(
                    block="Rampachodavaram",
                    district="Alluri Sitharama Raju",
                    commodity="LLIN Bed Nets (Long-Lasting)",
                    category="VectorControl",
                    quantity_available=340,
                    reorder_threshold=500,
                    unit="Nets",
                    irs_coverage_pct=74.2,
                ),
            ]
        )

    if db.query(MalariaCase).count() > 0:
        db.commit()
        _backfill_dossiers(db)
        return

    sample_cases = [
        {
            "case_uid": "MLR-OD-2026-001",
            "abha_id": "91-4821-7734-1092",
            "patient_name": "Ramesh Majhi",
            "age_years": 28,
            "weight_kg": 56,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Odisha",
            "district": "Koraput",
            "block": "Lamtaput",
            "village": "Chikapar",
            "latitude": 18.612,
            "longitude": 82.615,
            "test_type": "RDT",
            "species": "P. falciparum",
            "microscopy_slide_status": "Confirmed",
            "case_classification": "Indigenous",
            "pq_days_completed": 1,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "ASHA Sunita Devi",
        },
        {
            "case_uid": "MLR-OD-2026-002",
            "abha_id": "91-5519-3302-4418",
            "patient_name": "Laxmi Khilla",
            "age_years": 24,
            "weight_kg": 48,
            "sex": "Female",
            "pregnant": True,
            "pregnancy_trimester": 1,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Odisha",
            "district": "Koraput",
            "block": "Lamtaput",
            "village": "Chikapar",
            "latitude": 18.616,
            "longitude": 82.619,
            "test_type": "Microscopy",
            "species": "P. falciparum",
            "microscopy_slide_status": "Concordant",
            "case_classification": "Indigenous",
            "pq_days_completed": 0,
            "treatment_failure_72h": False,
            "ihip_form_type": "M2",
            "ihip_sync_status": "Synced",
            "reported_by": "MPW Rajesh Panda",
        },
        {
            "case_uid": "MLR-JH-2026-003",
            "abha_id": "91-3190-8842-6721",
            "patient_name": "Birsa Munda",
            "age_years": 34,
            "weight_kg": 60,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Jharkhand",
            "district": "West Singhbhum",
            "block": "Manoharpur",
            "village": "Saranda Tola",
            "latitude": 22.368,
            "longitude": 85.194,
            "test_type": "RDT",
            "species": "P. vivax",
            "microscopy_slide_status": "Pending",
            "case_classification": "Indigenous",
            "pq_days_completed": 9,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "ASHA Anita Toppo",
        },
        {
            "case_uid": "MLR-AS-2026-004",
            "abha_id": "91-7723-1904-5530",
            "patient_name": "Bikash Brahma",
            "age_years": 19,
            "weight_kg": 54,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Assam",
            "district": "Kokrajhar",
            "block": "Kachugaon",
            "village": "Gossaigaon East",
            "latitude": 26.462,
            "longitude": 90.088,
            "test_type": "RDT",
            "species": "P. falciparum",
            "microscopy_slide_status": "Confirmed",
            "case_classification": "Imported",
            "pq_days_completed": 1,
            "treatment_failure_72h": True,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Pending",
            "reported_by": "CHO Dipankar Roy",
        },
        {
            "case_uid": "MLR-OD-2026-005",
            "abha_id": "91-6024-9910-1284",
            "patient_name": "Sita Pangi",
            "age_years": 41,
            "weight_kg": 52,
            "sex": "Female",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": True,
            "severe_danger_signs": False,
            "state": "Odisha",
            "district": "Malkangiri",
            "block": "Chitrakonda",
            "village": "Papermetla",
            "latitude": 18.081,
            "longitude": 82.087,
            "test_type": "Microscopy",
            "species": "P. vivax",
            "microscopy_slide_status": "Confirmed",
            "case_classification": "Relapse",
            "pq_days_completed": 0,
            "treatment_failure_72h": False,
            "ihip_form_type": "M2",
            "ihip_sync_status": "Synced",
            "reported_by": "PHC MO Dr. S. Nayak",
        },
        {
            "case_uid": "MLR-OD-2026-006",
            "abha_id": "91-8192-4401-7762",
            "patient_name": "Harihar Golori",
            "age_years": 12,
            "weight_kg": 32,
            "sex": "Male",
            "pregnant": False,
            "pregnancy_trimester": 0,
            "g6pd_deficient": False,
            "severe_danger_signs": False,
            "state": "Odisha",
            "district": "Koraput",
            "block": "Lamtaput",
            "village": "Chikapar",
            "latitude": 18.614,
            "longitude": 82.617,
            "test_type": "RDT",
            "species": "Negative",
            "microscopy_slide_status": "Not Required",
            "case_classification": "Indigenous",
            "pq_days_completed": 0,
            "treatment_failure_72h": False,
            "ihip_form_type": "M1",
            "ihip_sync_status": "Synced",
            "reported_by": "ASHA Sunita Devi",
        },
    ]

    for row in sample_cases:
        cdss = compute_icmr_regimen(
            age_years=row["age_years"],
            weight_kg=row["weight_kg"],
            pregnant=row["pregnant"],
            pregnancy_trimester=row["pregnancy_trimester"],
            g6pd_deficient=row["g6pd_deficient"],
            severe_danger_signs=row["severe_danger_signs"],
            state=row["state"],
            species=row["species"],
        )
        db.add(
            MalariaCase(
                **row,
                regimen_name=cdss.regimen_name,
                regimen_notes=cdss.regimen_notes,
                primaquine_blocked=cdss.primaquine_blocked,
                primaquine_block_reason=cdss.primaquine_block_reason,
                pq_total_days=cdss.pq_total_days,
            )
        )

    alerts = [
        RRTAlert(
            alert_uid="RRT-KOR-01",
            district="Koraput",
            block="Lamtaput",
            village="Chikapar",
            latitude=18.614,
            longitude=82.617,
            case_count_1km=2,
            severity="Critical",
            status="Open",
            assigned_team="Unassigned",
        ),
        RRTAlert(
            alert_uid="RRT-WSB-02",
            district="West Singhbhum",
            block="Manoharpur",
            village="Saranda Tola",
            latitude=22.368,
            longitude=85.194,
            case_count_1km=1,
            severity="High",
            status="Dispatched",
            assigned_team="Block RRT Unit-2 (Dr. Mahato)",
        ),
    ]
    db.add_all(alerts)

    stock = [
        StockItem(
            block="Lamtaput",
            district="Koraput",
            commodity="Bivalent RDT Kits",
            category="Diagnostic",
            quantity_available=140,
            reorder_threshold=200,
            unit="Tests",
            irs_coverage_pct=84.5,
        ),
        StockItem(
            block="Lamtaput",
            district="Koraput",
            commodity="ACT (AS-SP) Adult Blister Packs",
            category="Antimalarial",
            quantity_available=320,
            reorder_threshold=150,
            unit="Packs",
            irs_coverage_pct=84.5,
        ),
        StockItem(
            block="Kachugaon",
            district="Kokrajhar",
            commodity="ACT-AL (Artemether-Lumefantrine)",
            category="Antimalarial",
            quantity_available=65,
            reorder_threshold=120,
            unit="Packs",
            irs_coverage_pct=71.0,
        ),
        StockItem(
            block="Manoharpur",
            district="West Singhbhum",
            commodity="Primaquine 7.5mg Tablets",
            category="Antimalarial",
            quantity_available=890,
            reorder_threshold=300,
            unit="Tablets",
            irs_coverage_pct=91.2,
        ),
        StockItem(
            block="Chitrakonda",
            district="Malkangiri",
            commodity="LLIN Bed Nets (Long-Lasting)",
            category="VectorControl",
            quantity_available=410,
            reorder_threshold=500,
            unit="Nets",
            irs_coverage_pct=68.4,
        ),
    ]
    db.add_all(stock)
    db.commit()
    _backfill_dossiers(db)


def _backfill_dossiers(db: Session) -> None:
    """Ensure every case has an ICMR Care Plan, and ASR cases have seeded weekly & uploaded reports."""
    uploads_dir = Path(__file__).resolve().parents[1] / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    all_cases = db.query(MalariaCase).all()
    for c in all_cases:
        if not c.clinical_state:
            c.clinical_state = (
                "Referred" if c.severe_danger_signs else ("Cured" if c.species == "Negative" else "Under Treatment")
            )
        if db.query(CarePlanStep).filter(CarePlanStep.case_id == c.id).count() == 0:
            steps = generate_care_plan_steps(
                species=c.species,
                regimen_name=c.regimen_name,
                primaquine_blocked=c.primaquine_blocked,
                severe_danger_signs=c.severe_danger_signs,
            )
            for idx, s in enumerate(steps):
                db.add(
                    CarePlanStep(
                        case_id=c.id,
                        day_label=s["day_label"],
                        title=s["title"],
                        instructions=s["instructions"],
                        category=s["category"],
                        completed=(idx == 0 and c.pq_days_completed > 0),
                        completed_by=c.reported_by if (idx == 0 and c.pq_days_completed > 0) else "",
                    )
                )

    asr_map = {c.case_uid: c for c in all_cases if c.case_uid.startswith("MLR-ASR-")}
    if "MLR-ASR-2026-001" in asr_map:
        c1 = asr_map["MLR-ASR-2026-001"]
        if db.query(WeeklyReport).filter(WeeklyReport.case_id == c1.id).count() == 0:
            db.add(
                WeeklyReport(
                    case_id=c1.id,
                    week_number=1,
                    patient_state="Improving",
                    fever_status="Afebrile",
                    adherence_pct=100,
                    parasite_clearance="Cleared",
                    notes="Completed 3-day AS-SP + Day-2 Primaquine. Household LLIN verified by ASHA.",
                    reported_by="ASHA Satyavati (Paderu)",
                    uploader_role="anm",
                )
            )
            c1.clinical_state = "Improving"
        if db.query(PatientReport).filter(PatientReport.case_id == c1.id).count() == 0:
            p1 = uploads_dir / "MLR-ASR-2026-001_rdt_report.txt"
            p1.write_text(
                "NCVBDC Bivalent RDT Report\nCase: MLR-ASR-2026-001 (Killo Raju)\n"
                "Result: P. falciparum Positive (Pf band strong)\nVillage: Chintalaveedhi, Paderu\n",
                encoding="utf-8",
            )
            db.add(
                PatientReport(
                    case_id=c1.id,
                    report_type="RDT Photo",
                    file_name="MLR-ASR-2026-001_rdt_report.txt",
                    stored_path=str(p1),
                    content_type="text/plain",
                    clinical_findings="Bivalent RDT Pf band positive at 15 min; AS-SP started immediately.",
                    uploaded_by="ASHA Satyavati (Paderu)",
                    uploader_role="anm",
                )
            )

    if "MLR-ASR-2026-002" in asr_map:
        c2 = asr_map["MLR-ASR-2026-002"]
        if db.query(PatientReport).filter(PatientReport.case_id == c2.id).count() == 0:
            p2 = uploads_dir / "MLR-ASR-2026-002_microscopy_m2.txt"
            p2.write_text(
                "IHIP M2 Microscopy Smear Report\nCase: MLR-ASR-2026-002 (Gemmeli Lakshmi)\n"
                "Result: P. falciparum ring stages (+2)\nPregnancy: 2nd Trimester — PQ Held.\n",
                encoding="utf-8",
            )
            db.add(
                PatientReport(
                    case_id=c2.id,
                    report_type="Microscopy Slide Report",
                    file_name="MLR-ASR-2026-002_microscopy_m2.txt",
                    stored_path=str(p2),
                    content_type="text/plain",
                    clinical_findings="Thick/thin smear concordant Pf; 2nd trimester ACT-SP safe, PQ held.",
                    uploaded_by="MPW Srinivas Rao (Paderu)",
                    uploader_role="phc_mo",
                )
            )

    if "MLR-ASR-2026-003" in asr_map:
        c3 = asr_map["MLR-ASR-2026-003"]
        if db.query(WeeklyReport).filter(WeeklyReport.case_id == c3.id).count() == 0:
            db.add_all(
                [
                    WeeklyReport(
                        case_id=c3.id,
                        week_number=1,
                        patient_state="Improving",
                        fever_status="Afebrile",
                        adherence_pct=100,
                        parasite_clearance="Cleared",
                        notes="Completed 3-day Chloroquine; Day 7 of 14-day Primaquine.",
                        reported_by="ASHA Padmavathi (Chintapalli)",
                        uploader_role="anm",
                    ),
                    WeeklyReport(
                        case_id=c3.id,
                        week_number=2,
                        patient_state="Cured",
                        fever_status="Afebrile",
                        adherence_pct=100,
                        parasite_clearance="Cleared",
                        notes="14-day Primaquine radical cure completed without adverse events.",
                        reported_by="Dr. K. Venkata Rao (MO, Chintapalli)",
                        uploader_role="phc_mo",
                    ),
                ]
            )
            c3.clinical_state = "Cured"

    today = date.today()
    for uid, v_type, offset, loc, worker in [
        (
            "MLR-ASR-2026-001",
            "Week 1 PHC Microscopy Follow-Up",
            3,
            "Paderu PHC",
            "PHC Lab Tech / MO",
        ),
        (
            "MLR-ASR-2026-002",
            "72-Hour Maternal Malaria Check",
            2,
            "Chintalaveedhi SC, Paderu",
            "ANM Satyavati (Paderu)",
        ),
    ]:
        if uid in asr_map:
            c_obj = asr_map[uid]
            if db.query(ScheduledVisit).filter(ScheduledVisit.case_id == c_obj.id).count() == 0:
                db.add(
                    ScheduledVisit(
                        case_id=c_obj.id,
                        visit_type=v_type,
                        scheduled_date=(today + timedelta(days=offset)).isoformat(),
                        time_slot="09:00 AM - 11:00 AM",
                        facility_or_location=loc,
                        assigned_to=worker,
                        status="Scheduled",
                        booked_by="ASR District Scheduler",
                        notes="ICMR-NCVBDC scheduled follow-up visit.",
                    )
                )

    if db.query(HazardReport).count() == 0:
        db.add(
            HazardReport(
                report_uid="HZD-ASR-2026-001",
                reporter_abha="91-2814-6620-1104",
                reporter_name="Killo Raju (Chintalaveedhi, Paderu)",
                reporter_role="citizen",
                hazard_type="Stagnant Water",
                severity="High",
                description="Stagnant rainwater pool near handpump with heavy mosquito breeding.",
                district="Alluri Sitharama Raju",
                block="Paderu",
                village="Chintalaveedhi",
                address_hint="Near Chintalaveedhi Anganwadi",
                latitude=18.0845,
                longitude=82.6638,
                status="Reported",
                assigned_team="Pending Assignment",
            )
        )

    db.commit()
    _backfill_137_responses(db, all_cases)
    _seed_asr_framework_data(db)


def _backfill_137_responses(db: Session, all_cases: list[MalariaCase]) -> None:
    """Strictly additive, IntegrityError-safe 1-3-7 SLA backfill for existing cases."""
    now = datetime.now(timezone.utc)
    for c in all_cases:
        exists = db.query(CaseResponse137).filter(CaseResponse137.case_id == c.id).first()
        if exists:
            continue
        created = c.created_at or now
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)

        if c.case_uid == "MLR-ASR-2026-001":
            rec = CaseResponse137(
                case_id=c.id,
                day1_notified_at=created + timedelta(hours=4),
                day1_notified_by="ASHA Satyavati (Paderu)",
                day1_within_sla=True,
                day1_notes="Notified within 4h via RDT screening at Chintalaveedhi.",
                day3_investigated_at=created + timedelta(hours=36),
                day3_investigated_by="MTS B. Ramakrishna / ANM Satyavati",
                day3_travel_history="None (Local)",
                day3_likely_source="Indigenous - Local Stream (Chintalaveedhi)",
                day3_classification_confirmed="Indigenous",
                day3_within_sla=True,
                day3_notes="Case investigation verified; no interstate travel in past 30 days.",
                overall_sla_status="Day 3 Done",
            )
        elif c.case_uid in {"MLR-ASR-2026-002", "MLR-ASR-2026-003"}:
            rec = CaseResponse137(
                case_id=c.id,
                day1_notified_at=created + timedelta(hours=3),
                day1_notified_by=c.reported_by,
                day1_within_sla=True,
                day1_notes="Day-1 IHIP M1/M2 notification completed within 24h.",
                day3_investigated_at=created + timedelta(hours=30),
                day3_investigated_by="MTS B. Ramakrishna & PHC MO",
                day3_travel_history="None (Local)" if c.case_classification == "Indigenous" else "Interstate Migration",
                day3_likely_source=f"{c.case_classification} - {c.village} Focus",
                day3_classification_confirmed=c.case_classification,
                day3_within_sla=True,
                day3_notes="Day-3 household & travel investigation completed within 72h.",
                day7_completed_at=created + timedelta(hours=110),
                day7_completed_by="MPHW Srinivas Rao & Block RRT",
                day7_racd_screened_households=48 if c.case_uid == "MLR-ASR-2026-002" else 36,
                day7_racd_slides_or_rdts=18 if c.case_uid == "MLR-ASR-2026-002" else 14,
                day7_vector_control_actions="Focal IRS + LLIN check + Friday Dry Day + Temephos larviciding",
                day7_within_sla=True,
                day7_notes="Day-7 50-household RACD & focal vector control completed within 168h.",
                overall_sla_status="Completed (1-3-7)",
            )
        else:
            rec = CaseResponse137(
                case_id=c.id,
                day1_notified_at=created,
                day1_notified_by=c.reported_by or "ASHA Worker",
                day1_within_sla=True,
                day1_notes="Day-1 notification logged on case registration.",
                overall_sla_status="Day 1 Done",
            )
        try:
            db.add(rec)
            db.flush()
        except IntegrityError:
            db.rollback()
    db.commit()


def _seed_asr_framework_data(db: Session) -> None:
    """Seed 9-point inspections, 10-role work calendar tasks, and VC1-VC6 logs additively."""
    today = date.today()
    today_iso = today.isoformat()
    now_utc = datetime.now(timezone.utc)

    if db.query(FieldInspection).count() == 0:
        inspections = [
            FieldInspection(
                inspection_uid="INSP-ASR-2026-001",
                district="Alluri Sitharama Raju",
                block="Paderu",
                phc_name="Paderu PHC",
                sub_center="Chintalaveedhi SC",
                village="Chintalaveedhi",
                inspector_role="health_supervisor",
                inspector_name="HS K. Narayana (Paderu Sector)",
                inspected_staff_role="asha",
                inspected_staff_name="ASHA Satyavati",
                inspection_date=(today - timedelta(days=2)).isoformat(),
                household_coverage_ok=True,
                fever_surveillance_ok=True,
                testing_ok=True,
                treatment_ok=True,
                followup_ok=True,
                llin_ok=True,
                irs_ok=True,
                registers_ok=True,
                reporting_ok=True,
                score_out_of_9=9,
                compliance_pct=100.0,
                observations="Fortnightly house-to-house ACD, 1-3-7 timelines, and Friday Dry Day registers verified.",
                corrective_action="Maintain current RDT buffer above 250 tests.",
                status="Compliant",
            ),
            FieldInspection(
                inspection_uid="INSP-ASR-2026-002",
                district="Alluri Sitharama Raju",
                block="Chintapalli",
                phc_name="Chintapalli PHC",
                sub_center="Lothugedda SC",
                village="Lothugedda",
                inspector_role="mts",
                inspector_name="MTS B. Ramakrishna",
                inspected_staff_role="mphw",
                inspected_staff_name="MPHW Raju Babu",
                inspection_date=(today - timedelta(days=4)).isoformat(),
                household_coverage_ok=True,
                fever_surveillance_ok=True,
                testing_ok=True,
                treatment_ok=True,
                followup_ok=True,
                llin_ok=True,
                irs_ok=False,
                registers_ok=True,
                reporting_ok=True,
                score_out_of_9=8,
                compliance_pct=88.9,
                observations="12 locked houses pending mop-up spray in Lothugedda hamlet.",
                corrective_action="Complete IRS mop-up for locked houses within 72 hours.",
                status="Compliant",
            ),
            FieldInspection(
                inspection_uid="INSP-ASR-2026-003",
                district="Alluri Sitharama Raju",
                block="Araku Valley",
                phc_name="Araku Valley PHC",
                sub_center="Padmapuram SC",
                village="Padmapuram",
                inspector_role="mpheo",
                inspector_name="MPHEO G. Satyanarayana",
                inspected_staff_role="anm",
                inspected_staff_name="ANM Parvathi",
                inspection_date=(today - timedelta(days=1)).isoformat(),
                household_coverage_ok=True,
                fever_surveillance_ok=True,
                testing_ok=True,
                treatment_ok=True,
                followup_ok=False,
                llin_ok=True,
                irs_ok=False,
                registers_ok=True,
                reporting_ok=False,
                score_out_of_9=6,
                compliance_pct=66.7,
                observations="Day-7 RACD follow-up documentation and IHIP Form-P sync delayed by 1 day.",
                corrective_action="Complete RACD line-list and upload IHIP Form-P before Friday review.",
                status="Needs Action",
            ),
            FieldInspection(
                inspection_uid="INSP-ASR-2026-004",
                district="Alluri Sitharama Raju",
                block="Rampachodavaram",
                phc_name="Rampachodavaram PHC",
                sub_center="Maredumilli SC",
                village="Maredumilli",
                inspector_role="dmo",
                inspector_name="Dr. M. Suryanarayana (DMO, ASR)",
                inspected_staff_role="phc_mo",
                inspected_staff_name="MO Maredumilli PHC",
                inspection_date=(today - timedelta(days=3)).isoformat(),
                household_coverage_ok=True,
                fever_surveillance_ok=True,
                testing_ok=False,
                treatment_ok=True,
                followup_ok=False,
                llin_ok=False,
                irs_ok=False,
                registers_ok=True,
                reporting_ok=False,
                score_out_of_9=4,
                compliance_pct=44.4,
                observations="LLIN stock below reorder threshold; microscopy slide turnaround > 48h.",
                corrective_action="Urgent LLIN replenishment (500 nets) and PHC lab technician refresher.",
                status="Critical Gap",
            ),
        ]
        for insp in inspections:
            try:
                db.add(insp)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(WorkCalendarTask).count() == 0:
        tasks = [
            WorkCalendarTask(
                task_uid="TSK-ASHA-001",
                role="asha",
                cadence="Daily",
                title="Active Fever Screening & 24h Bivalent RDT Testing",
                description="Screen fever households, test within 24h, notify positive cases (1-3-7 Day 1), and supervise DOT doses.",
                scheduled_day_hint="Daily Morning Beat",
                due_date=today_iso,
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-ASHA-002",
                role="asha",
                cadence="Weekly",
                title="Friday Dry Day — Source Reduction & Stagnant Water Drain",
                description="Conduct Friday Dry Day household container emptying, water-tank scrubbing, and IEC per NCVBDC 26 Sep 2025 advisory.",
                scheduled_day_hint="Every Friday (Dry Day)",
                due_date=today_iso,
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-ASHA-003",
                role="asha",
                cadence="Monthly",
                title="Fortnightly House-to-House ACD & M1 Register Reconciliation",
                description="Complete 1st & 15th fortnightly house-to-house active fever surveillance and submit M1 summary to ANM.",
                scheduled_day_hint="Fortnightly (1st & 15th)",
                due_date=(today - timedelta(days=1)).isoformat(),
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="Overdue",
                priority="Critical",
            ),
            WorkCalendarTask(
                task_uid="TSK-ANM-001",
                role="anm",
                cadence="Daily",
                title="Sub-Centre M1/M2 Verification & Maternal Malaria Screening",
                description="Verify ASHA RDTs, screen ANC mothers, update IHIP Form S/P, and replenish ASHA RDT/ACT kits.",
                scheduled_day_hint="Daily OPD / Field",
                due_date=today_iso,
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="In Progress",
                priority="Normal",
            ),
            WorkCalendarTask(
                task_uid="TSK-ANM-002",
                role="anm",
                cadence="Weekly",
                title="Friday Dry Day Convergence & High-Risk Hamlet Check",
                description="Supervise ASHA Friday Dry Day drives and verify 14-day Primaquine adherence logs.",
                scheduled_day_hint="Every Friday (Dry Day)",
                due_date=today_iso,
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-MPHW-001",
                role="mphw",
                cadence="Daily",
                title="Active Blood Smear Collection & Day-7 RACD Follow-Up",
                description="Collect thick/thin blood smears for M2, conduct 50-household RACD around positive cases.",
                scheduled_day_hint="Daily Field Visit",
                due_date=today_iso,
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-MPHW-002",
                role="mphw",
                cadence="Weekly",
                title="VC1/VC4 Friday Dry Day Larval Survey & Temephos Application",
                description="Execute VC1 breeding site micro-plan and VC4 larval source management (Temephos/Bti/Gambusia) in tribal streams.",
                scheduled_day_hint="Every Friday (Dry Day)",
                due_date=today_iso,
                block="Paderu",
                sub_center="Chintalaveedhi SC",
                status="Completed",
                priority="Normal",
                completed_by="MPHW Srinivas Rao",
                completed_at=now_utc,
            ),
            WorkCalendarTask(
                task_uid="TSK-HS-001",
                role="health_supervisor",
                cadence="Weekly",
                title="Sector 9-Point Supervisory Field Inspection (2 Sub-Centres)",
                description="Complete 9-point checklist verification (ACD, Testing, Treatment, 1-3-7, LLIN, IRS, Registers, IHIP).",
                scheduled_day_hint="Every Wednesday & Friday",
                due_date=today_iso,
                block="Paderu",
                sub_center="Paderu Sector",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-HS-002",
                role="health_supervisor",
                cadence="Monthly",
                title="Sector M1-M4 & Stock Indenting Reconciliation",
                description="Audit Sub-Centre M1/M2 registers and balance RDT/ACT/PQ stock across Paderu Sector.",
                scheduled_day_hint="25th of Every Month",
                due_date=(today + timedelta(days=5)).isoformat(),
                block="Paderu",
                sub_center="Paderu Sector",
                status="Pending",
                priority="Normal",
            ),
            WorkCalendarTask(
                task_uid="TSK-MTS-001",
                role="mts",
                cadence="Daily",
                title="1-3-7 Day-3 Investigation & Day-7 Focus Entomology Audit",
                description="Verify travel history, likely source, Indigenous/Imported/Relapse classification, and focal IRS/RACD.",
                scheduled_day_hint="Within 72h of Notification",
                due_date=today_iso,
                block="Chintapalli",
                sub_center="Chintapalli Cluster",
                status="Pending",
                priority="Critical",
            ),
            WorkCalendarTask(
                task_uid="TSK-MTS-002",
                role="mts",
                cadence="Monthly",
                title="VC2 IRS Spray Quality & VC6 Entomological Consolidation Report",
                description="Audit VC2 IRS room coverage, mop-up lock houses, and submit VC6 monthly entomological consolidation.",
                scheduled_day_hint="Monthly (Last Week)",
                due_date=(today + timedelta(days=4)).isoformat(),
                block="Chintapalli",
                sub_center="Chintapalli Cluster",
                status="In Progress",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-MPHEO-001",
                role="mpheo",
                cadence="Weekly",
                title="Block Friday Dry Day & Inter-Departmental Convergence",
                description="Coordinate Panchayat, School, Ashram Hostel & Tribal Welfare Friday Dry Day drives and VC1-VC6 logs.",
                scheduled_day_hint="Every Friday (Dry Day)",
                due_date=today_iso,
                block="Araku Valley",
                sub_center="Araku Block HQ",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-MPHEO-002",
                role="mpheo",
                cadence="Monthly",
                title="Sub-Unit M1-M4 & VC6 Consolidation Submission",
                description="Consolidate block M4 epidemiological and VC6 vector control formats for DMO review.",
                scheduled_day_hint="Monthly (5th)",
                due_date=(today + timedelta(days=3)).isoformat(),
                block="Araku Valley",
                sub_center="Araku Block HQ",
                status="Pending",
                priority="Normal",
            ),
            WorkCalendarTask(
                task_uid="TSK-MO-001",
                role="phc_mo",
                cadence="Daily",
                title="PHC Clinical Review, Severe Referral & 72h Failure Check",
                description="Confirm ICMR weight/pregnancy/G6PD regimens, Day-3 case classification, and severe malaria FRU referrals.",
                scheduled_day_hint="Daily PHC OPD",
                due_date=today_iso,
                block="Paderu",
                sub_center="Paderu PHC",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-MO-002",
                role="phc_mo",
                cadence="Monthly",
                title="PHC IHIP M4 Certification & 9-Point Supervisory Review",
                description="Sign off monthly PHC M4 report and review 9-point inspection gaps with Health Supervisors.",
                scheduled_day_hint="Monthly (Last Working Day)",
                due_date=(today + timedelta(days=6)).isoformat(),
                block="Paderu",
                sub_center="Paderu PHC",
                status="Pending",
                priority="Normal",
            ),
            WorkCalendarTask(
                task_uid="TSK-DVBD-001",
                role="dvbd_consultant",
                cadence="Weekly",
                title="District 1-3-7 SLA & VC1-VC6 Technical Compliance Audit",
                description="Review all pending Day-3/Day-7 SLA items, slide concordance, and Ashram hostel screening.",
                scheduled_day_hint="Every Monday & Friday",
                due_date=today_iso,
                block="Paderu",
                sub_center="ASR District HQ",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-DMO-001",
                role="dmo",
                cadence="Weekly",
                title="DMO Supportive Supervision & PHC Multi-Metric Ranking Review",
                description="Review non-punitive PHC ranking (coverage, testing, treatment, 1-3-7, zero mortality, VC) and dispatch RRTs.",
                scheduled_day_hint="Every Tuesday",
                due_date=today_iso,
                block="Paderu",
                sub_center="ASR District HQ",
                status="Pending",
                priority="High",
            ),
            WorkCalendarTask(
                task_uid="TSK-DMHO-001",
                role="dmho",
                cadence="Monthly",
                title="District Administrative Order & ITDA PO Convergence Review",
                description="Chair monthly 10-point District Administrative Order review with PO ITDA, DMO, DVBD, and PHC MOs.",
                scheduled_day_hint="Monthly District Task Force",
                due_date=(today + timedelta(days=2)).isoformat(),
                block="Paderu",
                sub_center="DM&HO Office, Paderu",
                status="Pending",
                priority="High",
            ),
        ]
        for t in tasks:
            try:
                db.add(t)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(VectorControlLog).count() == 0:
        period = today.strftime("%Y-%m")
        vc_logs = [
            VectorControlLog(
                record_uid="VC1-ASR-2026-001",
                format_code="VC1",
                format_title="VC1 — Breeding Site & Source Reduction Micro-Plan",
                district="Alluri Sitharama Raju",
                block="Paderu",
                phc_name="Paderu PHC",
                village="Chintalaveedhi",
                reporting_period=period,
                target_units=180,
                covered_units=168,
                coverage_pct=93.3,
                dry_day_observed=True,
                larvicide_used="Source Reduction (Friday Dry Day)",
                llin_distributed=0,
                irs_rooms_sprayed=0,
                submitted_by="ASHA Satyavati & MPHW Srinivas Rao",
                submitted_role="mphw",
                remarks="Friday Dry Day breeding site emptying & stream margin clearance across 168/180 households.",
            ),
            VectorControlLog(
                record_uid="VC2-ASR-2026-002",
                format_code="VC2",
                format_title="VC2 — IRS Daily & Round-wise Spray Coverage Register",
                district="Alluri Sitharama Raju",
                block="Paderu",
                phc_name="Paderu PHC",
                village="Chintalaveedhi",
                reporting_period=period,
                target_units=420,
                covered_units=374,
                coverage_pct=89.0,
                dry_day_observed=False,
                larvicide_used="",
                llin_distributed=0,
                irs_rooms_sprayed=374,
                submitted_by="MTS B. Ramakrishna",
                submitted_role="mts",
                remarks="Alpha-cypermethrin 5% WP focal IRS round; 374/420 rooms sprayed, lock-house mop-up scheduled.",
            ),
            VectorControlLog(
                record_uid="VC3-ASR-2026-003",
                format_code="VC3",
                format_title="VC3 — LLIN Distribution & Household Utilization Register",
                district="Alluri Sitharama Raju",
                block="Araku Valley",
                phc_name="Araku Valley PHC",
                village="Padmapuram",
                reporting_period=period,
                target_units=320,
                covered_units=295,
                coverage_pct=92.2,
                dry_day_observed=False,
                larvicide_used="",
                llin_distributed=295,
                irs_rooms_sprayed=0,
                submitted_by="MPHEO G. Satyanarayana",
                submitted_role="mpheo",
                remarks="Priority LLIN saturation & nocturnal usage check for ANC mothers and Ashram hostel dormitories.",
            ),
            VectorControlLog(
                record_uid="VC4-ASR-2026-004",
                format_code="VC4",
                format_title="VC4 — Larval Source Management & Friday Dry Day Action Log",
                district="Alluri Sitharama Raju",
                block="Chintapalli",
                phc_name="Chintapalli PHC",
                village="Lothugedda",
                reporting_period=period,
                target_units=45,
                covered_units=41,
                coverage_pct=91.1,
                dry_day_observed=True,
                larvicide_used="Temephos 50% EC + Bti + Gambusia",
                llin_distributed=0,
                irs_rooms_sprayed=0,
                submitted_by="MPHW Raju Babu",
                submitted_role="mphw",
                remarks="Friday Dry Day container clearance + 41 perennial stream margins & check-dam pools treated.",
            ),
            VectorControlLog(
                record_uid="VC5-ASR-2026-005",
                format_code="VC5",
                format_title="VC5 — Vector Control Commodity & Equipment Stock Ledger",
                district="Alluri Sitharama Raju",
                block="Chintapalli",
                phc_name="Chintapalli PHC",
                village="Lothugedda",
                reporting_period=period,
                target_units=100,
                covered_units=92,
                coverage_pct=92.0,
                dry_day_observed=False,
                larvicide_used="Temephos / Bti / Stirrup Pumps",
                llin_distributed=180,
                irs_rooms_sprayed=0,
                submitted_by="HS K. Narayana & MPHEO",
                submitted_role="mpheo",
                remarks="Opening/issue/closing balances verified for LLINs, IRS SP, Temephos, Bti, and stirrup pumps.",
            ),
            VectorControlLog(
                record_uid="VC6-ASR-2026-006",
                format_code="VC6",
                format_title="VC6 — Monthly Vector Control Consolidation & Entomological Report",
                district="Alluri Sitharama Raju",
                block="Rampachodavaram",
                phc_name="Rampachodavaram PHC",
                village="Maredumilli",
                reporting_period=period,
                target_units=120,
                covered_units=96,
                coverage_pct=80.0,
                dry_day_observed=True,
                larvicide_used="Temephos + Friday Dry Day",
                llin_distributed=140,
                irs_rooms_sprayed=210,
                submitted_by="Dr. P. Sailaja (DVBD Consultant) & MPHEO",
                submitted_role="dvbd_consultant",
                remarks="Monthly VC1-VC5 consolidation & Anopheles culicifacies/fluviatilis density within threshold.",
            ),
        ]
        for vc in vc_logs:
            try:
                db.add(vc)
                db.flush()
            except IntegrityError:
                db.rollback()

    _seed_extended_asr_features(db)
    db.commit()


def _seed_extended_asr_features(db: Session) -> None:
    """Idempotently seed realistic ASR District data for the 9 extended malaria control modules."""
    today = date.today()
    today_iso = today.isoformat()

    if db.query(CorrectiveAction).count() == 0:
        actions = [
            CorrectiveAction(
                action_uid="CA-ASR-2026-001",
                district="Alluri Sitharama Raju",
                phc="Paderu PHC",
                block="Paderu",
                observation="Two remote tribal hamlets in Chintalaveedhi SC missed fortnightly ACD visit due to stream flooding.",
                assigned_to="MPHEO G. Satyanarayana & ASHA Satyavati",
                due_date=(today + timedelta(days=5)).isoformat(),
                status="In Progress",
                closure_notes="Mobile fever team dispatched via jeep on alternate forest track.",
            ),
            CorrectiveAction(
                action_uid="CA-ASR-2026-002",
                district="Alluri Sitharama Raju",
                phc="Chintapalli PHC",
                block="Chintapalli",
                observation="Microscopy slide turnaround time exceeded 48 hours for Lothugedda sub-center samples.",
                assigned_to="PHC MO Chintapalli & Lab Technician",
                due_date=(today + timedelta(days=3)).isoformat(),
                status="Open",
                closure_notes="",
            ),
            CorrectiveAction(
                action_uid="CA-ASR-2026-003",
                district="Alluri Sitharama Raju",
                phc="G. Madugula PHC",
                block="G. Madugula",
                observation="LLIN nocturnal sleeping verification below 80% in Solabham forest-fringe habitation.",
                assigned_to="Health Supervisor & ASHA G. Madugula",
                due_date=(today + timedelta(days=7)).isoformat(),
                status="Open",
                closure_notes="",
            ),
            CorrectiveAction(
                action_uid="CA-ASR-2026-004",
                district="Alluri Sitharama Raju",
                phc="Araku Valley PHC",
                block="Araku Valley",
                observation="Ashram school hostel water tanks needed Friday Dry Day scrubbing and larvicide dosing.",
                assigned_to="MPHW Araku Valley & Hostel Warden",
                due_date=(today - timedelta(days=2)).isoformat(),
                status="Closed",
                closure_notes="Verified 100% Friday Dry Day clearance and Temephos 50% EC dosing completed.",
            ),
            CorrectiveAction(
                action_uid="CA-ASR-2026-005",
                district="Alluri Sitharama Raju",
                phc="Rampachodavaram PHC",
                block="Rampachodavaram",
                observation="IRS spray pump nozzle tips worn out in Maredumilli sub-unit; replacement indented.",
                assigned_to="MTS Rampachodavaram & DMO Store",
                due_date=(today + timedelta(days=4)).isoformat(),
                status="In Progress",
                closure_notes="20 brass nozzle tips approved by DMO; dispatch scheduled.",
            ),
        ]
        for item in actions:
            try:
                db.add(item)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(HouseholdRegister).count() == 0:
        households = [
            HouseholdRegister(
                household_uid="HH-ASR-PAD-001",
                district="Alluri Sitharama Raju",
                block="Paderu",
                village="Chintalaveedhi",
                habitation="Chintalaveedhi Main",
                head_of_household="Killo Sanyasi",
                members_count=5,
                llin_distributed=3,
                llin_sleeping_verified=True,
                last_fortnightly_survey_date=(today - timedelta(days=3)).isoformat(),
                fever_cases_found=1,
                missed_habitation=False,
                surveyed_by="ASHA Satyavati",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-PAD-002",
                district="Alluri Sitharama Raju",
                block="Paderu",
                village="Chintalaveedhi",
                habitation="Konda Guda Hamlet",
                head_of_household="Gemmeli Chinna Rao",
                members_count=4,
                llin_distributed=2,
                llin_sleeping_verified=False,
                last_fortnightly_survey_date=(today - timedelta(days=19)).isoformat(),
                fever_cases_found=0,
                missed_habitation=True,
                surveyed_by="ASHA Satyavati",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-ARA-003",
                district="Alluri Sitharama Raju",
                block="Araku Valley",
                village="Padmapuram",
                habitation="Padmapuram Colony",
                head_of_household="Vanthala Ramaiah",
                members_count=6,
                llin_distributed=3,
                llin_sleeping_verified=True,
                last_fortnightly_survey_date=(today - timedelta(days=4)).isoformat(),
                fever_cases_found=1,
                missed_habitation=False,
                surveyed_by="ASHA Bhavani (Araku)",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-ARA-004",
                district="Alluri Sitharama Raju",
                block="Araku Valley",
                village="Dumbriguda",
                habitation="Ghat Road Tanda",
                head_of_household="Pangi Kondamma",
                members_count=3,
                llin_distributed=2,
                llin_sleeping_verified=True,
                last_fortnightly_survey_date=(today - timedelta(days=6)).isoformat(),
                fever_cases_found=0,
                missed_habitation=False,
                surveyed_by="MPHW Prakash (Araku)",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-CHI-005",
                district="Alluri Sitharama Raju",
                block="Chintapalli",
                village="Lothugedda",
                habitation="Lothugedda Stream Colony",
                head_of_household="Korra Devudu",
                members_count=5,
                llin_distributed=3,
                llin_sleeping_verified=True,
                last_fortnightly_survey_date=(today - timedelta(days=2)).isoformat(),
                fever_cases_found=2,
                missed_habitation=False,
                surveyed_by="ASHA Padmavathi",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-GMD-006",
                district="Alluri Sitharama Raju",
                block="G. Madugula",
                village="Solabham",
                habitation="Solabham Hilltop",
                head_of_household="Muvvala Appanna",
                members_count=4,
                llin_distributed=2,
                llin_sleeping_verified=False,
                last_fortnightly_survey_date="",
                fever_cases_found=0,
                missed_habitation=True,
                surveyed_by="Unassigned (Remote Hamlet)",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-GMD-007",
                district="Alluri Sitharama Raju",
                block="G. Madugula",
                village="G. Madugula",
                habitation="Market Veedhi",
                head_of_household="Sabbavarapu Nookalu",
                members_count=5,
                llin_distributed=3,
                llin_sleeping_verified=True,
                last_fortnightly_survey_date=(today - timedelta(days=5)).isoformat(),
                fever_cases_found=0,
                missed_habitation=False,
                surveyed_by="ASHA Kumari (G. Madugula)",
            ),
            HouseholdRegister(
                household_uid="HH-ASR-RMP-008",
                district="Alluri Sitharama Raju",
                block="Rampachodavaram",
                village="Maredumilli",
                habitation="Maredumilli Forest Fringe",
                head_of_household="Karam Veeranna",
                members_count=4,
                llin_distributed=2,
                llin_sleeping_verified=True,
                last_fortnightly_survey_date=(today - timedelta(days=7)).isoformat(),
                fever_cases_found=1,
                missed_habitation=False,
                surveyed_by="ASHA Jyothi",
            ),
        ]
        for hh in households:
            try:
                db.add(hh)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(UrgentEscalation).count() == 0:
        escalations = [
            UrgentEscalation(
                escalation_uid="ESC-ASR-2026-001",
                severity="Severe Malaria",
                district="Alluri Sitharama Raju",
                block="Paderu",
                phc="Paderu PHC",
                village="Chintalaveedhi",
                patient_name="Gemmeli Lakshmi",
                case_uid="MLR-ASR-2026-002",
                danger_signs="High-grade fever, persistent vomiting, 2nd trimester pregnancy with P. falciparum",
                reported_by="MPW Srinivas Rao (Paderu)",
                escalated_to="PHC MO Paderu & DMO ASR",
                status="Acknowledged",
                audit_findings="Pre-referral IV Artesunate initiated; admitted to Area Hospital Paderu.",
                referral_facility="Area Hospital Paderu",
            ),
            UrgentEscalation(
                escalation_uid="ESC-ASR-2026-002",
                severity="Unusual Cluster",
                district="Alluri Sitharama Raju",
                block="Chintapalli",
                phc="Chintapalli PHC",
                village="Lothugedda",
                patient_name="Cluster (4 fever positives in 7 days)",
                case_uid="MLR-ASR-2026-003",
                danger_signs="4 indigenous positives clustered within 500m of perennial stream",
                reported_by="ASHA Padmavathi (Chintapalli)",
                escalated_to="DMO ASR & RRT Chintapalli",
                status="Open",
                audit_findings="Focal IRS and 50-household RACD initiated under 1-3-7 Day-7 protocol.",
                referral_facility="CHC Chintapalli",
            ),
            UrgentEscalation(
                escalation_uid="ESC-ASR-2026-003",
                severity="Severe Malaria",
                district="Alluri Sitharama Raju",
                block="G. Madugula",
                phc="G. Madugula PHC",
                village="Solabham",
                patient_name="Killo Somulu",
                case_uid="",
                danger_signs="Altered sensorium, severe anemia (Hb 6.2 g/dL), positive Pf RDT",
                reported_by="PHC MO G. Madugula",
                escalated_to="DMO & DM&HO ASR",
                status="Resolved",
                audit_findings="Stabilized at Area Hospital Paderu; discharged after full IV Artesunate + ACT.",
                referral_facility="Area Hospital Paderu",
            ),
        ]
        for esc in escalations:
            try:
                db.add(esc)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(PhcMicroplan).count() == 0:
        microplans = [
            PhcMicroplan(
                microplan_uid="MP-ASR-PAD-2026",
                district="Alluri Sitharama Raju",
                phc="Paderu PHC",
                subunit="Chintalaveedhi Sub-Unit",
                block="Paderu",
                high_risk_villages_count=14,
                priority_villages="Chintalaveedhi, Konda Guda, Minumuluru, Modapalli",
                monthly_fever_target=480,
                monthly_rdt_target=420,
                irs_round1_date="2026-05-15",
                irs_round2_date="2026-08-15",
                llin_target=3200,
                status="Active",
                prepared_by="PHC MO Paderu & MPHEO",
            ),
            PhcMicroplan(
                microplan_uid="MP-ASR-ARA-2026",
                district="Alluri Sitharama Raju",
                phc="Araku Valley PHC",
                subunit="Padmapuram Sub-Unit",
                block="Araku Valley",
                high_risk_villages_count=11,
                priority_villages="Padmapuram, Dumbriguda, Sunkarametta, Chompi",
                monthly_fever_target=410,
                monthly_rdt_target=360,
                irs_round1_date="2026-05-20",
                irs_round2_date="2026-08-20",
                llin_target=2800,
                status="Active",
                prepared_by="PHC MO Araku Valley",
            ),
            PhcMicroplan(
                microplan_uid="MP-ASR-CHI-2026",
                district="Alluri Sitharama Raju",
                phc="Chintapalli PHC",
                subunit="Lothugedda Sub-Unit",
                block="Chintapalli",
                high_risk_villages_count=18,
                priority_villages="Lothugedda, Lambasingi, Tajangi, Sapparla",
                monthly_fever_target=520,
                monthly_rdt_target=470,
                irs_round1_date="2026-05-10",
                irs_round2_date="2026-08-10",
                llin_target=3900,
                status="Active",
                prepared_by="PHC MO Chintapalli & MTS",
            ),
            PhcMicroplan(
                microplan_uid="MP-ASR-GMD-2026",
                district="Alluri Sitharama Raju",
                phc="G. Madugula PHC",
                subunit="Solabham Sub-Unit",
                block="G. Madugula",
                high_risk_villages_count=16,
                priority_villages="Solabham, Gemmeli, Vanjari, Nurmathi",
                monthly_fever_target=390,
                monthly_rdt_target=350,
                irs_round1_date="2026-05-12",
                irs_round2_date="2026-08-12",
                llin_target=3100,
                status="Approved",
                prepared_by="PHC MO G. Madugula",
            ),
            PhcMicroplan(
                microplan_uid="MP-ASR-RMP-2026",
                district="Alluri Sitharama Raju",
                phc="Rampachodavaram PHC",
                subunit="Maredumilli Sub-Unit",
                block="Rampachodavaram",
                high_risk_villages_count=15,
                priority_villages="Maredumilli, Valamuru, Gudisa, Chintoor Border",
                monthly_fever_target=460,
                monthly_rdt_target=410,
                irs_round1_date="2026-05-18",
                irs_round2_date="2026-08-18",
                llin_target=3400,
                status="Active",
                prepared_by="PHC MO Rampachodavaram",
            ),
        ]
        for mp in microplans:
            try:
                db.add(mp)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(LogisticsIndent).count() == 0:
        indents = [
            LogisticsIndent(
                indent_uid="IND-ASR-2026-001",
                district="Alluri Sitharama Raju",
                category="IRS Insecticide",
                item_name="Alpha-Cypermethrin 5% WP (25kg drums)",
                phc="Chintapalli PHC",
                block="Chintapalli",
                current_qty=6,
                required_qty=24,
                urgency="Critical",
                escalated_to="DM&HO",
                status="Approved",
                remarks="Pre-monsoon Round-1 IRS stock needed for 18 high-risk forest-fringe villages.",
            ),
            LogisticsIndent(
                indent_uid="IND-ASR-2026-002",
                district="Alluri Sitharama Raju",
                category="Spray Pumps & PPE",
                item_name="Hudson Stirrup Pumps + Brass Nozzle Tips + N95 PPE Kits",
                phc="Rampachodavaram PHC",
                block="Rampachodavaram",
                current_qty=8,
                required_qty=20,
                urgency="Urgent",
                escalated_to="DMO",
                status="Pending",
                remarks="12 pumps require nozzle calibration and PPE replacement before IRS.",
            ),
            LogisticsIndent(
                indent_uid="IND-ASR-2026-003",
                district="Alluri Sitharama Raju",
                category="IEC/BCC Materials",
                item_name="Telugu & Tribal Dialect LLIN + Friday Dry Day Flipcharts",
                phc="G. Madugula PHC",
                block="G. Madugula",
                current_qty=40,
                required_qty=250,
                urgency="Normal",
                escalated_to="ITDA PO",
                status="Dispatched",
                remarks="For Ashram schools, weekly tribal shandies, and Gram Sabhas.",
            ),
            LogisticsIndent(
                indent_uid="IND-ASR-2026-004",
                district="Alluri Sitharama Raju",
                category="Lab & Transport",
                item_name="JSB Stain Kits, Glass Slides & Mobile Jeep POL Allocation",
                phc="Paderu PHC",
                block="Paderu",
                current_qty=120,
                required_qty=500,
                urgency="Urgent",
                escalated_to="DMO",
                status="Approved",
                remarks="Supports 24-hour microscopy cross-checking for RDT positives.",
            ),
            LogisticsIndent(
                indent_uid="IND-ASR-2026-005",
                district="Alluri Sitharama Raju",
                category="Manpower Vacancy",
                item_name="MPHW (Male) & Lab Technician Contractual Deployment",
                phc="G. Madugula PHC",
                block="G. Madugula",
                current_qty=2,
                required_qty=5,
                urgency="Critical",
                escalated_to="ITDA PO",
                status="Pending",
                remarks="3 remote sub-centers lacking dedicated MPHW for fortnightly ACD.",
            ),
        ]
        for ind in indents:
            try:
                db.add(ind)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(CrossNotification).count() == 0:
        cross_notes = [
            CrossNotification(
                notification_uid="XNOT-ASR-2026-001",
                district="Alluri Sitharama Raju",
                record_type="Migrant Cross-Notification",
                facility_or_source="Araku Railway & Coffee Plantation Labour Camp",
                origin_district_or_state="Koraput, Odisha",
                current_block="Araku Valley",
                village="Padmapuram",
                patient_name="Vanthala Somanna",
                species="P. falciparum",
                test_type="RDT",
                reported_by="CHO Ramesh (Araku PHC)",
                status="Notified",
                notes="Cross-notified to DMO Koraput (Odisha) via IHIP portal; radical ACT+PQ initiated.",
            ),
            CrossNotification(
                notification_uid="XNOT-ASR-2026-002",
                district="Alluri Sitharama Raju",
                record_type="Private Facility Report",
                facility_or_source="Sri Sai Tribal Diagnostic Clinic, Paderu",
                origin_district_or_state="Alluri Sitharama Raju, AP",
                current_block="Paderu",
                village="Minumuluru",
                patient_name="Koda Ramulu",
                species="P. vivax",
                test_type="Microscopy",
                reported_by="Dr. K. Prasad (Private Practitioner)",
                status="Verified",
                notes="Private lab smear confirmed by PHC Paderu LT; 14-day Primaquine follow-up assigned to ASHA.",
            ),
            CrossNotification(
                notification_uid="XNOT-ASR-2026-003",
                district="Alluri Sitharama Raju",
                record_type="Migrant Cross-Notification",
                facility_or_source="Highway Road-Works Camp, Maredumilli",
                origin_district_or_state="Sukma, Chhattisgarh",
                current_block="Rampachodavaram",
                village="Maredumilli",
                patient_name="Madkam Hidma",
                species="Mixed",
                test_type="RDT",
                reported_by="MPHW Maredumilli",
                status="Pending",
                notes="Awaiting inter-state cross-notification acknowledgement from Chhattisgarh NVBDCP.",
            ),
            CrossNotification(
                notification_uid="XNOT-ASR-2026-004",
                district="Alluri Sitharama Raju",
                record_type="Private Facility Report",
                facility_or_source="Chintapalli Mission Hospital",
                origin_district_or_state="Alluri Sitharama Raju, AP",
                current_block="Chintapalli",
                village="Tajangi",
                patient_name="Korra Parvathi",
                species="P. falciparum",
                test_type="RDT",
                reported_by="Mission Hospital Medical Officer",
                status="Verified",
                notes="Reported under statutory notifiable disease mandate within 24h.",
            ),
        ]
        for cn in cross_notes:
            try:
                db.add(cn)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(EntomologySite).count() == 0:
        sites = [
            EntomologySite(
                site_uid="ENT-ASR-2026-001",
                district="Alluri Sitharama Raju",
                village="Chintalaveedhi",
                block="Paderu",
                habitat_type="Perennial Stream",
                latitude=18.0842,
                longitude=82.6635,
                vector_species="An. fluviatilis",
                larval_density="High",
                intervention="Gambusia Fish",
                insecticide_susceptibility="Susceptible to Alpha-Cypermethrin 5% (98% mortality)",
                surveyed_by="DVBD Consultant Dr. P. Sailaja",
                status="Treated",
            ),
            EntomologySite(
                site_uid="ENT-ASR-2026-002",
                district="Alluri Sitharama Raju",
                village="Lothugedda",
                block="Chintapalli",
                habitat_type="Check Dam",
                latitude=17.8731,
                longitude=82.3562,
                vector_species="Mixed",
                larval_density="High",
                intervention="Temephos Larvicide",
                insecticide_susceptibility="Susceptible to Synthetic Pyrethroid; DDT resistant",
                surveyed_by="MPHW Raju Babu",
                status="Active",
            ),
            EntomologySite(
                site_uid="ENT-ASR-2026-003",
                district="Alluri Sitharama Raju",
                village="Padmapuram",
                block="Araku Valley",
                habitat_type="Paddy Field",
                latitude=18.3285,
                longitude=82.8781,
                vector_species="An. culicifacies",
                larval_density="Moderate",
                intervention="Gambusia Fish",
                insecticide_susceptibility="Susceptible to Alpha-Cypermethrin 5%",
                surveyed_by="MTS Araku Valley",
                status="Treated",
            ),
            EntomologySite(
                site_uid="ENT-ASR-2026-004",
                district="Alluri Sitharama Raju",
                village="Solabham",
                block="G. Madugula",
                habitat_type="Stagnant Pool",
                latitude=17.9912,
                longitude=82.4958,
                vector_species="An. fluviatilis",
                larval_density="High",
                intervention="Pending",
                insecticide_susceptibility="Pending WHO tube bioassay",
                surveyed_by="Health Supervisor G. Madugula",
                status="Active",
            ),
            EntomologySite(
                site_uid="ENT-ASR-2026-005",
                district="Alluri Sitharama Raju",
                village="Maredumilli",
                block="Rampachodavaram",
                habitat_type="Domestic Container",
                latitude=17.5991,
                longitude=81.7155,
                vector_species="An. culicifacies",
                larval_density="Low",
                intervention="Source Reduction",
                insecticide_susceptibility="Susceptible to Alpha-Cypermethrin 5%",
                surveyed_by="ASHA Jyothi (Friday Dry Day)",
                status="Cleared",
            ),
        ]
        for st in sites:
            try:
                db.add(st)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(TrainingModule).count() == 0:
        modules = [
            TrainingModule(
                module_code="NCVBDC-ASHA-2025",
                title_en="ASHA 2025 Fever Surveillance, Bivalent RDT & DOT Protocol",
                title_te="ఆశా 2025 జ్వర సర్వేక్షణ, బైవాలెంట్ RDT & DOT మార్గదర్శకాలు",
                target_roles="asha,anm",
                duration_mins=25,
                summary_en="House-to-house fortnightly ACD, 24-hour bivalent RDT testing, blood smear preparation, and supervised DOT completion.",
                summary_te="ప్రతి 15 రోజులకు ఇంటింటి జ్వర సర్వే, 24 గంటల్లో RDT పరీక్ష, రక్తపు స్లైడ్ సేకరణ మరియు పూర్తి చికిత్స పర్యవేక్షణ.",
                key_points_en="Test all fever cases within 24h; Never give Primaquine to pregnant women, infants <1 yr, or G6PD deficient; Refer severe danger signs immediately.",
                key_points_te="ప్రతి జ్వర బాధితునికి 24 గంటల్లో పరీక్ష; గర్భిణులు మరియు 1 ఏడాది లోపు శిశువులకు ప్రైమాక్విన్ ఇవ్వరాదు; తీవ్ర లక్షణాలు ఉంటే వెంటనే ఆసుపత్రికి పంపాలి.",
                guideline_ref="NCVBDC ASHA Module 2025",
            ),
            TrainingModule(
                module_code="NCVBDC-MPHW-2025",
                title_en="MPHW 2025 Vector Control, IRS Supervision & VC1–VC6 Formats",
                title_te="MPHW 2025 దోమల నియంత్రణ, IRS పర్యవేక్షణ & VC1–VC6 నివేదికలు",
                target_roles="mphw,health_supervisor,mts,mpheo",
                duration_mins=30,
                summary_en="IRS spray quality (>=85% room coverage), larvicide dosing (Temephos 1 ppm), Gambusia release, and VC1–VC6 digital reporting.",
                summary_te="IRS పిచికారీ నాణ్యత (>=85% గదులు), టెమెఫోస్ లార్విసైడ్, గంబూసియా చేపల విడుదల మరియు VC1–VC6 నివేదికలు.",
                key_points_en="Calibrate stirrup pump nozzles at 45cm wall distance; Record lock-houses for mop-up; Consolidate weekly VC4 Friday Dry Day logs.",
                key_points_te="గోడ నుండి 45 సెం.మీ దూరంలో పిచికారీ చేయాలి; తాళం వేసిన ఇళ్లకు మరల పిచికారీ; ప్రతి శుక్రవారం డ్రై డే నివేదిక నమోదు చేయాలి.",
                guideline_ref="NCVBDC MPHW Operational Manual 2025",
            ),
            TrainingModule(
                module_code="NCVBDC-137-SLA",
                title_en="1-3-7 Malaria Elimination Surveillance & Focus Response SLA",
                title_te="1-3-7 మలేరియా నిర్మూలన సర్వేక్షణ & ఫోకస్ రెస్పాన్స్ గడువులు",
                target_roles="asha,anm,mphw,health_supervisor,mts,mpheo,phc_mo,dmo",
                duration_mins=20,
                summary_en="Day 1 case notification (<=24h), Day 3 case investigation & classification (<=72h), Day 7 RACD & focal vector control (<=168h).",
                summary_te="1వ రోజు కేసు నమోదు (24 గం.), 3వ రోజు కేసు విచారణ (72 గం.), 7వ రోజు పరిసర 50 ఇళ్ల తనిఖీ & దోమల నివారణ.",
                key_points_en="Notify every RDT/slide positive on Day 1; Classify Indigenous vs Imported by Day 3; Screen 50 surrounding households by Day 7.",
                key_points_te="ప్రతి పాజిటివ్ కేసును 1వ రోజున నమోదు చేయాలి; 3వ రోజులోగా స్థానిక/వలస నిర్ధారణ; 7వ రోజులోగా చుట్టుపక్కల 50 ఇళ్లలో పరీక్షలు.",
                guideline_ref="NCVBDC 1-3-7 Elimination SOP",
            ),
            TrainingModule(
                module_code="ICMR-DRUG-2025",
                title_en="ICMR National Drug Policy: ACT-AL, ACT-SP, CQ & Primaquine Safety",
                title_te="ICMR జాతీయ మలేరియా చికిత్స విధానం: ACT-AL, CQ & ప్రైమాక్విన్ భద్రత",
                target_roles="asha,anm,mphw,phc_mo,dmo",
                duration_mins=25,
                summary_en="Species-specific treatment: P. vivax (CQ 3d + PQ 14d), P. falciparum (ACT-SP 3d + PQ Day 2; ACT-AL in NE states), Pregnancy & Severe Malaria.",
                summary_te="P. vivax (CQ 3 రోజులు + PQ 14 రోజులు), P. falciparum (ACT 3 రోజులు + PQ 2వ రోజు), గర్భిణులు & తీవ్ర మలేరియా చికిత్స.",
                key_points_en="1st trimester Pf: Quinine 7 days (no ACT/PQ); Severe malaria: IV Artesunate 2.4 mg/kg immediately; Check 72h fever clearance.",
                key_points_te="మొదటి త్రైమాసిక గర్భిణులకు క్వినైన్ 7 రోజులు; తీవ్ర మలేరియాకు వెంటనే IV ఆర్టెసునేట్; 72 గంటల్లో జ్వరం తగ్గకపోతే పునఃపరీక్ష.",
                guideline_ref="ICMR-NIMR National Drug Policy",
            ),
            TrainingModule(
                module_code="NCVBDC-DRYDAY-LLIN",
                title_en="Friday Dry Day & LLIN Actual Sleeping Verification (26 Sept 2025)",
                title_te="శుక్రవారం డ్రై డే & LLIN దోమతెర వినియోగ నిర్ధారణ (26 సెప్టెంబర్ 2025)",
                target_roles="asha,anm,mphw,health_supervisor,mpheo",
                duration_mins=15,
                summary_en="Mandatory weekly Friday Dry Day container emptying, shade-drying of LLINs, and verifying nocturnal sleeping usage across tribal hamlets.",
                summary_te="ప్రతి శుక్రవారం నీటి తొట్టెలు ఖాళీ చేయడం, దోమతెరలను నీడలో ఆరబెట్టడం మరియు రాత్రిపూట వినియోగం నిర్ధారించడం.",
                key_points_en="Wash LLINs gently in cold water only; Dry in shade, never direct sun; Prioritize ANC mothers, children <5, and Ashram hostels.",
                key_points_te="దోమతెరలను చల్లని నీటితో మాత్రమే కడగాలి; నీడలో ఆరబెట్టాలి; గర్భిణులు, 5 ఏళ్ల లోపు పిల్లలు & ఆశ్రమ పాఠశాలలకు ప్రాధాన్యత.",
                guideline_ref="NCVBDC 26 Sept 2025 Advisory",
            ),
        ]
        for mod in modules:
            try:
                db.add(mod)
                db.flush()
            except IntegrityError:
                db.rollback()

    if db.query(TrainingCompletion).count() == 0:
        completions = [
            TrainingCompletion(
                completion_uid="TRN-ASR-2026-001",
                staff_name="ASHA Satyavati",
                role="asha",
                block="Paderu",
                district="Alluri Sitharama Raju",
                module_code="NCVBDC-ASHA-2025",
                quiz_score_pct=92.0,
                certified=True,
            ),
            TrainingCompletion(
                completion_uid="TRN-ASR-2026-002",
                staff_name="MPW Srinivas Rao",
                role="mphw",
                block="Paderu",
                district="Alluri Sitharama Raju",
                module_code="NCVBDC-MPHW-2025",
                quiz_score_pct=88.0,
                certified=True,
            ),
            TrainingCompletion(
                completion_uid="TRN-ASR-2026-003",
                staff_name="ASHA Padmavathi",
                role="asha",
                block="Chintapalli",
                district="Alluri Sitharama Raju",
                module_code="NCVBDC-137-SLA",
                quiz_score_pct=85.0,
                certified=True,
            ),
            TrainingCompletion(
                completion_uid="TRN-ASR-2026-004",
                staff_name="CHO Ramesh",
                role="anm",
                block="Araku Valley",
                district="Alluri Sitharama Raju",
                module_code="ICMR-DRUG-2025",
                quiz_score_pct=95.0,
                certified=True,
            ),
            TrainingCompletion(
                completion_uid="TRN-ASR-2026-005",
                staff_name="ASHA Jyothi",
                role="asha",
                block="Rampachodavaram",
                district="Alluri Sitharama Raju",
                module_code="NCVBDC-DRYDAY-LLIN",
                quiz_score_pct=90.0,
                certified=True,
            ),
        ]
        for comp in completions:
            try:
                db.add(comp)
                db.flush()
            except IntegrityError:
                db.rollback()
