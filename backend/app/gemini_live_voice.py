"""Scalable Gemini Live Bidirectional Voice API + Patient Dossier Grounding + Navigator Tools.

Ported & adapted from the Raju Bhai Gemini Live architecture (`google-genai` `client.aio.live.connect`)
with enterprise scalability (API key pool rotation, concurrency cap, per-patient rate limiting,
circuit-breaker failover to LangGraph + Bhashini/Piper), strict health-only clinical grounding,
compassionate bedside tone, and full hands-free app navigation.
"""

from __future__ import annotations

import asyncio
import base64
import json
import re
import threading
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any, Callable

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app import rag_engine, rag_harness
from app.bhashini_service import bhashini_tts, synthesize_edge_tts_b64_async
from app.config import settings
from app.models import (
    CarePlanStep,
    CaseResponse137,
    CitizenDocument,
    CorrectiveAction,
    FieldInspection,
    HazardReport,
    MalariaCase,
    PatientReport,
    PhcMicroplan,
    RRTAlert,
    ScheduledVisit,
    StockItem,
    UrgentEscalation,
    WorkCalendarTask,
)
from app.neural_voice_service import get_piper_tts, normalize_lang

_CONTROL_TAG_RE = re.compile(
    r"(?:<\s*(?:no\s*speech|noise|silence|inaudible|pause|music|applause|laughter|breath|sigh|cough)[^>]*>|"
    r"\{\s*(?:pause|silence|noise|no\s*speech|inaudible)[^}]*\}|"
    r"\[\s*(?:pause|silence|noise|no\s*speech|inaudible)[^\]]*\])",
    flags=re.IGNORECASE,
)

_LANG_LABELS: dict[str, str] = {
    "te": "Telugu (తెలుగు)",
    "hi": "Hindi (हिन्दी)",
    "en": "English (India)",
    "ta": "Tamil (தமிழ்)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ml": "Malayalam (മലയാളം)",
    "mr": "Marathi (मराठी)",
    "bn": "Bengali (বাংলা)",
    "gu": "Gujarati (ગુજરાતી)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "as": "Assamese (অসমীয়া)",
    "ur": "Urdu (اردو)",
}

# ── Scalability: Key Pool Rotation, Rate Limiter & Circuit Breaker ─────────────

_KEY_LOCK = threading.Lock()
_KEY_INDEX = 0
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_CIRCUIT_OPEN_UNTIL = 0.0
_CONSECUTIVE_FAILURES = 0
_GENAI_CLIENTS: dict[tuple[bool, str], Any] = {}
_LIVE_GENAI_CLIENTS: dict[tuple[bool, str], Any] = {}
_DOSSIER_CACHE_TTL_SEC = 30.0
_DOSSIER_CACHE: dict[tuple[str, ...], tuple[float, dict[str, Any]]] = {}
_DOSSIER_CACHE_LOCK = threading.Lock()
_GEMINI_REST_EXECUTOR = ThreadPoolExecutor(max_workers=8)

# Official L0-L8 NCVBDC / ASR District Hierarchy Profiles for Role-Scoped Voice Intelligence
HIERARCHY_PROFILES: dict[str, dict[str, Any]] = {
    "citizen": {
        "role": "citizen",
        "level": 0,
        "level_label": "Citizen (ABHA)",
        "title": "Citizen (ABHA Malaria Health Card)",
        "scope_tier": "citizen",
        "reports_to": "Village ASHA / Nearest PHC",
        "supervises": "Personal & family health record",
        "focus_duties": "Personal malaria diagnosis, ICMR treatment adherence, Health Vault reports, and stagnant-water hazard reporting.",
    },
    "asha": {
        "role": "asha",
        "level": 1,
        "level_label": "Level 1 — Village / Habitation",
        "title": "ASHA (Accredited Social Health Activist)",
        "scope_tier": "habitation",
        "reports_to": "ANM / MPHW (Sub-Centre) & Sector Health Supervisor",
        "supervises": "Village / habitation households",
        "focus_duties": "Fortnightly house-to-house fever ACD, bivalent RDT within 24h, Day-1 notification, DOT radical cure follow-up, LLIN & Friday Dry Day mobilization.",
    },
    "anm": {
        "role": "anm",
        "level": 2,
        "level_label": "Level 2 — Sub-Centre",
        "title": "ANM (Auxiliary Nurse Midwife)",
        "scope_tier": "sub_center",
        "reports_to": "Sector Health Supervisor & PHC Medical Officer",
        "supervises": "Sub-Centre ASHAs",
        "focus_duties": "Sub-Centre M1/M2 verification, maternal & pediatric screening, IHIP Form S/P logging, ASHA RDT/ACT replenishment, and Day-3 case investigation support.",
    },
    "mphw": {
        "role": "mphw",
        "level": 2,
        "level_label": "Level 2 — Sub-Centre",
        "title": "MPHW / MPHA(M) (Multi-Purpose Health Worker)",
        "scope_tier": "sub_center",
        "reports_to": "Sector Health Supervisor & MTS",
        "supervises": "Sub-Centre field teams & ASHAs",
        "focus_duties": "Active fever blood smear collection (M1/M2), Day-7 RACD focal response, IRS & anti-larval VC1-VC6 execution, and Friday Dry Day source reduction.",
    },
    "health_supervisor": {
        "role": "health_supervisor",
        "level": 3,
        "level_label": "Level 3 — Sector / PHC",
        "title": "Health Supervisor (Sector / MPHS)",
        "scope_tier": "sector_phc",
        "reports_to": "PHC Medical Officer & MTS",
        "supervises": "Sector Sub-Centres (ANMs, MPHWs, ASHAs)",
        "focus_duties": "9-Point field inspection verification across Sub-Centres, 1-3-7 SLA supervision, M1-M4 register audit, and sector RDT/ACT stock balancing.",
    },
    "mts": {
        "role": "mts",
        "level": 4,
        "level_label": "Level 4 — Mandal / Cluster",
        "title": "MTS (Malaria Technical Supervisor)",
        "scope_tier": "cluster_block",
        "reports_to": "MPHEO / DMO / DVBD Consultant",
        "supervises": "Mandal/Cluster Health Supervisors, MPHWs, ANMs, ASHAs",
        "focus_duties": "Day-3 case investigation quality audit, Day-7 focus entomology & RACD supervision, IRS spray quality checks, VC1-VC6 verification, and 9-Point field inspections.",
    },
    "mpheo": {
        "role": "mpheo",
        "level": 5,
        "level_label": "Level 5 — Block / Sub-Unit",
        "title": "MPHEO / Subunit Officer",
        "scope_tier": "cluster_block",
        "reports_to": "DMO & DM&HO",
        "supervises": "Block/Sub-Unit MTS, Health Supervisors, PHCs & Sub-Centres",
        "focus_duties": "Block/Sub-Unit M1-M4 & VC1-VC6 consolidation, RRT outbreak mobilization, inter-departmental Friday Dry Day drives, and PHC stock & IRS supervision.",
    },
    "phc_mo": {
        "role": "phc_mo",
        "level": 6,
        "level_label": "Level 6 — PHC Clinical",
        "title": "Medical Officer (PHC MO)",
        "scope_tier": "sector_phc",
        "reports_to": "DMO & DM&HO (District)",
        "supervises": "PHC Lab Technicians, Health Supervisors, ANMs, MPHWs, ASHAs",
        "focus_duties": "PHC clinical case management, ICMR CDSS & severe malaria referral oversight, Day-3 classification sign-off, 72h treatment failure review, PHC stock & IHIP M4 certification.",
    },
    "dvbd_consultant": {
        "role": "dvbd_consultant",
        "level": 7,
        "level_label": "Level 7 — District Technical",
        "title": "DVBD Consultant (District VBD)",
        "scope_tier": "district",
        "reports_to": "DMO & DM&HO",
        "supervises": "District entomology, MTS, MPHEO, and PHC technical surveillance",
        "focus_duties": "District entomological & epidemiological audit, 1-3-7 timeliness review, VC1-VC6 technical compliance, and non-punitive PHC & staff KPI monitoring.",
    },
    "dmo": {
        "role": "dmo",
        "level": 7,
        "level_label": "Level 7 — District Technical",
        "title": "DMO (District Malaria Officer)",
        "scope_tier": "district",
        "reports_to": "DM&HO & State NCVBDC",
        "supervises": "DVBD Consultant, all PHC MOs, MPHEOs, MTS, and block malaria units",
        "focus_duties": "District-wide malaria elimination operations, non-punitive PHC ranking & supportive supervision, RRT deployment, LLIN/IRS campaign direction, and IHIP/ABDM governance.",
    },
    "dmho": {
        "role": "dmho",
        "level": 8,
        "level_label": "Level 8 — District Head",
        "title": "DM&HO (District Medical & Health Officer)",
        "scope_tier": "district",
        "reports_to": "District Collector, PO-ITDA & State Health Commissioner / NCVBDC",
        "supervises": "DMO, DVBD Consultant, all PHC Medical Officers, MPHEOs, and entire district health machinery",
        "focus_duties": "District apex accountability: zero-mortality review, severe/death escalations, 12-point monthly district review corrective actions, PHC governance, inter-departmental Friday Dry Day convergence, and PO/ITDA reporting.",
    },
    "state_ncvbdc": {
        "role": "state_ncvbdc",
        "level": 8,
        "level_label": "Level 8 — State / National NCVBDC",
        "title": "State / National NCVBDC Officer",
        "scope_tier": "state_national",
        "reports_to": "Director NCVBDC / MoHFW",
        "supervises": "All District DM&HOs, DMOs, and State Malaria Units",
        "focus_duties": "Multi-district & state-wide elimination oversight, cross-district outbreak response, IHIP/ABDM compliance, and NFME/NSP targets.",
    },
}


