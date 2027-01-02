import base64
import hashlib
import hmac
import json
import secrets
import time
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.routers.compliance_audit import get_client_ip, record_audit

router = APIRouter(prefix="/api/auth", tags=["Hierarchical Auth (e-Pramaan / ABHA / HPR)"])

# In-memory session store for local/sandbox verification (swap for Redis in KVM2 prod)
ACTIVE_SESSIONS: dict[str, dict] = {}

HIERARCHICAL_ROLES = [
    {
        "role": "citizen",
        "level": 0,
        "level_label": "Citizen (ABHA)",
        "title": "Citizen (ABHA Malaria Health Card)",
        "title_hi": "नागरिक (ABHA मलेरिया स्वास्थ्य कार्ड)",
        "title_te": "పౌరుడు (ABHA మలేరియా ఆరోగ్య కార్డు)",
        "auth_method": "14-Digit ABHA ID + Mobile OTP",
        "jurisdiction": "Individual Health Record (ASR District)",
        "demo_id": "91-2814-6620-1104",
        "demo_name": "Killo Raju (Chintalaveedhi, Paderu)",
        "default_block": "Paderu",
        "accountability_summary": (
            "View ABHA-linked malaria diagnosis, ICMR treatment & radical cure schedule, "
            "Health Vault reports, and report stagnant-water hazards."
        ),
    },
    {
        "role": "asha",
        "level": 1,
        "level_label": "Level 1 — Village / Habitation",
        "title": "ASHA (Accredited Social Health Activist)",
        "title_hi": "आशा (मान्यता प्राप्त सामाजिक स्वास्थ्य कार्यकर्ता)",
        "title_te": "ఆశా కార్యకర్త (గ్రామ / ఆవాస స్థాయి)",
        "auth_method": "HPR / ASHA ID + Mobile OTP",
        "jurisdiction": "Chintalaveedhi Habitation, Paderu Block, ASR",
        "demo_id": "HPR-AP-ASR-ASHA-101",
        "demo_name": "ASHA Satyavati (Chintalaveedhi, Paderu)",
        "default_block": "Paderu",
        "accountability_summary": (
            "Fortnightly house-to-house fever ACD (NCVBDC 26 Sep 2025 advisory), bivalent RDT within 24h, "
            "Day-1 notification, DOT radical cure follow-up, LLIN & Friday Dry Day mobilization."
        ),
    },
    {
        "role": "anm",
        "level": 2,
        "level_label": "Level 2 — Sub-Centre",
        "title": "ANM (Auxiliary Nurse Midwife)",
        "title_hi": "एएनएम (सहायक नर्स मिडवाइफ — उप-केंद्र)",
        "title_te": "ఏఎన్ఎం (సబ్-సెంటర్ స్థాయి)",
        "auth_method": "HPR / Employee ID + Mobile OTP",
        "jurisdiction": "Chintalaveedhi SC, Paderu Block, ASR",
        "demo_id": "HPR-AP-ASR-ANM-104",
        "demo_name": "ANM Padmavathi (Chintalaveedhi SC, Paderu)",
        "default_block": "Paderu",
        "accountability_summary": (
            "Sub-Centre M1/M2 verification, maternal & pediatric screening, IHIP Form S/P logging, "
            "ASHA RDT/ACT stock replenishment, and Day-3 case investigation support."
        ),
    },
    {
        "role": "mphw",
        "level": 2,
        "level_label": "Level 2 — Sub-Centre",
        "title": "MPHW / MPHA(M) (Multi-Purpose Health Worker)",
        "title_hi": "एमपीएचडब्ल्यू / एमपीएचए(एम) (बहुउद्देशीय स्वास्थ्य कार्यकर्ता)",
        "title_te": "ఎంపీహెచ్‌డబ్ల్యూ / ఎంపీహెచ్‌ఏ(ఎం) (సబ్-సెంటర్)",
        "auth_method": "HPR / Employee ID + Mobile OTP",
        "jurisdiction": "Chintalaveedhi SC, Paderu Block, ASR",
        "demo_id": "HPR-AP-ASR-MPHW-205",
        "demo_name": "MPHW Srinivas Rao (Paderu SC)",
        "default_block": "Paderu",
        "accountability_summary": (
            "Active fever blood smear collection (M1/M2), Day-7 RACD focal response, "
            "IRS & anti-larval VC1–VC6 execution, and Friday Dry Day source reduction."
        ),
    },
    {
        "role": "health_supervisor",
        "level": 3,
        "level_label": "Level 3 — Sector / PHC",
        "title": "Health Supervisor (Sector / MPHS)",
        "title_hi": "स्वास्थ्य पर्यवेक्षक (सेक्टर / एमपीएचएस)",
        "title_te": "హెల్త్ సూపర్‌వైజర్ (సెక్టార్ / పిహెచ్‌సి)",
        "auth_method": "HPR / Employee ID + Mobile OTP",
        "jurisdiction": "Paderu Sector, Paderu Block, ASR",
        "demo_id": "HPR-AP-ASR-HS-301",
        "demo_name": "HS K. Narayana (Paderu Sector)",
        "default_block": "Paderu",
        "accountability_summary": (
            "9-Point field inspection verification across Sub-Centres, 1–3–7 SLA supervision, "
            "M1–M4 register audit, and sector RDT/ACT stock balancing."
        ),
    },
    {
        "role": "mts",
        "level": 4,
        "level_label": "Level 4 — Mandal / Cluster",
        "title": "MTS (Malaria Technical Supervisor)",
        "title_hi": "एमटीएस (मलेरिया तकनीकी पर्यवेक्षक)",
        "title_te": "ఎంటిఎస్ (మలేరియా టెక్నికల్ సూపర్‌వైజర్)",
        "auth_method": "HPR / Employee ID + Mobile OTP",
        "jurisdiction": "Chintapalli & Paderu Cluster, ASR",
        "demo_id": "HPR-AP-ASR-MTS-401",
        "demo_name": "MTS B. Ramakrishna (Chintapalli Cluster)",
        "default_block": "Chintapalli",
        "accountability_summary": (
            "Day-3 case investigation quality audit, Day-7 focus entomology & RACD supervision, "
            "IRS spray quality checks, VC1–VC6 verification, and 9-Point field inspections."
        ),
    },
    {
        "role": "mpheo",
        "level": 5,
        "level_label": "Level 5 — Block / Sub-Unit",
        "title": "MPHEO / Subunit Officer",
        "title_hi": "एमपीएचईओ / सब-यूनिट अधिकारी",
        "title_te": "ఎంపీహెచ్‌ఈఓ / సబ్-యూనిట్ అధికారి",
        "auth_method": "e-Pramaan / HPR ID + OTP",
        "jurisdiction": "Araku Valley Sub-Unit, ASR",
        "demo_id": "HPR-AP-ASR-MPHEO-501",
        "demo_name": "MPHEO G. Satyanarayana (Araku Valley)",
        "default_block": "Araku Valley",
        "accountability_summary": (
            "Block/Sub-Unit M1–M4 & VC1–VC6 consolidation, RRT outbreak mobilization, "
            "inter-departmental Friday Dry Day drives, and PHC stock & IRS supervision."
        ),
    },
    {
        "role": "phc_mo",
        "level": 6,
        "level_label": "Level 6 — PHC Clinical",
        "title": "Medical Officer (PHC MO)",
        "title_hi": "चिकित्सा अधिकारी (पीएचसी एमओ)",
        "title_te": "మెడికల్ ఆఫీసర్ (పిహెచ్‌సి ఎంఓ)",
        "auth_method": "e-Pramaan / HPR ID + OTP",
        "jurisdiction": "Paderu PHC, Alluri Sitharama Raju",
        "demo_id": "HPR-AP-ASR-MO-012",
        "demo_name": "Dr. K. Venkata Rao (MO, Paderu PHC)",
        "default_block": "Paderu",
        "accountability_summary": (
            "Clinical case management, ICMR CDSS & severe malaria referral oversight, "
            "Day-3 classification sign-off, 72h treatment failure review, and PHC IHIP M4 certification."
        ),
    },
    {
        "role": "dvbd_consultant",
        "level": 7,
        "level_label": "Level 7 — District Technical",
        "title": "DVBD Consultant (District VBD)",
        "title_hi": "डीवीबीडी सलाहकार (जिला वेक्टर जनित रोग)",
        "title_te": "డివిబిడి కన్సల్టెంట్ (జిల్లా స్థాయి)",
        "auth_method": "NIC e-Pramaan / HPR ID + OTP",
        "jurisdiction": "Alluri Sitharama Raju (ASR) District, AP",
        "demo_id": "NIC-AP-DVBD-ASR-701",
        "demo_name": "Dr. P. Sailaja (DVBD Consultant, ASR)",
        "default_block": "All Blocks (ASR)",
        "accountability_summary": (
            "District entomological & epidemiological audit, 1–3–7 timeliness review, "
            "VC1–VC6 technical compliance, and non-punitive PHC & staff KPI monitoring."
        ),
    },
    {
        "role": "dmo",
        "level": 7,
        "level_label": "Level 7 — District Technical",
        "title": "DMO (District Malaria Officer)",
        "title_hi": "डीएमओ (जिला मलेरिया अधिकारी)",
        "title_te": "డిఎంఓ (జిల్లా మలేరియా అధికారి)",
        "auth_method": "NIC e-Pramaan Official ID + OTP",
        "jurisdiction": "Alluri Sitharama Raju (ASR) District, AP",
        "demo_id": "NIC-AP-DMO-ASR-702",
        "demo_name": "Dr. M. Suryanarayana (DMO, ASR District)",
        "default_block": "All Blocks (ASR)",
        "accountability_summary": (
            "District-wide malaria elimination operations, non-punitive PHC ranking & supportive supervision, "
            "RRT deployment, LLIN/IRS campaign direction, and IHIP/ABDM governance."
        ),
    },
    {
        "role": "dmho",
        "level": 8,
        "level_label": "Level 8 — District Head",
        "title": "DM&HO (District Medical & Health Officer)",
        "title_hi": "डीएम एंड एचओ (जिला चिकित्सा एवं स्वास्थ्य अधिकारी)",
        "title_te": "డిఎం అండ్ హెచ్‌ఓ (జిల్లా వైద్య ఆరోగ్య అధికారి)",
        "auth_method": "NIC e-Pramaan Official ID + OTP",
        "jurisdiction": "Alluri Sitharama Raju (ASR) District, AP",
        "demo_id": "NIC-AP-DMHO-ASR-01",
        "demo_name": "Dr. R. Subba Rao (DM&HO, ASR District)",
        "default_block": "All Blocks (ASR)",
        "accountability_summary": (
            "District apex accountability under Proposed District Administrative Order: "
            "inter-departmental Friday Dry Day convergence, zero-mortality review, PHC governance, and PO/ITDA reporting."
        ),
    },
]

