from datetime import date, timedelta
from pathlib import Path
from sqlalchemy.orm import Session

from app.icmr_cdss import compute_icmr_regimen, generate_care_plan_steps
from app.models import (
    CarePlanStep,
    HazardReport,
    MalariaCase,
    PatientReport,
    RRTAlert,
    ScheduledVisit,
    StockItem,
    WeeklyReport,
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