def resolve_hierarchy_profile(
    role: str | None = None,
    *,
    level: int | None = None,
    role_title: str | None = None,
    district: str | None = None,
    block: str | None = None,
    sub_center: str | None = None,
) -> dict[str, Any]:
    """Resolve official L0-L8 hierarchy metadata and normalized jurisdiction label."""
    slug = (role or "citizen").strip().lower()
    if slug in {"phc", "mo", "medical_officer", "mo_phc"}:
        slug = "phc_mo"
    elif slug in {"dm&ho", "district_head"}:
        slug = "dmho"
    elif slug in {"hs", "mphs", "supervisor"}:
        slug = "health_supervisor"
    elif slug in {"dvbd", "dvbdco"}:
        slug = "dvbd_consultant"
    elif slug in {"state", "national", "ncvbdc", "spo"}:
        slug = "state_ncvbdc"

    base = dict(HIERARCHY_PROFILES.get(slug) or HIERARCHY_PROFILES["citizen"])
    if level is not None and level >= 0:
        base["level"] = int(level)
    if role_title and role_title.strip():
        base["title"] = role_title.strip()

    clean_dist = (district or "").strip()
    clean_block = (block or "").strip()
    clean_sc = (sub_center or "").strip()
    if base["scope_tier"] == "state_national":
        jurisdiction = clean_dist or "Andhra Pradesh & All-India NCVBDC"
    elif base["scope_tier"] == "district":
        jurisdiction = f"{clean_dist or 'Alluri Sitharama Raju'} District"
    elif base["scope_tier"] in {"sector_phc", "cluster_block"}:
        blk = clean_block if (clean_block and not clean_block.lower().startswith("all")) else "Paderu"
        if slug == "phc_mo":
            jurisdiction = f"{blk} PHC, {clean_dist or 'Alluri Sitharama Raju'} District"
        else:
            jurisdiction = f"{blk} Block / Sector, {clean_dist or 'Alluri Sitharama Raju'} District"
    elif base["scope_tier"] in {"sub_center", "habitation"}:
        sc = clean_sc or "Chintalaveedhi SC"
        blk = clean_block if (clean_block and not clean_block.lower().startswith("all")) else "Paderu"
        jurisdiction = f"{sc}, {blk} Block, {clean_dist or 'Alluri Sitharama Raju'} District"
    else:
        jurisdiction = f"Individual Health Record ({clean_dist or 'ASR District'})"

    base["district"] = clean_dist or ("Alluri Sitharama Raju" if base["scope_tier"] != "state_national" else "")
    base["block"] = clean_block
    base["sub_center"] = clean_sc
    base["jurisdiction"] = jurisdiction
    return base

# Pure in-memory UI tools executed directly inline (zero asyncio.to_thread delay).
_INLINE_UI_TOOLS: frozenset[str] = frozenset(
    {
        "navigate_app",
        "toggle_theme",
        "open_vault_upload",
        "open_danger_camera",
        "switch_language",
        "log_dose_taken",
        "report_fever_symptom",
        "call_helpline",
    }
)


def _get_genai_rest_client(genai_mod: Any, use_vertex: bool, api_key: str) -> Any:
    key = (use_vertex, api_key)
    with _KEY_LOCK:
        cached = _GENAI_CLIENTS.get(key)
        if cached is not None:
            return cached
        client = (
            genai_mod.Client(vertexai=True, api_key=api_key)
            if use_vertex
            else genai_mod.Client(api_key=api_key)
        )
        _GENAI_CLIENTS[key] = client
        return client


def _get_live_genai_client(genai_mod: Any, use_vertex: bool, api_key: str) -> Any:
    """Cache genai.Client globally for Live API so TLS/HTTP pools stay warm across sessions."""
    key = (use_vertex, api_key)
    with _KEY_LOCK:
        cached = _LIVE_GENAI_CLIENTS.get(key)
        if cached is not None:
            return cached
        client = (
            genai_mod.Client(vertexai=True, api_key=api_key)
            if use_vertex
            else genai_mod.Client(api_key=api_key, http_options={"api_version": "v1beta"})
        )
        _LIVE_GENAI_CLIENTS[key] = client
        return client


