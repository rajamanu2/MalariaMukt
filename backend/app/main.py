import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import abdm_bridge, auth, cases, chat, gis, hazards, ihip, inventory, vault
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    uploads_dir = Path(__file__).resolve().parents[1] / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    Base.metadata.create_all(bind=engine)
    if settings.database_url.startswith("sqlite"):
        with engine.begin() as conn:
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(malaria_cases)")).fetchall()]
            if "clinical_state" not in cols:
                conn.execute(
                    text("ALTER TABLE malaria_cases ADD COLUMN clinical_state VARCHAR(32) DEFAULT 'Under Treatment'")
                )
            rep_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(patient_reports)")).fetchall()]
            if "ai_risk_level" not in rep_cols:
                conn.execute(text("ALTER TABLE patient_reports ADD COLUMN ai_risk_level VARCHAR(24) DEFAULT ''"))
            if "ai_summary" not in rep_cols:
                conn.execute(text("ALTER TABLE patient_reports ADD COLUMN ai_summary TEXT DEFAULT ''"))

    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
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


if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
