import secrets
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/auth", tags=["Hierarchical Auth (e-Pramaan / ABHA / HPR)"])

# In-memory session store for local/sandbox verification (swap for Redis in KVA 2 prod)
ACTIVE_SESSIONS: dict[str, dict] = {}

HIERARCHICAL_ROLES = [
    {
        "role": "citizen",
        "level": 1,
        "title": "Citizen / Patient (ABHA)",
        "title_hi": "नागरिक / रोगी (ABHA)",
        "title_te": "పౌరుడు / రోగి (ABHA)",
        "auth_method": "14-Digit ABHA ID + Mobile OTP",
        "jurisdiction": "Individual Health Record (ASR District)",
        "demo_id": "91-2814-6620-1104",
        "demo_name": "Killo Raju (Chintalaveedhi, Paderu)",
        "default_block": "Paderu",
    },
    {
        "role": "anm",
        "level": 2,
        "title": "ANM / ASHA / MPW (Sub-Center)",
        "title_hi": "ANM / आशा / MPW (उप-केंद्र)",
        "title_te": "ANM / ఆశా / MPW (సబ్-సెంటర్)",
        "auth_method": "HPR / Employee ID + Mobile OTP",
        "jurisdiction": "Chintalaveedhi SC, Paderu Block, ASR",
        "demo_id": "HPR-AP-ASR-ANM-104",
        "demo_name": "ANM Satyavati (Paderu SC)",
        "default_block": "Paderu",
    },
    {
        "role": "phc_mo",
        "level": 3,
        "title": "PHC Medical Officer / Lab Tech",
        "title_hi": "PHC चिकित्सा अधिकारी / लैब",
        "title_te": "PHC మెడికల్ ఆఫీసర్ / ల్యాబ్",
        "auth_method": "e-Pramaan / HPR ID + OTP",
        "jurisdiction": "Paderu PHC, Alluri Sitharama Raju",
        "demo_id": "HPR-AP-ASR-MO-012",
        "demo_name": "Dr. K. Venkata Rao (MO, Paderu PHC)",
        "default_block": "Paderu",
    },
    {
        "role": "dmho",
        "level": 4,
        "title": "DMHO / District Malaria Officer (ASR)",
        "title_hi": "DMHO / जिला मलेरिया अधिकारी (ASR)",
        "title_te": "DMHO / జిల్లా మలేరియా అధికారి (ASR)",
        "auth_method": "NIC e-Pramaan Official ID + OTP",
        "jurisdiction": "Alluri Sitharama Raju (ASR) District, AP",
        "demo_id": "NIC-AP-DMHO-ASR-01",
        "demo_name": "Dr. R. Subba Rao (DMHO, ASR District)",
        "default_block": "All Blocks (ASR)",
    },
    {
        "role": "state_ncvbdc",
        "level": 5,
        "title": "State / National NCVBDC Officer",
        "title_hi": "राज्य / राष्ट्रीय NCVBDC अधिकारी",
        "title_te": "రాష్ట్ర / జాతీయ NCVBDC అధికారి",
        "auth_method": "NIC Gov.in SSO / e-Pramaan",
        "jurisdiction": "Andhra Pradesh & All-India NCVBDC",
        "demo_id": "NIC-GOI-NCVBDC-01",
        "demo_name": "Joint Director (NCVBDC / AP State)",
        "default_block": "All India",
    },
]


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
    role_obj = next((r for r in HIERARCHICAL_ROLES if r["role"] == payload.role), None)
    if not role_obj:
        raise HTTPException(status_code=400, detail="Invalid hierarchical role")
    return {
        "status": "otp_sent",
        "message": f"Sandbox OTP sent to registered mobile for {payload.identifier}",
        "sandbox_otp": "123456",
    }


@router.post("/login")
def login(payload: LoginRequest):
    role_obj = next((r for r in HIERARCHICAL_ROLES if r["role"] == payload.role), None)
    if not role_obj:
        raise HTTPException(status_code=400, detail="Invalid hierarchical role")
    if payload.otp.strip() != "123456":
        raise HTTPException(status_code=401, detail="Invalid OTP. Use sandbox OTP 123456.")

    token = secrets.token_urlsafe(24)
    session = {
        "token": token,
        "role": role_obj["role"],
        "level": role_obj["level"],
        "role_title": role_obj["title"],
        "user_name": role_obj["demo_name"]
        if payload.identifier == role_obj["demo_id"]
        else f"{role_obj['title']} ({payload.identifier})",
        "identifier": payload.identifier,
        "district": payload.district,
        "block": payload.block,
        "sub_center": payload.sub_center,
        "default_scope": "india" if role_obj["role"] == "state_ncvbdc" else "asr",
    }
    ACTIVE_SESSIONS[token] = session
    return session
