"""Tests for Malaria Mukt Bharat v2.1.0: Flexible Natural Voice Intent Routing, Empathetic Bedside Tone, and HF Neural Voice Endpoints."""

from __future__ import annotations

import base64
import io
import struct
import wave
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.rag_engine import answer_query

client = TestClient(app)


def _make_wav_bytes(duration_sec: float = 0.25, sample_rate: int = 16000) -> bytes:
    """Generate a valid PCM WAV byte stream with proper RIFF/WAVE header."""
    buf = io.BytesIO()
    num_frames = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * num_frames, *([0] * num_frames)))
    return buf.getvalue()


@pytest.mark.parametrize(
    ("transcript", "lang", "expected_type", "expected_target"),
    [
        ("Health Vault", "en", "NAVIGATE", "vault"),
        ("my reports", "en", "NAVIGATE", "vault"),
        ("హెల్త్ వాల్ట్", "te", "NAVIGATE", "vault"),
        ("रिपोर्ट्स", "hi", "NAVIGATE", "vault"),
        ("Report danger", "en", "NAVIGATE", "hazards"),
        ("stagnant water", "en", "NAVIGATE", "hazards"),
        ("దోమలు", "te", "NAVIGATE", "hazards"),
        ("मच्छर", "hi", "NAVIGATE", "hazards"),
        ("home", "en", "NAVIGATE", "home"),
        ("హోమ్", "te", "NAVIGATE", "home"),
        ("records", "en", "NAVIGATE", "cases"),
        ("రికార్డులు", "te", "NAVIGATE", "cases"),
        ("ai chat", "en", "NAVIGATE", "chat"),
        ("took tablet", "en", "LOG_DOSE", None),
        ("మందు వేసుకున్నాను", "te", "LOG_DOSE", None),
        ("गोली खा ली", "hi", "LOG_DOSE", None),
        ("నాకు జ్వరం", "te", "REPORT_FEVER", None),
        ("बुखार है", "hi", "REPORT_FEVER", None),
        ("Back", "en", "GO_BACK", None),
        ("close", "en", "GO_BACK", None),
        ("వెనక్కి", "te", "GO_BACK", None),
        ("वापस", "hi", "GO_BACK", None),
        ("తెలుగు", "en", "SWITCH_LANGUAGE", None),
        ("switch language to hindi", "en", "SWITCH_LANGUAGE", None),
    ],
)
def test_natural_voice_intent_routing_no_open_prefix(
    transcript: str, lang: str, expected_type: str, expected_target: str | None
):
    """Short natural voice commands in EN/TE/HI route to client_action with polite spoken_text."""
    res = client.post(
        "/api/voice/command",
        json={"transcript": transcript, "lang_code": lang, "current_screen": "home"},
    )
    assert res.status_code == 200
    body = res.json()
    action = body.get("client_action")
    assert action is not None, f"Expected client_action for {transcript!r}, got None"
    assert action["type"] == expected_type
    if expected_target is not None:
        assert action.get("target") == expected_target
    if expected_type == "SWITCH_LANGUAGE":
        assert action.get("lang_code") in {"te", "hi", "en"}
    assert body.get("spoken_text") and len(body["spoken_text"].strip()) >= 6
    assert "**" not in body["spoken_text"]
    assert "##" not in body["spoken_text"]


def test_questions_not_hijacked_by_navigation():
    """Informational/prevention/symptom questions must NOT be misrouted as UI navigation."""
    db = SessionLocal()
    try:
        q_prev = answer_query("How to prevent mosquito breeding at home?", db=db, lang_code="en")
        assert q_prev["intent"] == "prevention"
        assert q_prev["client_action"] is None
        assert q_prev["prescription"]["applicable"] is False

        q_symp = answer_query("What causes high fever and chills in malaria?", db=db, lang_code="en")
        assert q_symp["intent"] == "clinical_qa"
        assert q_symp["client_action"] is None
    finally:
        db.close()


def test_empathetic_bedside_tone_and_zero_ai_slop():
    """Verify warm bedside acknowledgement in en/te/hi and zero markdown/AI-slop disclaimers."""
    db = SessionLocal()
    try:
        res_en = answer_query("I have high fever, chills, and body pain", db=db, lang_code="en")
        res_te = answer_query("నాకు జ్వరం మరియు ఒళ్ళు నొప్పులు ఉన్నాయి", db=db, lang_code="te")
        res_hi = answer_query("मुझे बुखार और ठंड लग रही है", db=db, lang_code="hi")

        for res in (res_en, res_te, res_hi):
            for field in (res["answer"], res["spoken_text"]):
                assert "**" not in field
                assert "##" not in field
                assert "- " not in field
                assert "as an ai" not in field.lower()
                assert "based on the context provided" not in field.lower()

        assert "understand" in res_en["answer"].lower() or "here to help" in res_en["answer"].lower()
        assert "నేను మీ బాధను అర్థం చేసుకోగలను" in res_te["answer"]
        assert "मैं आपकी तकलीफ समझ सकता हूँ" in res_hi["answer"]
    finally:
        db.close()


