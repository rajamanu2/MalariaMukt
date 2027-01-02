"""Tests for clean, fast, human-readable /api/chat RAG responses and garbled LLM filtering."""

from __future__ import annotations

import re
import time
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.langgraph_agent import _strip_ai_slop, _try_neural_llm_reply
from app.main import app

client = TestClient(app)


def _assert_clean_text(text: str) -> None:
    assert text and text.strip(), "Expected non-empty response text"
    assert "????" not in text, f"Found garbled '????' in: {text!r}"
    assert "[KB:" not in text and "[kb:" not in text.lower(), f"Found raw '[KB:' citation in: {text!r}"
    assert "**" not in text, f"Found raw markdown '**' in: {text!r}"
    assert "`" not in text, f"Found raw backtick '`' in: {text!r}"
    assert not re.search(
        r"IMG_[0-9a-fA-F]{6,}(?:-[0-9a-fA-F]+)*",
        text,
    ), f"Found raw UUID filename in: {text!r}"


def test_api_chat_summarize_uploaded_reports_en_and_te_clean_and_fast():
    """POST /api/chat for 'Summarize my uploaded reports' returns clean, warm, fast summaries in en and te."""
    for lang_code in ("en", "te"):
        t0 = time.perf_counter()
        resp = client.post(
            "/api/chat",
            json={
                "message": "Summarize my uploaded reports",
                "abha_id": "91-2814-6620-1104",
                "lang_code": lang_code,
            },
        )
        elapsed = time.perf_counter() - t0
        assert resp.status_code == 200, f"Unexpected status {resp.status_code}: {resp.text}"
        assert elapsed < 5.0, f"/api/chat ({lang_code}) took too long: {elapsed:.2f}s"

        data = resp.json()
        answer = data.get("answer", "")
        spoken = data.get("spoken_text", "")
        _assert_clean_text(answer)
        _assert_clean_text(spoken)

        if lang_code == "te":
            assert any("\u0c00" <= ch <= "\u0c7f" for ch in answer), f"Expected Telugu script in answer: {answer!r}"


def test_try_neural_llm_reply_gated_and_rejects_garbled_output(monkeypatch):
    """_try_neural_llm_reply is disabled by default and rejects '????' or >30% '?' mocked outputs."""
    from app import neural_llm

    called = {"count": 0}

    def fake_generate(**kwargs):
        called["count"] += 1
        return {"answer": "??????????"}

    monkeypatch.setattr(neural_llm, "generate_empathetic_reply", fake_generate)

    # Default (unset / false) should gate off without calling neural_llm
    monkeypatch.delenv("ENABLE_LOCAL_QWEN_CHAT", raising=False)
    res_off = _try_neural_llm_reply(
        query="Summarize my uploaded reports",
        lang="en",
        hits=[],
        risk_metrics={},
        history=[],
        intent="patient_summary",
    )
    assert res_off is None
    assert called["count"] == 0

    # When enabled, >3 consecutive '?' ('????') must be rejected
    monkeypatch.setenv("ENABLE_LOCAL_QWEN_CHAT", "true")
    res_garbled = _try_neural_llm_reply(
        query="Summarize my uploaded reports",
        lang="en",
        hits=[],
        risk_metrics={},
        history=[],
        intent="patient_summary",
    )
    assert res_garbled is None
    assert called["count"] == 1

    # >30% '?' ratio must also be rejected
    monkeypatch.setattr(neural_llm, "generate_empathetic_reply", lambda **kw: {"answer": "a?b?c?d?e?"})
    res_ratio = _try_neural_llm_reply(
        query="Summarize my uploaded reports",
        lang="en",
        hits=[],
        risk_metrics={},
        history=[],
        intent="patient_summary",
    )
    assert res_ratio is None

    # Clean output passes when explicitly enabled
    monkeypatch.setattr(
        neural_llm,
        "generate_empathetic_reply",
        lambda **kw: {"answer": "Your malaria report looks stable. Continue your prescribed doses."},
    )
    chunk = SimpleNamespace(text="Sample", file="guide.md", section="Summary")
    res_ok = _try_neural_llm_reply(
        query="Summarize my uploaded reports",
        lang="en",
        hits=[(chunk, 0.9)],
        risk_metrics={},
        history=[],
        intent="patient_summary",
    )
    assert res_ok is not None
    assert "stable" in res_ok["answer"]


def test_strip_ai_slop_removes_kb_markdown_uuid_and_garbled_qmarks():
    raw = (
        "**Patient Summary** (`IMG_ffb3a0e2-1234-5678-9abc-def012345678.jpg`): "
        "Lab values normal [KB: icmr/malaria_guidelines.md]. ????????"
    )
    cleaned = _strip_ai_slop(raw)
    _assert_clean_text(cleaned)
    assert "Patient Summary" in cleaned
    assert "Lab values normal" in cleaned