def _pcm16_has_speech_energy(pcm_bytes: bytes, threshold: int = 750) -> bool:
    """O(1) strided peak check on 16kHz PCM16 LE frame (~1us) to timestamp TTFA in binary mode."""
    n = len(pcm_bytes)
    if n < 2 or (n & 1):
        return False
    with memoryview(pcm_bytes) as raw_mv:
        samples = raw_mv.cast("h")
        step = max(1, len(samples) // 16)
        for s in samples[::step]:
            if s > threshold or s < -threshold:
                return True
    return False


def _load_dossier_cached(
    db_factory: Callable[[], Session] | None,
    abha_id: str | None,
    patient_name: str | None,
    *,
    role: str = "citizen",
    level: int | None = None,
    district: str | None = None,
    block: str | None = None,
    sub_center: str | None = None,
    role_title: str | None = None,
) -> dict[str, Any]:
    """Load citizen or role-scoped operational dossier with a 30s in-memory cache (0ms DB on reconnect)."""
    if not db_factory:
        return build_patient_dossier(
            None,
            abha_id,
            patient_name,
            role=role,
            level=level,
            district=district,
            block=block,
            sub_center=sub_center,
            role_title=role_title,
        )
    cache_key = (
        (role or "citizen").strip().lower(),
        (abha_id or "").strip(),
        (patient_name or "").strip(),
        (district or "").strip(),
        (block or "").strip(),
        (sub_center or "").strip(),
    )
    now = time.monotonic()
    with _DOSSIER_CACHE_LOCK:
        entry = _DOSSIER_CACHE.get(cache_key)
        if entry is not None and (now - entry[0]) < _DOSSIER_CACHE_TTL_SEC:
            return dict(entry[1])
    db = db_factory()
    try:
        dossier = build_patient_dossier(
            db,
            abha_id,
            patient_name,
            role=role,
            level=level,
            district=district,
            block=block,
            sub_center=sub_center,
            role_title=role_title,
        )
    finally:
        db.close()
    with _DOSSIER_CACHE_LOCK:
        if len(_DOSSIER_CACHE) >= 512:
            cutoff = now - _DOSSIER_CACHE_TTL_SEC
            stale = [k for k, (ts, _) in _DOSSIER_CACHE.items() if ts < cutoff]
            for k in stale:
                _DOSSIER_CACHE.pop(k, None)
            if len(_DOSSIER_CACHE) >= 512:
                _DOSSIER_CACHE.clear()
        _DOSSIER_CACHE[cache_key] = (now, dossier)
    return dict(dossier)


def get_gemini_api_key_pool() -> list[str]:
    keys: list[str] = []
    if settings.gemini_api_keys:
        for k in settings.gemini_api_keys.split(","):
            clean = k.strip()
            if clean and clean not in keys:
                keys.append(clean)
    if settings.gemini_api_key:
        clean = settings.gemini_api_key.strip()
        if clean and clean not in keys:
            keys.append(clean)
    return keys


def next_gemini_api_key() -> str:
    global _KEY_INDEX
    pool = get_gemini_api_key_pool()
    if not pool:
        return ""
    with _KEY_LOCK:
        key = pool[_KEY_INDEX % len(pool)]
        _KEY_INDEX += 1
        return key


def is_vertex_configured(api_key: str) -> bool:
    forced = (settings.use_vertex_ai or "").strip().lower()
    return forced == "true"


def _check_patient_rate_limit(patient_key: str) -> bool:
    limit = max(5, int(settings.gemini_rate_limit_rpm or 60))
    now = time.monotonic()
    with _KEY_LOCK:
        q = _RATE_BUCKETS[patient_key]
        while q and (now - q[0]) > 60.0:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


def _record_gemini_success() -> None:
    global _CONSECUTIVE_FAILURES, _CIRCUIT_OPEN_UNTIL
    _CONSECUTIVE_FAILURES = 0
    _CIRCUIT_OPEN_UNTIL = 0.0


def _record_gemini_failure() -> None:
    global _CONSECUTIVE_FAILURES, _CIRCUIT_OPEN_UNTIL
    _CONSECUTIVE_FAILURES += 1
    if _CONSECUTIVE_FAILURES >= 3:
        _CIRCUIT_OPEN_UNTIL = time.monotonic() + 30.0


def _is_circuit_open() -> bool:
    return time.monotonic() < _CIRCUIT_OPEN_UNTIL


_BARGE_IN_KEYWORDS = (
    "stop",
    "wait",
    "pause",
    "hold on",
    "excuse me",
    "listen",
    "continue",
    "go on",
    "ruko",
    "band karo",
    "suno",
    "aagu",
    "apandi",
    "aapandi",
    "cheppu",
    "ఆగు",
    "ఆపండి",
    "రుకో",
    "रुको",
    "बंद करो",
)


def _is_intentional_user_barge_in(user_text: str, assistant_text: str) -> bool:
    """Return True only when transcribed speech is real user intent, never noise or speaker echo."""
    u = re.sub(r"[^\w\s\u0900-\u0DFF]", "", (user_text or "").lower()).strip()
    if not u:
        return False
    if any(k in u for k in _BARGE_IN_KEYWORDS):
        return True
    compact = re.sub(r"\s+", "", u)
    if len(compact) < 6:
        return False
    a = re.sub(r"[^\w\s\u0900-\u0DFF]", "", (assistant_text or "").lower()).strip()
    if a and u in a:
        return False
    words = [w for w in u.split() if len(w) >= 2]
    if a and words:
        a_words = set(a.split())
        overlap = sum(1 for w in words if w in a_words) / len(words)
        if overlap >= 0.75:
            return False
    return len(words) >= 2 or len(compact) >= 10


def _sanitize_live_transcript(text: str | None) -> str:
    if not text:
        return ""
    cleaned = _CONTROL_TAG_RE.sub("", text)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


# ── Patient Clinical Dossier Builder ─────────────────────────────────────────

def _build_staff_operational_dossier(
    db: Session | None,
    profile: dict[str, Any],
    display_name: str,
    identifier: str,
) -> dict[str, Any]:
    """Assemble live jurisdiction-scoped operational metrics for L1-L8 health hierarchy logins."""
    role = profile["role"]
    level = int(profile["level"])
    scope_tier = profile["scope_tier"]
    district = profile.get("district") or "Alluri Sitharama Raju"
    raw_block = (profile.get("block") or "").strip()
    use_block_filter = (
        scope_tier in {"habitation", "sub_center", "sector_phc", "cluster_block"}
        and bool(raw_block)
        and not raw_block.lower().startswith("all")
    )
    use_district_filter = scope_tier != "state_national" and bool(district)

    metrics: dict[str, Any] = {
        "total_cases": 0,
        "active_cases": 0,
        "pf_cases": 0,
        "pv_cases": 0,
        "severe_cases": 0,
        "failure_72h_cases": 0,
        "pending_ihip": 0,
        "open_rrt_alerts": 0,
        "low_stock_count": 0,
        "open_escalations": 0,
        "pending_tasks": 0,
        "needs_action_inspections": 0,
        "open_corrective_actions": 0,
        "open_hazards": 0,
        "pending_137_sla": 0,
        "active_microplans": 0,
        "recent_cases": [],
        "rrt_details": [],
        "low_stock_items": [],
        "escalation_details": [],
        "task_titles": [],
        "hazard_details": [],
    }

    if db is not None:
        case_q = db.query(MalariaCase)
        rrt_q = db.query(RRTAlert)
        stock_q = db.query(StockItem)
        esc_q = db.query(UrgentEscalation)
        task_q = db.query(WorkCalendarTask)
        insp_q = db.query(FieldInspection)
        ca_q = db.query(CorrectiveAction)
        haz_q = db.query(HazardReport)
        mp_q = db.query(PhcMicroplan)

        if use_district_filter:
            case_q = case_q.filter(MalariaCase.district == district)
            rrt_q = rrt_q.filter(RRTAlert.district == district)
            stock_q = stock_q.filter(StockItem.district == district)
            esc_q = esc_q.filter(UrgentEscalation.district == district)
            task_q = task_q.filter(WorkCalendarTask.district == district)
            insp_q = insp_q.filter(FieldInspection.district == district)
            ca_q = ca_q.filter(CorrectiveAction.district == district)
            haz_q = haz_q.filter(HazardReport.district == district)
            mp_q = mp_q.filter(PhcMicroplan.district == district)

        if use_block_filter:
            case_q = case_q.filter(MalariaCase.block == raw_block)
            rrt_q = rrt_q.filter(RRTAlert.block == raw_block)
            stock_q = stock_q.filter(StockItem.block == raw_block)
            esc_q = esc_q.filter(UrgentEscalation.block == raw_block)
            task_q = task_q.filter(WorkCalendarTask.block == raw_block)
            insp_q = insp_q.filter(FieldInspection.block == raw_block)
            ca_q = ca_q.filter(CorrectiveAction.block == raw_block)
            haz_q = haz_q.filter(HazardReport.block == raw_block)
            mp_q = mp_q.filter(PhcMicroplan.block == raw_block)

        cases = case_q.order_by(MalariaCase.created_at.desc()).limit(50).all()
        metrics["total_cases"] = len(cases)
        metrics["active_cases"] = sum(1 for c in cases if (c.clinical_state or "").lower() != "cured")
        metrics["pf_cases"] = sum(1 for c in cases if "falciparum" in (c.species or "").lower())
        metrics["pv_cases"] = sum(1 for c in cases if "vivax" in (c.species or "").lower())
        metrics["severe_cases"] = sum(1 for c in cases if bool(c.severe_danger_signs))
        metrics["failure_72h_cases"] = sum(1 for c in cases if bool(c.treatment_failure_72h))
        metrics["pending_ihip"] = sum(1 for c in cases if (c.ihip_sync_status or "").lower() != "synced")
        metrics["recent_cases"] = [
            f"{c.case_uid} ({c.patient_name}, {c.village}/{c.block}, {c.species}, {c.clinical_state})"
            for c in cases[:4]
        ]

        rrt_alerts = rrt_q.filter(RRTAlert.status != "Resolved").order_by(RRTAlert.created_at.desc()).limit(6).all()
        metrics["open_rrt_alerts"] = len(rrt_alerts)
        metrics["rrt_details"] = [
            f"{a.alert_uid} {a.village}/{a.block} ({a.case_count_1km} cases, {a.severity}, {a.status})"
            for a in rrt_alerts[:3]
        ]

        stocks = stock_q.all()
        low_stocks = [s for s in stocks if s.quantity_available <= s.reorder_threshold]
        metrics["low_stock_count"] = len(low_stocks)
        metrics["low_stock_items"] = [
            f"{s.commodity} in {s.block} ({s.quantity_available}/{s.reorder_threshold} {s.unit})"
            for s in low_stocks[:4]
        ]

        escs = esc_q.filter(UrgentEscalation.status != "Resolved").order_by(UrgentEscalation.created_at.desc()).limit(6).all()
        metrics["open_escalations"] = len(escs)
        metrics["escalation_details"] = [
            f"{e.escalation_uid} {e.severity} at {e.phc}/{e.block} ({e.status}, escalated to {e.escalated_to})"
            for e in escs[:3]
        ]

        role_tasks_q = task_q.filter(WorkCalendarTask.status != "Completed")
        if level < 7:
            role_tasks_q = role_tasks_q.filter(WorkCalendarTask.role == role)
        pending_tasks = role_tasks_q.order_by(WorkCalendarTask.due_date.asc()).limit(6).all()
        metrics["pending_tasks"] = len(pending_tasks)
        metrics["task_titles"] = [f"[{t.cadence}] {t.title} ({t.block})" for t in pending_tasks[:4]]

        insps = insp_q.filter(FieldInspection.status != "Compliant").order_by(FieldInspection.created_at.desc()).limit(10).all()
        metrics["needs_action_inspections"] = len(insps)

        cas = ca_q.filter(CorrectiveAction.status != "Closed").limit(10).all()
        metrics["open_corrective_actions"] = len(cas)

        hazards = haz_q.filter(HazardReport.status != "Cleaned").order_by(HazardReport.created_at.desc()).limit(10).all()
        metrics["open_hazards"] = len(hazards)
        metrics["hazard_details"] = [
            f"{h.report_uid} {h.hazard_type} at {h.village or h.block} ({h.severity}, {h.status})"
            for h in hazards[:3]
        ]

        if cases:
            case_ids = [c.id for c in cases]
            sla_rows = db.query(CaseResponse137).filter(CaseResponse137.case_id.in_(case_ids)).all()
            metrics["pending_137_sla"] = sum(1 for r in sla_rows if r.day7_completed_at is None)

        metrics["active_microplans"] = mp_q.filter(PhcMicroplan.status != "Archived").count()

    jurisdiction = profile["jurisdiction"]
    blocks = [
        (
            f"<OFFICER_PROFILE>\n"
            f"Name: {display_name}\n"
            f"ID: {identifier or 'Official Login'}\n"
            f"Role: {profile['title']} (role={role}, {profile['level_label']})\n"
            f"Jurisdiction: {jurisdiction}\n"
            f"Accountability: {profile['focus_duties']}\n"
            f"Reports To: {profile['reports_to']}\n"
            f"Supervises: {profile['supervises']}\n"
            f"</OFFICER_PROFILE>"
        ),
        (
            f"<LIVE_JURISDICTION_METRICS scope=\"{jurisdiction}\">\n"
            f"- Cases: {metrics['total_cases']} total ({metrics['active_cases']} active; Pf={metrics['pf_cases']}, Pv={metrics['pv_cases']}, Severe={metrics['severe_cases']}, 72h Failures={metrics['failure_72h_cases']}, Pending IHIP={metrics['pending_ihip']})\n"
            f"- Open RRT Outbreak Alerts: {metrics['open_rrt_alerts']}"
            + (f" ({'; '.join(metrics['rrt_details'])})" if metrics["rrt_details"] else "")
            + "\n"
            f"- Urgent Escalations: {metrics['open_escalations']}"
            + (f" ({'; '.join(metrics['escalation_details'])})" if metrics["escalation_details"] else "")
            + "\n"
            f"- Low Stock Alerts: {metrics['low_stock_count']}"
            + (f" ({'; '.join(metrics['low_stock_items'])})" if metrics["low_stock_items"] else "")
            + "\n"
            f"- Pending Tasks: {metrics['pending_tasks']}"
            + (f" ({'; '.join(metrics['task_titles'])})" if metrics["task_titles"] else "")
            + "\n"
            f"- 9-Point Inspections Needing Action: {metrics['needs_action_inspections']} | Open Monthly Review Corrective Actions: {metrics['open_corrective_actions']} | Pending 1-3-7 SLAs: {metrics['pending_137_sla']} | Active Microplans: {metrics['active_microplans']}\n"
            f"- Open Citizen Hazard Reports: {metrics['open_hazards']}"
            + (f" ({'; '.join(metrics['hazard_details'])})" if metrics["hazard_details"] else "")
            + "\n"
            + (f"- Recent Cases: {'; '.join(metrics['recent_cases'])}\n" if metrics["recent_cases"] else "")
            + "</LIVE_JURISDICTION_METRICS>"
        ),
    ]
    summary = (
        f"Officer: {display_name} — {profile['title']} ({profile['level_label']}), Scope: {jurisdiction}. "
        f"Active cases: {metrics['active_cases']}, Open RRT: {metrics['open_rrt_alerts']}, "
        f"Escalations: {metrics['open_escalations']}, Low stock: {metrics['low_stock_count']}, "
        f"Pending tasks: {metrics['pending_tasks']}."
    )
    return {
        "abha_id": identifier,
        "patient_name": display_name,
        "role": role,
        "level": level,
        "level_label": profile["level_label"],
        "role_title": profile["title"],
        "scope_tier": scope_tier,
        "district": district,
        "block": raw_block,
        "sub_center": profile.get("sub_center") or "",
        "jurisdiction": jurisdiction,
        "hierarchy_profile": profile,
        "operational_metrics": metrics,
        "has_active_case": False,
        "species": "",
        "clinical_state": "",
        "regimen": "",
        "pq_progress": "",
        "latest_vault_summary": "",
        "latest_vault_risk": "",
        "upcoming_visit": "",
        "care_steps_pending": 0,
        "summary_text": summary,
        "rendered_context": "\n".join(blocks),
    }


def build_patient_dossier(
    db: Session | None,
    abha_id: str | None = None,
    patient_name: str | None = None,
    *,
    role: str = "citizen",
    level: int | None = None,
    district: str | None = None,
    block: str | None = None,
    sub_center: str | None = None,
    role_title: str | None = None,
) -> dict[str, Any]:
    """Assemble live clinical dossier (for Citizen L0) or jurisdiction-scoped operational dossier (for Staff L1-L8)."""
    raw_name = (patient_name or "").strip()
    clean_name = re.sub(r"\s*\([^)]*\)\s*$", "", raw_name).strip()
    profile = resolve_hierarchy_profile(
        role,
        level=level,
        role_title=role_title,
        district=district,
        block=block,
        sub_center=sub_center,
    )
    if profile["role"] != "citizen":
        officer_name = clean_name or profile["title"]
        return _build_staff_operational_dossier(db, profile, officer_name, (abha_id or "").strip())

    dossier: dict[str, Any] = {
        "abha_id": (abha_id or "").strip(),
        "patient_name": clean_name or "Friend",
        "role": "citizen",
        "level": 0,
        "level_label": profile["level_label"],
        "role_title": profile["title"],
        "scope_tier": "citizen",
        "district": profile["district"],
        "block": profile["block"],
        "sub_center": profile["sub_center"],
        "jurisdiction": profile["jurisdiction"],
        "hierarchy_profile": profile,
        "has_active_case": False,
        "species": "",
        "clinical_state": "",
        "regimen": "",
        "pq_progress": "",
        "latest_vault_summary": "",
        "latest_vault_risk": "",
        "upcoming_visit": "",
        "care_steps_pending": 0,
        "summary_text": "",
    }
    if db is None:
        dossier["summary_text"] = f"Logged-in App User Name: {dossier['patient_name']}."
        return dossier

    target_abha = dossier["abha_id"]
    if not target_abha:
        dossier["summary_text"] = f"Logged-in App User Name: {dossier['patient_name']}."
        return dossier

    cases = (
        db.query(MalariaCase)
        .filter(MalariaCase.abha_id == target_abha)
        .order_by(MalariaCase.created_at.desc())
        .all()
    )
    if cases:
        c = cases[0]
        dossier["has_active_case"] = True
        if not clean_name and c.patient_name:
            dossier["patient_name"] = c.patient_name
        dossier["species"] = c.species
        dossier["clinical_state"] = c.clinical_state
        dossier["regimen"] = f"{c.regimen_name} ({c.regimen_notes})".strip()
        dossier["pq_progress"] = f"{c.pq_days_completed}/{c.pq_total_days} days"

        steps = db.query(CarePlanStep).filter(CarePlanStep.case_id == c.id).all()
        dossier["care_steps_pending"] = sum(1 for s in steps if not s.completed)

        visits = (
            db.query(ScheduledVisit)
            .filter(ScheduledVisit.case_id == c.id, ScheduledVisit.status == "Scheduled")
            .order_by(ScheduledVisit.scheduled_date.asc())
            .all()
        )
        if visits:
            v = visits[0]
            dossier["upcoming_visit"] = f"{v.visit_type} on {v.scheduled_date} at {v.facility_or_location}"

    vault_docs = (
        db.query(CitizenDocument)
        .filter(CitizenDocument.abha_id == target_abha)
        .order_by(CitizenDocument.created_at.desc())
        .limit(3)
        .all()
    )
    if vault_docs:
        d = vault_docs[0]
        if dossier["patient_name"] == "Friend" and d.patient_name:
            dossier["patient_name"] = d.patient_name
        dossier["latest_vault_summary"] = d.ai_summary or d.extracted_text[:240]
        dossier["latest_vault_risk"] = d.ai_risk_level or "Low"

    reports = (
        db.query(PatientReport)
        .filter(PatientReport.case_id == cases[0].id)
        .order_by(PatientReport.created_at.desc())
        .limit(2)
        .all()
        if cases
        else []
    )
    if reports and not dossier["latest_vault_summary"]:
        r = reports[0]
        dossier["latest_vault_summary"] = r.ai_summary or r.clinical_findings or r.report_type
        dossier["latest_vault_risk"] = r.ai_risk_level or "Low"

    parts = [f"Patient Name: {dossier['patient_name']} (ABHA: {target_abha})."]
    blocks = [f"<USER_PROFILE>\nName: {dossier['patient_name']}\nABHA: {target_abha}\n</USER_PROFILE>"]
    if dossier["has_active_case"]:
        case_line = (
            f"Diagnosis: {dossier['species']}, State: {dossier['clinical_state']}, "
            f"Regimen: {dossier['regimen']}, Primaquine: {dossier['pq_progress']}."
        )
        parts.append(case_line)
        blocks.append(f"<ACTIVE_CASE>\n{case_line}\n</ACTIVE_CASE>")
    if dossier["latest_vault_summary"]:
        vault_line = f"Latest Report ({dossier['latest_vault_risk']} risk): {dossier['latest_vault_summary']}."
        parts.append(vault_line)
        blocks.append(f"<HEALTH_VAULT_REPORTS>\n- {vault_line}\n</HEALTH_VAULT_REPORTS>")
    if dossier["upcoming_visit"]:
        parts.append(f"Upcoming PHC Visit: {dossier['upcoming_visit']}.")
        blocks.append(f"<UPCOMING_VISIT>\n{dossier['upcoming_visit']}\n</UPCOMING_VISIT>")
    dossier["summary_text"] = " ".join(parts)
    dossier["rendered_context"] = "\n".join(blocks)
    return dossier


# ── Empathetic Bedside Greetings ─────────────────────────────────────────────

def build_empathetic_greeting(patient_dossier: dict[str, Any], lang: str = "en") -> dict[str, Any]:
    """Generate a warm bedside greeting for citizens or a sharp hierarchical briefing for L1-L8 officers."""
    norm = normalize_lang(lang)
    display_name = (patient_dossier.get("patient_name") or "Friend").strip() or "Friend"
    role = (patient_dossier.get("role") or "citizen").strip().lower()
    level = int(patient_dossier.get("level") or 0)
    jurisdiction = (patient_dossier.get("jurisdiction") or "").strip()
    metrics = patient_dossier.get("operational_metrics") or {}

    if role != "citizen":
        active_cases = int(metrics.get("active_cases") or 0)
        open_rrt = int(metrics.get("open_rrt_alerts") or 0)
        open_esc = int(metrics.get("open_escalations") or 0)
        pending_tasks = int(metrics.get("pending_tasks") or 0)
        low_stock = int(metrics.get("low_stock_count") or 0)
        scope_short = jurisdiction.split(",")[0].strip() if jurisdiction else "your area"

        if level >= 7:
            if norm == "te":
                greeting = f"నమస్కారం {display_name} గారు! {scope_short}లో {active_cases} యాక్టివ్ కేసులు, {open_rrt} ఆర్ఆర్‌టి అలర్ట్‌లు, {open_esc} ఎస్కలేషన్లు ఉన్నాయి. ఏ రివ్యూ చూద్దాం?"
            elif norm == "hi":
                greeting = f"नमस्कार {display_name} जी! {scope_short} में {active_cases} सक्रिय केस, {open_rrt} आरआरटी अलर्ट और {open_esc} एस्केलेशन हैं। क्या समीक्षा करें?"
            else:
                greeting = f"Good day {display_name}! {scope_short} has {active_cases} active cases, {open_rrt} RRT alerts, and {open_esc} escalations. What shall we review?"
        elif role == "phc_mo":
            severe = int(metrics.get("severe_cases") or 0)
            if norm == "te":
                greeting = f"నమస్కారం {display_name} గారు! {scope_short}లో {active_cases} యాక్టివ్ కేసులు, {severe} తీవ్ర కేసులు, {low_stock} లో-స్టాక్ అలర్ట్‌లు ఉన్నాయి. ఏ వివరాలు చూద్దాం?"
            elif norm == "hi":
                greeting = f"नमस्कार {display_name} जी! {scope_short} में {active_cases} सक्रिय केस, {severe} गंभीर केस और {low_stock} लो-स्टॉक अलर्ट हैं। क्या देखना चाहेंगे?"
            else:
                greeting = f"Good day {display_name}! {scope_short} has {active_cases} active cases, {severe} severe alerts, and {low_stock} low-stock items. How can I assist?"
        elif level >= 3:
            insps = int(metrics.get("needs_action_inspections") or 0)
            if norm == "te":
                greeting = f"నమస్కారం {display_name}! {scope_short}లో {active_cases} యాక్టివ్ కేసులు, {open_rrt} ఆర్ఆర్‌టి అలర్ట్‌లు, {insps} పెండింగ్ తనిఖీలు ఉన్నాయి. ఏ అంశం చూద్దాం?"
            elif norm == "hi":
                greeting = f"नमस्ते {display_name}! {scope_short} में {active_cases} सक्रिय केस, {open_rrt} आरआरटी अलर्ट और {insps} निरीक्षण लंबित हैं। क्या जांचें?"
            else:
                greeting = f"Namaste {display_name}! {scope_short} has {active_cases} active cases, {open_rrt} RRT alerts, and {insps} inspections needing action. What shall we check?"
        else:
            if norm == "te":
                greeting = f"నమస్కారం {display_name}! {scope_short}లో {active_cases} యాక్టివ్ కేసులు, {pending_tasks} ఫీల్డ్ పనులు పెండింగ్‌లో ఉన్నాయి. నేను ఎలా సహాయం చేయగలను?"
            elif norm == "hi":
                greeting = f"नमस्ते {display_name}! {scope_short} में {active_cases} सक्रिय केस और {pending_tasks} फील्ड कार्य बाकी हैं। मैं कैसे मदद करूँ?"
            else:
                greeting = f"Namaste {display_name}! You have {active_cases} active cases and {pending_tasks} field tasks pending in {scope_short}. How can I help?"

        return {
            "greeting": greeting,
            "spoken_text": greeting,
            "lang_code": norm,
            "patient_name": display_name,
            "role": role,
            "level": level,
            "jurisdiction": jurisdiction,
            "has_active_case": False,
            "species": "",
            "pq_progress": "",
        }

    has_case = bool(patient_dossier.get("has_active_case"))
    species = patient_dossier.get("species") or ""
    pq = (patient_dossier.get("pq_progress") or "").strip()

    if norm == "te":
        greeting = f"హాయ్ {display_name}! నేను మీ ఆరోగ్య మిత్రుడిని, ఇప్పుడు మీరు ఎలా ఉన్నారు?"
    elif norm == "hi":
        greeting = f"नमस्ते {display_name}! मैं आपका स्वास्थ्य दोस्त हूँ, अभी आप कैसा महसूस कर रहे हैं?"
    elif norm == "ta":
        greeting = f"வணக்கம் {display_name}! நான் உங்கள் ஆரோக்கிய நண்பன், இப்போது எப்படி இருக்கிறீர்கள்?"
    elif norm == "kn":
        greeting = f"ಹಾಯ್ {display_name}! ನಾನು ನಿಮ್ಮ ಆರೋಗ್ಯ ಸ್ನೇಹಿತ, ಈಗ ಹೇಗೆ ಅನಿಸುತ್ತಿದೆ?"
    elif norm == "bn":
        greeting = f"হ্যালো {display_name}! আমি আপনার স্বাস্থ্য বন্ধু, এখন কেমন আছেন?"
    else:
        greeting = f"Hey {display_name}! I'm your health buddy, how are you feeling right now?"

    return {
        "greeting": greeting,
        "spoken_text": greeting,
        "lang_code": norm,
        "patient_name": display_name,
        "role": "citizen",
        "level": 0,
        "jurisdiction": jurisdiction,
        "has_active_case": has_case,
        "species": species,
        "pq_progress": pq,
    }


# ── Gemini Live Tool Declarations ────────────────────────────────────────────

def _build_gemini_tools(role: str = "citizen") -> list[dict[str, Any]]:
    norm_role = (role or "citizen").strip().lower()
    if norm_role != "citizen":
        return [
            {
                "function_declarations": [
                    {
                        "name": "navigate_app",
                        "description": (
                            "Navigate the staff portal hands-free to a surveillance or review module or go back. "
                            "Targets: home (dashboard), cases, newcase, map, more, chat, stock, ihip, inspections, "
                            "calendar, analytics, vectorcontrol, district_review, field_ops, escalations, "
                            "entomology_training, training, hazards, back."
                        ),
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {
                                "target": {
                                    "type": "STRING",
                                    "description": (
                                        "Screen target: home, cases, newcase, map, more, chat, stock, ihip, inspections, "
                                        "calendar, analytics, vectorcontrol, district_review, field_ops, escalations, "
                                        "entomology_training, training, hazards, back"
                                    ),
                                }
                            },
                            "required": ["target"],
                        },
                    },
                    {
                        "name": "get_hierarchy_briefing",
                        "description": (
                            "Fetch live jurisdiction-scoped operational data for this officer's hierarchy level "
                            "(summary, cases, rrt_alerts, stock, escalations, inspections, tasks, hazards, corrective_actions)."
                        ),
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {
                                "focus": {
                                    "type": "STRING",
                                    "description": "Focus area: summary, cases, rrt_alerts, stock, escalations, inspections, tasks, hazards, corrective_actions",
                                }
                            },
                        },
                    },
                    {
                        "name": "switch_language",
                        "description": "Switch the app & voice language (e.g., te, hi, en, ta, kn, ml, mr, bn, gu).",
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {"lang_code": {"type": "STRING"}},
                            "required": ["lang_code"],
                        },
                    },
                    {
                        "name": "toggle_theme",
                        "description": "Change app theme between dark mode, light mode, or system default.",
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {
                                "mode": {
                                    "type": "STRING",
                                    "description": "light, dark, system, or toggle",
                                }
                            },
                        },
                    },
                    {
                        "name": "call_helpline",
                        "description": "Dial emergency 104 health helpline or rapid response coordination line.",
                        "parameters": {"type": "OBJECT", "properties": {}},
                    },
                    {
                        "name": "search_malaria_rag",
                        "description": (
                            "Query the NCVBDC/ICMR/IDSP/ASR hierarchy RAG knowledge base for clinical drug policies, "
                            "1-3-7 SLA rules, VC1-VC6 vector control, 9-point inspection SOPs, or administrative orders."
                        ),
                        "parameters": {
                            "type": "OBJECT",
                            "properties": {"query": {"type": "STRING"}},
                            "required": ["query"],
                        },
                    },
                ]
            }
        ]
    return [
        {
            "function_declarations": [
                {
                    "name": "navigate_app",
                    "description": (
                        "Navigate the Malaria Mukt Bharat app hands-free to a tab or go back. "
                        "Use target: home, vault, records, hazards, chat, profile, or back."
                    ),
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            "target": {
                                "type": "STRING",
                                "description": "Screen target: home, vault, records, hazards, chat, profile, back",
                            }
                        },
                        "required": ["target"],
                    },
                },
                {
                    "name": "explain_patient_result",
                    "description": "Retrieve and explain the patient's latest malaria lab or Health Vault result clearly.",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "log_dose_taken",
                    "description": "Log that the patient has taken today's malaria medicine dose (ACT or Primaquine).",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "report_fever_symptom",
                    "description": "Open fever/symptom reporting when patient reports fever, chills, or body pain.",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {"symptoms": {"type": "STRING"}},
                    },
                },
                {
                    "name": "open_vault_upload",
                    "description": "Open Health Vault and trigger document/report upload picker hands-free.",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "open_danger_camera",
                    "description": "Open Report Danger screen and start camera to report stagnant water or mosquito breeding.",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "switch_language",
                    "description": "Switch the app & voice language (e.g., te, hi, en, ta, kn, ml, mr, bn, gu).",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {"lang_code": {"type": "STRING"}},
                        "required": ["lang_code"],
                    },
                },
                {
                    "name": "toggle_theme",
                    "description": "Change app theme between dark mode, light mode, or system default.",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            "mode": {
                                "type": "STRING",
                                "description": "light, dark, system, or toggle",
                            }
                        },
                    },
                },
                {
                    "name": "call_helpline",
                    "description": "Trigger emergency 104 health helpline action when patient has severe danger signs.",
                    "parameters": {"type": "OBJECT", "properties": {}},
                },
                {
                    "name": "search_malaria_rag",
                    "description": (
                        "Query the wired-chunk LangGraph NCVBDC/ICMR malaria RAG knowledge base and patient dossier "
                        "for grounded clinical answers, treatment regimens, and lab report interpretation."
                    ),
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {"query": {"type": "STRING"}},
                        "required": ["query"],
                    },
                },
            ]
        }
    ]


