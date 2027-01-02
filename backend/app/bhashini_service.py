"""MeitY Bhashini (ULCA / Dhruva) Pan-India Multilingual ASR/NMT/TTS + Indian Neural Edge-TTS."""

from __future__ import annotations

import asyncio
import base64
import re
import time
from collections import OrderedDict
from typing import Any

import httpx

from app.config import settings

try:
    import edge_tts
except ImportError:  # pragma: no cover
    edge_tts = None  # type: ignore

BHASHINI_PIPELINE_SEARCH_URL = (
    "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
)

# All 22 Scheduled Indian Languages + English
BHASHINI_SUPPORTED_LANGS: set[str] = {
    "te", "hi", "en", "ta", "kn", "ml", "mr", "bn", "gu", "or",
    "pa", "as", "ur", "sa", "ks", "kok", "mni", "ne", "sd", "brx",
    "doi", "mai", "sat",
}

_PIPELINE_CACHE: dict[tuple[str, str, str], tuple[float, dict[str, Any]]] = {}
_PIPELINE_CACHE_TTL_SEC = 3600.0  # 1 hour TTL for high-scale traffic

_EDGE_TTS_CACHE: OrderedDict[tuple[str, str], str] = OrderedDict()
_EDGE_TTS_CACHE_MAX = 96
_EDGE_TTS_COOLDOWN_UNTIL = 0.0

_HTTP_CLIENT: httpx.Client | None = None

_EDGE_VOICE_MAP: dict[str, str] = {
    "te": "te-IN-ShrutiNeural",
    "hi": "hi-IN-SwaraNeural",
    "ta": "ta-IN-PallaviNeural",
    "kn": "kn-IN-SapnaNeural",
    "ml": "ml-IN-SobhanaNeural",
    "mr": "mr-IN-AarohiNeural",
    "bn": "bn-IN-TanishaaNeural",
    "gu": "gu-IN-DhwaniNeural",
    "pa": "pa-IN-OjasNeural",
    "ur": "ur-IN-GulNeural",
    "en": "en-IN-NeerjaExpressiveNeural",
}


def _get_http_client() -> httpx.Client:
    global _HTTP_CLIENT
    if _HTTP_CLIENT is None:
        _HTTP_CLIENT = httpx.Client(
            timeout=httpx.Timeout(10.0, connect=4.0),
            limits=httpx.Limits(max_connections=80, max_keepalive_connections=20),
        )
    return _HTTP_CLIENT


def _norm_lang(lang: str | None) -> str:
    raw = (lang or "en").strip().lower().split("-")[0].split("_")[0]
    return raw if raw in BHASHINI_SUPPORTED_LANGS else "en"


def is_bhashini_configured() -> bool:
    return bool(
        settings.bhashini_user_id.strip()
        and (settings.bhashini_ulca_api_key.strip() or settings.bhashini_inference_api_key.strip())
    )


