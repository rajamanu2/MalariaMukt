"""Automated RAG Context Rendering & Clinical Safety Harness Test Suite."""

from __future__ import annotations

from app import rag_engine, rag_harness
from app.gemini_live_voice import _build_malaria_system_instruction, _execute_malaria_tool


def test_expanded_medication_safety_kb_indexed_in_rag():
    rag_engine._INDEX_CACHE = None
    status = rag_harness.get_rag_harness_status()
    assert status["status"] == "ready"
    assert status["total_documents"] >= 20
    assert status["total_chunks"] >= 50
    assert status["medication_safety_kb_loaded"] is True


def test_rag_harness_context_rendering_and_medication_safety():
    out = rag_harness.execute_voice_rag_tool(
        query="Because of fever I took paracetamol and azithromycin tablets on my own, should I take Dolo 650?",
        db=None,
        abha_id=None,
        patient_name="Likhita",
        lang_code="en",
    )
    rendered = out["rendered_context"]
    assert "<GROUNDED_ANSWER>" in rendered
    assert "<SAFETY_CONSTRAINTS>" in rendered
    assert any("Dolo 650" in c for c in out["safety_constraints"])
    assert any("azithromycin" in c.lower() for c in out["safety_constraints"])
    assert out["harness"]["safety_passed"] is True
    assert out["harness"]["chunks_retrieved"] >= 1


def test_rag_harness_verifier_catches_unsafe_answers():
    bad_dolo = rag_harness.verify_clinical_harness(
        query="I already took paracetamol for fever",
        answer="You should take Dolo 650 right now.",
    )
    assert bad_dolo["safety_passed"] is False
    assert "paracetamol_double_dose_risk" in bad_dolo["violations"]

    bad_slop = rag_harness.verify_clinical_harness(
        query="Summarize my report",
        answer="[KB: test.md] ???? IMG_12345678",
    )
    assert bad_slop["safety_passed"] is False
    assert "ai_slop_artifact_detected" in bad_slop["violations"]

    bad_preg = rag_harness.verify_clinical_harness(
        query="I am pregnant with P. vivax malaria",
        answer="Take Chloroquine and Primaquine.",
        prescription={"applicable": True, "regimen": "Chloroquine + Primaquine 14 days"},
    )
    assert bad_preg["safety_passed"] is False
    assert "primaquine_contraindication_violation" in bad_preg["violations"]


def test_gemini_live_tool_search_malaria_rag_and_switch_language():
    dossier = {"patient_name": "Killo Raju", "abha_id": "91-2814-6620-1104", "summary_text": "Patient: Killo Raju"}
    rag_res, action = _execute_malaria_tool(
        "search_malaria_rag",
        {"query": "What is ICMR treatment for Plasmodium vivax?"},
        dossier,
        db_factory=None,
        lang_code="en",
    )
    assert action is None
    assert "<GROUNDED_ANSWER>" in rag_res["rendered_context"]
    assert rag_res["harness"]["safety_passed"] is True

    sw_res, sw_action = _execute_malaria_tool(
        "switch_language",
        {"lang_code": "te"},
        dossier,
        db_factory=None,
        lang_code="en",
    )
    assert sw_res["lang_code"] == "te"
    assert sw_action == {"type": "SWITCH_LANGUAGE", "lang_code": "te", "target": "te"}


