import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import (
    abdm_bridge,
    analytics,
    auth,
    cases,
    chat,
    compliance_audit,
    cross_notifications,
    diseases,
    entomology,
    escalations,
    exports,
    gis,
    governance,
    hazards,
    households,
    ihip,
    indents,
    inspections,
    inventory,
    microplans,
    sync,
    tasks,
    training,
    vault,
    vector_control,
    voice,
)
from app.seed import seed_database


def _ensure_column(conn, inspector, existing_tables: set[str], table: str, column: str, ddl_type: str) -> None:
    """Non-destructive, dialect-agnostic helper to add a missing column to an existing table."""
    if table not in existing_tables:
        return
    cols = {col["name"] for col in inspector.get_columns(table)}
    if column not in cols:
        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))


def _ensure_schema_migrations(db_engine) -> None:
    """Non-destructive, dialect-agnostic column additions for SQLite and PostgreSQL."""
    inspector = inspect(db_engine)
    existing_tables = set(inspector.get_table_names())

    with db_engine.begin() as conn:
        for tbl in ("malaria_cases", "rrt_alerts", "hazard_reports"):
            if tbl == "malaria_cases":
                _ensure_column(conn, inspector, existing_tables, tbl, "clinical_state", "VARCHAR(32) DEFAULT 'Under Treatment'")
                _ensure_column(conn, inspector, existing_tables, tbl, "disease_type", "VARCHAR(64) DEFAULT 'Malaria'")
            _ensure_column(conn, inspector, existing_tables, tbl, "location_shared", "BOOLEAN DEFAULT FALSE")
            _ensure_column(conn, inspector, existing_tables, tbl, "location_updated_at", "TIMESTAMP NULL")
        _ensure_column(conn, inspector, existing_tables, "patient_reports", "ai_risk_level", "VARCHAR(24) DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "patient_reports", "ai_summary", "TEXT DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "corrective_actions", "closure_notes", "TEXT DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "household_registers", "missed_habitation", "BOOLEAN DEFAULT FALSE")
        _ensure_column(conn, inspector, existing_tables, "urgent_escalations", "audit_findings", "TEXT DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "logistics_indents", "remarks", "TEXT DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "cross_notifications", "notes", "TEXT DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "entomology_sites", "insecticide_susceptibility", "VARCHAR(120) DEFAULT ''")
        _ensure_column(conn, inspector, existing_tables, "training_completions", "certified", "BOOLEAN DEFAULT FALSE")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    uploads_dir = Path(__file__).resolve().parents[1] / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    is_pg = engine.dialect.name == "postgresql"
    lock_conn = None
    try:
        if is_pg:
            lock_conn = engine.connect()
            lock_conn.execute(text("SELECT pg_advisory_lock(88421001)"))

        Base.metadata.create_all(bind=engine)
        _ensure_schema_migrations(engine)

        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    finally:
        if is_pg and lock_conn is not None:
            try:
                lock_conn.execute(text("SELECT pg_advisory_unlock(88421001)"))
            finally:
                lock_conn.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Government of India (MoHFW / NCVBDC / ICMR-NIMR) Malaria Elimination API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(abdm_bridge.router)
app.include_router(auth.router)
app.include_router(cases.router)
app.include_router(chat.router)
app.include_router(ihip.router)
app.include_router(gis.router)
app.include_router(inventory.router)
app.include_router(vault.router)
app.include_router(hazards.router)
app.include_router(voice.router)
app.include_router(inspections.router)
app.include_router(tasks.router)
app.include_router(analytics.router)
app.include_router(vector_control.router)
app.include_router(governance.router)
app.include_router(households.router)
app.include_router(escalations.router)
app.include_router(microplans.router)
app.include_router(indents.router)
app.include_router(cross_notifications.router)
app.include_router(entomology.router)
app.include_router(training.router)
app.include_router(sync.router)
app.include_router(diseases.router)
app.include_router(compliance_audit.router)
app.include_router(exports.router)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "standards": ["ICMR-NIMR", "NCVBDC-IHIP", "ABDM-FHIR-R4", "GIGW-3.0", "DPDP-2023"],
    }


_root = Path(__file__).resolve()
frontend_dist = next(
    (p for p in [_root.parents[1] / "frontend" / "dist", _root.parents[2] / "frontend" / "dist"] if p.exists()),
    _root.parents[2] / "frontend" / "dist",
)


@app.get("/api/app-update")
def app_update_manifest():
    """Dynamic OTA update manifest for the Android app, read from frontend_dist/app-version.json."""
    default_play_url = "https://play.google.com/store/apps/details?id=com.ncvbdc.malariamukt"
    manifest = frontend_dist / "app-version.json"
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("play_store_url", default_play_url)
                return data
        except Exception:
            pass
    return {
        "version_code": 1,
        "version_name": "1.0.0",
        "apk_url": "",
        "play_store_url": default_play_url,
        "release_notes": "",
        "force_update": False,
        "published_at": "",
    }


@app.get("/privacy-policy", response_class=HTMLResponse)
def privacy_policy():
    """GIGW 3.0 & DPDP Act 2023 compliant Privacy Policy for Malaria Mukt Bharat."""
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Privacy Policy — Malaria Mukt Bharat (MoHFW / NCVBDC)</title>
  <style>
    body { font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; line-height: 1.65; color: #1b2430; background: #f7f9fc; margin: 0; padding: 24px 16px; }
    main { max-width: 860px; margin: 0 auto; background: #ffffff; border: 1px solid #d9e2ec; border-radius: 12px; padding: 32px; box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05); }
    h1 { color: #0b3d91; margin-top: 0; font-size: 1.75rem; }
    h2 { color: #102a43; margin-top: 1.75rem; font-size: 1.2rem; border-bottom: 1px solid #e6edf5; padding-bottom: 6px; }
    .badge { display: inline-block; background: #e6f4ea; color: #137333; font-weight: 600; font-size: 0.85rem; padding: 4px 10px; border-radius: 999px; margin-bottom: 12px; }
    ul { padding-left: 20px; }
    li { margin-bottom: 8px; }
    footer { margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #e6edf5; font-size: 0.9rem; color: #486581; }
  </style>
</head>
<body>
  <main>
    <span class="badge">GIGW 3.0 &amp; DPDP Act 2023 Compliant</span>
    <h1>Privacy Policy — Malaria Mukt Bharat</h1>
    <p>
      <strong>Malaria Mukt Bharat</strong> is a public health initiative aligned with the
      Ministry of Health &amp; Family Welfare (MoHFW), National Center for Vector Borne Diseases Control (NCVBDC),
      and ICMR-NIMR guidelines. We are committed to protecting citizen privacy in full compliance with the
      <strong>Digital Personal Data Protection (DPDP) Act, 2023</strong> and
      <strong>Guidelines for Indian Government Websites (GIGW 3.0)</strong>.
    </p>

    <h2>1. Information We Process &amp; Purpose Limitation</h2>
    <ul>
      <li><strong>ABHA ID &amp; Clinical Case Records:</strong> Used strictly to link malaria diagnostic tests (RDT/Microscopy), ICMR-recommended treatment regimens, and IHIP M1–M4 public health surveillance with explicit citizen consent.</li>
      <li><strong>Health Vault Documents:</strong> Lab reports, prescriptions, and clinical PDFs/images uploaded to your Health Vault are analyzed locally on sovereign government-controlled infrastructure to extract biomarkers, risk metrics, and clinical guidance.</li>
      <li><strong>Camera Permission:</strong> Used solely when you choose to capture a malaria RDT/microscopy report or report a stagnant-water mosquito breeding hazard. Images are not used for advertising or biometric profiling.</li>
      <li><strong>Location (GPS) Permission:</strong> Used only when submitting a vector hazard report or geo-tagging an active malaria surveillance case for targeted vector control.</li>
      <li><strong>Microphone &amp; Sovereign Voice Processing:</strong> Voice commands and speech recognition run via on-device Android speech services and our sovereign LangGraph RAG backend without third-party commercial AI API keys. Audio recordings are not sold or shared with external vendors.</li>
    </ul>

    <h2>2. Zero Third-Party Ad Tracking &amp; Data Sovereignty</h2>
    <p>
      This application contains <strong>zero third-party advertising SDKs, behavioral trackers, or commercial analytics brokers</strong>.
      All health data remains within sovereign Indian health infrastructure and is never monetized.
    </p>

    <h2>3. Citizen Data Rights (DPDP Act 2023)</h2>
    <ul>
      <li><strong>Right to Access &amp; Correction:</strong> Citizens may view their ABHA-linked cases and Health Vault records at any time and request corrections through their ASHA/ANM worker or PHC Medical Officer.</li>
      <li><strong>Right to Withdraw Consent &amp; Erasure:</strong> You may withdraw consent for optional Health Vault uploads or non-statutory processing, subject to statutory public health reporting obligations under IHIP/NCVBDC.</li>
      <li><strong>Data Security:</strong> Sensitive local app data is excluded from unencrypted cloud backups, and network communications are restricted to authorized health endpoints.</li>
    </ul>

    <h2>4. Grievance &amp; Contact</h2>
    <p>
      For health support, call the National Health Helpline <strong>104</strong>.
      For privacy or DPDP Act 2023 grievance inquiries, contact the Data Protection Officer,
      Malaria Mukt Bharat Pilot Program (NCVBDC / State Health Society).
    </p>

    <footer>
      Effective Date: December 2026 &middot; Standards: DPDP Act 2023, GIGW 3.0, ABDM HL7 FHIR R4, ICMR-NIMR.
    </footer>
  </main>
</body>
</html>"""


if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
