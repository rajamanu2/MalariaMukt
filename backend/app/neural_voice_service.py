"""Sovereign on-device neural voice service (Piper TTS + Faster-Whisper Tiny STT).

Zero external API keys. Lazy-loads models on first use with LRU voice caching
and graceful fallback when models or native packages are not yet installed.
"""

from __future__ import annotations

import io
import logging
import os
import tempfile
import threading
import wave
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

PIPER_VOICE_MAP: dict[str, str] = {
    "te": "te_IN-maya-medium.onnx",
    "hi": "hi_IN-priyamvada-medium.onnx",
    "en": "en_US-amy-medium.onnx",
}

# Regional Indian languages fall back cleanly to hi or en if no dedicated model exists
LANG_FALLBACK_ORDER: dict[str, tuple[str, ...]] = {
    "te": ("te", "en"),
    "hi": ("hi", "en"),
    "en": ("en",),
    "mr": ("hi", "en"),
    "gu": ("hi", "en"),
    "pa": ("hi", "en"),
    "bn": ("hi", "en"),
    "or": ("hi", "en"),
    "as": ("hi", "en"),
    "ur": ("hi", "en"),
    "mai": ("hi", "en"),
    "ne": ("hi", "en"),
}


def resolve_models_dir() -> Path:
    """Resolve MODELS_DIR from env, /app/models (Docker), or backend/models (local)."""
    env_dir = os.getenv("MODELS_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    docker_dir = Path("/app/models")
    if docker_dir.exists() or Path("/app/app").exists():
        return docker_dir
    return Path(__file__).resolve().parents[1] / "models"


def normalize_lang(lang: str | None) -> str:
    """Normalize BCP-47 / locale strings (e.g. 'te-IN' -> 'te') into short code."""
    if not lang:
        return "en"
    code = lang.strip().lower().split("-")[0].split("_")[0]
    return code or "en"


class PiperTTS:
    """Lazy-loaded LRU-cached Piper ONNX TTS wrapper for Telugu, Hindi, and English."""

    def __init__(self, models_dir: Path | None = None, max_cached: int = 3) -> None:
        self._models_dir = models_dir or resolve_models_dir()
        self._max_cached = max_cached
        self._lock = threading.Lock()
        self._voices: dict[str, Any] = {}
        self._lru_order: list[str] = []
        self._piper_import_ok: bool | None = None

    @property
    def piper_dir(self) -> Path:
        return self._models_dir / "piper"

    def _can_import_piper(self) -> bool:
        if self._piper_import_ok is None:
            try:
                from piper.voice import PiperVoice  # noqa: F401

                self._piper_import_ok = True
            except Exception:
                self._piper_import_ok = False
        return self._piper_import_ok

    def _find_model_pair(self, lang: str) -> tuple[str, Path, Path] | None:
        norm = normalize_lang(lang)
        candidates = LANG_FALLBACK_ORDER.get(norm, (norm, "en"))
        for code in candidates:
            fname = PIPER_VOICE_MAP.get(code)
            if not fname:
                continue
            onnx_path = self.piper_dir / fname
            json_path = self.piper_dir / f"{fname}.json"
            if onnx_path.exists() and onnx_path.stat().st_size > 10_000:
                return code, onnx_path, json_path
        return None

    def available_languages(self) -> dict[str, bool]:
        """Return whether each primary Piper voice ONNX file exists on disk."""
        status: dict[str, bool] = {}
        for code, fname in PIPER_VOICE_MAP.items():
            p = self.piper_dir / fname
            status[code] = p.exists() and p.is_file() and p.stat().st_size > 10_000
        return status

    def is_available(self, lang: str = "en") -> bool:
        return self._can_import_piper() and self._find_model_pair(lang) is not None

    def _get_voice(self, lang: str) -> Any | None:
        if not self._can_import_piper():
            return None
        found = self._find_model_pair(lang)
        if not found:
            return None
        resolved_code, onnx_path, json_path = found

        with self._lock:
            if resolved_code in self._voices:
                if resolved_code in self._lru_order:
                    self._lru_order.remove(resolved_code)
                self._lru_order.append(resolved_code)
                return self._voices[resolved_code]

            try:
                from piper.voice import PiperVoice

                cfg = str(json_path) if json_path.exists() else None
                voice = PiperVoice.load(str(onnx_path), config_path=cfg)
            except Exception as exc:
                logger.warning("Failed to load Piper voice %s: %s", onnx_path, exc)
                return None

            if len(self._lru_order) >= self._max_cached:
                evict = self._lru_order.pop(0)
                self._voices.pop(evict, None)
            self._voices[resolved_code] = voice
            self._lru_order.append(resolved_code)
            return voice

    def synthesize_wav_bytes(self, text: str, lang: str = "en") -> bytes | None:
        """Synthesize text to PCM WAV bytes (16/22.05 kHz), or None if unavailable."""
        cleaned = (text or "").strip()
        if not cleaned:
            return None
        voice = self._get_voice(lang)
        if voice is None:
            return None

        buf = io.BytesIO()
        try:
            with wave.open(buf, "wb") as wav_file:
                if hasattr(voice, "synthesize_wav"):
                    voice.synthesize_wav(cleaned, wav_file)
                else:
                    voice.synthesize(cleaned, wav_file)
            data = buf.getvalue()
            return data if len(data) > 44 else None
        except Exception as exc:
            logger.warning("Piper TTS synthesis failed for lang=%s: %s", lang, exc)
            return None

    def status(self) -> dict[str, Any]:
        return {
            "package_installed": self._can_import_piper(),
            "languages": self.available_languages(),
            "loaded_voices": list(self._voices.keys()),
        }


class WhisperSTT:
    """Lazy-loaded Faster-Whisper Tiny (CPU int8) speech-to-text wrapper."""

    def __init__(self, models_dir: Path | None = None) -> None:
        self._models_dir = models_dir or resolve_models_dir()
        self._lock = threading.Lock()
        self._model: Any | None = None
        self._load_attempted = False
        self._fw_import_ok: bool | None = None

    @property
    def whisper_dir(self) -> Path:
        return self._models_dir / "whisper-tiny"

    def _can_import_fw(self) -> bool:
        if self._fw_import_ok is None:
            try:
                from faster_whisper import WhisperModel  # noqa: F401

                self._fw_import_ok = True
            except Exception:
                self._fw_import_ok = False
        return self._fw_import_ok

    def has_local_model(self) -> bool:
        model_bin = self.whisper_dir / "model.bin"
        return model_bin.exists() and model_bin.is_file() and model_bin.stat().st_size > 100_000

    def _get_model(self) -> Any | None:
        if not self._can_import_fw():
            return None
        with self._lock:
            if self._model is not None:
                return self._model
            if self._load_attempted and not self.has_local_model():
                return None
            self._load_attempted = True
            try:
                from faster_whisper import WhisperModel

                model_source = str(self.whisper_dir) if self.has_local_model() else "tiny"
                local_only = self.has_local_model()
                self._model = WhisperModel(
                    model_source,
                    device="cpu",
                    compute_type="int8",
                    cpu_threads=2,
                    local_files_only=local_only,
                )
                return self._model
            except Exception as exc:
                logger.warning("Faster-Whisper Tiny failed to load: %s", exc)
                self._model = None
                return None

    def is_available(self) -> bool:
        return self._can_import_fw() and (self._model is not None or self.has_local_model())

    @staticmethod
    def _decode_riff_wav_to_16k_mono(audio_bytes: bytes) -> Any | None:
        """Decode PCM16 RIFF WAV directly via stdlib wave + numpy, bypassing PyAV metadata_errors."""
        try:
            import numpy as np

            with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
                channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                rate = wf.getframerate()
                frames = wf.readframes(wf.getnframes())
            if not frames or sampwidth != 2:
                return None
            pcm = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            if channels > 1:
                pcm = pcm.reshape(-1, channels).mean(axis=1)
            if rate > 0 and rate != 16000 and len(pcm) > 1:
                target_len = max(1, int(round(len(pcm) * 16000.0 / rate)))
                pcm = np.interp(
                    np.linspace(0, len(pcm) - 1, target_len, dtype=np.float32),
                    np.arange(len(pcm), dtype=np.float32),
                    pcm,
                ).astype(np.float32)
            return pcm
        except Exception:
            return None

    def transcribe_audio_bytes(
        self,
        audio_bytes: bytes,
        language_hint: str | None = None,
        filename: str = "audio.webm",
    ) -> str:
        """Transcribe WAV/WebM/OGG/MP3 bytes to text using Faster-Whisper Tiny."""
        if not audio_bytes:
            return ""
        model = self._get_model()
        if model is None:
            return ""

        suffix = Path(filename or "audio.webm").suffix.lower()
        if suffix not in {".wav", ".webm", ".ogg", ".mp3", ".m4a", ".flac"}:
            suffix = ".webm"

        norm_lang = normalize_lang(language_hint) if language_hint else None
        if norm_lang not in {"en", "hi", "te", "ta", "kn", "ml", "mr", "bn", "gu", "pa", "ur"}:
            norm_lang = None

        # Fast-path RIFF WAV decode via stdlib wave + numpy (avoids PyAV metadata_errors)
        if audio_bytes[:4] == b"RIFF":
            pcm = self._decode_riff_wav_to_16k_mono(audio_bytes)
            if pcm is not None and len(pcm) > 0:
                try:
                    segments, _info = model.transcribe(
                        pcm,
                        language=norm_lang,
                        beam_size=1,
                        vad_filter=False,
                    )
                    text = " ".join(seg.text.strip() for seg in segments if seg.text and seg.text.strip())
                    return text.strip()
                except Exception as exc:
                    logger.warning("Whisper numpy WAV transcription failed: %s", exc)
                    return ""

        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            segments, _info = model.transcribe(
                tmp_path,
                language=norm_lang,
                beam_size=1,
                vad_filter=True,
            )
            text = " ".join(seg.text.strip() for seg in segments if seg.text and seg.text.strip())
            return text.strip()
        except Exception as exc:
            logger.warning("Whisper transcription failed: %s", exc)
            return ""
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    def status(self) -> dict[str, Any]:
        return {
            "package_installed": self._can_import_fw(),
            "local_model_present": self.has_local_model(),
            "loaded": self._model is not None,
            "model_id": "Systran/faster-whisper-tiny",
            "compute_type": "int8",
        }


_PIPER_SINGLETON: PiperTTS | None = None
_WHISPER_SINGLETON: WhisperSTT | None = None
_SINGLETON_LOCK = threading.Lock()


def get_piper_tts() -> PiperTTS:
    global _PIPER_SINGLETON
    if _PIPER_SINGLETON is None:
        with _SINGLETON_LOCK:
            if _PIPER_SINGLETON is None:
                _PIPER_SINGLETON = PiperTTS()
    return _PIPER_SINGLETON


def get_whisper_stt() -> WhisperSTT:
    global _WHISPER_SINGLETON
    if _WHISPER_SINGLETON is None:
        with _SINGLETON_LOCK:
            if _WHISPER_SINGLETON is None:
                _WHISPER_SINGLETON = WhisperSTT()
    return _WHISPER_SINGLETON


def get_voice_models_status() -> dict[str, Any]:
    """Return readiness summary for Piper TTS and Faster-Whisper Tiny STT."""
    piper = get_piper_tts()
    whisper = get_whisper_stt()
    return {
        "models_dir": str(resolve_models_dir()),
        "piper_tts": piper.status(),
        "whisper_stt": whisper.status(),
    }
