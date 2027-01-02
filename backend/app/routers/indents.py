"""Extended Logistics, Spray Equipment & Manpower Indent Tracker endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LogisticsIndent, utcnow
from app.schemas import LogisticsIndentCreate, LogisticsIndentOut, LogisticsIndentUpdate

router = APIRouter(prefix="/api/indents", tags=["Logistics, Spray Equipment & Manpower Indents"])


@router.get("", response_model=list[LogisticsIndentOut])
def list_indents(
    district: str | None = None,
    category: str | None = None,
    block: str | None = None,
    phc: str | None = None,
    urgency: str | None = None,
    escalated_to: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(LogisticsIndent)
    if district:
        q = q.filter(LogisticsIndent.district == district)
    if category:
        q = q.filter(LogisticsIndent.category == category)
    if block and block != "All Blocks (ASR)":
        q = q.filter(LogisticsIndent.block == block)
    if phc:
        q = q.filter(LogisticsIndent.phc == phc)
    if urgency:
        q = q.filter(LogisticsIndent.urgency == urgency)
    if escalated_to:
        q = q.filter(LogisticsIndent.escalated_to == escalated_to)
    if status:
        q = q.filter(LogisticsIndent.status == status)
    return q.order_by(LogisticsIndent.created_at.desc(), LogisticsIndent.id.desc()).all()


@router.post("", response_model=LogisticsIndentOut, status_code=201)
def create_indent(payload: LogisticsIndentCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    uid = f"IND-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = LogisticsIndent(indent_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/{indent_id}", response_model=LogisticsIndentOut)
def update_indent(
    indent_id: int,
    payload: LogisticsIndentUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(LogisticsIndent).filter(LogisticsIndent.id == indent_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Logistics indent not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
