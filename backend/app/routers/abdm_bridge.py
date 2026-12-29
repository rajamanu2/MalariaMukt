from uuid import uuid4
from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.abdm_gateway import is_abdm_configured
from app.config import settings
from app.database import get_db
from app.ihip_connector import is_ihip_configured
from app.models import IntegrationLog, MalariaCase

router = APIRouter(prefix="/api/abdm", tags=["ABDM Bridge & Live Status"])


@router.get("/status")
def get_integration_status():
    base = settings.public_base_url.rstrip("/")
    return {
        "abdm": {
            "configured": is_abdm_configured(),
            "mode": "live" if is_abdm_configured() else "sandbox_ready",
            "base_url": settings.abdm_base_url,
            "hip_id": settings.abdm_hip_id,
            "hiu_id": settings.abdm_hiu_id,
            "bridge_callback_url": f"{base}/api/abdm/bridge/v0.5/callback",
        },
        "ihip": {
            "configured": is_ihip_configured(),
            "mode": "live" if is_ihip_configured() else "sandbox_ready",
        },
    }


@router.post("/bridge/v0.5/callback", status_code=202)
def abdm_bridge_callback(
    payload: dict = Body(default_factory=dict),
    db: Session = Depends(get_db),
):
    """
    Asynchronous webhook receiver for ABDM Gateway callbacks
    (on-discover, on-init, on-confirm, consent/notify).
    """
    req_id = str(payload.get("requestId") or uuid4())
    event_type = str(payload.get("eventType") or "gateway-callback")
    case_uid = str(payload.get("case_uid") or "BRIDGE-EVENT")

    matched_case = (
        db.query(MalariaCase).filter(MalariaCase.case_uid == case_uid).first()
        if case_uid != "BRIDGE-EVENT"
        else None
    )
    ack_id = f"ABDM-CB-{uuid4().hex[:8].upper()}"
    log = IntegrationLog(
        case_id=matched_case.id if matched_case else None,
        case_uid=case_uid,
        target_system="ABDM-BRIDGE-CALLBACK",
        ack_id=ack_id,
        status="Received",
        payload_summary=f"Event: {event_type} | requestId: {req_id}",
    )
    db.add(log)
    db.commit()
    return {"status": "accepted", "ack_id": ack_id, "requestId": req_id}
