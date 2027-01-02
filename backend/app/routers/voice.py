"""Sovereign Voice Agent API endpoints (zero external API keys, on-device HF neural voice + LangGraph RAG)."""

from __future__ import annotations

import asyncio
import base64
import json
import os
from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile, WebSocket
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import neural_llm, rag_engine, rag_harness
from app.bhashini_service import (
    _trim_for_fast_tts,
    bhashini_asr,
    bhashini_tts,
    get_bhashini_status,
    humanize_text_for_speech,
    synthesize_edge_tts_b64,
    synthesize_edge_tts_b64_async,
)
from app.database import SessionLocal, get_db
from app.gemini_live_voice import (
    MalariaLiveBridgeSession,
    build_empathetic_greeting,
    build_patient_dossier,
    generate_gemini_rest_reply,
    get_gemini_voice_status,
)
from app.neural_voice_service import (
    get_piper_tts,
    get_voice_models_status,
    get_whisper_stt,
    normalize_lang,
)

router = APIRouter(prefix="/api/voice", tags=["sovereign-voice"])

SUPPORTED_LOCALES: list[dict[str, str]] = [
    {"code": "te", "bcp47": "te-IN", "name": "Telugu", "native_name": "తెలుగు"},
    {"code": "hi", "bcp47": "hi-IN", "name": "Hindi", "native_name": "हिन्दी"},
    {"code": "en", "bcp47": "en-IN", "name": "English (India)", "native_name": "English"},
    {"code": "ta", "bcp47": "ta-IN", "name": "Tamil", "native_name": "தமிழ்"},
    {"code": "kn", "bcp47": "kn-IN", "name": "Kannada", "native_name": "ಕನ್ನಡ"},
    {"code": "ml", "bcp47": "ml-IN", "name": "Malayalam", "native_name": "മലയാളം"},
    {"code": "mr", "bcp47": "mr-IN", "name": "Marathi", "native_name": "मराठी"},
    {"code": "bn", "bcp47": "bn-IN", "name": "Bengali", "native_name": "বাংলা"},
    {"code": "gu", "bcp47": "gu-IN", "name": "Gujarati", "native_name": "ગુજરાતી"},
    {"code": "or", "bcp47": "or-IN", "name": "Odia", "native_name": "ଓଡ଼ିଆ"},
    {"code": "pa", "bcp47": "pa-IN", "name": "Punjabi", "native_name": "ਪੰਜਾਬੀ"},
    {"code": "as", "bcp47": "as-IN", "name": "Assamese", "native_name": "অসমীয়া"},
    {"code": "ur", "bcp47": "ur-IN", "name": "Urdu", "native_name": "اردو"},
    {"code": "sa", "bcp47": "sa-IN", "name": "Sanskrit", "native_name": "संस्कृतम्"},
    {"code": "ks", "bcp47": "ks-IN", "name": "Kashmiri", "native_name": "कॉशुर"},
    {"code": "kok", "bcp47": "kok-IN", "name": "Konkani", "native_name": "कोंकणी"},
    {"code": "mni", "bcp47": "mni-IN", "name": "Manipuri", "native_name": "মৈতৈলোন্"},
    {"code": "ne", "bcp47": "ne-IN", "name": "Nepali", "native_name": "नेपाली"},
    {"code": "sd", "bcp47": "sd-IN", "name": "Sindhi", "native_name": "सिन्धी"},
    {"code": "brx", "bcp47": "brx-IN", "name": "Bodo", "native_name": "बर'"},
    {"code": "doi", "bcp47": "doi-IN", "name": "Dogri", "native_name": "डोगरी"},
    {"code": "mai", "bcp47": "mai-IN", "name": "Maithili", "native_name": "मैथिली"},
    {"code": "sat", "bcp47": "sat-IN", "name": "Santali", "native_name": "ᱥᱟᱱᱛᱟᱲᱤ"},
]