def test_gemini_live_system_instruction_includes_preloaded_kb_and_rag_rule():
    from app.gemini_live_voice import _is_intentional_user_barge_in

    dossier = {"patient_name": "Killo Raju", "rendered_context": "<USER_PROFILE>\nName: Killo Raju\n</USER_PROFILE>"}
    inst = _build_malaria_system_instruction(dossier, "te")
    assert "PRE-RENDERED CLINICAL KNOWLEDGE BASE:" in inst
    assert "search_malaria_rag" in inst
    assert "NEVER repeat the greeting after Turn 1" in inst
    assert "BARGE-IN & CONTINUE:" in inst
    assert "toggle_theme" in inst

    # Echo-proof barge-in guard checks
    assert _is_intentional_user_barge_in("uh", "Taking multiple tablets is not safe") is False
    assert _is_intentional_user_barge_in("multiple tablets", "Taking multiple tablets is not safe") is False
    assert _is_intentional_user_barge_in("wait", "Taking multiple tablets is not safe") is True
    assert _is_intentional_user_barge_in("aagu", "మీ ఆరోగ్యం గురించి") is True
    assert _is_intentional_user_barge_in("open my health vault", "How are you feeling right now?") is True

    theme_res, theme_action = _execute_malaria_tool("toggle_theme", {"mode": "dark"}, dossier)
    assert theme_res["mode"] == "dark"
    assert theme_action == {"type": "TOGGLE_THEME", "target": "dark"}


def test_live_genai_client_cached_and_vad_config_tuned():
    from app import gemini_live_voice

    gemini_live_voice._LIVE_GENAI_CLIENTS.clear()
    created_calls: list[dict] = []

    class _FakeGenAI:
        class Client:
            def __init__(self, **kwargs):
                created_calls.append(kwargs)

    c1 = gemini_live_voice._get_live_genai_client(_FakeGenAI, False, "k-live-1")
    c2 = gemini_live_voice._get_live_genai_client(_FakeGenAI, False, "k-live-1")
    c3 = gemini_live_voice._get_live_genai_client(_FakeGenAI, True, "k-live-1")
    assert c1 is c2
    assert c1 is not c3
    assert len(created_calls) == 2
    assert created_calls[0] == {"api_key": "k-live-1", "http_options": {"api_version": "v1beta"}}
    assert created_calls[1] == {"vertexai": True, "api_key": "k-live-1"}

    cfg_25 = gemini_live_voice._build_live_connect_config(
        "sys", "Aoede", "gemini-2.5-flash-native-audio-latest"
    )
    assert cfg_25["thinking_config"] == {"thinking_budget": 0}
    assert cfg_25["speech_config"]["voice_config"]["prebuilt_voice_config"]["voice_name"] == "Aoede"
    vad = cfg_25["realtime_input_config"]["automatic_activity_detection"]
    assert vad["silence_duration_ms"] == 220
    assert vad["prefix_padding_ms"] == 60
    assert vad["end_of_speech_sensitivity"] == "END_SENSITIVITY_HIGH"
    assert vad["start_of_speech_sensitivity"] == "START_SENSITIVITY_LOW"

    cfg_20 = gemini_live_voice._build_live_connect_config("sys", "Aoede", "gemini-2.0-flash-live-001")
    assert "thinking_config" not in cfg_20


def test_dossier_30s_in_memory_cache_avoids_db_on_reconnect(monkeypatch):
    from app import gemini_live_voice

    gemini_live_voice._DOSSIER_CACHE.clear()
    db_opens = 0
    now_val = [100.0]

    class _FakeDB:
        def close(self):
            pass

    def _fake_db_factory():
        nonlocal db_opens
        db_opens += 1
        return _FakeDB()

    def _fake_build(db, abha_id, patient_name, **kwargs):
        return {
            "abha_id": abha_id or "",
            "patient_name": patient_name or "Friend",
            "has_active_case": False,
            "summary_text": f"Patient {patient_name}",
            "rendered_context": f"<USER_PROFILE>\nName: {patient_name}\n</USER_PROFILE>",
        }

    monkeypatch.setattr(gemini_live_voice, "build_patient_dossier", _fake_build)
    monkeypatch.setattr(gemini_live_voice.time, "monotonic", lambda: now_val[0])

    d1 = gemini_live_voice._load_dossier_cached(_fake_db_factory, "91-1111", "Likhita")
    d2 = gemini_live_voice._load_dossier_cached(_fake_db_factory, "91-1111", "Likhita")
    assert db_opens == 1
    assert d1 == d2
    assert d1 is not d2  # shallow copy protects cache from mutation

    # Different key hits DB
    gemini_live_voice._load_dossier_cached(_fake_db_factory, "91-2222", "Ravi")
    assert db_opens == 2

    # After 31s TTL expiry, re-queries DB
    now_val[0] = 131.5
    gemini_live_voice._load_dossier_cached(_fake_db_factory, "91-1111", "Likhita")
    assert db_opens == 3


