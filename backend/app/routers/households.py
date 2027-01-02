"""Household Master Register & Fortnightly Active Surveillance endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import HouseholdRegister, utcnow
from app.schemas import HouseholdCreate, HouseholdOut, HouseholdUpdate

router = APIRouter(prefix="/api/households", tags=["Household Register & Fortnightly ACD"])


@router.get("/summary")
def get_households_summary(
    district: str | None = None,
    block: str | None = None,
    db: Session = Depends(get_db),
):
    """Return total households, fortnightly coverage %, missed habitations, and actual LLIN sleeping %."""
    q = db.query(HouseholdRegister)
    if district:
        q = q.filter(HouseholdRegister.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(HouseholdRegister.block == block)
    rows = q.all()

    total_households = len(rows)
    surveyed_households = sum(
        1 for h in rows if (not h.missed_habitation and bool(h.last_fortnightly_survey_date))
    )
    fortnightly_coverage_pct = (
        round((surveyed_households / total_households) * 100.0, 1) if total_households else 0.0
    )

    missed_rows = [h for h in rows if h.missed_habitation]
    missed_habitations = [
        {
            "id": h.id,
            "household_uid": h.household_uid,
            "block": h.block,
            "village": h.village,
            "habitation": h.habitation,
            "head_of_household": h.head_of_household,
            "last_fortnightly_survey_date": h.last_fortnightly_survey_date,
        }
        for h in missed_rows
    ]

    total_llin_distributed = sum(h.llin_distributed for h in rows)
    llin_sleeping_verified_count = sum(1 for h in rows if h.llin_sleeping_verified)
    actual_llin_sleeping_pct = (
        round((llin_sleeping_verified_count / total_households) * 100.0, 1)
        if total_households
        else 0.0
    )
    total_fever_cases_found = sum(h.fever_cases_found for h in rows)

    return {
        "district": district or "Alluri Sitharama Raju",
        "block": block or "All Blocks (ASR)",
        "total_households": total_households,
        "surveyed_households": surveyed_households,
        "fortnightly_coverage_pct": fortnightly_coverage_pct,
        "missed_habitations_count": len(missed_habitations),
        "missed_habitations": missed_habitations,
        "total_llin_distributed": total_llin_distributed,
        "llin_sleeping_verified_count": llin_sleeping_verified_count,
        "actual_llin_sleeping_pct": actual_llin_sleeping_pct,
        "total_fever_cases_found": total_fever_cases_found,
        "advisory_reference": "NCVBDC 26 Sept 2025 Advisory — Actual LLIN Sleeping & Fortnightly ACD",
    }


@router.get("", response_model=list[HouseholdOut])
def list_households(
    district: str | None = None,
    block: str | None = None,
    village: str | None = None,
    missed_only: bool = False,
    db: Session = Depends(get_db),
):
    q = db.query(HouseholdRegister)
    if district:
        q = q.filter(HouseholdRegister.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(HouseholdRegister.block == block)
    if village:
        q = q.filter(HouseholdRegister.village == village)
    if missed_only:
        q = q.filter(HouseholdRegister.missed_habitation.is_(True))
    return q.order_by(HouseholdRegister.block.asc(), HouseholdRegister.id.desc()).all()


@router.post("", response_model=HouseholdOut, status_code=201)
def create_household(payload: HouseholdCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if not data.get("last_fortnightly_survey_date") and not data.get("missed_habitation"):
        data["last_fortnightly_survey_date"] = date.today().isoformat()
    uid = f"HH-ASR-{uuid4().hex[:6].upper()}"
    rec = HouseholdRegister(household_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/{household_id}", response_model=HouseholdOut)
def update_household(
    household_id: int,
    payload: HouseholdUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(HouseholdRegister).filter(HouseholdRegister.id == household_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Household record not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