LEGACY_ROLE_ALIASES: dict[str, dict] = {
    "state_ncvbdc": {
        "role": "state_ncvbdc",
        "level": 8,
        "level_label": "State / National NCVBDC",
        "title": "State / National NCVBDC Officer",
        "title_hi": "राज्य / राष्ट्रीय NCVBDC अधिकारी",
        "title_te": "రాష్ట్ర / జాతీయ NCVBDC అధికారి",
        "auth_method": "NIC Gov.in SSO / e-Pramaan",
        "jurisdiction": "Andhra Pradesh & All-India NCVBDC",
        "demo_id": "NIC-GOI-NCVBDC-01",
        "demo_name": "Joint Director (NCVBDC / AP State)",
        "default_block": "All India",
        "accountability_summary": "State & National NCVBDC elimination oversight across all districts.",
    }
}


def _resolve_role(role_slug: str) -> dict | None:
    obj = next((r for r in HIERARCHICAL_ROLES if r["role"] == role_slug), None)
    if obj:
        return obj
    return LEGACY_ROLE_ALIASES.get(role_slug)


class SendOtpRequest(BaseModel):
    role: str
    identifier: str


class LoginRequest(BaseModel):
    role: str
    identifier: str
    otp: str
    district: str = "Alluri Sitharama Raju"
    block: str = "Paderu"
    sub_center: str = "Chintalaveedhi SC"