def test_qwen_slm_hook_and_fallback(monkeypatch):
    """Verify node_sovereign_voice_synth gates Qwen by default and strips slop when enabled."""
    db = SessionLocal()
    try:
        mock_reply = {
            "reply": "**I understand your worry.** As an AI, please rest and get an RDT test today.",
            "spoken_text": "I understand your worry. Please rest and get an RDT test today.",
            "model": "Qwen2.5-0.5B-Instruct-Q4_K_M",
        }
        monkeypatch.delenv("ENABLE_LOCAL_QWEN_CHAT", raising=False)
        with patch("app.neural_llm.generate_empathetic_reply", return_value=mock_reply):
            res_off = answer_query("What is P. vivax treatment?", db=db, lang_code="en")
            assert "rest and get an RDT test today" not in res_off["answer"]

        monkeypatch.setenv("ENABLE_LOCAL_QWEN_CHAT", "true")
        with patch("app.neural_llm.generate_empathetic_reply", return_value=mock_reply):
            res = answer_query("What is P. vivax treatment?", db=db, lang_code="en")
            assert "**" not in res["answer"]
            assert "as an ai" not in res["answer"].lower()
            assert "rest and get an RDT test today" in res["answer"]
    finally:
        db.close()


def test_negative_non_medical_navigation_have_zero_prescriptions():
    """Negative tests, non-medical uploads, prevention, and navigation turns must have applicable=False."""
    db = SessionLocal()
    try:
        for query in (
            "My malaria test is negative, no parasite seen",
            "Selfie photo unrelated to malaria",
            "Health Vault",
            "Report danger",
            "Back",
            "How can I prevent mosquito breeding?",
        ):
            res = answer_query(query, db=db, lang_code="en")
            assert res["prescription"]["applicable"] is False, f"Unexpected Rx for {query!r}"
            assert res["prescription"]["regimen"] == ""
            assert res["prescription"]["dosage_summary"] == ""
    finally:
        db.close()


def test_voice_health_and_tts_endpoints():
    """Verify GET /api/voice/health and POST /api/voice/tts (graceful 503 + mocked Piper WAV)."""
    h_res = client.get("/api/voice/health")
    assert h_res.status_code == 200
    h_body = h_res.json()
    assert h_body["status"] == "ok"
    assert h_body["external_api_key_required"] is False
    assert "piper_tts" in h_body
    assert "whisper_stt" in h_body
    assert "qwen_slm" in h_body

    # Graceful 503 when Bhashini, Edge-TTS, and Piper are all unavailable
    async def _no_edge(*args, **kwargs):
        return None

    mock_piper_off = MagicMock()
    mock_piper_off.synthesize_wav_bytes.return_value = None
    with (
        patch("app.routers.voice.bhashini_tts", return_value=None),
        patch("app.routers.voice.synthesize_edge_tts_b64_async", side_effect=_no_edge),
        patch("app.routers.voice.get_piper_tts", return_value=mock_piper_off),
    ):
        tts_503 = client.post("/api/voice/tts", json={"text": "Hello", "lang_code": "en"})
        assert tts_503.status_code == 503
        assert tts_503.json()["fallback"] == "web_speech_api"

    # Mocked Piper returning real WAV bytes when Edge-TTS is offline
    wav_bytes = _make_wav_bytes()
    mock_piper_on = MagicMock()
    mock_piper_on.synthesize_wav_bytes.return_value = wav_bytes
    with (
        patch("app.routers.voice.bhashini_tts", return_value=None),
        patch("app.routers.voice.synthesize_edge_tts_b64_async", side_effect=_no_edge),
        patch("app.routers.voice.get_piper_tts", return_value=mock_piper_on),
    ):
        tts_ok = client.post("/api/voice/tts", json={"text": "Namaste", "lang_code": "te"})
        assert tts_ok.status_code == 200
        assert tts_ok.headers["content-type"].startswith("audio/wav")
        assert tts_ok.content[:4] == b"RIFF"


def test_voice_audio_command_with_mocked_whisper_and_piper():
    """Verify POST /api/voice/audio-command with real WAV bytes and mocked WhisperSTT & PiperTTS."""
    wav_bytes = _make_wav_bytes()

    mock_stt = MagicMock()
    mock_stt.is_available.return_value = True
    mock_stt.transcribe_audio_bytes.return_value = "Health Vault"

    mock_piper = MagicMock()
    mock_piper.synthesize_wav_bytes.return_value = wav_bytes

    async def _no_edge(*args, **kwargs):
        return None

    with (
        patch("app.routers.voice.bhashini_tts", return_value=None),
        patch("app.routers.voice.synthesize_edge_tts_b64_async", side_effect=_no_edge),
        patch("app.routers.voice.get_whisper_stt", return_value=mock_stt),
        patch("app.routers.voice.get_piper_tts", return_value=mock_piper),
        patch("app.neural_llm.generate_empathetic_reply", return_value=None),
    ):
        res = client.post(
            "/api/voice/audio-command",
            data={"lang": "en", "role": "citizen", "current_screen": "home"},
            files={"audio": ("command.wav", wav_bytes, "audio/wav")},
        )

    assert res.status_code == 200
    body = res.json()
    assert body["transcript"] == "Health Vault"
    assert body["client_action"] == {"type": "NAVIGATE", "target": "vault"}
    assert body["prescription"]["applicable"] is False
    assert body["tts_mime"] == "audio/wav"
    assert body["tts_audio_b64"] is not None
    decoded = base64.b64decode(body["tts_audio_b64"])
    assert decoded[:4] == b"RIFF"