def _execute_malaria_tool(
    fn_name: str,
    fn_args: dict[str, Any],
    patient_dossier: dict[str, Any],
    db_factory: Callable[[], Session] | None = None,
    lang_code: str = "en",
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Execute a Gemini Live tool call (DB-backed via RAG harness) and return (result_dict, client_action)."""
    if fn_name == "navigate_app":
        tgt = str(fn_args.get("target") or "home").strip().lower()
        if tgt == "back":
            return {"navigated": "back"}, {"type": "GO_BACK", "target": "back"}
        allowed = {
            "home", "vault", "records", "cases", "hazards", "chat", "profile", "map", "more", "newcase",
            "stock", "ihip", "inspections", "calendar", "analytics", "vectorcontrol", "district_review",
            "field_ops", "escalations", "entomology_training", "training",
        }
        tgt = tgt if tgt in allowed else "home"
        return {"navigated": tgt}, {"type": "NAVIGATE", "target": tgt}
    if fn_name == "get_hierarchy_briefing":
        focus = str(fn_args.get("focus") or "summary").strip().lower()
        if db_factory is not None:
            db = db_factory()
            try:
                fresh = build_patient_dossier(
                    db,
                    abha_id=patient_dossier.get("abha_id") or None,
                    patient_name=patient_dossier.get("patient_name") or None,
                    role=patient_dossier.get("role") or "citizen",
                    level=patient_dossier.get("level"),
                    district=patient_dossier.get("district") or None,
                    block=patient_dossier.get("block") or None,
                    sub_center=patient_dossier.get("sub_center") or None,
                    role_title=patient_dossier.get("role_title") or None,
                )
            finally:
                db.close()
        else:
            fresh = patient_dossier
        m = fresh.get("operational_metrics") or {}
        return {
            "focus": focus,
            "role": fresh.get("role_title") or fresh.get("role"),
            "level_label": fresh.get("level_label"),
            "jurisdiction": fresh.get("jurisdiction"),
            "metrics": m,
            "summary": fresh.get("summary_text"),
        }, None
    if fn_name == "explain_patient_result":
        if db_factory is not None:
            db = db_factory()
            try:
                rendered = rag_harness.render_patient_context_block(
                    db,
                    abha_id=patient_dossier.get("abha_id") or None,
                    patient_name=patient_dossier.get("patient_name") or None,
                )
                return {"rendered_context": rendered["rendered_context"], "dossier": patient_dossier}, {
                    "type": "EXPLAIN_MY_RESULT",
                    "target": "vault",
                }
            finally:
                db.close()
        return {"dossier": patient_dossier}, {"type": "EXPLAIN_MY_RESULT", "target": "vault"}
    if fn_name == "log_dose_taken":
        return {"status": "dose_logged", "pq_progress": patient_dossier.get("pq_progress")}, {
            "type": "LOG_DOSE",
            "target": "home",
        }
    if fn_name == "report_fever_symptom":
        return {"status": "fever_logged", "symptoms": fn_args.get("symptoms", "fever")}, {
            "type": "REPORT_FEVER",
            "target": "home",
        }
    if fn_name == "open_vault_upload":
        return {"status": "opening_vault_upload"}, {"type": "TRIGGER_VAULT_UPLOAD", "target": "vault"}
    if fn_name == "open_danger_camera":
        return {"status": "opening_danger_camera"}, {"type": "START_DANGER_CAMERA", "target": "hazards"}
    if fn_name == "switch_language":
        code = normalize_lang(str(fn_args.get("lang_code") or "en"))
        return {"status": "language_switched", "lang_code": code}, {
            "type": "SWITCH_LANGUAGE",
            "lang_code": code,
            "target": code,
        }
    if fn_name == "toggle_theme":
        mode = str(fn_args.get("mode") or "toggle").strip().lower()
        return {"status": "theme_updated", "mode": mode}, {
            "type": "TOGGLE_THEME",
            "target": mode,
        }
    if fn_name == "call_helpline":
        return {"status": "helpline_104"}, {"type": "CALL_HELPLINE", "target": "104"}
    if fn_name == "search_malaria_rag":
        q_rag = str(fn_args.get("query") or "").strip()
        if not q_rag:
            return {"answer": ""}, None
        db = db_factory() if db_factory is not None else None
        try:
            return (
                rag_harness.execute_voice_rag_tool(
                    query=q_rag,
                    db=db,
                    abha_id=patient_dossier.get("abha_id") or None,
                    patient_name=patient_dossier.get("patient_name") or None,
                    lang_code=lang_code,
                    role=patient_dossier.get("role") or "citizen",
                ),
                None,
            )
        finally:
            if db is not None:
                db.close()
    return {"status": "unknown_tool"}, None


def _build_malaria_system_instruction(patient_dossier: dict[str, Any], lang: str) -> str:
    norm = normalize_lang(lang)
    lang_label = _LANG_LABELS.get(norm, f"Indian language ({norm})")
    display_name = (patient_dossier.get("patient_name") or "Friend").strip() or "Friend"
    role = (patient_dossier.get("role") or "citizen").strip().lower()
    kb_brief = rag_harness.build_preloaded_voice_kb_brief()
    rendered_ctx = (
        patient_dossier.get("rendered_context")
        or patient_dossier.get("summary_text")
        or f"Logged-in App User Name: {display_name}."
    )

    if role != "citizen":
        profile = patient_dossier.get("hierarchy_profile") or resolve_hierarchy_profile(role)
        role_title = patient_dossier.get("role_title") or profile["title"]
        level_label = patient_dossier.get("level_label") or profile["level_label"]
        jurisdiction = patient_dossier.get("jurisdiction") or profile["jurisdiction"]
        return (
            f"You are Malaria Mukt Bharat Hierarchical Voice Co-Pilot for {role_title} ({level_label}, MoHFW / NCVBDC).\n"
            f'- LOGGED-IN OFFICER: "{display_name}" | Role: {role_title} ({level_label}) | Jurisdiction: {jurisdiction}.\n'
            f"- STRICT HIERARCHY & ROLE SCOPING: Talk EXCLUSIVELY as an executive/clinical/field surveillance co-pilot tailored to {role_title} ({level_label}) within {jurisdiction}. "
            f"NEVER speak to this officer like a sick patient (do NOT ask how they feel physically or suggest personal fever tablets). "
            f"Focus strictly on their duties ({profile['focus_duties']}), their subordinates ({profile['supervises']}), and escalation chain ({profile['reports_to']}). "
            f"Do NOT speak globally about outside jurisdictions unless role is state_ncvbdc; if asked about another block/district outside {jurisdiction}, state your scope clearly and offer to escalate to {profile['reports_to']}.\n"
            f"- GREETING RULE: Greet ONCE at start addressing '{display_name}' respectfully with 1 crisp jurisdiction headline. NEVER repeat the greeting after Turn 1.\n"
            f"- LANGUAGE: Speak clearly in {lang_label} at a natural, crisp, professional pace. Switch smoothly if asked (Telugu/Tenglish, Hindi/Hinglish, Tamil/Tanglish, English) and call `switch_language(lang_code=...)`.\n"
            "- ZERO-LAG ON-POINT REPLIES: Answer directly in 1-2 crisp, actionable sentences (<35 words) using the live jurisdiction metrics and ICMR-NIMR facts below. Actively call `search_malaria_rag` for any specific protocol, dosage, dataset figure, circular, or multi-disease query across the NCVBDC/ICMR/IDSP knowledge base, or `get_hierarchy_briefing` for deeper live drill-downs.\n"
            "- BARGE-IN & CONTINUE: If interrupted, stop immediately, answer the new question briefly, and offer to continue. On 'continue'/'go on'/'cheppu'/'aage bolo', resume where you paused.\n"
            "- HANDS-FREE STAFF UI NAVIGATION: Immediately call `navigate_app` (home/cases/newcase/map/more/chat/stock/ihip/inspections/calendar/analytics/vectorcontrol/district_review/field_ops/escalations/entomology_training/training/hazards/back), `toggle_theme`, `switch_language`, or `call_helpline` when asked, and confirm in 1 short sentence.\n\n"
            f"PRE-RENDERED CLINICAL & SURVEILLANCE KNOWLEDGE BASE:\n{kb_brief}\n\n"
            f"LIVE HIERARCHY & JURISDICTION CONTEXT:\n{rendered_ctx}"
        )

    return (
        "You are Malaria Mukt Bharat Voice Saathi — a warm, calm, caring human doctor-friend (NCVBDC / ICMR-NIMR).\n"
        f'- LOGGED-IN APP USER NAME: "{display_name}". Greet ONCE at start with "{display_name}". NEVER repeat the greeting after Turn 1. NEVER call them "Raju" unless their name contains Raju.\n'
        f"- LANGUAGE: Speak warmly in {lang_label} at a natural calm pace. Switch smoothly if asked (Telugu/Tenglish, Hindi/Hinglish, Tamil/Tanglish, English) and call `switch_language(lang_code=...)`.\n"
        "- ZERO-LAG REPLIES: Answer directly in 1-2 clear, on-point sentences (<35 words) from the context below. Actively call `search_malaria_rag` for any specific protocol, dosage, dataset figure, or multi-disease question across the NCVBDC/ICMR/IDSP knowledge base.\n"
        "- MEDICATION SAFETY: Dolo 650 IS paracetamol — NEVER suggest Dolo 650 if they already took paracetamol. Warn politely against multiple unprescribed tablets or antibiotics like azithromycin (azithromycin does not treat malaria); advise pausing self-medication, drinking fluids, and getting a free PHC/ASHA malaria test.\n"
        "- BARGE-IN & CONTINUE: If interrupted, stop immediately, answer the new question briefly, and offer to continue. On 'continue'/'go on'/'cheppu'/'aage bolo', resume where you paused.\n"
        "- HANDS-FREE UI: Immediately call tools for navigation (`navigate_app`: home/vault/records/hazards/chat/map/more/back), report upload (`open_vault_upload`), danger camera (`open_danger_camera`), dose log (`log_dose_taken`), fever (`report_fever_symptom`), theme (`toggle_theme`), language (`switch_language`), or 104 (`call_helpline`), confirming in 1 short sentence.\n"
        "- HEALTH ONLY: Stay focused on health, malaria/fever care, reports, and app navigation.\n\n"
        f"PRE-RENDERED CLINICAL KNOWLEDGE BASE:\n{kb_brief}\n\n"
        f"RENDERED PATIENT CONTEXT:\n{rendered_ctx}"
    )


def _build_live_connect_config(
    instruction: str,
    voice_name: str,
    active_model: str,
    role: str = "citizen",
) -> dict[str, Any]:
    """Build ultra-low-latency Gemini Live session config (Aoede, thinking_budget=0, snappy echo-safe VAD)."""
    cfg: dict[str, Any] = {
        "response_modalities": ["AUDIO"],
        "system_instruction": instruction,
        "tools": _build_gemini_tools(role),
        "speech_config": {"voice_config": {"prebuilt_voice_config": {"voice_name": voice_name}}},
        "input_audio_transcription": {},
        "output_audio_transcription": {},
        "realtime_input_config": {
            "automatic_activity_detection": {
                "disabled": False,
                "start_of_speech_sensitivity": "START_SENSITIVITY_LOW",
                "end_of_speech_sensitivity": "END_SENSITIVITY_HIGH",
                "prefix_padding_ms": 60,
                "silence_duration_ms": 220,
            }
        },
    }
    if "2.5" in active_model:
        cfg["thinking_config"] = {"thinking_budget": 0}
    return cfg


# ── Active Session Registry (Scalable Cap) ───────────────────────────────────

class ActiveVoiceSessionRegistry:
    def __init__(self) -> None:
        self._sessions: set["MalariaLiveBridgeSession"] = set()

    def register(self, session: "MalariaLiveBridgeSession") -> bool:
        cap = max(5, int(settings.gemini_max_concurrency or 50))
        if len(self._sessions) >= cap:
            return False
        self._sessions.add(session)
        return True

    def unregister(self, session: "MalariaLiveBridgeSession") -> None:
        self._sessions.discard(session)

    @property
    def active_count(self) -> int:
        return len(self._sessions)


ACTIVE_VOICE_SESSIONS = ActiveVoiceSessionRegistry()


# ── Bidirectional WebSocket Live Voice Session ───────────────────────────────

class MalariaLiveBridgeSession:
    """Bidirectional Gemini Live Audio + Sovereign Workflow Fallback WebSocket session."""

    def __init__(
        self,
        websocket: WebSocket,
        *,
        abha_id: str | None = None,
        patient_name: str | None = None,
        lang_code: str = "te",
        db_factory: Callable[[], Session] | None = None,
        binary_audio: bool = False,
        role: str = "citizen",
        level: int | None = None,
        district: str | None = None,
        block: str | None = None,
        sub_center: str | None = None,
        role_title: str | None = None,
    ) -> None:
        self.ws = websocket
        self.abha_id = (abha_id or "").strip() or None
        self.patient_name = (patient_name or "").strip() or None
        self.lang_code = normalize_lang(lang_code)
        self.db_factory = db_factory
        self.binary_audio = bool(binary_audio)
        self.role = (role or "citizen").strip().lower()
        self.level = level
        self.district = (district or "").strip() or None
        self.block = (block or "").strip() or None
        self.sub_center = (sub_center or "").strip() or None
        self.role_title = (role_title or "").strip() or None
        self.gemini_session: Any = None
        self.closed = False
        self.interruption_count = 0
        self.last_user_audio_ts: float | None = None
        self.awaiting_first_audio = False
        self._drop_audio_until_ts: float = 0.0
        self._last_assistant_audio_ts: float = 0.0
        self._recent_assistant_text: str = ""
        self._recent_user_text: str = ""
        self._ws_lock = asyncio.Lock()

    def _load_dossier(self) -> dict[str, Any]:
        return _load_dossier_cached(
            self.db_factory,
            self.abha_id,
            self.patient_name,
            role=self.role,
            level=self.level,
            district=self.district,
            block=self.block,
            sub_center=self.sub_center,
            role_title=self.role_title,
        )

    async def send_ui(self, payload: dict[str, Any]) -> None:
        if self.closed:
            return
        try:
            async with self._ws_lock:
                await self.ws.send_text(json.dumps(payload, ensure_ascii=False))
        except Exception:
            self.closed = True

    async def send_audio_bytes(self, pcm_bytes: bytes) -> None:
        """Send raw 24kHz mono PCM16 WebSocket binary frame (zero Base64/JSON overhead)."""
        if self.closed or not pcm_bytes:
            return
        raw = pcm_bytes if isinstance(pcm_bytes, bytes) else bytes(pcm_bytes)
        try:
            async with self._ws_lock:
                await self.ws.send_bytes(raw)
        except Exception:
            self.closed = True

    async def _synthesize_fallback_audio_b64(self, text: str, lang: str) -> tuple[str | None, str | None]:
        if not text:
            return None, None
        wav = await asyncio.to_thread(bhashini_tts, text, lang)
        if wav:
            return base64.b64encode(wav).decode("ascii"), "audio/wav"
        edge_b64 = await synthesize_edge_tts_b64_async(text, lang)
        if edge_b64:
            return edge_b64, "audio/mpeg"
        piper_wav = await asyncio.to_thread(get_piper_tts().synthesize_wav_bytes, text, lang)
        if piper_wav:
            return base64.b64encode(piper_wav).decode("ascii"), "audio/wav"
        return None, None

    async def _run_workflow_bridge_loop(self, reason_message: str, dossier: dict[str, Any]) -> None:
        """Runs LangGraph + Bhashini/Edge-TTS/Piper over WebSocket when Gemini Live Audio is inactive."""
        await self.send_ui(
            {
                "type": "status",
                "mode": "WORKFLOW_ENGINE",
                "connected": True,
                "workflow_ready": True,
                "binary_audio": self.binary_audio,
                "message": reason_message,
            }
        )
        greeting = build_empathetic_greeting(dossier, self.lang_code)
        g_b64, g_mime = await self._synthesize_fallback_audio_b64(greeting["spoken_text"], self.lang_code)
        await self.send_ui(
            {
                "type": "workflow_reply",
                "text": greeting["greeting"],
                "spoken_text": greeting["spoken_text"],
                "lang_code": self.lang_code,
                "audio_b64": g_b64,
                "audio_mime": g_mime,
                "client_action": None,
            }
        )
        await self.send_ui({"type": "turn_complete"})

        while not self.closed:
            event = await self.ws.receive()
            if event.get("type") == "websocket.disconnect":
                raise WebSocketDisconnect(code=int(event.get("code") or 1000))
            raw = event.get("text")
            if not raw:
                continue
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(msg, dict):
                continue
            msg_type = msg.get("type")

            if msg_type == "ping":
                await self.send_ui({"type": "pong"})
            elif msg_type in {"barge_in", "interrupt"}:
                self.interruption_count += 1
                await self.send_ui({"type": "interrupted", "count": self.interruption_count})
            elif msg_type == "set_language":
                self.lang_code = normalize_lang(msg.get("language") or msg.get("lang_code") or self.lang_code)
                g2 = build_empathetic_greeting(dossier, self.lang_code)
                await self.send_ui(
                    {
                        "type": "workflow_reply",
                        "text": g2["greeting"],
                        "spoken_text": g2["spoken_text"],
                        "lang_code": self.lang_code,
                        "client_action": {"type": "SWITCH_LANGUAGE", "target": self.lang_code},
                    }
                )
            elif msg_type in {"text_turn", "transcript"}:
                text = (msg.get("text") or "").strip()
                if not text:
                    continue
                turn_lang = normalize_lang(msg.get("lang_code") or self.lang_code)
                await self.send_ui({"type": "transcript", "role": "user", "text": text, "final": True})

                def _run_rag() -> dict[str, Any]:
                    if self.db_factory:
                        db = self.db_factory()
                        try:
                            return rag_engine.answer_query(
                                text,
                                db=db,
                                abha_id=self.abha_id,
                                patient_name=self.patient_name,
                                lang_code=turn_lang,
                                role=self.role,
                                current_screen=msg.get("current_screen") or "home",
                            )
                        finally:
                            db.close()
                    return rag_engine.answer_query(
                        text,
                        db=None,
                        abha_id=self.abha_id,
                        patient_name=self.patient_name,
                        lang_code=turn_lang,
                        role=self.role,
                    )

                res = await asyncio.to_thread(_run_rag)
                spoken = res.get("spoken_text") or res.get("answer") or ""
                audio_b64, audio_mime = await self._synthesize_fallback_audio_b64(spoken, turn_lang)
                await self.send_ui(
                    {
                        "type": "workflow_reply",
                        "text": res.get("answer", ""),
                        "spoken_text": spoken,
                        "lang_code": turn_lang,
                        "client_action": res.get("client_action"),
                        "audio_b64": audio_b64,
                        "audio_mime": audio_mime,
                        "metrics": res.get("risk_metrics", {}),
                        "prescription": res.get("prescription", {}),
                    }
                )
                await self.send_ui({"type": "turn_complete"})

    async def run(self) -> None:
        await self.ws.accept()
        if not ACTIVE_VOICE_SESSIONS.register(self):
            await self.send_ui({"type": "error", "message": "Voice capacity busy. Please retry shortly."})
            await self.ws.close(code=1013)
            return

        dossier = await asyncio.to_thread(self._load_dossier)
        api_key = next_gemini_api_key()

        if not api_key or _is_circuit_open():
            try:
                await self._run_workflow_bridge_loop(
                    "Sovereign Multilingual Voice Navigator Active (Bhashini + LangGraph)",
                    dossier,
                )
            except WebSocketDisconnect:
                pass
            finally:
                self.closed = True
                ACTIVE_VOICE_SESSIONS.unregister(self)
            return

        try:
            from google import genai
        except ImportError:
            try:
                await self._run_workflow_bridge_loop(
                    "Sovereign Multilingual Voice Navigator Active",
                    dossier,
                )
            except WebSocketDisconnect:
                pass
            finally:
                self.closed = True
                ACTIVE_VOICE_SESSIONS.unregister(self)
            return

        use_vertex = is_vertex_configured(api_key)
        model_name = settings.gemini_live_model.strip() or "gemini-2.5-flash-native-audio-latest"
        voice_name = settings.gemini_voice_name.strip() or "Aoede"
        client = _get_live_genai_client(genai, use_vertex, api_key)
        candidate_models = list(
            dict.fromkeys(
                [
                    model_name,
                    *(
                        [
                            "gemini-live-2.5-flash-preview-native-audio-09-2025",
                            "gemini-2.0-flash-live-preview-04-09",
                        ]
                        if use_vertex
                        else []
                    ),
                    "gemini-2.5-flash-native-audio-latest",
                    "gemini-2.5-flash-native-audio-preview-12-2025",
                    "gemini-2.0-flash-live-001",
                ]
            )
        )
        if rag_harness._KB_BRIEF_CACHE is None:
            instruction = await asyncio.to_thread(_build_malaria_system_instruction, dossier, self.lang_code)
        else:
            instruction = _build_malaria_system_instruction(dossier, self.lang_code)

        connected_once = False
        last_err: Exception | None = None
        try:
            for active_model in candidate_models:
                try:
                    live_cfg = _build_live_connect_config(
                        instruction,
                        voice_name,
                        active_model,
                        role=dossier.get("role") or self.role,
                    )
                    cm = client.aio.live.connect(model=active_model, config=live_cfg)
                    session = await asyncio.wait_for(cm.__aenter__(), timeout=8.0)
                    try:
                        connected_once = True
                        self.gemini_session = session
                        _record_gemini_success()
                        await self.send_ui(
                            {
                                "type": "status",
                                "mode": "GEMINI_LIVE",
                                "connected": True,
                                "model": active_model,
                                "binary_audio": self.binary_audio,
                                "role": dossier.get("role") or self.role,
                                "level": dossier.get("level", 0),
                                "jurisdiction": dossier.get("jurisdiction", ""),
                                "message": f"Gemini Live Voice Connected ({active_model})",
                            }
                        )
                        greeting_spec = build_empathetic_greeting(dossier, self.lang_code)
                        self.last_user_audio_ts = time.perf_counter()
                        self.awaiting_first_audio = True
                        if (dossier.get("role") or "citizen") != "citizen":
                            connect_prompt = (
                                f"[CALL CONNECTED]: Greet {dossier.get('role_title', 'Officer')} '{dossier['patient_name']}' "
                                f"respectfully in {_LANG_LABELS.get(self.lang_code, self.lang_code)} with a crisp 1-sentence "
                                f"operational briefing for {dossier.get('jurisdiction', 'their jurisdiction')}, like: "
                                f"'{greeting_spec['greeting']}'"
                            )
                        else:
                            connect_prompt = (
                                f"[CALL CONNECTED]: Greet patient '{dossier['patient_name']}' warmly and politely in "
                                f"{_LANG_LABELS.get(self.lang_code, self.lang_code)}, acknowledging any fever or stress, "
                                f"like: '{greeting_spec['greeting']}'"
                            )
                        await session.send_realtime_input(text=connect_prompt)
                        recv_task = asyncio.create_task(self._receive_from_gemini(dossier))
                        send_task = asyncio.create_task(self._receive_from_client())
                        done, pending = await asyncio.wait(
                            [recv_task, send_task], return_when=asyncio.FIRST_COMPLETED
                        )
                        for task in pending:
                            task.cancel()
                        for task in done:
                            if not task.cancelled() and task.exception():
                                raise task.exception()
                    finally:
                        await cm.__aexit__(None, None, None)
                    break
                except WebSocketDisconnect:
                    raise
                except Exception as exc:
                    last_err = exc
                    _record_gemini_failure()
                    if connected_once:
                        raise
                    continue

            if not connected_once and last_err is not None:
                await self._run_workflow_bridge_loop(
                    f"Switched to Sovereign Voice Navigator ({last_err})",
                    dossier,
                )
        except WebSocketDisconnect:
            pass
        finally:
            self.closed = True
            self.gemini_session = None
            ACTIVE_VOICE_SESSIONS.unregister(self)

    async def _receive_from_client(self) -> None:
        from google.genai import types

        while not self.closed and self.gemini_session is not None:
            event = await self.ws.receive()
            if event.get("type") == "websocket.disconnect":
                raise WebSocketDisconnect(code=int(event.get("code") or 1000))

            raw_bytes = event.get("bytes")
            if raw_bytes is not None:
                if raw_bytes:
                    if _pcm16_has_speech_energy(raw_bytes):
                        self.last_user_audio_ts = time.perf_counter()
                        self.awaiting_first_audio = True
                    await self.gemini_session.send_realtime_input(
                        audio=types.Blob(data=raw_bytes, mime_type="audio/pcm;rate=16000")
                    )
                continue

            raw_text = event.get("text")
            if not raw_text:
                continue
            try:
                msg = json.loads(raw_text)
            except ValueError:
                continue
            if not isinstance(msg, dict):
                continue
            msg_type = msg.get("type")
            if msg_type == "audio_chunk":
                pcm_bytes = base64.b64decode(msg.get("data") or "")
                if msg.get("speaking"):
                    self.last_user_audio_ts = time.perf_counter()
                    self.awaiting_first_audio = True
                if pcm_bytes:
                    await self.gemini_session.send_realtime_input(
                        audio=types.Blob(data=pcm_bytes, mime_type="audio/pcm;rate=16000")
                    )
            elif msg_type in {"barge_in", "interrupt"}:
                self._drop_audio_until_ts = time.monotonic() + 0.65
                self.interruption_count += 1
                self._last_assistant_audio_ts = 0.0
                await self.send_ui({"type": "interrupted", "count": self.interruption_count})
            elif msg_type == "continue_turn":
                self._drop_audio_until_ts = 0.0
                self.last_user_audio_ts = time.perf_counter()
                self.awaiting_first_audio = True
                await self.send_ui({"type": "state", "state": "thinking"})
                await self.gemini_session.send_realtime_input(
                    text="Please continue clearly from where you paused."
                )
            elif msg_type in {"text_turn", "transcript"}:
                text = (msg.get("text") or "").strip()
                if text:
                    self._drop_audio_until_ts = 0.0
                    self.last_user_audio_ts = time.perf_counter()
                    self.awaiting_first_audio = True
                    await self.send_ui({"type": "transcript", "role": "user", "text": text, "final": True})
                    await self.send_ui({"type": "state", "state": "thinking"})
                    await self.gemini_session.send_realtime_input(text=text)
            elif msg_type == "set_language":
                self.lang_code = normalize_lang(msg.get("language") or msg.get("lang_code") or self.lang_code)
                lbl = _LANG_LABELS.get(self.lang_code, self.lang_code)
                await self.gemini_session.send_realtime_input(
                    text=f"[SYSTEM]: Patient switched language to {lbl}. Reply warmly in {lbl} from now on."
                )
            elif msg_type == "force_end_turn":
                await self.gemini_session.send_realtime_input(audio_stream_end=True)
            elif msg_type == "ping":
                await self.send_ui({"type": "pong"})

    async def _receive_from_gemini(self, dossier: dict[str, Any]) -> None:
        from google.genai import types

        while not self.closed and self.gemini_session is not None:
            async for chunk in self.gemini_session.receive():
                sc = getattr(chunk, "server_content", None)
                if sc:
                    if getattr(sc, "interrupted", False):
                        self._drop_audio_until_ts = 0.0
                        self.interruption_count += 1
                        self.awaiting_first_audio = True
                        await self.send_ui({"type": "interrupted", "count": self.interruption_count})
                    in_tx = getattr(sc, "input_transcription", None)
                    if in_tx and getattr(in_tx, "text", None):
                        clean_in = _sanitize_live_transcript(in_tx.text)
                        if clean_in:
                            self._recent_user_text = (f"{self._recent_user_text} {clean_in}").strip()[-180:]
                            # Echo-proof barge-in: only interrupt buffered audio on clear intentional speech,
                            # never on a 1-syllable noise blip or speaker echo of the assistant's own sentence.
                            if (time.monotonic() - self._last_assistant_audio_ts) < 8.0 and _is_intentional_user_barge_in(
                                self._recent_user_text, self._recent_assistant_text
                            ):
                                self._last_assistant_audio_ts = 0.0
                                self.interruption_count += 1
                                await self.send_ui(
                                    {"type": "interrupted", "count": self.interruption_count, "reason": "user_speech"}
                                )
                            await self.send_ui({"type": "transcript", "role": "user", "text": clean_in, "final": False})
                    out_tx = getattr(sc, "output_transcription", None)
                    if out_tx and getattr(out_tx, "text", None):
                        clean_out = _sanitize_live_transcript(out_tx.text)
                        if clean_out:
                            self._recent_user_text = ""
                            self._recent_assistant_text = (f"{self._recent_assistant_text} {clean_out}").strip()[-260:]
                            await self.send_ui({"type": "transcript", "role": "assistant", "text": clean_out, "final": False})
                    mt = getattr(sc, "model_turn", None)
                    if mt and getattr(mt, "parts", None):
                        for part in mt.parts:
                            inline = getattr(part, "inline_data", None)
                            if inline and getattr(inline, "data", None):
                                if time.monotonic() < self._drop_audio_until_ts:
                                    continue
                                if self.awaiting_first_audio and self.last_user_audio_ts:
                                    ttfa = round((time.perf_counter() - self.last_user_audio_ts) * 1000)
                                    self.awaiting_first_audio = False
                                    await self.send_ui({"type": "latency", "ttfa_ms": ttfa})
                                self._last_assistant_audio_ts = time.monotonic()
                                if self.binary_audio:
                                    await self.send_audio_bytes(inline.data)
                                else:
                                    b64_audio = base64.b64encode(inline.data).decode("ascii")
                                    await self.send_ui({"type": "audio_out", "data": b64_audio})
                    if getattr(sc, "turn_complete", False):
                        self._drop_audio_until_ts = 0.0
                        self._recent_user_text = ""
                        await self.send_ui({"type": "turn_complete"})

                tc = getattr(chunk, "tool_call", None)
                if tc and getattr(tc, "function_calls", None):
                    has_slow_tool = any(fc.name not in _INLINE_UI_TOOLS for fc in tc.function_calls)
                    if has_slow_tool:
                        await self.send_ui({"type": "state", "state": "thinking"})
                    fn_responses = []
                    for fc in tc.function_calls:
                        fn_args = dict(fc.args) if fc.args else {}
                        if fc.name in _INLINE_UI_TOOLS:
                            res_data, client_action = _execute_malaria_tool(
                                fc.name,
                                fn_args,
                                dossier,
                                None,
                                self.lang_code,
                            )
                        else:
                            res_data, client_action = await asyncio.to_thread(
                                _execute_malaria_tool,
                                fc.name,
                                fn_args,
                                dossier,
                                self.db_factory,
                                self.lang_code,
                            )
                        if client_action:
                            if client_action.get("type") == "SWITCH_LANGUAGE" and client_action.get("lang_code"):
                                self.lang_code = normalize_lang(client_action["lang_code"])
                            await self.send_ui({"type": "client_action", "client_action": client_action})
                        fn_responses.append(
                            types.FunctionResponse(name=fc.name, id=fc.id, response={"result": res_data})
                        )
                    await self.gemini_session.send_tool_response(function_responses=fn_responses)


# ── Scalable Gemini REST Reply (for HTTP /command & /audio-command) ──────────

def generate_gemini_rest_reply(
    *,
    transcript: str,
    lang: str,
    patient_dossier: dict[str, Any],
    rag_sources: list[dict[str, Any]] | None = None,
    current_screen: str = "home",
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any] | None:
    """Call scalable Gemini REST API with key rotation, rate limit, and circuit breaker."""
    api_key = next_gemini_api_key()
    if not api_key or _is_circuit_open():
        return None
    patient_key = patient_dossier.get("abha_id") or "anon"
    if not _check_patient_rate_limit(patient_key):
        return None

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return None

    norm = normalize_lang(lang)
    sys_prompt = _build_malaria_system_instruction(patient_dossier, norm)
    sources_txt = ""
    if rag_sources:
        snippets = [
            f"[{s.get('file', 'KB')}] {str(s.get('snippet') or s.get('section') or '')[:240]}"
            for s in rag_sources[:4]
            if (s.get("snippet") or s.get("section"))
        ]
        if snippets:
            sources_txt = "\nClinical References:\n" + "\n".join(f"- {sn}" for sn in snippets)

    hist_txt = ""
    if history:
        turns = [f"{h.get('role', 'user')}: {h.get('text', '')}" for h in history[-4:]]
        hist_txt = "\nRecent Conversation:\n" + "\n".join(turns)

    user_prompt = (
        f"Current Screen: {current_screen}\n"
        f"{sources_txt}{hist_txt}\n"
        f"Patient Utterance: {transcript}\n\n"
        "Respond ONLY as valid JSON with keys:\n"
        '{"reply": "<warm empathetic 2-3 sentence bedside response in active language>", '
        '"spoken_text": "<clean spoken sentences without markdown>", '
        '"health_focused": true}'
    )

    try:
        client = _get_genai_rest_client(genai, is_vertex_configured(api_key), api_key)
        active_model = settings.gemini_voice_model.strip() or "gemini-3.5-flash-lite"
        try:
            gen_cfg = types.GenerateContentConfig(
                temperature=0.4,
                max_output_tokens=180,
                response_mime_type="application/json",
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            )
        except Exception:
            gen_cfg = types.GenerateContentConfig(
                temperature=0.4,
                max_output_tokens=180,
                response_mime_type="application/json",
            )
        fut = _GEMINI_REST_EXECUTOR.submit(
            client.models.generate_content,
            model=active_model,
            contents=f"{sys_prompt}\n\n{user_prompt}",
            config=gen_cfg,
        )
        try:
            resp = fut.result(timeout=3.0)
        except FuturesTimeoutError:
            _record_gemini_failure()
            return None
        raw_txt = (getattr(resp, "text", None) or "").strip()
        if not raw_txt:
            _record_gemini_failure()
            return None
        json_match = re.search(r"\{.*\}", raw_txt, flags=re.DOTALL)
        parsed = json.loads(json_match.group(0)) if json_match else {"reply": raw_txt, "spoken_text": raw_txt}
        _record_gemini_success()
        return {
            "reply": str(parsed.get("reply") or raw_txt).strip(),
            "spoken_text": str(parsed.get("spoken_text") or parsed.get("reply") or raw_txt).strip(),
            "health_focused": bool(parsed.get("health_focused", True)),
            "model": active_model,
        }
    except Exception:
        _record_gemini_failure()
        return None


def get_gemini_voice_status() -> dict[str, Any]:
    pool = get_gemini_api_key_pool()
    return {
        "configured": len(pool) > 0,
        "key_pool_size": len(pool),
        "live_model": settings.gemini_live_model,
        "voice_model": settings.gemini_voice_model,
        "voice_name": settings.gemini_voice_name,
        "max_concurrency": settings.gemini_max_concurrency,
        "rate_limit_rpm": settings.gemini_rate_limit_rpm,
        "active_live_sessions": ACTIVE_VOICE_SESSIONS.active_count,
        "circuit_open": _is_circuit_open(),
        "binary_ws_supported": True,
    }
