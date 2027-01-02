"""Sovereign on-device Qwen2.5-0.5B-Instruct GGUF wrapper with empathetic SFT conditioning.

Uses llama-cpp-python (CPU Q4_K_M, n_ctx=1536, n_threads=2) with lazy loading
and graceful fallback to None when GGUF or llama_cpp is unavailable (e.g. unit tests).
"""

from __future__ import annotations

import json
import logging
import re
import threading
from pathlib import Path
from typing import Any

from app.neural_voice_service import normalize_lang, resolve_models_dir

logger = logging.getLogger(__name__)

LLM_FILENAME = "qwen2.5-0.5b-instruct-q4_k_m.gguf"

_LLM_LOCK = threading.Lock()
_LLM_INSTANCE: Any | None = None
_LLM_LOAD_ATTEMPTED = False
_LLAMA_IMPORT_OK: bool | None = None
_EXEMPLAR_INDEX_CACHE: dict[str, Any] | None = None


def _can_import_llama_cpp() -> bool:
    global _LLAMA_IMPORT_OK
    if _LLAMA_IMPORT_OK is None:
        try:
            from llama_cpp import Llama  # noqa: F401

            _LLAMA_IMPORT_OK = True
        except Exception:
            _LLAMA_IMPORT_OK = False
    return _LLAMA_IMPORT_OK


def _resolve_gguf_path() -> Path:
    return resolve_models_dir() / "llm" / LLM_FILENAME


def _load_exemplar_index() -> dict[str, Any]:
    global _EXEMPLAR_INDEX_CACHE
    if _EXEMPLAR_INDEX_CACHE is not None:
        return _EXEMPLAR_INDEX_CACHE
    idx_path = Path(__file__).resolve().parents[1] / "training" / "wired_exemplar_index.json"
    if idx_path.exists():
        try:
            _EXEMPLAR_INDEX_CACHE = json.loads(idx_path.read_text(encoding="utf-8"))
            return _EXEMPLAR_INDEX_CACHE
        except Exception as exc:
            logger.warning("Could not load wired_exemplar_index.json: %s", exc)
    _EXEMPLAR_INDEX_CACHE = {"by_lang": {}, "by_tag": {}, "records": {}}
    return _EXEMPLAR_INDEX_CACHE


def _get_llama() -> Any | None:
    global _LLM_INSTANCE, _LLM_LOAD_ATTEMPTED
    if not _can_import_llama_cpp():
        return None
    gguf_path = _resolve_gguf_path()
    if not gguf_path.exists() or gguf_path.stat().st_size < 1_000_000:
        return None

    with _LLM_LOCK:
        if _LLM_INSTANCE is not None:
            return _LLM_INSTANCE
        if _LLM_LOAD_ATTEMPTED:
            return None
        _LLM_LOAD_ATTEMPTED = True
        try:
            from llama_cpp import Llama

            _LLM_INSTANCE = Llama(
                model_path=str(gguf_path),
                n_ctx=1536,
                n_threads=2,
                verbose=False,
            )
            return _LLM_INSTANCE
        except Exception as exc:
            logger.warning("Failed to load Qwen GGUF model at %s: %s", gguf_path, exc)
            _LLM_INSTANCE = None
            return None


def _select_exemplars(query: str, lang: str, intent: str, max_examples: int = 2) -> list[dict[str, Any]]:
    idx = _load_exemplar_index()
    records: dict[str, dict[str, Any]] = idx.get("records", {})
    if not records:
        return []

    norm_lang = normalize_lang(lang)
    if norm_lang not in {"en", "te", "hi"}:
        norm_lang = "en"

    q_lower = query.lower()
    by_tag: dict[str, list[str]] = idx.get("by_tag", {})
    candidate_ids: list[str] = []

    for tag, rids in by_tag.items():
        if tag in q_lower:
            candidate_ids.extend(rids)

    # Add language-matched bedside exemplars
    for rid in idx.get("by_lang", {}).get(norm_lang, []):
        if rid.startswith("bedside_"):
            candidate_ids.append(rid)

    scored: list[tuple[int, dict[str, Any]]] = []
    seen: set[str] = set()
    for rid in candidate_ids:
        if rid in seen or rid not in records:
            continue
        seen.add(rid)
        rec = records[rid]
        score = 0
        if rec.get("lang") == norm_lang:
            score += 4
        if rec.get("is_bedside"):
            score += 3
        if rec.get("intent") == intent:
            score += 2
        scored.append((score, rec))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:max_examples]]