def get_pipeline_config(
    task_type: str,
    source_lang: str,
    target_lang: str = "en",
) -> dict[str, Any] | None:
    """Fetch & 1-hour-cache Bhashini ULCA pipeline config (callbackUrl, auth key, serviceId)."""
    if not is_bhashini_configured():
        return None

    src = _norm_lang(source_lang)
    tgt = _norm_lang(target_lang)
    cache_key = (task_type, src, tgt)
    now = time.monotonic()
    cached = _PIPELINE_CACHE.get(cache_key)
    if cached and (now - cached[0]) < _PIPELINE_CACHE_TTL_SEC:
        return cached[1]

    task_obj: dict[str, Any] = {
        "taskType": task_type,
        "config": {"language": {"sourceLanguage": src}},
    }
    if task_type == "translation":
        task_obj["config"]["language"]["targetLanguage"] = tgt

    payload = {
        "pipelineTasks": [task_obj],
        "pipelineRequestConfig": {
            "pipelineId": settings.bhashini_pipeline_id.strip() or "64392f96daac500b55c543cd"
        },
    }
    headers = {
        "userID": settings.bhashini_user_id.strip(),
        "ulcaApiKey": settings.bhashini_ulca_api_key.strip(),
        "Content-Type": "application/json",
    }

    try:
        resp = _get_http_client().post(BHASHINI_PIPELINE_SEARCH_URL, json=payload, headers=headers)
        if resp.status_code != 200:
            return None
        data = resp.json()
        ep = data.get("pipelineInferenceAPIEndPoint") or {}
        callback_url = ep.get("callbackUrl")
        auth_hdr = ep.get("inferenceApiKey") or {}
        header_name = auth_hdr.get("name") or "Authorization"
        header_val = auth_hdr.get("value") or settings.bhashini_inference_api_key.strip()
        resp_cfg = data.get("pipelineResponseConfig") or []
        service_id = ""
        if resp_cfg and isinstance(resp_cfg, list):
            cfg_list = resp_cfg[0].get("config") or []
            if cfg_list:
                service_id = cfg_list[0].get("serviceId") or ""
        if not callback_url or not service_id:
            return None
        result = {
            "callback_url": callback_url,
            "header_name": header_name,
            "header_val": header_val,
            "service_id": service_id,
            "source_lang": src,
            "target_lang": tgt,
        }
        _PIPELINE_CACHE[cache_key] = (now, result)
        return result
    except Exception:
        return None


def bhashini_asr(audio_bytes: bytes, source_lang: str = "te") -> str | None:
    """Transcribe Indian-language speech via MeitY Bhashini Dhruva ASR."""
    if not audio_bytes or not is_bhashini_configured():
        return None
    src = _norm_lang(source_lang)
    cfg = get_pipeline_config("asr", src, src)
    if not cfg:
        return None

    b64_audio = base64.b64encode(audio_bytes).decode("ascii")
    payload = {
        "pipelineTasks": [
            {
                "taskType": "asr",
                "config": {
                    "language": {"sourceLanguage": src},
                    "serviceId": cfg["service_id"],
                    "audioFormat": "wav",
                    "samplingRate": 16000,
                },
            }
        ],
        "inputData": {"audio": [{"audioContent": b64_audio}]},
    }
    headers = {
        cfg["header_name"]: cfg["header_val"],
        "Content-Type": "application/json",
    }
    try:
        resp = _get_http_client().post(cfg["callback_url"], json=payload, headers=headers)
        if resp.status_code != 200:
            return None
        data = resp.json()
        outputs = (data.get("pipelineResponse") or [{}])[0].get("output") or []
        if outputs and isinstance(outputs, list):
            txt = (outputs[0].get("source") or "").strip()
            return txt or None
    except Exception:
        return None
    return None


def bhashini_translate(text: str, source_lang: str, target_lang: str) -> str | None:
    """Translate clinical text across 22+ Indian languages via Bhashini NMT."""
    src = _norm_lang(source_lang)
    tgt = _norm_lang(target_lang)
    if not text.strip() or src == tgt or not is_bhashini_configured():
        return text if src == tgt else None

    cfg = get_pipeline_config("translation", src, tgt)
    if not cfg:
        return None

    payload = {
        "pipelineTasks": [
            {
                "taskType": "translation",
                "config": {
                    "language": {"sourceLanguage": src, "targetLanguage": tgt},
                    "serviceId": cfg["service_id"],
                },
            }
        ],
        "inputData": {"input": [{"source": text}]},
    }
    headers = {
        cfg["header_name"]: cfg["header_val"],
        "Content-Type": "application/json",
    }
    try:
        resp = _get_http_client().post(cfg["callback_url"], json=payload, headers=headers)
        if resp.status_code != 200:
            return None
        data = resp.json()
        outputs = (data.get("pipelineResponse") or [{}])[0].get("output") or []
        if outputs and isinstance(outputs, list):
            translated = (outputs[0].get("target") or "").strip()
            return translated or None
    except Exception:
        return None
    return None