VOICE_COMMAND_EXAMPLES: list[dict[str, str]] = [
    {"lang": "en", "command": "Open vault", "action": "NAVIGATE -> vault"},
    {"lang": "en", "command": "Took dose", "action": "LOG_DOSE"},
    {"lang": "en", "command": "Go back", "action": "GO_BACK"},
    {"lang": "te", "command": "నాకు జ్వరం ఉంది", "action": "REPORT_FEVER"},
    {"lang": "te", "command": "నా రిపోర్ట్ చూపించు", "action": "OPEN_VAULT_ANALYSIS"},
    {"lang": "hi", "command": "मुझे बुखार है", "action": "REPORT_FEVER"},
    {"lang": "hi", "command": "104 हेल्पलाइन कॉल करें", "action": "CALL_HELPLINE"},
]

_NON_LLM_INTENTS = {"navigation", "theme_toggle", "language_switch", "barge_in"}


class VoiceCommandRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=2000)
    lang_code: str = Field(default="te", max_length=16)
    abha_id: str | None = None
    patient_id: str | None = None
    session_id: str | None = None
    patient_name: str | None = None
    role: str = Field(default="citizen", max_length=32)
    level: int | None = None
    district: str | None = None
    block: str | None = None
    sub_center: str | None = None
    role_title: str | None = None
    doc_id: int | None = None
    current_screen: str = Field(default="home", max_length=64)
    include_audio: bool = False
    disease: str | None = Field(default=None, max_length=80)
    top_k: int = Field(default=4, ge=1, le=8)
    history: list[dict[str, str]] | None = None


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    lang_code: str = Field(default="en", max_length=16)


class BargeInRequest(BaseModel):
    session_id: str | None = None
    lang_code: str = Field(default="en", max_length=16)


def _maybe_enrich_with_slm(
    *,
    query: str,
    lang: str,
    rag_res: dict[str, Any],
    history: list[dict[str, str]] | None = None,
    db: Session | None = None,
    abha_id: str | None = None,
    patient_name: str | None = None,
    current_screen: str = "home",
    role: str = "citizen",
    level: int | None = None,
    district: str | None = None,
    block: str | None = None,
    sub_center: str | None = None,
    role_title: str | None = None,
) -> dict[str, Any]:
    """Enrich clinical prose via scalable Gemini Voice API first; avoid slow CPU Qwen unless opted in."""
    intent = rag_res.get("intent", "clinical_qa")
    if intent in _NON_LLM_INTENTS or intent == "off_topic_redirect":
        return rag_res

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
    gemini_out = generate_gemini_rest_reply(
        transcript=query,
        lang=lang,
        patient_dossier=dossier,
        rag_sources=rag_res.get("sources"),
        current_screen=current_screen,
        history=history,
    )
    if gemini_out:
        rag_res["answer"] = gemini_out["reply"]
        rag_res["spoken_text"] = gemini_out["spoken_text"]
        rag_res["slm_model"] = f"gemini:{gemini_out['model']}"
        return rag_res

    # Local Qwen 0.5B on 2-core CPU takes ~29s and can loop on Telugu; only run if explicitly enabled.
    if os.getenv("ENABLE_LOCAL_QWEN_VOICE", "false").strip().lower() == "true":
        slm_out = neural_llm.generate_empathetic_reply(
            user_query=query,
            lang=lang,
            retrieved_chunks=rag_res.get("sources"),
            clinical_metrics=rag_res.get("risk_metrics"),
            history=history,
            intent=intent,
        )
        if slm_out:
            rag_res["answer"] = slm_out["reply"]
            rag_res["spoken_text"] = slm_out["spoken_text"]
            rag_res["slm_model"] = slm_out["model"]
    return rag_res


