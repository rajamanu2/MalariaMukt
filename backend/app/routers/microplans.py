"""PHC & Sub-Unit Microplan + 5-Year Seasonal Trends & High-Risk Villages endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PhcMicroplan, utcnow
from app.schemas import PhcMicroplanCreate, PhcMicroplanOut, PhcMicroplanUpdate

router = APIRouter(prefix="/api/microplans", tags=["PHC Microplans & 5-Year Seasonal Trends"])

# 5-Year (2022–2026) ASR District seasonal malaria incidence & monsoon surge profile
_ASR_5YR_SEASONAL_TRENDS = [
    {"month": "Jan", "y2022": 112, "y2023": 94, "y2024": 78, "y2025": 61, "y2026": 48, "season": "Winter"},
    {"month": "Feb", "y2022": 98, "y2023": 85, "y2024": 71, "y2025": 54, "y2026": 42, "season": "Winter"},
    {"month": "Mar", "y2022": 115, "y2023": 96, "y2024": 80, "y2025": 64, "y2026": 51, "season": "Pre-Monsoon"},
    {"month": "Apr", "y2022": 134, "y2023": 110, "y2024": 91, "y2025": 72, "y2026": 59, "season": "Pre-Monsoon"},
    {"month": "May", "y2022": 168, "y2023": 142, "y2024": 116, "y2025": 88, "y2026": 71, "season": "Pre-Monsoon"},
    {"month": "Jun", "y2022": 265, "y2023": 224, "y2024": 182, "y2025": 139, "y2026": 108, "season": "Monsoon Surge"},
    {"month": "Jul", "y2022": 392, "y2023": 330, "y2024": 268, "y2025": 204, "y2026": 156, "season": "Monsoon Peak"},
    {"month": "Aug", "y2022": 438, "y2023": 365, "y2024": 295, "y2025": 221, "y2026": 168, "season": "Monsoon Peak"},
    {"month": "Sep", "y2022": 344, "y2023": 286, "y2024": 230, "y2025": 176, "y2026": 132, "season": "Monsoon Surge"},
    {"month": "Oct", "y2022": 258, "y2023": 212, "y2024": 170, "y2025": 129, "y2026": 98, "season": "Post-Monsoon"},
    {"month": "Nov", "y2022": 184, "y2023": 152, "y2024": 122, "y2025": 92, "y2026": 70, "season": "Post-Monsoon"},
    {"month": "Dec", "y2022": 136, "y2023": 112, "y2024": 89, "y2025": 68, "y2026": 52, "season": "Winter"},
]

_HIGH_RISK_FOREST_FRINGE_VILLAGES = [
    {
        "village": "Chintalaveedhi",
        "block": "Paderu",
        "phc": "Paderu PHC",
        "api_per_1000": 8.4,
        "dominant_vector": "An. fluviatilis",
        "risk_tier": "High-Risk Forest Fringe",
        "priority_action": "Pre-monsoon IRS Round-1 + Gambusia release in perennial stream",
    },
    {
        "village": "Lothugedda",
        "block": "Chintapalli",
        "phc": "Chintapalli PHC",
        "api_per_1000": 9.1,
        "dominant_vector": "An. fluviatilis & An. culicifacies",
        "risk_tier": "High-Risk Forest Fringe",
        "priority_action": "Focal IRS + 100% LLIN saturation + 14-day ACD mop-up",
    },
    {
        "village": "Solabham",
        "block": "G. Madugula",
        "phc": "G. Madugula PHC",
        "api_per_1000": 7.8,
        "dominant_vector": "An. fluviatilis",
        "risk_tier": "Remote Hilltop Hamlet",
        "priority_action": "Mobile fever jeep deployment + evening LLIN sleeping verification",
    },
    {
        "village": "Padmapuram",
        "block": "Araku Valley",
        "phc": "Araku Valley PHC",
        "api_per_1000": 5.6,
        "dominant_vector": "An. culicifacies",
        "risk_tier": "Migrant & Hostel Belt",
        "priority_action": "Ashram hostel screening + Odisha border migrant cross-notification",
    },
    {
        "village": "Maredumilli",
        "block": "Rampachodavaram",
        "phc": "Rampachodavaram PHC",
        "api_per_1000": 6.9,
        "dominant_vector": "An. fluviatilis",
        "risk_tier": "High-Risk Forest Fringe",
        "priority_action": "IRS Round-1/2 + Friday Dry Day container clearance + highway camp testing",
    },
]


def _normalize_priority_villages(val: str | list[str]) -> str:
    if isinstance(val, list):
        return ", ".join(str(v).strip() for v in val if str(v).strip())
    return val.strip()


@router.get("/seasonal-trends")
def get_seasonal_trends(
    district: str = "Alluri Sitharama Raju",
    db: Session = Depends(get_db),
):
    """Return 5-year (2022–2026) monthly/seasonal ASR malaria incidence, monsoon surge & high-risk villages."""
    microplans = db.query(PhcMicroplan).filter(PhcMicroplan.district == district).all()
    annual_totals = {
        "2022": sum(m["y2022"] for m in _ASR_5YR_SEASONAL_TRENDS),
        "2023": sum(m["y2023"] for m in _ASR_5YR_SEASONAL_TRENDS),
        "2024": sum(m["y2024"] for m in _ASR_5YR_SEASONAL_TRENDS),
        "2025": sum(m["y2025"] for m in _ASR_5YR_SEASONAL_TRENDS),
        "2026": sum(m["y2026"] for m in _ASR_5YR_SEASONAL_TRENDS),
    }
    reduction_pct = round(
        ((annual_totals["2022"] - annual_totals["2026"]) / annual_totals["2022"]) * 100.0, 1
    )

    return {
        "district": district,
        "years": [2022, 2023, 2024, 2025, 2026],
        "annual_totals": annual_totals,
        "five_year_reduction_pct": reduction_pct,
        "monthly_trends": _ASR_5YR_SEASONAL_TRENDS,
        "monsoon_surge_summary": {
            "peak_months": ["June", "July", "August", "September"],
            "monsoon_share_pct": 53.6,
            "irs_round1_window": "May (Pre-Monsoon)",
            "irs_round2_window": "August (Peak Monsoon)",
            "advisory": "Complete Round-1 IRS before June onset and maintain fortnightly ACD across forest-fringe hamlets.",
        },
        "high_risk_forest_fringe_villages": _HIGH_RISK_FOREST_FRINGE_VILLAGES,
        "active_microplans_count": len(microplans),
        "total_high_risk_villages_planned": sum(m.high_risk_villages_count for m in microplans),
    }


@router.get("", response_model=list[PhcMicroplanOut])
def list_microplans(
    district: str | None = None,
    block: str | None = None,
    phc: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(PhcMicroplan)
    if district:
        q = q.filter(PhcMicroplan.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(PhcMicroplan.block == block)
    if phc:
        q = q.filter(PhcMicroplan.phc == phc)
    if status:
        q = q.filter(PhcMicroplan.status == status)
    return q.order_by(PhcMicroplan.block.asc(), PhcMicroplan.id.desc()).all()


@router.post("", response_model=PhcMicroplanOut, status_code=201)
def create_microplan(payload: PhcMicroplanCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["priority_villages"] = _normalize_priority_villages(data.get("priority_villages", ""))
    uid = f"MP-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = PhcMicroplan(microplan_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/{microplan_id}", response_model=PhcMicroplanOut)
def update_microplan(
    microplan_id: int,
    payload: PhcMicroplanUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(PhcMicroplan).filter(PhcMicroplan.id == microplan_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="PHC microplan not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            if field == "priority_villages":
                val = _normalize_priority_villages(val)
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
