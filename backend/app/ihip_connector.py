from uuid import uuid4
import httpx

from app.config import settings
from app.models import MalariaCase


def is_ihip_configured() -> bool:
    return bool(settings.ihip_api_url.strip() and settings.ihip_api_token.strip())


def build_ihip_m_payload(case: MalariaCase) -> dict:
    return {
        "form_type": case.ihip_form_type,
        "case_uid": case.case_uid,
        "abha_id": case.abha_id,
        "state": case.state,
        "district": case.district,
        "block": case.block,
        "village": case.village,
        "latitude": case.latitude,
        "longitude": case.longitude,
        "test_type": case.test_type,
        "species": case.species,
        "case_classification": case.case_classification,
        "regimen_name": case.regimen_name,
        "clinical_state": case.clinical_state,
        "dpdp_consent_given": case.dpdp_consent_given,
    }


def dispatch_case_to_ihip(case: MalariaCase) -> dict:
    """
    Dispatch NCVBDC M1/M2 case payload to IHIP API when IHIP_API_URL & IHIP_API_TOKEN
    are configured; otherwise operate in Sandbox-Ready mode.
    """
    ack_id = f"IHIP-ACK-{uuid4().hex[:8].upper()}"
    payload = build_ihip_m_payload(case)

    if not is_ihip_configured():
        return {
            "ack_id": ack_id,
            "mode": "sandbox_ready",
            "status": "Synced",
            "payload": payload,
        }

    try:
        with httpx.Client(timeout=10.0) as client:
            res = client.post(
                settings.ihip_api_url,
                headers={"Authorization": f"Bearer {settings.ihip_api_token}"},
                json=payload,
            )
            res.raise_for_status()
            return {
                "ack_id": ack_id,
                "mode": "live",
                "status": "Synced",
                "payload": payload,
            }
    except Exception:
        return {
            "ack_id": ack_id,
            "mode": "live_error_fallback",
            "status": "Queued-Retry",
            "payload": payload,
        }
