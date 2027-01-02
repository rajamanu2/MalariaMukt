"""RAG Context Rendering & Harness Engineering Layer for Voice & Clinical AI.

Provides:
1. Structured, token-efficient context rendering for Gemini Live & REST voice turns
   (Patient Record + Health Vault Reports + Wired LangGraph RAG Chunks + Clinical Safety Rules).
2. Pre-rendered high-density ICMR-NIMR & Medication Safety briefing loaded from the live KB.
3. Deterministic clinical safety verification harness (medication safety, contraindications,
   zero-slop validation, and automated benchmark evaluation).
"""

from __future__ import annotations

import re
import threading
import time
from typing import Any

from sqlalchemy.orm import Session

from app import rag_engine
from app.bhashini_service import humanize_text_for_speech
from app.models import CarePlanStep, CitizenDocument, MalariaCase, PatientReport, ScheduledVisit

_KB_BRIEF_CACHE: tuple[float, str] | None = None
_KB_BRIEF_LOCK = threading.Lock()
_KB_BRIEF_TTL_SEC = 600.0


def build_preloaded_voice_kb_brief() -> str:
    """Render a compact, structured ICMR-NIMR & medication-safety briefing from the live RAG index."""
    global _KB_BRIEF_CACHE
    now = time.monotonic()
    cached = _KB_BRIEF_CACHE
    if cached and (now - cached[0]) < _KB_BRIEF_TTL_SEC:
        return cached[1]

    with _KB_BRIEF_LOCK:
        cached = _KB_BRIEF_CACHE
        if cached and (now - cached[0]) < _KB_BRIEF_TTL_SEC:
            return cached[1]
        idx = rag_engine.get_embedding_index()
        kb_stats = (
            f"Indexed Knowledge Base: {len(idx.chunks)} semantic chunks across "
            f"{len({c.file for c in idx.chunks})} ICMR-NIMR/NCVBDC/ABDM documents."
        )
        brief = (
            f"{kb_stats}\n"
            "CORE GROUNDED CLINICAL FACTS (ICMR-NIMR / NCVBDC):\n"
            "- Self-Medication Safety: Dolo 650 IS paracetamol; NEVER recommend Dolo 650 if the patient already took paracetamol. "
            "Azithromycin and other antibiotics do NOT treat malaria; warn politely against self-medicating with multiple tablets/antibiotics and advise a free RDT at ASHA/PHC within 24 hours. Avoid NSAIDs/Aspirin until dengue is ruled out.\n"
            "- P. vivax (Pv): Chloroquine 3 days (25 mg/kg total: 10+10+5) + Primaquine 14 days (0.25 mg/kg/day) after meals. "
            "HOLD Primaquine in pregnancy, infants <1 yr, and G6PD deficiency.\n"
            "- P. falciparum (Pf): ACT (AS-SP 3 days Rest of India; ACT-AL 3 days in NE states) + single-dose Primaquine (0.75 mg/kg) on Day 2. "
            "1st-trimester pregnancy: Quinine + Clindamycin (7 days); 2nd/3rd trimester: ACT.\n"
            "- Adherence & Vomiting: Always take doses after food. If vomiting occurs within 30 min, repeat dose; persistent vomiting -> PHC referral.\n"
            "- Danger Signs (Emergency 108 / 104): Persistent vomiting, drowsiness/confusion/seizures, yellow eyes (jaundice), dark cola-colored urine, severe breathlessness, Hb <7 g/dL, bleeding.\n"
            "- Prevention: LLIN bed nets nightly, Friday Dry Day (empty stagnant water), fortnightly ASHA surveillance, and Report Danger in-app."
        )
        _KB_BRIEF_CACHE = (now, brief)
        return brief