def bhashini_tts(text: str, target_lang: str = "te", gender: str = "female") -> bytes | None:
    """Synthesize natural Indian speech WAV via MeitY Bhashini Dhruva TTS."""
    if not text.strip() or not is_bhashini_configured():
        return None
    tgt = _norm_lang(target_lang)
    cfg = get_pipeline_config("tts", tgt, tgt)
    if not cfg:
        return None

    payload = {
        "pipelineTasks": [
            {
                "taskType": "tts",
                "config": {
                    "language": {"sourceLanguage": tgt},
                    "serviceId": cfg["service_id"],
                    "gender": gender,
                    "samplingRate": 16000,
                },
            }
        ],
        "inputData": {"input": [{"source": text[:1200]}]},
    }
    headers = {
        cfg["header_name"]: cfg["header_val"],
        "Content-Type": "application/json",
    }
    try:
        resp = _get_http_client().post(cfg["callback_url"], json=payload, headers=headers)
        if resp.status_code != 200:
            return None
        data = resp.json()
        audio_list = (data.get("pipelineResponse") or [{}])[0].get("audio") or []
        if audio_list and isinstance(audio_list, list):
            b64 = audio_list[0].get("audioContent") or ""
            if b64:
                return base64.b64decode(b64)
    except Exception:
        return None
    return None


