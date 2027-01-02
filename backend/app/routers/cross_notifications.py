"""Cross-Notification, Migrant Cases & Private Facility Reporting endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CrossNotification, utcnow
from app.schemas import CrossNotificationCreate, CrossNotificationOut, CrossNotificationUpdate

router = APIRouter(
    prefix="/api/cross-notifications",
    tags=["Cross-Notification, Migrant & Private Facility Reporting"],
)


@router.get("", response_model=list[CrossNotificationOut])
def list_cross_notifications(
    district: str | None = None,
    record_type: str | None = None,
    current_block: str | None = None,
    species: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(CrossNotification)
    if district:
        q = q.filter(CrossNotification.district == district)
    if record_type:
        q = q.filter(CrossNotification.record_type == record_type)
    if current_block and current_block != "All Blocks (ASR)":
        q = q.filter(CrossNotification.current_block == current_block)
    if species:
        q = q.filter(CrossNotification.species == species)
    if status:
        q = q.filter(CrossNotification.status == status)
    return q.order_by(CrossNotification.created_at.desc(), CrossNotification.id.desc()).all()


@router.post("", response_model=CrossNotificationOut, status_code=201)
def create_cross_notification(payload: CrossNotificationCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    uid = f"XNOT-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = CrossNotification(notification_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/{notification_id}", response_model=CrossNotificationOut)
def update_cross_notification(
    notification_id: int,
    payload: CrossNotificationUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(CrossNotification).filter(CrossNotification.id == notification_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Cross-notification record not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