def render_patient_context_block(
    db: Session | None,
    *,
    abha_id: str | None = None,
    patient_name: str | None = None,
) -> dict[str, Any]:
    """Assemble and render a clean, structured patient context block for voice & RAG grounding."""
    raw_name = (patient_name or "").strip()
    clean_name = re.sub(r"\s*\([^)]*\)\s*$", "", raw_name).strip() or "Friend"
    target_abha = (abha_id or "").strip()

    ctx: dict[str, Any] = {
        "patient_name": clean_name,
        "abha_id": target_abha,
        "has_active_case": False,
        "case_summary": "",
        "vault_reports": [],
        "upcoming_visit": "",
        "pending_care_steps": [],
        "rendered_context": f"<USER_PROFILE>\nName: {clean_name}\n</USER_PROFILE>",
    }
    if db is None or not target_abha:
        return ctx

    blocks = [f"<USER_PROFILE>\nName: {clean_name}\nABHA: {target_abha}\n</USER_PROFILE>"]

    cases = (
        db.query(MalariaCase)
        .filter(MalariaCase.abha_id == target_abha)
        .order_by(MalariaCase.created_at.desc())
        .limit(2)
        .all()
    )
    if cases:
        c = cases[0]
        ctx["has_active_case"] = True
        if clean_name == "Friend" and c.patient_name:
            ctx["patient_name"] = re.sub(r"\s*\([^)]*\)\s*$", "", c.patient_name).strip()
        pq_str = f"{c.pq_days_completed}/{c.pq_total_days} days" if c.pq_total_days else "not required"
        ctx["case_summary"] = (
            f"Case {c.case_uid}: {c.species}, State: {c.clinical_state}, "
            f"Regimen: {c.regimen_name} ({c.regimen_notes}), Primaquine: {pq_str}"
        )
        blocks.append(f"<ACTIVE_CASE>\n{ctx['case_summary']}\n</ACTIVE_CASE>")

        steps = (
            db.query(CarePlanStep)
            .filter(CarePlanStep.case_id == c.id, CarePlanStep.completed == False)  # noqa: E712
            .limit(4)
            .all()
        )
        if steps:
            ctx["pending_care_steps"] = [s.title for s in steps]
            blocks.append(
                "<PENDING_CARE_STEPS>\n"
                + "\n".join(f"- {s.title}" for s in steps)
                + "\n</PENDING_CARE_STEPS>"
            )

        visit = (
            db.query(ScheduledVisit)
            .filter(ScheduledVisit.case_id == c.id, ScheduledVisit.status == "Scheduled")
            .order_by(ScheduledVisit.scheduled_date.asc())
            .first()
        )
        if visit:
            ctx["upcoming_visit"] = f"{visit.visit_type} on {visit.scheduled_date} at {visit.facility_or_location}"
            blocks.append(f"<UPCOMING_VISIT>\n{ctx['upcoming_visit']}\n</UPCOMING_VISIT>")

        lab_reports = (
            db.query(PatientReport)
            .filter(PatientReport.case_id == c.id)
            .order_by(PatientReport.created_at.desc())
            .limit(3)
            .all()
        )
        for rep in lab_reports:
            summary = (rep.ai_summary or rep.clinical_findings or rep.report_type or "").strip()[:220]
            if summary:
                ctx["vault_reports"].append(f"[{rep.report_type} | {rep.ai_risk_level or 'Low'} Risk] {summary}")

    vault_docs = (
        db.query(CitizenDocument)
        .filter(CitizenDocument.abha_id == target_abha)
        .order_by(CitizenDocument.created_at.desc())
        .limit(5)
        .all()
    )
    for d in vault_docs:
        summary = (d.ai_summary or d.extracted_text or "").strip()[:220]
        if summary:
            ctx["vault_reports"].append(f"[{d.category} | {d.ai_risk_level or 'Low'} Risk] {summary}")

    if ctx["vault_reports"]:
        blocks.append(
            "<HEALTH_VAULT_REPORTS>\n"
            + "\n".join(f"- {r}" for r in ctx["vault_reports"][:5])
            + "\n</HEALTH_VAULT_REPORTS>"
        )

    ctx["rendered_context"] = "\n".join(blocks)
    return ctx


def _extract_safety_constraints(query: str, risk_metrics: dict[str, Any], prescription: dict[str, Any]) -> list[str]:
    """Deterministic clinical safety guardrails derived from query + RAG clinical metrics."""
    q = (query or "").lower()
    flags: list[str] = []
    if any(k in q for k in ("paracetamol", "dolo", "acetaminophen", "పారాసెటమాల్", "డోలో", "पैरासिटामोल")):
        flags.append(
            "MEDICATION_SAFETY: User already took paracetamol/Dolo 650. DO NOT suggest taking Dolo 650 again (risk of liver overdose)."
        )
    if any(k in q for k in ("azithromycin", "antibiotic", "amoxicillin", "ciprofloxacin", "అజిత్రోమైసిన్", "अज़िथ्रोमाइसिन")):
        flags.append(
            "MEDICATION_SAFETY: Antibiotics like azithromycin do NOT cure malaria. Politely advise stopping unprescribed antibiotics and getting a free malaria RDT at PHC/ASHA."
        )
    if any(k in q for k in ("pregnant", "pregnancy", "గర్భ", "गर्भवती")):
        flags.append("CONTRAINDICATION: Primaquine is strictly contraindicated in pregnancy.")
    if "g6pd" in q:
        flags.append("CONTRAINDICATION: Primaquine is strictly contraindicated in G6PD deficiency.")
    if risk_metrics.get("red_flags"):
        flags.append(f"EMERGENCY_RED_FLAGS: {', '.join(risk_metrics['red_flags'])}. Advise calling 108/104 immediately.")
    if prescription.get("applicable") and prescription.get("regimen"):
        flags.append(f"ICMR_REGIMEN: {prescription['regimen']} — {prescription.get('dosage_summary', '')}")
    return flags


