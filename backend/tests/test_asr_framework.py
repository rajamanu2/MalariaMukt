"""Black-box acceptance tests for Phase 1 ASR Malaria Control ("MalariaMukt") framework."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import MalariaCase
from app.rag_engine import get_embedding_index
from app.seed import seed_database


REPO_ROOT = Path(__file__).resolve().parents[2]

EXPECTED_ROLES = [
    ("citizen", 0),
    ("asha", 1),
    ("anm", 2),
    ("mphw", 2),
    ("health_supervisor", 3),
    ("mts", 4),
    ("mpheo", 5),
    ("phc_mo", 6),
    ("dvbd_consultant", 7),
    ("dmo", 7),
    ("dmho", 8),
]


@pytest.fixture
def isolated_client(tmp_path: Path):
    """Run TestClient against an isolated per-test SQLite DB so seeded/live DBs are untouched."""
    db_path = tmp_path / "test_asr_framework.db"
    test_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine, future=True
    )
    Base.metadata.create_all(bind=test_engine)

    seed_db = TestingSessionLocal()
    try:
        seed_database(seed_db)
    finally:
        seed_db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    prev_overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, TestingSessionLocal
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(prev_overrides)
        test_engine.dispose()


def _create_sample_case(client: TestClient) -> dict:
    res = client.post(
        "/api/cases",
        json={
            "abha_id": "91-5544-3322-1100",
            "patient_name": "Korra Devanna",
            "age_years": 28,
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
            "latitude": 18.084,
            "longitude": 82.663,
            "dpdp_consent_given": True,
            "test_type": "RDT",
            "species": "P. falciparum",
            "case_classification": "Indigenous",
            "reported_by": "ASHA Chintalaveedhi",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_auth_all_11_roles_and_legacy_alias(isolated_client):
    client, _ = isolated_client

    roles_res = client.get("/api/auth/roles")
    assert roles_res.status_code == 200
    roles = roles_res.json()["roles"]
    assert len(roles) == 11
    assert [(r["role"], r["level"]) for r in roles] == EXPECTED_ROLES

    for role_info in roles:
        assert role_info["level_label"]
        assert role_info["title"]
        assert role_info["demo_id"]
        assert role_info["default_block"]
        assert role_info["accountability_summary"]

        otp_res = client.post(
            "/api/auth/send-otp",
            json={"role": role_info["role"], "identifier": role_info["demo_id"]},
        )
        assert otp_res.status_code == 200

        login_res = client.post(
            "/api/auth/login",
            json={
                "role": role_info["role"],
                "identifier": role_info["demo_id"],
                "otp": "123456",
            },
        )
        assert login_res.status_code == 200
        session = login_res.json()
        assert session["token"]
        assert session["role"] == role_info["role"]
        assert session["level"] == role_info["level"]
        assert session["level_label"] == role_info["level_label"]
        assert session["role_title"] == role_info["title"]

    # Legacy state_ncvbdc alias must remain accepted cleanly
    legacy_otp = client.post(
        "/api/auth/send-otp",
        json={"role": "state_ncvbdc", "identifier": "NIC-GOI-NCVBDC-01"},
    )
    assert legacy_otp.status_code == 200

    legacy_login = client.post(
        "/api/auth/login",
        json={
            "role": "state_ncvbdc",
            "identifier": "NIC-GOI-NCVBDC-01",
            "otp": "123456",
        },
    )
    assert legacy_login.status_code == 200
    assert legacy_login.json()["token"]

    assert (
        client.post(
            "/api/auth/login",
            json={"role": "unknown_role", "identifier": "X", "otp": "123456"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"role": "asha", "identifier": "HPR-AP-ASR-ASHA-101", "otp": "000000"},
        ).status_code
        == 401
    )


def test_case_137_auto_creation_dossier_auto_init_and_sla_updates(isolated_client):
    client, TestingSessionLocal = isolated_client

    # 1. POST /api/cases auto-creates CaseResponse137 with Day 1 SLA satisfied
    created = _create_sample_case(client)
    case_id = created["id"]

    dossier_res = client.get(f"/api/cases/{case_id}/dossier")
    assert dossier_res.status_code == 200
    dossier = dossier_res.json()
    assert "response_137" in dossier
    r137 = dossier["response_137"]
    assert r137["case_id"] == case_id
    assert r137["day1_within_sla"] is True
    assert r137["day1_notified_at"] is not None

    # 2. GET /api/cases/{id}/response-137 auto-initializes if missing on legacy cases
    db = TestingSessionLocal()
    try:
        legacy_case = MalariaCase(
            case_uid=f"MLR-LEG-{uuid4().hex[:6].upper()}",
            abha_id="91-1122-3344-5566",
            patient_name="Legacy Case Patient",
            age_years=35,
            weight_kg=58,
            sex="Female",
            pregnant=False,
            pregnancy_trimester=0,
            g6pd_deficient=False,
            severe_danger_signs=False,
            state="Andhra Pradesh",
            district="Alluri Sitharama Raju",
            block="Chintapalli",
            village="Lammasingi",
            latitude=17.95,
            longitude=82.5,
            dpdp_consent_given=True,
            test_type="RDT",
            species="P. vivax",
            microscopy_slide_status="Pending",
            case_classification="Indigenous",
            regimen_name="Chloroquine (3d) + Primaquine (14d)",
            regimen_notes="",
            primaquine_blocked=False,
            primaquine_block_reason="",
            pq_days_completed=0,
            pq_total_days=14,
            treatment_failure_72h=False,
            ihip_form_type="M1",
            ihip_sync_status="Synced",
            clinical_state="Under Treatment",
            reported_by="Legacy Seed",
        )
        db.add(legacy_case)
        db.commit()
        db.refresh(legacy_case)
        legacy_id = legacy_case.id
    finally:
        db.close()

    auto_init_1 = client.get(f"/api/cases/{legacy_id}/response-137")
    assert auto_init_1.status_code == 200
    auto_init_2 = client.get(f"/api/cases/{legacy_id}/response-137")
    assert auto_init_2.status_code == 200
    assert auto_init_1.json()["id"] == auto_init_2.json()["id"]
    assert auto_init_1.json()["case_id"] == legacy_id
    assert auto_init_1.json()["day1_within_sla"] is True

    assert client.get("/api/cases/999999/response-137").status_code == 404

    # 3. PATCH /api/cases/{id}/response-137 updates Day 3 investigation & syncs case classification
    created_at = datetime.fromisoformat(created["created_at"].replace("Z", "+00:00"))
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    day3_ts = (created_at + timedelta(hours=36)).isoformat()

    day3_res = client.patch(
        f"/api/cases/{case_id}/response-137",
        json={
            "day3_investigated_at": day3_ts,
            "day3_investigated_by": "MTS Chintapalli",
            "day3_travel_history": "Interstate Migration",
            "day3_likely_source": "Imported - Odisha Border",
            "day3_classification_confirmed": "Imported",
            "day3_notes": "Patient worked across Malkangiri border 10 days prior.",
        },
    )
    assert day3_res.status_code == 200
    day3_data = day3_res.json()
    assert day3_data["day3_within_sla"] is True
    assert day3_data["day3_travel_history"] == "Interstate Migration"
    assert day3_data["day3_likely_source"] == "Imported - Odisha Border"
    assert day3_data["day3_classification_confirmed"] == "Imported"
    assert day3_data["overall_sla_status"] == "Day 3 Done"

    synced_dossier = client.get(f"/api/cases/{case_id}/dossier").json()
    assert synced_dossier["case"]["case_classification"] == "Imported"

    # 4. PUT /api/cases/{id}/response-137 updates Day 7 focus response within SLA
    day7_ts = (created_at + timedelta(days=5)).isoformat()
    day7_res = client.put(
        f"/api/cases/{case_id}/response-137",
        json={
            "day7_completed_at": day7_ts,
            "day7_completed_by": "MPHEO Paderu",
            "day7_racd_screened_households": 45,
            "day7_racd_slides_or_rdts": 112,
            "day7_vector_control_actions": "Focal IRS + LLIN check + Friday Dry Day + Temephos",
            "day7_notes": "50-house RACD completed with zero secondary positives.",
        },
    )
    assert day7_res.status_code == 200
    day7_data = day7_res.json()
    assert day7_data["day7_within_sla"] is True
    assert day7_data["day7_racd_screened_households"] == 45
    assert day7_data["day7_racd_slides_or_rdts"] == 112
    assert day7_data["overall_sla_status"] == "Completed (1-3-7)"

    # 5. Server-side SLA calculation flags overdue Day 7 timestamp (> 168h)
    late_day7_ts = (created_at + timedelta(days=10)).isoformat()
    late_res = client.patch(
        f"/api/cases/{case_id}/response-137",
        json={"day7_completed_at": late_day7_ts},
    )
    assert late_res.status_code == 200
    assert late_res.json()["day7_within_sla"] is False


@pytest.mark.parametrize(
    ("true_count", "expected_status", "expected_pct"),
    [
        (9, "Compliant", 100.0),
        (6, "Needs Action", 66.7),
        (3, "Critical Gap", 33.3),
    ],
)
def test_field_inspections_crud_and_scoring(
    isolated_client, true_count: int, expected_status: str, expected_pct: float
):
    client, _ = isolated_client

    checklist_keys = [
        "household_coverage_ok",
        "fever_surveillance_ok",
        "testing_ok",
        "treatment_ok",
        "followup_ok",
        "llin_ok",
        "irs_ok",
        "registers_ok",
        "reporting_ok",
    ]
    payload = {
        "district": "Alluri Sitharama Raju",
        "block": "Paderu",
        "phc_name": "Paderu PHC",
        "sub_center": "Chintalaveedhi SC",
        "village": "Chintalaveedhi",
        "inspector_role": "health_supervisor",
        "inspector_name": "Health Supervisor Raju",
        "inspected_staff_role": "asha",
        "inspected_staff_name": "ASHA Devi",
        "inspection_date": "2026-12-28",
        "observations": "Supervisory field audit completed.",
        "corrective_action": "Ensure Friday Dry Day register sign-off.",
    }
    for idx, key in enumerate(checklist_keys):
        payload[key] = idx < true_count

    create_res = client.post("/api/inspections", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["score_out_of_9"] == true_count
    assert abs(created["compliance_pct"] - expected_pct) <= 0.2
    assert created["status"] == expected_status
    assert created["inspection_uid"]

    list_res = client.get("/api/inspections", params={"status": expected_status})
    assert list_res.status_code == 200
    assert any(item["id"] == created["id"] for item in list_res.json())

    patch_res = client.patch(
        f"/api/inspections/{created['id']}",
        json={
            "corrective_action": "Follow-up supervisory revisit scheduled for Friday.",
            "observations": "Updated after PHC MO review.",
        },
    )
    assert patch_res.status_code == 200
    assert (
        patch_res.json()["corrective_action"]
        == "Follow-up supervisory revisit scheduled for Friday."
    )
    assert client.patch("/api/inspections/999999", json={"observations": "x"}).status_code == 404


def test_work_calendar_tasks_alerts_and_completion(isolated_client):
    client, _ = isolated_client

    initial_res = client.get("/api/tasks/calendar")
    assert initial_res.status_code == 200
    initial = initial_res.json()
    for required_key in (
        "pending_alerts_count",
        "overdue_count",
        "cadence_summary",
        "tasks",
        "alerts",
    ):
        assert required_key in initial
    assert set(initial["cadence_summary"].keys()) >= {"Daily", "Weekly", "Monthly"}

    create_res = client.post(
        "/api/tasks/calendar",
        json={
            "role": "asha",
            "cadence": "Weekly",
            "title": "Friday Dry Day Household Container Check",
            "description": "Inspect domestic water containers and conduct IEC on Friday Dry Day.",
            "scheduled_day_hint": "Every Friday (Dry Day)",
            "due_date": "2026-12-30",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
            "sub_center": "Chintalaveedhi SC",
            "status": "Pending",
            "priority": "High",
        },
    )
    assert create_res.status_code == 201
    task = create_res.json()
    assert task["role"] == "asha"
    assert task["cadence"] == "Weekly"
    assert task["status"] == "Pending"

    role_cal_res = client.get("/api/tasks/calendar", params={"role": "asha"})
    assert role_cal_res.status_code == 200
    role_cal = role_cal_res.json()
    assert role_cal["pending_alerts_count"] >= 1
    assert any(t["id"] == task["id"] for t in role_cal["tasks"])

    complete_res = client.patch(
        f"/api/tasks/calendar/{task['id']}",
        json={"status": "Completed", "completed_by": "ASHA Satyamma"},
    )
    assert complete_res.status_code == 200
    completed = complete_res.json()
    assert completed["status"] == "Completed"
    assert completed["completed_by"] == "ASHA Satyamma"
    assert completed["completed_at"] is not None

    assert (
        client.patch(
            "/api/tasks/calendar/999999",
            json={"status": "Completed", "completed_by": "ASHA"},
        ).status_code
        == 404
    )


def test_analytics_phc_ranking_and_staff_kpis(isolated_client):
    client, _ = isolated_client

    phc_res = client.get("/api/analytics/phc-ranking")
    assert phc_res.status_code == 200
    phc_data = phc_res.json()
    assert phc_data["district"]
    note_lower = phc_data["methodology_note"].lower()
    assert "case count" in note_lower or "solely" in note_lower or "multi" in note_lower
    phcs = phc_data["phcs"]
    assert len(phcs) >= 1
    assert [p["rank"] for p in phcs] == list(range(1, len(phcs) + 1))
    scores = [p["composite_score"] for p in phcs]
    assert scores == sorted(scores, reverse=True)
    for phc in phcs:
        for field in (
            "phc_name",
            "block",
            "composite_score",
            "surveillance_coverage_pct",
            "testing_quality_pct",
            "treatment_quality_pct",
            "timeliness_137_pct",
            "vector_control_pct",
            "mortality_zero_score",
            "trend_label",
            "evaluation_note",
        ):
            assert field in phc

    kpi_res = client.get("/api/analytics/staff-kpis")
    assert kpi_res.status_code == 200
    kpi_data = kpi_res.json()
    assert kpi_data["district"]
    assert kpi_data["evaluation_principle"]
    assert len(kpi_data["roles"]) >= 1
    for role_kpi in kpi_data["roles"]:
        assert "role" in role_kpi and "level" in role_kpi and "title" in role_kpi
        assert "composite_score" in role_kpi
        assert "sla_137_pct" in role_kpi
        assert "inspection_avg_score" in role_kpi
        assert "pending_tasks" in role_kpi
        assert isinstance(role_kpi["kpis"], list) and len(role_kpi["kpis"]) >= 1

    filtered_kpi = client.get("/api/analytics/staff-kpis", params={"role": "asha"})
    assert filtered_kpi.status_code == 200
    assert any(r["role"] == "asha" for r in filtered_kpi.json()["roles"])


def test_vector_control_formats_vc1_to_vc6_and_coverage_pct(isolated_client):
    client, _ = isolated_client

    get_res = client.get("/api/vector-control/formats")
    assert get_res.status_code == 200
    payload = get_res.json()
    assert "formats_meta" in payload and "records" in payload
    meta_codes = {m.get("code") or m.get("format_code") for m in payload["formats_meta"]}
    assert meta_codes == {"VC1", "VC2", "VC3", "VC4", "VC5", "VC6"}

    post_res = client.post(
        "/api/vector-control/formats",
        json={
            "format_code": "VC3",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
            "phc_name": "Paderu PHC",
            "village": "Chintalaveedhi",
            "reporting_period": "2026-W52",
            "target_units": 200,
            "covered_units": 175,
            "dry_day_observed": True,
            "larvicide_used": "Temephos 50% EC",
            "llin_distributed": 120,
            "irs_rooms_sprayed": 0,
            "submitted_by": "MPHW Raju",
            "submitted_role": "mphw",
            "remarks": "Friday Dry Day anti-larval drive",
        },
    )
    assert post_res.status_code == 201
    created = post_res.json()
    assert created["format_code"] == "VC3"
    assert created["format_title"]
    assert created["coverage_pct"] == pytest.approx(87.5, abs=0.1)
    assert created["dry_day_observed"] is True

    vc3_list = client.get("/api/vector-control/formats", params={"format_code": "VC3"}).json()
    assert any(r["id"] == created["id"] for r in vc3_list["records"])


def test_rag_framework_indexed_and_zero_sunday_dry_day_copy():
    framework_path = REPO_ROOT / "context" / "asr_hierarchy_accountability_framework.md"
    assert framework_path.exists(), f"Missing {framework_path}"
    text = framework_path.read_text(encoding="utf-8")
    text_lower = text.lower()

    # Required ASR framework coverage
    for marker in (
        "asha",
        "anm",
        "mphw",
        "health supervisor",
        "mts",
        "mpheo",
        "dvbd consultant",
        "medical officer",
        "dmo",
        "m1",
        "m4",
        "vc1",
        "vc6",
        "friday dry day",
        "proposed district administrative order",
    ):
        assert marker in text_lower, f"Expected '{marker}' in {framework_path.name}"

    assert re.search(r"dm&?ho", text_lower), "Expected DM&HO / DMHO in framework doc"
    assert re.search(r"1[\s\-–]+3[\s\-–]+7", text_lower), "Expected 1-3-7 SLA in framework doc"
    assert re.search(r"(9|nine)[\s-]+point", text_lower), "Expected 9-point checklist in framework doc"
    assert re.search(r"(10|ten)[\s-]+point", text_lower), "Expected 10-point administrative order in framework doc"

    assert re.search(r"26\s+september\s+2025|september\s+26,?\s+2025", text_lower), (
        "Expected NCVBDC advisory date 26 September 2025 in framework doc"
    )

    # Verify embedding index indexes the new framework document
    index = get_embedding_index()
    assert any(
        c.folder == "context" and c.file == "asr_hierarchy_accountability_framework.md"
        for c in index.chunks
    )

    # Verify zero 'Sunday Dry Day' references in context/, knowledge_base/, or backend/app/
    text_exts = {".md", ".txt", ".csv", ".json", ".py", ".yml", ".yaml"}
    offenders: list[str] = []
    for folder_name in ("context", "knowledge_base", "backend/app"):
        root = REPO_ROOT / folder_name
        assert root.exists(), f"Missing folder {root}"
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in text_exts:
                continue
            if "__pycache__" in path.parts:
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
            if "sunday dry day" in content.lower():
                offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == [], f"Found forbidden 'Sunday Dry Day' copy in: {offenders}"


def test_day1_update_does_not_auto_stamp_day3_or_day7(isolated_client):
    """Regression: sending default Day-3/Day-7 metadata without substantive completion must not close Day 3/7."""
    client, _ = isolated_client
    created = _create_sample_case(client)
    case_id = created["id"]

    res = client.patch(
        f"/api/cases/{case_id}/response-137",
        json={
            "day1_notified_by": "ASHA Chintalaveedhi",
            "day1_notes": "Day-1 notification verified.",
            "day3_investigated_by": "MTS Paderu",
            "day7_completed_by": "MPHEO Paderu",
            "day7_vector_control_actions": "Focal IRS + LLIN check + Friday Dry Day + Temephos",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["day3_investigated_at"] is None
    assert data["day7_completed_at"] is None
    assert data["overall_sla_status"] == "Day 1 Done"


def test_calendar_cadence_filter_preserves_full_summary(isolated_client):
    """Regression: cadence=Daily filter must keep full Daily/Weekly/Monthly cadence_summary & pending_alerts_count."""
    client, _ = isolated_client
    unfiltered = client.get("/api/tasks/calendar", params={"role": "asha"}).json()
    filtered = client.get(
        "/api/tasks/calendar", params={"role": "asha", "cadence": "Daily"}
    ).json()

    assert filtered["cadence_summary"] == unfiltered["cadence_summary"]
    assert filtered["cadence_summary"]["Weekly"] >= 1
    assert filtered["cadence_summary"]["Monthly"] >= 1
    assert filtered["pending_alerts_count"] == unfiltered["pending_alerts_count"]
    assert all(t["cadence"] == "Daily" for t in filtered["tasks"])


def test_vector_control_canonical_vc_titles(isolated_client):
    """Regression: VC2..VC5 metadata titles match canonical ASR vector control registers."""
    client, _ = isolated_client
    res = client.get("/api/vector-control/formats")
    assert res.status_code == 200
    by_code = {m["format_code"]: m["format_title"] for m in res.json()["formats_meta"]}

    assert "IRS" in by_code["VC2"]
    assert "LLIN" in by_code["VC3"]
    assert "Larval Source Management" in by_code["VC4"]
    assert "Friday Dry Day" in by_code["VC4"]
    assert "Commodity & Equipment Stock Ledger" in by_code["VC5"]


def test_staff_kpis_empty_block_uses_sla_fallback(isolated_client):
    """Regression: filtering staff-kpis by a non-existent block must use 90.0 fallback without leaking other blocks."""
    client, _ = isolated_client
    res = client.get("/api/analytics/staff-kpis", params={"block": "NonExistentBlockXYZ"})
    assert res.status_code == 200
    roles = res.json()["roles"]
    assert len(roles) >= 1
    assert all(r["sla_137_pct"] == 90.0 for r in roles)


def test_chat_domain_queries_without_malaria_keyword_not_off_topic(isolated_client):
    """Regression: domain queries omitting the literal word 'malaria' must not trigger off_topic_redirect."""
    client, _ = isolated_client

    friday_res = client.post("/api/chat", json={"message": "What is Friday Dry Day?"})
    assert friday_res.status_code == 200
    friday_data = friday_res.json()
    assert friday_data["intent"] != "off_topic_redirect"
    assert "friday dry day" in friday_data["answer"].lower()

    advisory_res = client.post(
        "/api/chat", json={"message": "Tell me about the 26 Sept 2025 NCVBDC advisory"}
    )
    assert advisory_res.status_code == 200
    advisory_data = advisory_res.json()
    assert advisory_data["intent"] != "off_topic_redirect"
    advisory_text = advisory_data["answer"].lower()
    assert (
        "26 september 2025" in advisory_text
        or "26 sept 2025" in advisory_text
        or "friday dry day" in advisory_text
        or "2025" in advisory_text
    )

    for domain_q in (
        "26 Sept 2025 NCVBDC advisory",
        "What is 1-3-7 SLA?",
        "Explain VC1-VC6 formats",
        "How does LLIN protect households?",
        "When is IRS sprayed?",
        "How does ABDM work here?",
        "What are IHIP M1 to M4 forms?",
        "Tell me about Paderu surveillance",
        "What is the ASR framework?",
        "How is Primaquine given?",
        "How is Chloroquine dosed?",
        "When should an RDT be done?",
        "What are ASHA duties?",
        "What does MPHEO supervise?",
        "What is the role of DMO?",
        "What is the role of DMHO?",
    ):
        r = client.post("/api/chat", json={"message": domain_q})
        assert r.status_code == 200, f"Failed for {domain_q}"
        assert r.json()["intent"] != "off_topic_redirect", f"Unexpected off_topic_redirect for {domain_q}"

    # Genuine off-topic query must still be redirected
    off_res = client.post("/api/chat", json={"message": "What is the capital of France?"})
    assert off_res.status_code == 200
    assert off_res.json()["intent"] == "off_topic_redirect"


def test_voice_empty_transcript_fallback_includes_chat_response_keys(isolated_client, monkeypatch):
    """Regression: empty-transcript voice fallback must include answer & risk_metrics alongside reply & metrics."""
    from app.routers import voice as voice_router

    class _EmptyStt:
        def is_available(self) -> bool:
            return True

        def transcribe_audio_bytes(self, *_args, **_kwargs) -> str:
            return ""

    monkeypatch.setattr(voice_router, "bhashini_asr", lambda *_a, **_kw: "")
    monkeypatch.setattr(voice_router, "get_whisper_stt", lambda: _EmptyStt())

    client, _ = isolated_client
    res = client.post(
        "/api/voice/audio-command",
        files={"audio": ("empty.wav", b"RIFF0000WAVE", "audio/wav")},
        data={"lang": "en"},
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["transcript"] == ""
    assert payload["answer"] == payload["reply"] and payload["answer"]
    assert payload["risk_metrics"] == payload["metrics"]
    assert payload["risk_metrics"]["risk_level"] == "Low"
