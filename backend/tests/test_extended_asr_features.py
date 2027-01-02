"""Comprehensive pytest suite for the 9 extended ASR Malaria Control features."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import _ensure_schema_migrations, app
from app.seed import seed_database


@pytest.fixture
def isolated_client(tmp_path: Path):
    """Run TestClient against an isolated per-test SQLite DB with full ASR seeding."""
    db_path = tmp_path / "test_extended_asr.db"
    test_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine, future=True
    )
    Base.metadata.create_all(bind=test_engine)
    _ensure_schema_migrations(test_engine)

    seed_db = TestingSessionLocal()
    try:
        seed_database(seed_db)
        # Verify idempotency by running seed_database a second time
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


def test_governance_monthly_review_and_corrective_actions(isolated_client):
    client, _ = isolated_client

    # 12-Point Monthly Review computed from live DB
    rev = client.get("/api/governance/monthly-review?district=Alluri+Sitharama+Raju")
    assert rev.status_code == 200
    body = rev.json()
    assert body["district"] == "Alluri Sitharama Raju"
    assert body["total_points"] == 12
    assert len(body["agenda_items"]) == 12
    assert [i["point_number"] for i in body["agenda_items"]] == list(range(1, 13))
    assert "12-POINT MONTHLY MALARIA REVIEW" in body["printable_summary"]

    # Seeded corrective actions
    ca_list = client.get("/api/governance/corrective-actions")
    assert ca_list.status_code == 200
    assert len(ca_list.json()) >= 5

    # Create corrective action
    create_res = client.post(
        "/api/governance/corrective-actions",
        json={
            "phc": "G. Madugula PHC",
            "block": "G. Madugula",
            "observation": "RDT buffer vials running low in Solabham SC.",
            "assigned_to": "MPHEO G. Madugula",
            "due_date": "2026-06-30",
            "status": "Open",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["status"] == "Open"
    assert created["action_uid"].startswith("CA-ASR-")

    # Patch corrective action to Closed
    patch_res = client.patch(
        f"/api/governance/corrective-actions/{created['id']}",
        json={
            "status": "Closed",
            "closure_notes": "Replenished 200 bivalent RDT kits from DMO store.",
        },
    )
    assert patch_res.status_code == 200
    patched = patch_res.json()
    assert patched["status"] == "Closed"
    assert "Replenished" in patched["closure_notes"]


def test_households_register_and_summary(isolated_client):
    client, _ = isolated_client

    # Seeded households across all 5 ASR blocks
    all_hh = client.get("/api/households")
    assert all_hh.status_code == 200
    rows = all_hh.json()
    assert len(rows) >= 8
    blocks = {r["block"] for r in rows}
    assert {"Paderu", "Araku Valley", "Chintapalli", "G. Madugula", "Rampachodavaram"}.issubset(blocks)

    # Filter missed_only=true
    missed = client.get("/api/households?missed_only=true")
    assert missed.status_code == 200
    missed_rows = missed.json()
    assert len(missed_rows) >= 2
    assert all(r["missed_habitation"] is True for r in missed_rows)

    # Summary endpoint
    summary = client.get("/api/households/summary")
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_households"] == len(rows)
    assert s["missed_habitations_count"] == len(missed_rows)
    assert 0.0 <= s["fortnightly_coverage_pct"] <= 100.0
    assert 0.0 <= s["actual_llin_sleeping_pct"] <= 100.0
    assert "26 Sept 2025" in s["advisory_reference"]

    # Create & patch household
    new_hh = client.post(
        "/api/households",
        json={
            "block": "Paderu",
            "village": "Minumuluru",
            "habitation": "Coffee Estate Hamlet",
            "head_of_household": "Killo Appa Rao",
            "members_count": 5,
            "llin_distributed": 3,
            "llin_sleeping_verified": False,
            "fever_cases_found": 1,
            "missed_habitation": True,
            "surveyed_by": "ASHA Satyavati",
        },
    )
    assert new_hh.status_code == 201
    hh_id = new_hh.json()["id"]

    upd = client.patch(
        f"/api/households/{hh_id}",
        json={
            "llin_sleeping_verified": True,
            "missed_habitation": False,
            "last_fortnightly_survey_date": "2026-06-15",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["llin_sleeping_verified"] is True
    assert upd.json()["missed_habitation"] is False


def test_urgent_escalations_crud(isolated_client):
    client, _ = isolated_client

    listed = client.get("/api/escalations")
    assert listed.status_code == 200
    assert len(listed.json()) >= 3

    created = client.post(
        "/api/escalations",
        json={
            "severity": "Malaria Death",
            "block": "Chintapalli",
            "phc": "Chintapalli PHC",
            "village": "Lambasingi",
            "patient_name": "Test Audit Case",
            "case_uid": "MLR-ASR-2026-999",
            "danger_signs": "Cerebral malaria, convulsions, delayed referral",
            "reported_by": "PHC MO Chintapalli",
            "escalated_to": "DM&HO & DMO ASR",
            "referral_facility": "Area Hospital Paderu",
        },
    )
    assert created.status_code == 201
    esc = created.json()
    assert esc["severity"] == "Malaria Death"
    assert esc["status"] == "Open"

    patched = client.patch(
        f"/api/escalations/{esc['id']}",
        json={
            "status": "Acknowledged",
            "audit_findings": "Death audit committee convened within 24 hours.",
        },
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "Acknowledged"
    assert "Death audit" in patched.json()["audit_findings"]


def test_microplans_and_5yr_seasonal_trends(isolated_client):
    client, _ = isolated_client

    # Seeded microplans for all 5 ASR blocks
    mp_list = client.get("/api/microplans")
    assert mp_list.status_code == 200
    assert len(mp_list.json()) >= 5

    # Seasonal trends endpoint
    trends = client.get("/api/microplans/seasonal-trends")
    assert trends.status_code == 200
    t = trends.json()
    assert t["years"] == [2022, 2023, 2024, 2025, 2026]
    assert len(t["monthly_trends"]) == 12
    assert t["five_year_reduction_pct"] > 0
    assert len(t["high_risk_forest_fringe_villages"]) >= 5
    assert "August" in t["monsoon_surge_summary"]["peak_months"]

    # Create microplan (also verifies list->str normalization for priority_villages)
    created = client.post(
        "/api/microplans",
        json={
            "phc": "Hukumpeta PHC",
            "subunit": "Hukumpeta SC",
            "block": "Paderu",
            "high_risk_villages_count": 9,
            "priority_villages": ["Hukumpeta", "Bakkuru", "Sukkuru"],
            "monthly_fever_target": 310,
            "monthly_rdt_target": 280,
            "irs_round1_date": "2026-05-14",
            "irs_round2_date": "2026-08-14",
            "llin_target": 2100,
            "status": "Draft",
            "prepared_by": "PHC MO Hukumpeta",
        },
    )
    assert created.status_code == 201
    mp = created.json()
    assert "Hukumpeta" in mp["priority_villages"]

    patched = client.patch(
        f"/api/microplans/{mp['id']}",
        json={"status": "Approved", "llin_target": 2400},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "Approved"
    assert patched.json()["llin_target"] == 2400


def test_logistics_indents_crud(isolated_client):
    client, _ = isolated_client

    listed = client.get("/api/indents")
    assert listed.status_code == 200
    assert len(listed.json()) >= 5

    created = client.post(
        "/api/indents",
        json={
            "category": "Spray Pumps & PPE",
            "item_name": "Compression Sprayer Tanks (10L)",
            "phc": "Araku Valley PHC",
            "block": "Araku Valley",
            "current_qty": 4,
            "required_qty": 15,
            "urgency": "Urgent",
            "escalated_to": "ITDA PO",
            "status": "Pending",
        },
    )
    assert created.status_code == 201
    ind = created.json()
    assert ind["escalated_to"] == "ITDA PO"

    patched = client.patch(
        f"/api/indents/{ind['id']}",
        json={"status": "Dispatched", "remarks": "Dispatched via ITDA logistics van."},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "Dispatched"


def test_cross_notifications_crud(isolated_client):
    client, _ = isolated_client

    listed = client.get("/api/cross-notifications")
    assert listed.status_code == 200
    assert len(listed.json()) >= 4

    created = client.post(
        "/api/cross-notifications",
        json={
            "record_type": "Migrant Cross-Notification",
            "facility_or_source": "Hydro Project Labour Camp",
            "origin_district_or_state": "Malkangiri, Odisha",
            "current_block": "Chintapalli",
            "village": "Sapparla",
            "patient_name": "Sodi Masa",
            "species": "P. falciparum",
            "test_type": "RDT",
            "reported_by": "MPHW Chintapalli",
        },
    )
    assert created.status_code == 201
    cn = created.json()
    assert cn["status"] == "Pending"

    patched = client.patch(
        f"/api/cross-notifications/{cn['id']}",
        json={"status": "Notified", "notes": "Cross-notified to Odisha state IHIP."},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "Notified"


def test_entomology_breeding_sites_crud(isolated_client):
    client, _ = isolated_client

    listed = client.get("/api/entomology")
    assert listed.status_code == 200
    assert len(listed.json()) >= 5

    created = client.post(
        "/api/entomology",
        json={
            "village": "Tajangi",
            "block": "Chintapalli",
            "habitat_type": "Perennial Stream",
            "latitude": 17.881,
            "longitude": 82.362,
            "vector_species": "An. fluviatilis",
            "larval_density": "High",
            "intervention": "Pending",
            "insecticide_susceptibility": "Susceptible to Alpha-Cypermethrin 5%",
            "surveyed_by": "MTS Chintapalli",
            "status": "Active",
        },
    )
    assert created.status_code == 201
    site = created.json()
    assert site["status"] == "Active"

    patched = client.patch(
        f"/api/entomology/{site['id']}",
        json={"intervention": "Gambusia Fish", "status": "Treated", "larval_density": "Low"},
    )
    assert patched.status_code == 200
    assert patched.json()["intervention"] == "Gambusia Fish"
    assert patched.json()["status"] == "Treated"


def test_training_hub_bilingual_and_completion(isolated_client):
    client, _ = isolated_client

    hub = client.get("/api/training")
    assert hub.status_code == 200
    data = hub.json()
    assert len(data["modules"]) == 5
    assert len(data["completions"]) >= 5
    # Verify bilingual English + Telugu content
    for mod in data["modules"]:
        assert mod["title_en"]
        assert mod["title_te"]
        assert mod["summary_en"]
        assert mod["summary_te"]

    # Role filter
    asha_hub = client.get("/api/training?role=asha")
    assert asha_hub.status_code == 200
    assert len(asha_hub.json()["modules"]) >= 4

    # Record completion
    comp = client.post(
        "/api/training/complete",
        json={
            "staff_name": "ASHA Kumari",
            "role": "asha",
            "block": "G. Madugula",
            "module_code": "NCVBDC-ASHA-2025",
            "quiz_score_pct": 88.5,
        },
    )
    assert comp.status_code == 201
    rec = comp.json()
    assert rec["certified"] is True
    assert rec["quiz_score_pct"] == 88.5


def test_offline_sync_batch_idempotency_and_partial_failure(isolated_client):
    client, _ = isolated_client

    u_case = f"uuid-case-{uuid4().hex[:8]}"
    u_insp = f"uuid-insp-{uuid4().hex[:8]}"
    u_hh = f"uuid-hh-{uuid4().hex[:8]}"
    u_esc = f"uuid-esc-{uuid4().hex[:8]}"
    u_bad = f"uuid-bad-{uuid4().hex[:8]}"

    batch_payload = {
        "device_id": "ANDROID-PADERU-ASHA-01",
        "role": "asha",
        "items": [
            {
                "client_uuid": u_case,
                "entity_type": "case",
                "payload": {
                    "abha_id": "91-7788-9900-1122",
                    "patient_name": "Offline Sync Patient",
                    "age_years": 30,
                    "weight_kg": 55,
                    "sex": "Male",
                    "state": "Andhra Pradesh",
                    "district": "Alluri Sitharama Raju",
                    "block": "Paderu",
                    "village": "Chintalaveedhi",
                    "latitude": 18.084,
                    "longitude": 82.662,
                    "test_type": "RDT",
                    "species": "P. vivax",
                    "reported_by": "ASHA Satyavati (Offline)",
                },
            },
            {
                "client_uuid": u_insp,
                "entity_type": "inspection",
                "payload": {
                    "block": "Paderu",
                    "phc_name": "Paderu PHC",
                    "village": "Chintalaveedhi",
                    "inspector_role": "health_supervisor",
                    "inspector_name": "HS Offline",
                    "household_coverage_ok": True,
                    "fever_surveillance_ok": True,
                    "testing_ok": True,
                    "treatment_ok": True,
                    "followup_ok": True,
                    "llin_ok": True,
                    "irs_ok": True,
                    "registers_ok": True,
                    "reporting_ok": False,
                },
            },
            {
                "client_uuid": u_hh,
                "entity_type": "household",
                "payload": {
                    "block": "G. Madugula",
                    "village": "Solabham",
                    "habitation": "Offline Hamlet",
                    "head_of_household": "Killo Babu",
                    "members_count": 4,
                    "llin_distributed": 2,
                    "llin_sleeping_verified": True,
                },
            },
            {
                "client_uuid": u_esc,
                "entity_type": "escalation",
                "payload": {
                    "severity": "Severe Malaria",
                    "block": "Paderu",
                    "phc": "Paderu PHC",
                    "village": "Chintalaveedhi",
                    "patient_name": "Offline Severe Case",
                    "danger_signs": "Prostration & high fever",
                    "reported_by": "ASHA Satyavati",
                },
            },
            {
                "client_uuid": u_bad,
                "entity_type": "household",
                "payload": {
                    "block": "Paderu",
                    # Missing required village, habitation, head_of_household
                },
            },
        ],
    }

    res1 = client.post("/api/sync/batch", json=batch_payload)
    assert res1.status_code == 200
    b1 = res1.json()
    assert b1["synced_count"] == 4
    assert b1["duplicate_count"] == 0
    assert b1["failed_count"] == 1
    assert len(b1["results"]) == 5

    # Re-sending the exact same batch must deduplicate all 4 previously synced items
    res2 = client.post("/api/sync/batch", json=batch_payload)
    assert res2.status_code == 200
    b2 = res2.json()
    assert b2["synced_count"] == 0
    assert b2["duplicate_count"] == 4
    assert b2["failed_count"] == 1
    dup_results = [r for r in b2["results"] if r["status"] == "duplicate"]
    assert len(dup_results) == 4
    assert all(r["server_record_id"] is not None and r["server_uid"] for r in dup_results)
