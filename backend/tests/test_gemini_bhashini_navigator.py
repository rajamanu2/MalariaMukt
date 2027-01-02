"""Tests for scalable Gemini Live Voice API, Bhashini ULCA/Dhruva, patient dossier & Voice Navigator."""

from __future__ import annotations

import base64
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app import bhashini_service, gemini_live_voice, rag_engine
from app.config import settings
from app.main import app


def test_bhashini_pipeline_cache_and_asr_nmt_tts(monkeypatch):
    bhashini_service._PIPELINE_CACHE.clear()
    monkeypatch.setattr(settings, "bhashini_user_id", "test-user")
    monkeypatch.setattr(settings, "bhashini_ulca_api_key", "test-ulca-key")
    monkeypatch.setattr(settings, "bhashini_inference_api_key", "test-inf-key")

    mock_client = MagicMock()

    def _fake_post(url, json=None, headers=None):
        resp = MagicMock()
        resp.status_code = 200
        if "getModelsPipeline" in url:
            resp.json.return_value = {
                "pipelineInferenceAPIEndPoint": {
                    "callbackUrl": "https://dhruva-api.bhashini.gov.in/services/inference/pipeline",
                    "inferenceApiKey": {"name": "Authorization", "value": "dhruva-token"},
                },
                "pipelineResponseConfig": [{"config": [{"serviceId": "ai4bharat/conformer-te"}]}],
            }
            return resp
        task_type = (json.get("pipelineTasks") or [{}])[0].get("taskType")
        if task_type == "asr":
            resp.json.return_value = {"pipelineResponse": [{"output": [{"source": "నాకు జ్వరం ఉంది"}]}]}
        elif task_type == "translation":
            resp.json.return_value = {"pipelineResponse": [{"output": [{"target": "నమస్తే"}]}]}
        elif task_type == "tts":
            wav_b64 = base64.b64encode(b"RIFF\x24\x00\x00\x00WAVEfmt ").decode("ascii")
            resp.json.return_value = {"pipelineResponse": [{"audio": [{"audioContent": wav_b64}]}]}
        return resp

    mock_client.post.side_effect = _fake_post
    monkeypatch.setattr(bhashini_service, "_get_http_client", lambda: mock_client)

    asr_txt = bhashini_service.bhashini_asr(b"RIFF\x24\x00\x00\x00WAVE", source_lang="te")
    assert asr_txt == "నాకు జ్వరం ఉంది"

    # Second ASR call in same language should reuse 1-hour cached pipeline config
    asr_txt2 = bhashini_service.bhashini_asr(b"RIFF\x24\x00\x00\x00WAVE", source_lang="te")
    assert asr_txt2 == "నాకు జ్వరం ఉంది"
    config_calls = [c for c in mock_client.post.call_args_list if "getModelsPipeline" in c.args[0]]
    assert len(config_calls) == 1

    tr = bhashini_service.bhashini_translate("Namaste", "en", "te")
    assert tr == "నమస్తే"

    tts_wav = bhashini_service.bhashini_tts("నమస్తే", target_lang="te")
    assert tts_wav is not None and tts_wav.startswith(b"RIFF")


def test_gemini_key_pool_rotation_and_circuit_breaker(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "key-primary")
    monkeypatch.setattr(settings, "gemini_api_keys", "key-a, key-b")
    gemini_live_voice._KEY_INDEX = 0
    pool = gemini_live_voice.get_gemini_api_key_pool()
    assert pool == ["key-a", "key-b", "key-primary"]

    rotated = [gemini_live_voice.next_gemini_api_key() for _ in range(4)]
    assert rotated == ["key-a", "key-b", "key-primary", "key-a"]

    gemini_live_voice._CONSECUTIVE_FAILURES = 0
    gemini_live_voice._CIRCUIT_OPEN_UNTIL = 0.0
    gemini_live_voice._record_gemini_failure()
    gemini_live_voice._record_gemini_failure()
    assert not gemini_live_voice._is_circuit_open()
    gemini_live_voice._record_gemini_failure()
    assert gemini_live_voice._is_circuit_open()
    gemini_live_voice._record_gemini_success()
    assert not gemini_live_voice._is_circuit_open()