def test_ws_voice_live_binary_fast_path_and_inline_tools(monkeypatch):
    import asyncio
    import base64
    import struct
    import sys
    from types import ModuleType, SimpleNamespace

    from fastapi.testclient import TestClient

    from app import gemini_live_voice
    from app.config import settings
    from app.main import app

    gemini_live_voice._LIVE_GENAI_CLIENTS.clear()
    gemini_live_voice._CONSECUTIVE_FAILURES = 0
    gemini_live_voice._CIRCUIT_OPEN_UNTIL = 0.0
    monkeypatch.setattr(settings, "gemini_api_key", "fake-live-key")
    monkeypatch.setattr(settings, "gemini_api_keys", "")
    monkeypatch.setattr(settings, "use_vertex_ai", "false")

    pcm_in_16k = struct.pack("<320h", *([1200] * 320))  # 640B (20ms) 16kHz PCM16 with speech energy
    pcm_out_24k = b"\x01\x02\x03\x04" * 240  # 960B (20ms) 24kHz PCM16

    sent_inputs: list[dict] = []
    tool_responses_sent: list[list] = []
    to_thread_calls: list[str] = []

    orig_to_thread = asyncio.to_thread

    async def _spy_to_thread(func, /, *args, **kwargs):
        to_thread_calls.append(getattr(func, "__name__", str(func)))
        return await orig_to_thread(func, *args, **kwargs)

    monkeypatch.setattr(gemini_live_voice.asyncio, "to_thread", _spy_to_thread)

    class _FakeLiveSession:
        def __init__(self):
            self._queue: asyncio.Queue = asyncio.Queue()
            self._audio_chunks_received = 0

        async def send_realtime_input(self, **kwargs):
            sent_inputs.append(kwargs)
            if "audio" in kwargs:
                self._audio_chunks_received += 1
                if self._audio_chunks_received == 1:
                    # Emit an inline UI tool call + 24kHz PCM16 audio chunk + turn_complete
                    fc = SimpleNamespace(name="navigate_app", id="call-1", args={"target": "vault"})
                    await self._queue.put(
                        SimpleNamespace(
                            server_content=None,
                            tool_call=SimpleNamespace(function_calls=[fc]),
                        )
                    )
                    audio_part = SimpleNamespace(inline_data=SimpleNamespace(data=pcm_out_24k))
                    sc = SimpleNamespace(
                        interrupted=False,
                        input_transcription=None,
                        output_transcription=None,
                        model_turn=SimpleNamespace(parts=[audio_part]),
                        turn_complete=True,
                    )
                    await self._queue.put(SimpleNamespace(server_content=sc, tool_call=None))

        async def send_tool_response(self, *, function_responses):
            tool_responses_sent.append(function_responses)

        async def receive(self):
            while True:
                item = await self._queue.get()
                yield item

    class _FakeCM:
        async def __aenter__(self):
            return _FakeLiveSession()

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class _FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.aio = SimpleNamespace(
                live=SimpleNamespace(connect=lambda **c_kwargs: _FakeCM())
            )

    class _FakeBlob:
        def __init__(self, *, data: bytes, mime_type: str):
            self.data = data
            self.mime_type = mime_type

    class _FakeFnResp:
        def __init__(self, *, name: str, id: str, response: dict):
            self.name = name
            self.id = id
            self.response = response

    fake_types = ModuleType("google.genai.types")
    fake_types.Blob = _FakeBlob
    fake_types.FunctionResponse = _FakeFnResp
    fake_genai = ModuleType("google.genai")
    fake_genai.Client = _FakeClient
    fake_genai.types = fake_types
    fake_google = ModuleType("google")
    fake_google.genai = fake_genai

    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", fake_types)

    # 1) Binary mode (?binary=1): raw PCM16 binary frames in & out + JSON control frames
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live?abha_id=91-2814-6620-1104&lang=te&binary=1") as ws:
            status = ws.receive_json()
            assert status["type"] == "status"
            assert status["mode"] == "GEMINI_LIVE"
            assert status["binary_audio"] is True

            ws.send_json({"type": "ping"})
            assert ws.receive_json() == {"type": "pong"}

            ws.send_bytes(pcm_in_16k)

            action_msg = ws.receive_json()
            assert action_msg == {
                "type": "client_action",
                "client_action": {"type": "NAVIGATE", "target": "vault"},
            }
            lat_msg = ws.receive_json()
            assert lat_msg["type"] == "latency"
            assert isinstance(lat_msg["ttfa_ms"], int)

            out_bytes = ws.receive_bytes()
            assert out_bytes == pcm_out_24k

            tc_msg = ws.receive_json()
            assert tc_msg["type"] == "turn_complete"

    # Verify raw binary audio reached Gemini Live directly without Base64
    audio_sends = [s["audio"] for s in sent_inputs if "audio" in s]
    assert len(audio_sends) == 1
    assert audio_sends[0].data == pcm_in_16k
    assert audio_sends[0].mime_type == "audio/pcm;rate=16000"
    # Verify navigate_app executed inline (never scheduled on asyncio.to_thread)
    assert "_execute_malaria_tool" not in to_thread_calls
    assert len(tool_responses_sent) == 1
    assert tool_responses_sent[0][0].name == "navigate_app"
    assert tool_responses_sent[0][0].response == {"result": {"navigated": "vault"}}

    # 2) Legacy JSON mode (binary omitted): JSON audio_chunk in & JSON audio_out out
    sent_inputs.clear()
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live?abha_id=91-2814-6620-1104&lang=te") as ws:
            status = ws.receive_json()
            assert status["type"] == "status"
            assert status["mode"] == "GEMINI_LIVE"
            assert status["binary_audio"] is False

            ws.send_json(
                {
                    "type": "audio_chunk",
                    "data": base64.b64encode(pcm_in_16k).decode("ascii"),
                    "speaking": True,
                }
            )
            action_msg = ws.receive_json()
            assert action_msg["type"] == "client_action"
            lat_msg = ws.receive_json()
            assert lat_msg["type"] == "latency"
            audio_out_msg = ws.receive_json()
            assert audio_out_msg["type"] == "audio_out"
            assert base64.b64decode(audio_out_msg["data"]) == pcm_out_24k
            tc_msg = ws.receive_json()
            assert tc_msg["type"] == "turn_complete"

    # 3) Workflow fallback mode with ?binary=1 ignores stray binary frames without crashing
    monkeypatch.setattr(settings, "gemini_api_key", "")
    with TestClient(app) as client:
        with client.websocket_connect("/api/voice/live?abha_id=91-2814-6620-1104&lang=te&binary=1") as ws:
            status = ws.receive_json()
            assert status["mode"] == "WORKFLOW_ENGINE"
            assert status["binary_audio"] is True
            assert ws.receive_json()["type"] == "workflow_reply"
            assert ws.receive_json()["type"] == "turn_complete"
            ws.send_bytes(pcm_in_16k)
            ws.send_json({"type": "ping"})
            assert ws.receive_json() == {"type": "pong"}


