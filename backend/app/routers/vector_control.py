"""NCVBDC VC1-VC6 Vector Control & Friday Dry Day Format endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import VectorControlLog
from app.schemas import VectorControlLogCreate, VectorControlLogOut

router = APIRouter(prefix="/api/vector-control", tags=["NCVBDC VC1-VC6 Vector Control"])

VC_FORMATS_META = [
    {
        "format_code": "VC1",
        "format_title": "VC1 — Breeding Site & Source Reduction Micro-Plan",
        "frequency": "Weekly (Every Friday)",
        "responsible_roles": ["mphw", "asha", "anm"],
        "description": (
            "Village water bodies, handpump drains, stream margins, and Friday Dry Day "
            "household/school source-reduction targets & coverage per NCVBDC 26 Sep 2025 advisory."
        ),
    },
    {
        "format_code": "VC2",
        "format_title": "VC2 — IRS Daily & Round-wise Spray Coverage Register",
        "frequency": "Seasonal Rounds / Focal",
        "responsible_roles": ["mphw", "mpheo", "mts"],
        "description": (
            "Target vs. sprayed houses and rooms (Synthetic Pyrethroid / Alpha-Cypermethrin), "
            "lock-house/refusal tracking, and >=80–85% coverage verification."
        ),
    },
    {
        "format_code": "VC3",
        "format_title": "VC3 — LLIN Distribution & Household Utilization Register",
        "frequency": "Monthly / Campaign",
        "responsible_roles": ["asha", "anm", "mpheo"],
        "description": (
            "Household census, Long-Lasting Insecticidal Nets (LLINs) distributed (1 per 1.8–2 persons), "
            "nocturnal usage checks, and cold-water shade-drying IEC compliance."
        ),
    },
    {
        "format_code": "VC4",
        "format_title": "VC4 — Larval Source Management & Friday Dry Day Action Log",
        "frequency": "Weekly (Every Friday) / Focal",
        "responsible_roles": ["mphw", "health_supervisor", "mts"],
        "description": (
            "Weekly Friday Dry Day container clearance counts, Temephos (1 ppm / 50% EC), "
            "Bti (0.5–0.75 ml/m2), and Gambusia larvivorous fish hatchery/release logs."
        ),
    },
    {
        "format_code": "VC5",
        "format_title": "VC5 — Vector Control Commodity & Equipment Stock Ledger",
        "frequency": "Monthly / Continuous",
        "responsible_roles": ["mpheo", "health_supervisor", "dmo"],
        "description": (
            "Opening, receipt, issue, and closing balances for LLINs, IRS insecticide, "
            "Temephos, Bti, stirrup pumps, and nozzle tips across PHCs and Sub-Units."
        ),
    },
    {
        "format_code": "VC6",
        "format_title": "VC6 — Monthly Vector Control Consolidation & Entomological Report",
        "frequency": "Monthly",
        "responsible_roles": ["mpheo", "dvbd_consultant", "dmo", "dmho"],
        "description": (
            "Block- and district-wide aggregation of VC1–VC5 metrics, adult vector density "
            "& susceptibility notes, and DMO PHC Ranking inputs."
        ),
    },
]

_VC_TITLE_BY_CODE = {item["format_code"]: item["format_title"] for item in VC_FORMATS_META}


@router.get("/formats")
def list_vector_control_formats(
    format_code: str | None = None,
    district: str | None = None,
    block: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(VectorControlLog)
    if format_code:
        q = q.filter(VectorControlLog.format_code == format_code)
    if district:
        q = q.filter(VectorControlLog.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(VectorControlLog.block == block)
    records = q.order_by(VectorControlLog.created_at.desc(), VectorControlLog.id.desc()).all()
    return {
        "formats_meta": VC_FORMATS_META,
        "records": [VectorControlLogOut.model_validate(r) for r in records],
    }


@router.post("/formats", response_model=VectorControlLogOut, status_code=201)
def create_vector_control_log(payload: VectorControlLogCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if not data.get("reporting_period"):
        data["reporting_period"] = date.today().strftime("%Y-%m")
    target = data["target_units"]
    covered = data["covered_units"]
    coverage_pct = round((covered / target) * 100.0, 1) if target > 0 else 0.0
    format_title = _VC_TITLE_BY_CODE.get(payload.format_code, payload.format_code)
    uid = f"{payload.format_code}-ASR-{uuid4().hex[:6].upper()}"

    rec = VectorControlLog(
        record_uid=uid,
        format_title=format_title,
        coverage_pct=coverage_pct,
        **data,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
