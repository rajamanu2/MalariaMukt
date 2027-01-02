"""Tests for P0/P1 backend web upgrades: signed HMAC-SHA256 auth tokens,
CERT-In 185-day audit trail, and official statutory CSV export endpoints.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.routers.auth import verify_access_token
from app.seed import seed_database


@pytest.fixture
def isolated_client(tmp_path: Path):
    """Run TestClient against an isolated per-test SQLite DB."""
    db_path = tmp_path / "test_web_upgrades.db"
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
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(prev_overrides)
        test_engine.dispose()


def test_login_returns_signed_access_token_and_preserves_legacy_fields(isolated_client: TestClient):
    res = isolated_client.post(
        "/api/auth/login",
        json={
            "role": "dmho",
            "identifier": "NIC-AP-DMHO-ASR-01",
            "otp": "123456",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
        },
    )
    assert res.status_code == 200
    body = res.json()

    # Legacy fields remain intact
    assert body["token"]
    assert body["role"] == "dmho"
    assert body["level"] == 8
    assert body["user_name"] == "Dr. R. Subba Rao (DM&HO, ASR District)"
    assert body["default_scope"] == "asr"

    # New HMAC-SHA256 signed access_token
    access_token = body["access_token"]
    assert isinstance(access_token, str)
    assert len(access_token.split(".")) == 3

    claims = verify_access_token(access_token)
    assert claims is not None
    assert claims["sub"] == "NIC-AP-DMHO-ASR-01"
    assert claims["role"] == "dmho"
    assert claims["level"] == 8
    assert claims["district"] == "Alluri Sitharama Raju"

    # Tampered token must be rejected
    tampered = access_token[:-2] + ("AA" if not access_token.endswith("AA") else "BB")
    assert verify_access_token(tampered) is None


def test_compliance_audit_logs_capture_login_case_and_escalation(isolated_client: TestClient):
    # 1. Login
    login_res = isolated_client.post(
        "/api/auth/login",
        json={
            "role": "phc_mo",
            "identifier": "HPR-AP-ASR-MO-012",
            "otp": "123456",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
        },
    )
    assert login_res.status_code == 200

    # 2. Case creation
    case_res = isolated_client.post(
        "/api/cases",
        json={
            "abha_id": "91-7788-9900-1122",
            "patient_name": "Pangi Lakshmi",
            "age_years": 32,
            "weight_kg": 52,
            "sex": "Female",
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
            "reported_by": "ASHA Satyavati",
        },
    )
    assert case_res.status_code == 201

    # 3. Urgent escalation
    esc_res = isolated_client.post(
        "/api/escalations",
        json={
            "severity": "Severe Malaria",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
            "phc": "Paderu PHC",
            "village": "Chintalaveedhi",
            "patient_name": "Pangi Lakshmi",
            "case_uid": case_res.json()["case_uid"],
            "danger_signs": "High-grade fever with prostration",
            "reported_by": "Dr. K. Venkata Rao",
            "escalated_to": "DMO & DM&HO",
            "referral_facility": "Area Hospital Paderu",
        },
    )
    assert esc_res.status_code == 201

    # 4. Query CERT-In 185-day audit log endpoint
    audit_res = isolated_client.get("/api/compliance/audit-logs?limit=50")
    assert audit_res.status_code == 200
    data = audit_res.json()
    assert data["retention_policy"] == "CERT-In 185-Day Audit Log & DPDP Act 2023"
    assert data["total"] >= 3
    actions = {entry["action"] for entry in data["logs"]}
    assert {"AUTH_LOGIN", "CASE_CREATE", "ESCALATION_CREATE"}.issubset(actions)
    for entry in data["logs"]:
        assert entry["event_uid"].startswith("AUD-")
        assert entry["ip_address"]
        assert entry["created_at"]


@pytest.mark.parametrize(
    ("endpoint", "expected_filename", "expected_header"),
    [
        (
            "/api/exports/vc-formats.csv",
            "asr_vc1_vc6_vector_control.csv",
            "Record UID",
        ),
        (
            "/api/exports/phc-scorecard.csv",
            "asr_phc_ranking_scorecard.csv",
            "PHC Name",
        ),
        (
            "/api/exports/monthly-review.csv",
            "asr_12point_monthly_review.csv",
            "Agenda Title",
        ),
        (
            "/api/exports/inspections.csv",
            "asr_9point_field_inspections.csv",
            "Inspection UID",
        ),
    ],
)
def test_statutory_csv_exports_and_audit_logging(
    isolated_client: TestClient,
    endpoint: str,
    expected_filename: str,
    expected_header: str,
):
    res = isolated_client.get(endpoint)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    assert expected_filename in res.headers.get("content-disposition", "")

    rows = list(csv.reader(io.StringIO(res.text)))
    assert len(rows) >= 2  # header + at least one seeded data row
    assert expected_header in rows[0]

    # Verify export download was audited
    audit_res = isolated_client.get("/api/compliance/audit-logs?limit=10&action=EXPORT_CSV")
    assert audit_res.status_code == 200
    audit_data = audit_res.json()
    assert audit_data["total"] >= 1
    assert any(log["resource"] == endpoint for log in audit_data["logs"])