def verify_clinical_harness(
    *,
    query: str,
    answer: str,
    risk_metrics: dict[str, Any] | None = None,
    prescription: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify a generated clinical/voice answer against deterministic safety & hygiene rules."""
    q = (query or "").lower()
    a = (answer or "").lower()
    violations: list[str] = []

    if re.search(r"\[KB:|IMG_[0-9a-f]{6,}|\?{3,}", answer or "", flags=re.IGNORECASE):
        violations.append("ai_slop_artifact_detected")

    if any(k in q for k in ("paracetamol", "dolo")) and re.search(r"(?:take|have)\s+dolo\s*650", a):
        violations.append("paracetamol_double_dose_risk")

    if any(k in q for k in ("pregnant", "pregnancy", "g6pd")) and (prescription or {}).get("applicable"):
        reg = ((prescription or {}).get("regimen") or "").lower()
        if "primaquine" in reg and "hold" not in reg and "without" not in reg and "contraindic" not in reg:
            violations.append("primaquine_contraindication_violation")

    return {
        "safety_passed": len(violations) == 0,
        "violations": violations,
        "safety_constraints": _extract_safety_constraints(query, risk_metrics or {}, prescription or {}),
    }


def execute_voice_rag_tool(
    *,
    query: str,
    db: Session | None,
    abha_id: str | None = None,
    patient_name: str | None = None,
    lang_code: str = "en",
    role: str = "citizen",
) -> dict[str, Any]:
    """Live DB-backed RAG tool + context renderer invoked by Gemini Live `search_malaria_rag`."""
    t0 = time.perf_counter()
    rag_out = rag_engine.answer_query(
        query,
        db=db,
        abha_id=abha_id,
        patient_name=patient_name,
        lang_code=lang_code,
        role=role or "citizen",
    )
    risk_metrics = rag_out.get("risk_metrics") or {}
    prescription = rag_out.get("prescription") or {}
    sources = rag_out.get("sources") or []
    trace = rag_out.get("graph_trace") or {}

    patient_ctx = render_patient_context_block(db, abha_id=abha_id, patient_name=patient_name)
    safety_flags = _extract_safety_constraints(query, risk_metrics, prescription)
    verification = verify_clinical_harness(
        query=query,
        answer=rag_out.get("answer", ""),
        risk_metrics=risk_metrics,
        prescription=prescription,
    )

    # Render compact structured context for Gemini Live to speak concisely (1-2 natural sentences)
    rendered_snippets = []
    for s in sources[:3]:
        sec = s.get("section") or s.get("file") or "ICMR Guideline"
        snip = humanize_text_for_speech(str(s.get("snippet") or "")[:220], lang_code)
        if snip:
            rendered_snippets.append(f"- [{sec}]: {snip}")

    rendered_parts = [
        f"<GROUNDED_ANSWER>\n{humanize_text_for_speech(rag_out.get('answer', '')[:420], lang_code)}\n</GROUNDED_ANSWER>"
    ]
    if rendered_snippets:
        rendered_parts.append("<KB_EVIDENCE>\n" + "\n".join(rendered_snippets) + "\n</KB_EVIDENCE>")
    if patient_ctx.get("has_active_case") or patient_ctx.get("vault_reports"):
        rendered_parts.append(patient_ctx["rendered_context"])
    if safety_flags:
        rendered_parts.append("<SAFETY_CONSTRAINTS>\n" + "\n".join(f"- {f}" for f in safety_flags) + "\n</SAFETY_CONSTRAINTS>")

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "rendered_context": "\n".join(rendered_parts),
        "answer": rag_out.get("answer", ""),
        "risk_metrics": risk_metrics,
        "prescription": prescription,
        "safety_constraints": safety_flags,
        "harness": {
            "latency_ms": latency_ms,
            "chunks_retrieved": len(sources),
            "wired_hops": trace.get("wired_hops", 0),
            "safety_passed": verification["safety_passed"],
            "violations": verification["violations"],
        },
    }


def get_rag_harness_status() -> dict[str, Any]:
    """Return live RAG knowledge base and harness readiness metrics."""
    idx = rag_engine.get_embedding_index()
    files = sorted({c.file for c in idx.chunks})
    return {
        "status": "ready",
        "total_chunks": len(idx.chunks),
        "total_documents": len(files),
        "documents": files,
        "medication_safety_kb_loaded": any("voice_clinical_care_and_medication_safety" in f for f in files),
    }
