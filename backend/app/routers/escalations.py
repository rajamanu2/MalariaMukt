"""Urgent Escalation & Severe Case / Death Audit endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UrgentEscalation, utcnow
from app.routers.compliance_audit import get_client_ip, record_audit
from app.schemas import UrgentEscalationCreate, UrgentEscalationOut, UrgentEscalationUpdate

router = APIRouter(prefix="/api/escalations", tags=["Urgent Escalations & Death Audit"])


@router.get("", response_model=list[UrgentEscalationOut])
def list_escalations(
    district: str | None = None,
    block: str | None = None,
    phc: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(UrgentEscalation)
    if district:
        q = q.filter(UrgentEscalation.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(UrgentEscalation.block == block)
    if phc:
        q = q.filter(UrgentEscalation.phc == phc)
    if severity:
        q = q.filter(UrgentEscalation.severity == severity)
    if status:
        q = q.filter(UrgentEscalation.status == status)
    return q.order_by(UrgentEscalation.created_at.desc(), UrgentEscalation.id.desc()).all()


@router.post("", response_model=UrgentEscalationOut, status_code=201)
def create_escalation(
    payload: UrgentEscalationCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    data = payload.model_dump()
    uid = f"ESC-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = UrgentEscalation(escalation_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    record_audit(
        db,
        actor_role="officer",
        actor_name=payload.reported_by or "Field Officer",
        action="ESCALATION_CREATE",
        resource=f"/api/escalations/{rec.escalation_uid}",
        details=(
            f"Severity={rec.severity} | PHC={rec.phc} | "
            f"Block={rec.block} | EscalatedTo={rec.escalated_to}"
        ),
        ip_address=get_client_ip(request),
    )
    return rec


@router.patch("/{escalation_id}", response_model=UrgentEscalationOut)
def update_escalation(
    escalation_id: int,
    payload: UrgentEscalationUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(UrgentEscalation).filter(UrgentEscalation.id == escalation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Urgent escalation not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
