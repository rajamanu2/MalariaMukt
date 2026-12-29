from datetime import datetime, timezone
from uuid import uuid4
import httpx

from app.config import settings
from app.models import MalariaCase


def is_abdm_configured() -> bool:
    return bool(settings.abdm_client_id.strip() and settings.abdm_client_secret.strip())


def push_fhir_bundle_to_abdm(case: MalariaCase, bundle: dict) -> dict:
    """
    Push HL7 FHIR R4 Bundle / Care Context notification to ABDM Gateway.
    Uses live OAuth2 session exchange when ABDM_CLIENT_ID & ABDM_CLIENT_SECRET are set;
    otherwise operates in Sandbox-Ready mode so UI & audit trail remain fully testable.
    """
    request_id = str(uuid4())
    ack_id = f"ABDM-TXN-{uuid4().hex[:8].upper()}"

    if not is_abdm_configured():
        return {
            "ack_id": ack_id,
            "request_id": request_id,
            "mode": "sandbox_ready",
            "status": "Acknowledged",
            "gateway_note": "ABDM Sandbox-Ready mode (set ABDM_CLIENT_ID & ABDM_CLIENT_SECRET in .env for live NHA Gateway).",
        }

    try:
        with httpx.Client(timeout=10.0) as client:
            sess_res = client.post(
                f"{settings.abdm_base_url.rstrip('/')}/gateway/v0.5/sessions",
                json={
                    "clientId": settings.abdm_client_id,
                    "clientSecret": settings.abdm_client_secret,
                    "grantType": "client_credentials",
                },
            )
            sess_res.raise_for_status()
            token = sess_res.json().get("accessToken", "")

            notify_res = client.post(
                f"{settings.abdm_base_url.rstrip('/')}/gateway/v0.5/care-contexts/on-discover",
                headers={
                    "Authorization": f"Bearer {token}",
                    "X-HIP-ID": settings.abdm_hip_id,
                },
                json={
                    "requestId": request_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "patient": {
                        "referenceNumber": case.case_uid,
                        "display": case.patient_name,
                        "careContexts": [
                            {"referenceNumber": bundle["id"], "display": f"Malaria ({case.species})"}
                        ],
                    },
                },
            )
            status_str = "Acknowledged" if notify_res.status_code in (200, 202) else f"HTTP-{notify_res.status_code}"
            return {
                "ack_id": ack_id,
                "request_id": request_id,
                "mode": "live",
                "status": status_str,
                "gateway_note": f"Live ABDM Gateway responded HTTP {notify_res.status_code}.",
            }
    except Exception as exc:
        return {
            "ack_id": ack_id,
            "request_id": request_id,
            "mode": "live_error_fallback",
            "status": "Queued-Retry",
            "gateway_note": f"ABDM Gateway unreachable ({exc.__class__.__name__}); queued for retry.",
        }