def _sanitize_bedside_prose(text: str) -> str:
    """Ensure clean, warm human bedside dialogue without markdown bullets or AI disclaimers."""
    cleaned = text.strip()
    cleaned = re.sub(r"(?i)\bas an ai(?: language model)?[,\s]*", "", cleaned)
    cleaned = re.sub(r"(?i)\bi am an ai[^.]*\.\s*", "", cleaned)
    lines: list[str] = []
    for raw in cleaned.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"^[-*•]\s+", "", line)
        line = re.sub(r"^\d+\.\s+", "", line)
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
        lines.append(line)
    out = re.sub(r"\s{2,}", " ", " ".join(lines)).strip()
    return out


def generate_empathetic_reply(
    user_query: str,
    lang: str = "en",
    retrieved_chunks: list[dict[str, Any]] | None = None,
    clinical_metrics: dict[str, Any] | None = None,
    history: list[dict[str, str]] | None = None,
    intent: str = "clinical_qa",
) -> dict[str, Any] | None:
    """Generate warm, grounded bedside dialogue via Qwen2.5-0.5B-Instruct GGUF, or None."""
    llm = _get_llama()
    if llm is None:
        return None

    norm_lang = normalize_lang(lang)
    lang_label = {"te": "Telugu", "hi": "Hindi", "en": "English"}.get(norm_lang, "English")
    exemplars = _select_exemplars(user_query, norm_lang, intent, max_examples=1)

    snippets: list[str] = []
    for ch in (retrieved_chunks or [])[:3]:
        snip = str(ch.get("snippet") or ch.get("text") or "").strip()
        if snip:
            snippets.append(snip[:260])

    metrics_str = ""
    if clinical_metrics:
        risk = clinical_metrics.get("risk_level", "Low")
        species = clinical_metrics.get("species_status", "Unknown")
        metrics_str = f"Risk={risk}, Species={species}."

    sys_prompt = (
        f"You are a warm, empathetic Indian PHC health worker speaking to a patient in {lang_label}. "
        "Acknowledge any fever, pain, or worry gently. Use plain spoken sentences with NO markdown bullets, "
        "NO headings, and NEVER say 'As an AI'. Ground every medical fact strictly in the provided ICMR/NCVBDC context."
    )

    prompt_parts = [f"<|im_start|>system\n{sys_prompt}<|im_end|>"]
    for ex in exemplars:
        prompt_parts.append(f"<|im_start|>user\n{ex['user']}<|im_end|>")
        prompt_parts.append(f"<|im_start|>assistant\n{ex['assistant']}<|im_end|>")

    if history:
        for turn in history[-2:]:
            role = "user" if turn.get("role") == "user" else "assistant"
            content = str(turn.get("content") or "").strip()
            if content:
                prompt_parts.append(f"<|im_start|>{role}\n{content[:240]}<|im_end|>")

    context_block = " ".join(snippets)
    user_block = (
        f"Clinical context: {metrics_str} {context_block}\n"
        f"Patient ({lang_label}): {user_query}"
    ).strip()
    prompt_parts.append(f"<|im_start|>user\n{user_block}<|im_end|>\n<|im_start|>assistant\n")
    prompt = "\n".join(prompt_parts)

    try:
        output = llm(
            prompt,
            max_tokens=160,
            temperature=0.35,
            top_p=0.9,
            stop=["<|im_end|>", "<|endoftext|>"],
        )
        raw_text = output["choices"][0]["text"] if output and output.get("choices") else ""
        reply = _sanitize_bedside_prose(raw_text)
        if not reply or len(reply) < 8:
            return None
        spoken = reply[:260]
        if len(reply) > 260:
            cut = reply.rfind(".", 0, 260)
            spoken = reply[: cut + 1] if cut > 100 else reply[:257].rstrip() + "..."
        return {
            "reply": reply,
            "spoken_text": spoken,
            "model": "Qwen2.5-0.5B-Instruct-Q4_K_M",
            "exemplars_used": [ex["id"] for ex in exemplars],
        }
    except Exception as exc:
        logger.warning("Qwen SLM generation failed: %s", exc)
        return None


def get_llm_status() -> dict[str, Any]:
    """Return readiness status for the sovereign Qwen2.5-0.5B-Instruct GGUF SLM."""
    gguf_path = _resolve_gguf_path()
    return {
        "package_installed": _can_import_llama_cpp(),
        "gguf_present": gguf_path.exists() and gguf_path.stat().st_size > 1_000_000,
        "loaded": _LLM_INSTANCE is not None,
        "model_id": "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        "filename": LLM_FILENAME,
    }
