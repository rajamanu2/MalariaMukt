"""CERT-In 185-Day Security & Access Audit Trail (DPDP Act 2023) endpoints & helper."""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog

router = APIRouter(prefix="/api/compliance", tags=["CERT-In Compliance & Audit Trail"])

RETENTION_POLICY = "CERT-In 185-Day Audit Log & DPDP Act 2023"


def get_client_ip(request: Request | None) -> str:
    """Safely extract the caller's IP address from a FastAPI Request."""
    if request is None:
        return "127.0.0.1"
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip() or "127.0.0.1"
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def record_audit(
    db: Session,
    actor_role: str,
    actor_name: str,
    action: str,
    resource: str,
    details: str = "",
    ip_address: str = "127.0.0.1",
) -> AuditLog:
    """Persist an immutable CERT-In 185-day audit log entry."""
    entry = AuditLog(
        event_uid=f"AUD-{uuid4().hex[:10].upper()}",
        actor_role=(actor_role or "system")[:48],
        actor_name=(actor_name or "System")[:160],
        action=(action or "UNKNOWN")[:64],
        resource=(resource or "/")[:160],
        details=details or "",
        ip_address=(ip_address or "127.0.0.1")[:64],
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(50, ge=1, le=500),
    action: str | None = None,
    actor_role: str | None = None,
    db: Session = Depends(get_db),
):
    """Return recent CERT-In 185-day audit log entries."""
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    if actor_role:
        q = q.filter(AuditLog.actor_role == actor_role)

    total = q.count()
    rows = (
        q.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "retention_policy": RETENTION_POLICY,
        "logs": [
            {
                "id": r.id,
                "event_uid": r.event_uid,
                "actor_role": r.actor_role,
                "actor_name": r.actor_name,
                "action": r.action,
                "resource": r.resource,
                "details": r.details,
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
    }