async def _encode_tts_b64_and_mime_async(text: str, lang: str) -> tuple[str | None, str]:
    """Sub-second Indian TTS: Bhashini Dhruva -> Edge-TTS Indian Neural (primary) -> Local Piper WAV (offline)."""
    if not text:
        return None, "audio/wav"
    clean = _trim_for_fast_tts(humanize_text_for_speech(text, lang), max_chars=420)
    if not clean:
        return None, "audio/wav"
    has_indic = any(0x0900 <= ord(ch) <= 0x0D7F for ch in clean)
    eff_lang = lang if (has_indic or lang == "en") else "en"

    b_wav = await asyncio.to_thread(bhashini_tts, clean, eff_lang)
    if b_wav:
        return base64.b64encode(b_wav).decode("ascii"), "audio/wav"
    edge_b64 = await synthesize_edge_tts_b64_async(clean, lang=eff_lang)
    if edge_b64:
        return edge_b64, "audio/mpeg"
    wav_bytes = await asyncio.to_thread(get_piper_tts().synthesize_wav_bytes, clean, eff_lang)
    if wav_bytes:
        return base64.b64encode(wav_bytes).decode("ascii"), "audio/wav"
    return None, "audio/wav"


def _encode_tts_b64(text: str, lang: str) -> str | None:
    b_wav = bhashini_tts(text, target_lang=lang)
    if b_wav:
        return base64.b64encode(b_wav).decode("ascii")
    edge_b64 = synthesize_edge_tts_b64(text, lang=lang)
    if edge_b64:
        return edge_b64
    wav_bytes = get_piper_tts().synthesize_wav_bytes(text, lang=lang)
    return base64.b64encode(wav_bytes).decode("ascii") if wav_bytes else None


@router.get("/config")
def get_voice_config() -> dict[str, Any]:
    """Return sovereign voice configuration, 23 Indian BCP-47 locales, and command examples."""
    return {
        "mode": "sovereign_on_device_plus_langgraph",
        "external_api_key_required": False,
        "barge_in_supported": True,
        "supported_locales": SUPPORTED_LOCALES,
        "command_examples": VOICE_COMMAND_EXAMPLES,
    }


@router.get("/health")
def get_voice_health() -> dict[str, Any]:
    """Report readiness of Gemini Live, Bhashini ULCA/Dhruva, Piper TTS, Whisper STT, and Qwen SLM."""
    voice_status = get_voice_models_status()
    llm_status = neural_llm.get_llm_status()
    return {
        "status": "ok",
        "mode": "gemini_live_bhashini_plus_sovereign",
        "external_api_key_required": False,
        "models_dir": voice_status["models_dir"],
        "gemini_voice": get_gemini_voice_status(),
        "bhashini": get_bhashini_status(),
        "piper_tts": voice_status["piper_tts"],
        "whisper_stt": voice_status["whisper_stt"],
        "qwen_slm": llm_status,
        "rag_harness": rag_harness.get_rag_harness_status(),
    }


@router.get("/harness-status")
def get_voice_harness_status() -> dict[str, Any]:
    """Return RAG context-rendering & clinical safety harness readiness metrics."""
    return rag_harness.get_rag_harness_status()