def test_hierarchical_voice_scoping_phc_dmho_asha_and_citizen():
    from app.gemini_live_voice import (
        _build_gemini_tools,
        _build_malaria_system_instruction,
        _execute_malaria_tool,
        build_empathetic_greeting,
        build_patient_dossier,
    )

    # 1) PHC Medical Officer (L6 — Paderu PHC)
    phc_dossier = build_patient_dossier(
        None,
        "HPR-AP-ASR-MO-012",
        "Dr. K. Venkata Rao (MO, Paderu PHC)",
        role="phc_mo",
        level=6,
        district="Alluri Sitharama Raju",
        block="Paderu",
    )
    assert phc_dossier["role"] == "phc_mo"
    assert phc_dossier["level"] == 6
    assert "Paderu PHC" in phc_dossier["jurisdiction"]
    phc_greet = build_empathetic_greeting(phc_dossier, "en")
    assert "Dr. K. Venkata Rao" in phc_greet["greeting"]
    assert "Paderu PHC" in phc_greet["greeting"]
    assert "how are you feeling" not in phc_greet["greeting"].lower()
    phc_inst = _build_malaria_system_instruction(phc_dossier, "en")
    assert "STRICT HIERARCHY & ROLE SCOPING" in phc_inst
    assert "Medical Officer (PHC MO)" in phc_inst
    assert "Paderu PHC" in phc_inst
    assert "NEVER speak to this officer like a sick patient" in phc_inst

    # 2) DM&HO (L8 — District Head, ASR District)
    dmho_dossier = build_patient_dossier(
        None,
        "NIC-AP-DMHO-ASR-01",
        "Dr. R. Subba Rao (DM&HO, ASR District)",
        role="dmho",
        level=8,
        district="Alluri Sitharama Raju",
        block="All Blocks (ASR)",
    )
    assert dmho_dossier["role"] == "dmho"
    assert dmho_dossier["level"] == 8
    assert "Alluri Sitharama Raju District" in dmho_dossier["jurisdiction"]
    dmho_greet_te = build_empathetic_greeting(dmho_dossier, "te")
    assert "Dr. R. Subba Rao" in dmho_greet_te["greeting"]
    assert "ఎస్కలేషన్లు" in dmho_greet_te["greeting"]
    dmho_inst = _build_malaria_system_instruction(dmho_dossier, "te")
    assert "DM&HO" in dmho_inst
    assert "Level 8 — District Head" in dmho_inst

    # 3) ASHA (L1 — Village / Habitation)
    asha_dossier = build_patient_dossier(
        None,
        "HPR-AP-ASR-ASHA-101",
        "ASHA Satyavati (Chintalaveedhi, Paderu)",
        role="asha",
        level=1,
        district="Alluri Sitharama Raju",
        block="Paderu",
        sub_center="Chintalaveedhi SC",
    )
    assert asha_dossier["role"] == "asha"
    assert asha_dossier["level"] == 1
    asha_greet = build_empathetic_greeting(asha_dossier, "en")
    assert "field tasks pending" in asha_greet["greeting"]

    # 4) Role-scoped tool lists: staff gets operational tools, NOT citizen vault/dose tools
    staff_tool_names = {d["name"] for d in _build_gemini_tools("dmho")[0]["function_declarations"]}
    citizen_tool_names = {d["name"] for d in _build_gemini_tools("citizen")[0]["function_declarations"]}
    assert "get_hierarchy_briefing" in staff_tool_names
    assert "open_vault_upload" not in staff_tool_names
    assert "log_dose_taken" not in staff_tool_names
    assert "open_vault_upload" in citizen_tool_names
    assert "get_hierarchy_briefing" not in citizen_tool_names

    # 5) Staff navigation tool supports staff modules (escalations, district_review, analytics, stock)
    res, act = _execute_malaria_tool("navigate_app", {"target": "escalations"}, dmho_dossier)
    assert res["navigated"] == "escalations"
    assert act == {"type": "NAVIGATE", "target": "escalations"}
    brief_res, brief_act = _execute_malaria_tool("get_hierarchy_briefing", {"focus": "escalations"}, dmho_dossier)
    assert brief_act is None
    assert brief_res["jurisdiction"] == "Alluri Sitharama Raju District"

