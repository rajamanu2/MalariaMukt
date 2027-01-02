import asyncio

import pytest

from app.bhashini_service import humanize_text_for_speech
from app.gemini_live_voice import build_empathetic_greeting
from app.routers import voice as voice_router


def test_tts_priority_prefers_edge_tts_over_piper(monkeypatch):
    monkeypatch.setattr(voice_router, "bhashini_tts", lambda text, lang: None)

    async def fake_edge(text: str, lang: str = "en"):
        return "ZmFrZS1tcDM="

    monkeypatch.setattr(voice_router, "synthesize_edge_tts_b64_async", fake_edge)

    class _FailPiper:
        def synthesize_wav_bytes(self, text: str, lang: str = "en"):
            raise AssertionError("Piper should not be called when Edge-TTS succeeds")

    monkeypatch.setattr(voice_router, "get_piper_tts", lambda: _FailPiper())
    b64, mime = asyncio.run(voice_router._encode_tts_b64_and_mime_async("Hey friend!", "en"))
    assert b64 == "ZmFrZS1tcDM="
    assert mime == "audio/mpeg"


def test_tts_falls_back_to_piper_when_edge_unavailable(monkeypatch):
    monkeypatch.setattr(voice_router, "bhashini_tts", lambda text, lang: None)

    async def fake_edge_none(text: str, lang: str = "en"):
        return None

    monkeypatch.setattr(voice_router, "synthesize_edge_tts_b64_async", fake_edge_none)

    class _OkPiper:
        def synthesize_wav_bytes(self, text: str, lang: str = "en"):
            return b"RIFFdemo"

    monkeypatch.setattr(voice_router, "get_piper_tts", lambda: _OkPiper())
    b64, mime = asyncio.run(voice_router._encode_tts_b64_and_mime_async("Hey friend!", "en"))
    assert b64 is not None
    assert mime == "audio/wav"


def test_greeting_never_outputs_zero_days_and_sounds_friendly():
    dossier = {
        "patient_name": "Killo Raju",
        "has_active_case": True,
        "species": "P. falciparum",
        "pq_progress": "0/0 days",
    }
    for lang in ("en", "te", "hi"):
        g = build_empathetic_greeting(dossier, lang=lang)
        assert "0/0" not in g["greeting"]
        assert "Killo" in g["greeting"]
        assert g["spoken_text"] == g["greeting"]


def test_humanize_text_for_speech_expands_clinical_terms():
    cleaned = humanize_text_for_speech("P. falciparum (0/0 days) at PHC via RDT", "en")
    assert "Plasmodium falciparum" in cleaned
    assert "Primary Health Centre" in cleaned
    assert "rapid malaria test" in cleaned
    assert "0/0" not in cleaned


def test_friendly_conversational_intents_and_off_topic_guard():
    from app import rag_engine

    for q in ("thanks", "I'm feeling scared", "what should I eat", "I have fever"):
        data = rag_engine.answer_query(q, db=None, lang_code="en", role="citizen")
        assert data["intent"] != "off_topic_redirect", f"Unexpected redirect for {q}"
        assert (data.get("spoken_text") or "").strip()

    off = rag_engine.answer_query("What is the capital of France?", db=None, lang_code="en", role="citizen")
    assert off["intent"] == "off_topic_redirect"


def test_negation_aware_language_switch_and_tenglish_hinglish_tanglish():
    from app import rag_engine

    sw_te = rag_engine.answer_query("Hey talk in Telugu", db=None, lang_code="en", role="citizen")
    assert sw_te["intent"] == "language_switch"
    assert sw_te["client_action"]["lang_code"] == "te"
    assert sw_te["lang_code"] == "te"
    assert "తెలుగు" in sw_te["spoken_text"]

    sw_neg = rag_engine.answer_query(
        "No, no, no, please don't talk in Telugu, talk in Hindi",
        db=None,
        lang_code="te",
        role="citizen",
    )
    assert sw_neg["intent"] == "language_switch"
    assert sw_neg["client_action"]["lang_code"] == "hi"
    assert sw_neg["lang_code"] == "hi"
    assert "हिंदी" in sw_neg["spoken_text"]

    for q, exp_lang in (
        ("telugu lo matladu", "te"),
        ("hindi mein baat karo", "hi"),
        ("talk in tanglish", "ta"),
        ("talk in hinglish", "hi"),
        ("talk in english", "en"),
    ):
        res = rag_engine.answer_query(q, db=None, lang_code="en", role="citizen")
        assert res["intent"] == "language_switch", f"Expected language_switch for {q}"
        assert res["client_action"]["lang_code"] == exp_lang

    te_fever = rag_engine.answer_query("naaku jwaram undi", db=None, lang_code="en", role="citizen")
    assert te_fever["intent"] == "report_fever"
    assert te_fever["lang_code"] == "te"

    hi_fever = rag_engine.answer_query("mujhe bukhar hai", db=None, lang_code="en", role="citizen")
    assert hi_fever["intent"] == "report_fever"
    assert hi_fever["lang_code"] == "hi"

    ta_fever = rag_engine.answer_query("enakku kaichal irukku", db=None, lang_code="en", role="citizen")
    assert ta_fever["intent"] == "report_fever"
    assert ta_fever["lang_code"] == "ta"


def test_exact_app_user_name_and_medication_safety_instruction():
    from app.gemini_live_voice import (
        _build_malaria_system_instruction,
        build_empathetic_greeting,
        build_patient_dossier,
    )

    dossier = build_patient_dossier(db=None, abha_id=None, patient_name="Likhita")
    assert dossier["patient_name"] == "Likhita"
    assert "Raju" not in dossier["summary_text"]

    g_te = build_empathetic_greeting(dossier, lang="te")
    assert "Likhita" in g_te["greeting"]
    assert "Raju" not in g_te["greeting"]

    killo_dossier = build_patient_dossier(db=None, abha_id=None, patient_name="Killo Raju")
    g_en = build_empathetic_greeting(killo_dossier, lang="en")
    assert "Killo Raju" in g_en["greeting"]

    inst = _build_malaria_system_instruction(dossier, lang="te")
    assert 'LOGGED-IN APP USER NAME: "Likhita"' in inst
    assert "Dolo 650" in inst
    assert "azithromycin" in inst