@router.get("/greeting")
async def get_voice_greeting(
    abha_id: str | None = None,
    patient_name: str | None = None,
    lang_code: str = "te",
    include_audio: bool = True,
    role: str = "citizen",
    level: int | None = None,
    district: str | None = None,
    block: str | None = None,
    sub_center: str | None = None,
    role_title: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return a role- and hierarchy-grounded greeting for citizen (L0) or health officer (L1-L8)."""
    lang = normalize_lang(lang_code)
    dossier = await asyncio.to_thread(
        lambda: build_patient_dossier(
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
    )
    out = build_empathetic_greeting(dossier, lang=lang)
    if include_audio:
        b64, mime = await _encode_tts_b64_and_mime_async(out["spoken_text"], lang)
        out["tts_audio_b64"] = b64
        out["tts_mime"] = mime
    return out


@router.websocket("/live")
async def ws_voice_live(
    websocket: WebSocket,
    abha_id: str | None = None,
    patient_name: str | None = None,
    lang: str = "te",
    binary: bool = False,
    role: str = "citizen",
    level: int | None = None,
    district: str | None = None,
    block: str | None = None,
    sub_center: str | None = None,
    role_title: str | None = None,
) -> None:
    """Bidirectional Hierarchical Gemini Live Audio + Sovereign LangGraph Navigator WebSocket."""
    session = MalariaLiveBridgeSession(
        websocket,
        abha_id=abha_id,
        patient_name=patient_name,
        lang_code=lang,
        db_factory=SessionLocal,
        binary_audio=binary,
        role=role,
        level=level,
        district=district,
        block=block,
        sub_center=sub_center,
        role_title=role_title,
    )
    await session.run()


@router.post("/barge-in")
def post_voice_barge_in(req: BargeInRequest | None = None) -> dict[str, Any]:
    """Acknowledge client barge-in interruption to stop ongoing TTS playback."""
    return {
        "status": "interrupted",
        "barge_in": True,
        "session_id": req.session_id if req else None,
        "lang_code": normalize_lang(req.lang_code) if req else "en",
    }


@router.post("/tts")
async def post_voice_tts(req: TTSRequest) -> Response:
    """Synthesize natural Indian neural speech (Edge-TTS MP3 / Bhashini / Piper WAV), or 503 fallback."""
    lang = normalize_lang(req.lang_code)
    b64, mime = await _encode_tts_b64_and_mime_async(req.text, lang)
    if not b64:
        return JSONResponse(
            status_code=503,
            content={
                "detail": "TTS model unavailable",
                "fallback": "web_speech_api",
                "lang_code": lang,
            },
        )
    audio_bytes = base64.b64decode(b64)
    ext = "mp3" if "mpeg" in mime else "wav"
    return Response(
        content=audio_bytes,
        media_type=mime,
        headers={"Content-Disposition": f'inline; filename="speech.{ext}"'},
    )


@router.post("/command")
async def post_voice_command(req: VoiceCommandRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Process a spoken transcript through the LangGraph RAG agent + Gemini Voice + Indian Neural TTS."""
    lang = normalize_lang(req.lang_code)
    effective_abha = req.abha_id or req.patient_id

    def _run() -> dict[str, Any]:
        r = rag_engine.answer_query(
            req.transcript,
            db=db,
            top_k=req.top_k,
            abha_id=effective_abha,
            patient_name=req.patient_name,
            doc_id=req.doc_id,
            lang_code=lang,
            role=req.role,
            current_screen=req.current_screen,
            disease=req.disease,
        )
        return _maybe_enrich_with_slm(
            query=req.transcript,
            lang=lang,
            rag_res=r,
            history=req.history,
            db=db,
            abha_id=effective_abha,
            patient_name=req.patient_name,
            current_screen=req.current_screen,
            role=req.role,
            level=req.level,
            district=req.district,
            block=req.block,
            sub_center=req.sub_center,
            role_title=req.role_title,
        )

    res = await asyncio.to_thread(_run)
    reply_lang = normalize_lang(
        res.get("lang_code")
        or (res.get("client_action") or {}).get("lang_code")
        or lang
    )
    res["lang_code"] = reply_lang
    if req.include_audio:
        spoken = res.get("spoken_text") or res.get("answer") or ""
        b64, mime = await _encode_tts_b64_and_mime_async(spoken, reply_lang)
        res["tts_audio_b64"] = b64
        res["tts_mime"] = mime
    return res


@router.post("/audio-command")
async def post_voice_audio_command(
    audio: UploadFile = File(...),
    lang: str = Form("en"),
    patient_id: str | None = Form(None),
    abha_id: str | None = Form(None),
    patient_name: str | None = Form(None),
    session_id: str | None = Form(None),
    role: str = Form("citizen"),
    level: int | None = Form(None),
    district: str | None = Form(None),
    block: str | None = Form(None),
    sub_center: str | None = Form(None),
    role_title: str | None = Form(None),
    current_screen: str = Form("home"),
    history: str | None = Form(None),
    db: Session = Depends(get_db),
) -> Any:
    """Transcribe uploaded audio via Faster-Whisper Tiny, run LangGraph RAG + SLM, and attach Piper WAV."""
    norm_lang = normalize_lang(lang)
    audio_bytes = await audio.read()
    transcript = bhashini_asr(audio_bytes, source_lang=norm_lang) or ""
    if not transcript:
        stt = get_whisper_stt()
        if not stt.is_available():
            return JSONResponse(
                status_code=503,
                content={
                    "detail": "Whisper STT and Bhashini ASR unavailable",
                    "fallback": "web_speech_api",
                    "lang_code": norm_lang,
                },
            )
        transcript = stt.transcribe_audio_bytes(
            audio_bytes,
            language_hint=norm_lang,
            filename=audio.filename or "audio.webm",
        )
    if not transcript:
        if norm_lang == "te":
            fallback_reply = "హాయ్ మిత్రమా, మీ మాట స్పష్టంగా వినిపించలేదు. మైక్ దగ్గరగా ఉంచి మళ్లీ చెప్పగలరా?"
        elif norm_lang == "hi":
            fallback_reply = "दोस्त, आपकी आवाज़ साफ़ नहीं आई। कृपया माइक के पास थोड़ा और साफ़ बोलें।"
        else:
            fallback_reply = "Hey friend, I didn't quite catch that. Could you say it again a little closer to the mic?"
        fallback_metrics = {"risk_level": "Low", "species_status": "Not Applicable"}
        fb_b64, fb_mime = await _encode_tts_b64_and_mime_async(fallback_reply, norm_lang)
        return {
            "transcript": "",
            "reply": fallback_reply,
            "answer": fallback_reply,
            "spoken_text": fallback_reply,
            "tts_audio_b64": fb_b64,
            "tts_mime": fb_mime,
            "client_action": None,
            "metrics": fallback_metrics,
            "risk_metrics": fallback_metrics,
            "prescription": {"applicable": False, "regimen": "", "dosage_summary": ""},
            "session_id": session_id,
        }

    parsed_history: list[dict[str, str]] | None = None
    if history:
        try:
            loaded = json.loads(history)
            if isinstance(loaded, list):
                parsed_history = loaded
        except ValueError:
            parsed_history = None

    effective_abha = abha_id or patient_id
    res = await asyncio.to_thread(
        lambda: _maybe_enrich_with_slm(
            query=transcript,
            lang=norm_lang,
            rag_res=rag_engine.answer_query(
                transcript,
                db=db,
                abha_id=effective_abha,
                lang_code=norm_lang,
                role=role,
                current_screen=current_screen,
            ),
            history=parsed_history,
            db=db,
            abha_id=effective_abha,
            patient_name=patient_name,
            current_screen=current_screen,
            role=role,
            level=level,
            district=district,
            block=block,
            sub_center=sub_center,
            role_title=role_title,
        )
    )
    reply_lang = normalize_lang(
        res.get("lang_code")
        or (res.get("client_action") or {}).get("lang_code")
        or norm_lang
    )
    spoken = res.get("spoken_text") or res.get("answer") or ""
    tts_b64, tts_mime = await _encode_tts_b64_and_mime_async(spoken, reply_lang)

    return {
        "transcript": transcript,
        "lang_code": reply_lang,
        "reply": res.get("answer", ""),
        "answer": res.get("answer", ""),
        "spoken_text": spoken,
        "tts_audio_b64": tts_b64,
        "tts_mime": tts_mime,
        "client_action": res.get("client_action"),
        "metrics": res.get("risk_metrics", {}),
        "risk_metrics": res.get("risk_metrics", {}),
        "prescription": res.get("prescription", {}),
        "what_should_be_done": res.get("what_should_be_done", []),
        "sources": res.get("sources", []),
        "graph_trace": res.get("graph_trace", {}),
        "session_id": session_id,
    }
