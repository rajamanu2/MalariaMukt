"""9-Point Supervisory Field Inspection Checklist endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FieldInspection
from app.schemas import FieldInspectionCreate, FieldInspectionOut, FieldInspectionUpdate

router = APIRouter(prefix="/api/inspections", tags=["9-Point Field Inspections"])

CHECKPOINT_FIELDS = (
    "household_coverage_ok",
    "fever_surveillance_ok",
    "testing_ok",
    "treatment_ok",
    "followup_ok",
    "llin_ok",
    "irs_ok",
    "registers_ok",
    "reporting_ok",
)


def _compute_score_fields(data: dict) -> tuple[int, float, str]:
    score = sum(1 for field in CHECKPOINT_FIELDS if bool(data.get(field, False)))
    compliance_pct = round((score / 9.0) * 100.0, 1)
    status = "Compliant" if score >= 8 else ("Needs Action" if score >= 5 else "Critical Gap")
    return score, compliance_pct, status


@router.get("", response_model=list[FieldInspectionOut])
def list_inspections(
    district: str | None = None,
    block: str | None = None,
    inspector_role: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(FieldInspection)
    if district:
        q = q.filter(FieldInspection.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(FieldInspection.block == block)
    if inspector_role:
        q = q.filter(FieldInspection.inspector_role == inspector_role)
    if status:
        q = q.filter(FieldInspection.status == status)
    return q.order_by(FieldInspection.inspection_date.desc(), FieldInspection.id.desc()).all()


@router.post("", response_model=FieldInspectionOut, status_code=201)
def create_inspection(payload: FieldInspectionCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if not data.get("inspection_date"):
        data["inspection_date"] = date.today().isoformat()
    score, compliance_pct, status = _compute_score_fields(data)
    uid = f"INSP-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = FieldInspection(
        inspection_uid=uid,
        **data,
        score_out_of_9=score,
        compliance_pct=compliance_pct,
        status=status,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/{inspection_id}", response_model=FieldInspectionOut)
def update_inspection(
    inspection_id: int,
    payload: FieldInspectionUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(FieldInspection).filter(FieldInspection.id == inspection_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Field inspection not found")

    checkpoints_changed = False
    for field in CHECKPOINT_FIELDS:
        val = getattr(payload, field)
        if val is not None:
            setattr(rec, field, val)
            checkpoints_changed = True

    if payload.observations is not None:
        rec.observations = payload.observations
    if payload.corrective_action is not None:
        rec.corrective_action = payload.corrective_action

    if checkpoints_changed:
        snap = {field: getattr(rec, field) for field in CHECKPOINT_FIELDS}
        score, compliance_pct, auto_status = _compute_score_fields(snap)
        rec.score_out_of_9 = score
        rec.compliance_pct = compliance_pct
        rec.status = auto_status

    if payload.status is not None:
        rec.status = payload.status

    db.commit()
    db.refresh(rec)
    return rec