def humanize_text_for_speech(text: str, lang: str = "en") -> str:
    """Make clinical/status text sound natural when read aloud by neural TTS."""
    if not text:
        return ""
    norm = _norm_lang(lang)
    out = text
    # Remove ugly 0/0 days artifacts
    out = re.sub(r"\(\s*0\s*/\s*0\s*(?:days|రోజులు|दिन)?\s*\)", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\b0\s*/\s*0\s*(?:days|రోజులు|दिन)?", "", out, flags=re.IGNORECASE)
    out = re.sub(
        r"\b(\d+)\s*/\s*([1-9]\d*)\s*days?\b",
        lambda m: f"{m.group(1)} of {m.group(2)} days" if norm == "en" else f"{m.group(1)} / {m.group(2)}",
        out,
        flags=re.IGNORECASE,
    )
    # Expand clinical shorthand for smooth pronunciation
    out = re.sub(r"\bP\.\s*falciparum\b", "Plasmodium falciparum", out, flags=re.IGNORECASE)
    out = re.sub(r"\bP\.\s*vivax\b", "Plasmodium vivax", out, flags=re.IGNORECASE)
    out = re.sub(r"\bACT\s*\(AS-SP\)", "ACT malaria medicine", out, flags=re.IGNORECASE)
    out = re.sub(r"\bAS-SP\b", "ACT malaria medicine", out, flags=re.IGNORECASE)
    out = re.sub(r"\bRDT\b", "rapid malaria test" if norm == "en" else "RDT", out)
    if norm == "en":
        out = re.sub(r"\bPHC\b", "Primary Health Centre", out)
    # Clean stray formatting, emojis, brackets, and repeated punctuation
    out = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27bf]+", " ", out)
    out = re.sub(r"[*_#`\[\]]+", " ", out)
    out = re.sub(r"\s*/\s*", " or ", out)
    out = re.sub(r"([.!?।])\1+", r"\1", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out[:1200]


def _trim_for_fast_tts(text: str, max_chars: int = 520) -> str:
    """Trim spoken text at a clean sentence boundary so neural TTS synthesizes in <650ms."""
    clean = (text or "").strip()
    if len(clean) <= max_chars:
        return clean
    window = clean[:max_chars]
    last_end = max(window.rfind("."), window.rfind("!"), window.rfind("?"), window.rfind("।"))
    if last_end >= int(max_chars * 0.45):
        return window[: last_end + 1].strip()
    last_space = window.rfind(" ")
    if last_space >= int(max_chars * 0.5):
        return window[:last_space].strip() + "."
    return window.strip()


def _clean_text_for_edge_tts(text: str, lang: str = "en") -> str:
    return _trim_for_fast_tts(humanize_text_for_speech(text, lang), max_chars=520)


def pick_indian_edge_voice(text: str, lang: str = "en") -> str:
    norm = _norm_lang(lang)
    if any("\u0c00" <= ch <= "\u0c7f" for ch in text):
        return _EDGE_VOICE_MAP["te"]
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return _EDGE_VOICE_MAP["hi"]
    if any("\u0b80" <= ch <= "\u0bff" for ch in text):
        return _EDGE_VOICE_MAP["ta"]
    if any("\u0c80" <= ch <= "\u0cff" for ch in text):
        return _EDGE_VOICE_MAP["kn"]
    if any("\u0980" <= ch <= "\u09ff" for ch in text):
        return _EDGE_VOICE_MAP["bn"]
    if any("\u0a80" <= ch <= "\u0aff" for ch in text):
        return _EDGE_VOICE_MAP["gu"]
    if any("\u0d00" <= ch <= "\u0d7f" for ch in text):
        return _EDGE_VOICE_MAP["ml"]
    return _EDGE_VOICE_MAP.get(norm, "en-IN-NeerjaExpressiveNeural")


async def synthesize_edge_tts_b64_async(text: str, lang: str = "en") -> str | None:
    """Ported from Raju Bhai app/tts.py: warm Indian neural speech (audio/mpeg base64)."""
    global _EDGE_TTS_COOLDOWN_UNTIL
    if edge_tts is None or not text or time.monotonic() < _EDGE_TTS_COOLDOWN_UNTIL:
        return None
    spoken = _clean_text_for_edge_tts(text, lang)
    if not spoken:
        return None

    voice = pick_indian_edge_voice(spoken, lang)
    cache_key = (voice, spoken)
    if cache_key in _EDGE_TTS_CACHE:
        _EDGE_TTS_CACHE.move_to_end(cache_key)
        return _EDGE_TTS_CACHE[cache_key]

    try:
        async def _synth(selected_voice: str) -> bytes:
            comm = edge_tts.Communicate(spoken, selected_voice, rate="+0%")
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio" and chunk.get("data"):
                    buf.extend(chunk["data"])
            return bytes(buf)

        audio_bytes = await asyncio.wait_for(_synth(voice), timeout=2.8)
        if not audio_bytes and voice != "en-IN-NeerjaExpressiveNeural":
            audio_bytes = await asyncio.wait_for(_synth("en-IN-NeerjaExpressiveNeural"), timeout=2.5)
        if not audio_bytes:
            return None

        b64 = base64.b64encode(audio_bytes).decode("ascii")
        _EDGE_TTS_CACHE[cache_key] = b64
        while len(_EDGE_TTS_CACHE) > _EDGE_TTS_CACHE_MAX:
            _EDGE_TTS_CACHE.popitem(last=False)
        return b64
    except Exception:
        _EDGE_TTS_COOLDOWN_UNTIL = time.monotonic() + 45.0
        return None


def synthesize_edge_tts_b64(text: str, lang: str = "en") -> str | None:
    """Synchronous wrapper for Edge-TTS synthesis when called from sync FastAPI routes."""
    if edge_tts is None or not text or time.monotonic() < _EDGE_TTS_COOLDOWN_UNTIL:
        return None
    try:
        asyncio.get_running_loop()
        # Inside an active event loop; caller should await synthesize_edge_tts_b64_async
        return None
    except RuntimeError:
        return asyncio.run(synthesize_edge_tts_b64_async(text, lang))


def get_bhashini_status() -> dict[str, Any]:
    return {
        "configured": is_bhashini_configured(),
        "pipeline_id": settings.bhashini_pipeline_id,
        "supported_languages": len(BHASHINI_SUPPORTED_LANGS),
        "cached_pipelines": len(_PIPELINE_CACHE),
        "edge_tts_available": edge_tts is not None,
    }