def test_voice_greeting_and_patient_dossier_endpoints():
    with TestClient(app) as client:
        r_health = client.get("/api/voice/health")
        assert r_health.status_code == 200
        data_h = r_health.json()
        assert "gemini_voice" in data_h
        assert "bhashini" in data_h
        assert data_h["bhashini"]["supported_languages"] == 23

        for lc in ("en", "te", "hi", "ta"):
            r_greet = client.get(
                f"/api/voice/greeting?abha_id=91-2814-6620-1104&lang_code={lc}&include_audio=false"
            )
            assert r_greet.status_code == 200
            body = r_greet.json()
            assert body["lang_code"] == lc
            assert len(body["greeting"]) > 20
            assert "Killo" in body["greeting"] or body["patient_name"]


def test_full_voice_navigator_intents_and_health_only_guard():
    cases = [
        ("Upload my report", "en", "TRIGGER_VAULT_UPLOAD"),
        ("Open danger camera", "en", "START_DANGER_CAMERA"),
        ("Explain my result", "en", "EXPLAIN_MY_RESULT"),
        ("My profile", "en", "NAVIGATE"),
        ("Switch to Tamil", "en", "SWITCH_LANGUAGE"),
        ("గో బ్యాక్", "te", None),
        ("Go back", "en", "GO_BACK"),
        ("Took dose", "en", "LOG_DOSE"),
        ("నాకు జ్వరం", "te", "REPORT_FEVER"),
    ]
    for q, lang, expected_action in cases:
        res = rag_engine.answer_query(q, db=None, lang_code=lang, role="citizen")
        if expected_action:
            assert res["client_action"] is not None, f"Expected action for {q}"
            assert res["client_action"]["type"] == expected_action, f"Got {res['client_action']} for {q}"

    # Health-only guardrail for off-topic queries
    for off_q in (
        "Tell me today IPL cricket score",
        "What is the capital of France?",
        "Write a poem about cricket",
    ):
        off_res = rag_engine.answer_query(off_q, db=None, lang_code="en", role="citizen")
        assert off_res["intent"] == "off_topic_redirect", f"Expected off_topic_redirect for {off_q}"
        assert off_res["prescription"]["applicable"] is False
        assert "malaria" in off_res["spoken_text"].lower() or "health" in off_res["spoken_text"].lower()

    # Telugu distress ("నాకు అస్సలు ఒంట్లో బాలేదు") -> warm Telugu health response, never off-topic
    te_sick = rag_engine.answer_query("నాకు అస్సలు ఒంట్లో బాలేదు", db=None, lang_code="te", role="citizen")
    assert te_sick["intent"] == "report_fever"
    assert te_sick["client_action"]["type"] == "REPORT_FEVER"
    assert "జ్వరం" in te_sick["spoken_text"] or "బాధ" in te_sick["spoken_text"]

    # RAG tool execution wired to Gemini Live
    rag_tool_res, rag_action = gemini_live_voice._execute_malaria_tool(
        "search_malaria_rag",
        {"query": "What is P. vivax radical cure regimen?"},
        {"abha_id": "91-2814-6620-1104", "patient_name": "Killo Raju"},
    )
    assert rag_action is None
    assert "primaquine" in rag_tool_res["answer"].lower() or "chloroquine" in rag_tool_res["answer"].lower()


def test_whisper_direct_riff_wav_decode_bypasses_pyav():
    import io
    import wave

    from app.neural_voice_service import WhisperSTT

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 1600)
    pcm = WhisperSTT._decode_riff_wav_to_16k_mono(buf.getvalue())
    assert pcm is not None
    assert len(pcm) == 1600


def test_ws_voice_live_workflow_bridge_turn():
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live?abha_id=91-2814-6620-1104&lang=te") as ws:
            status_msg = ws.receive_json()
            assert status_msg["type"] == "status"
            greet_msg = ws.receive_json()
            assert greet_msg["type"] == "workflow_reply"
            assert len(greet_msg["spoken_text"]) > 15
            tc1 = ws.receive_json()
            assert tc1["type"] == "turn_complete"

            ws.send_json({"type": "ping"})
            pong = ws.receive_json()
            assert pong["type"] == "pong"

            ws.send_json({"type": "text_turn", "text": "Upload my report", "lang_code": "en"})
            tx = ws.receive_json()
            assert tx["type"] == "transcript"
            reply = ws.receive_json()
            assert reply["type"] == "workflow_reply"
            assert reply["client_action"]["type"] == "TRIGGER_VAULT_UPLOAD"
            tc2 = ws.receive_json()
            assert tc2["type"] == "turn_complete"