@router.get("/roles")
def list_roles():
    return {"roles": HIERARCHICAL_ROLES}


@router.post("/send-otp")
def send_otp(payload: SendOtpRequest):
    role_obj = _resolve_role(payload.role)
    if not role_obj:
        raise HTTPException(status_code=400, detail="Invalid hierarchical role")
    return {
        "status": "otp_sent",
        "message": f"Sandbox OTP sent to registered mobile for {payload.identifier}",
        "sandbox_otp": "123456",
    }


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(
    subject: str,
    role: str,
    level: int,
    district: str,
    ttl_seconds: int = 86400,
) -> str:
    """Create a compact HMAC-SHA256 signed JWT-compatible access token."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    claims = {
        "sub": subject,
        "role": role,
        "level": level,
        "district": district,
        "iat": now,
        "exp": now + ttl_seconds,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
    sig = hmac.new(
        settings.auth_token_secret.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def verify_access_token(token: str) -> dict | None:
    """Verify an HMAC-SHA256 signed access token and return its claims if valid."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
    expected_sig = _b64url_encode(
        hmac.new(
            settings.auth_token_secret.encode("utf-8"),
            signing_input,
            hashlib.sha256,
        ).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        return None
    try:
        claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(claims, dict) or claims.get("exp", 0) < int(time.time()):
        return None
    return claims


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    role_obj = _resolve_role(payload.role)
    if not role_obj:
        raise HTTPException(status_code=400, detail="Invalid hierarchical role")
    if payload.otp.strip() != "123456":
        raise HTTPException(status_code=401, detail="Invalid OTP. Use sandbox OTP 123456.")

    token = secrets.token_urlsafe(24)
    access_token = create_access_token(
        subject=payload.identifier,
        role=role_obj["role"],
        level=role_obj["level"],
        district=payload.district,
    )
    user_name = (
        role_obj["demo_name"]
        if payload.identifier == role_obj["demo_id"]
        else f"{role_obj['title']} ({payload.identifier})"
    )
    session = {
        "token": token,
        "access_token": access_token,
        "token_type": "bearer",
        "role": role_obj["role"],
        "level": role_obj["level"],
        "level_label": role_obj["level_label"],
        "role_title": role_obj["title"],
        "user_name": user_name,
        "identifier": payload.identifier,
        "district": payload.district,
        "block": payload.block,
        "sub_center": payload.sub_center,
        "default_scope": "india" if role_obj["role"] == "state_ncvbdc" else "asr",
    }
    ACTIVE_SESSIONS[token] = session
    record_audit(
        db,
        actor_role=role_obj["role"],
        actor_name=user_name,
        action="AUTH_LOGIN",
        resource="/api/auth/login",
        details=f"Identifier={payload.identifier} | District={payload.district} | Block={payload.block}",
        ip_address=get_client_ip(request),
    )
    return session
