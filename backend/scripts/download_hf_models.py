"""Sovereign Hugging Face model downloader for Malaria Mukt Bharat v2.1.0.

Downloads all required on-device neural voice & SLM assets into MODELS_DIR
(/app/models inside Docker or backend/models locally) with zero external API keys:
  - Piper TTS ONNX + JSON (rhasspy/piper-voices): te, hi, en
  - Faster-Whisper Tiny STT (Systran/faster-whisper-tiny, CPU int8)
  - Qwen2.5-0.5B-Instruct GGUF (Qwen/Qwen2.5-0.5B-Instruct-GGUF, Q4_K_M)

Idempotent: skips already-downloaded valid files.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import sys
from pathlib import Path
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("download_hf_models")

PIPER_REPO = "rhasspy/piper-voices"
PIPER_VOICES: dict[str, dict[str, str]] = {
    "te": {
        "onnx_remote": "te/te_IN/maya/medium/te_IN-maya-medium.onnx",
        "json_remote": "te/te_IN/maya/medium/te_IN-maya-medium.onnx.json",
        "onnx_local": "te_IN-maya-medium.onnx",
        "json_local": "te_IN-maya-medium.onnx.json",
    },
    "hi": {
        "onnx_remote": "hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx",
        "json_remote": "hi/hi_IN/priyamvada/medium/hi_IN-priyamvada-medium.onnx.json",
        "onnx_local": "hi_IN-priyamvada-medium.onnx",
        "json_local": "hi_IN-priyamvada-medium.onnx.json",
    },
    "en": {
        "onnx_remote": "en/en_US/amy/medium/en_US-amy-medium.onnx",
        "json_remote": "en/en_US/amy/medium/en_US-amy-medium.onnx.json",
        "onnx_local": "en_US-amy-medium.onnx",
        "json_local": "en_US-amy-medium.onnx.json",
    },
}

WHISPER_REPO = "Systran/faster-whisper-tiny"
LLM_REPO = "Qwen/Qwen2.5-0.5B-Instruct-GGUF"
LLM_FILENAME = "qwen2.5-0.5b-instruct-q4_k_m.gguf"

MIN_BINARY_BYTES = 100_000


def resolve_models_dir(explicit_dir: str | Path | None = None) -> Path:
    """Resolve MODELS_DIR: explicit arg -> env MODELS_DIR -> /app/models (Docker) -> backend/models."""
    if explicit_dir:
        return Path(explicit_dir).expanduser().resolve()
    env_dir = os.getenv("MODELS_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    docker_dir = Path("/app/models")
    if docker_dir.exists() or Path("/app/app").exists():
        return docker_dir
    return Path(__file__).resolve().parents[1] / "models"


def _is_valid_binary(path: Path, min_bytes: int = MIN_BINARY_BYTES) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size >= min_bytes


def _is_valid_json(path: Path) -> bool:
    if not path.exists() or not path.is_file() or path.stat().st_size < 10:
        return False
    try:
        json.loads(path.read_text(encoding="utf-8"))
        return True
    except (OSError, ValueError):
        return False


def _download_hf_file(repo_id: str, remote_path: str, dest_path: Path, is_json: bool = False) -> bool:
    """Download a single file from HF Hub into dest_path, skipping if already valid."""
    if is_json and _is_valid_json(dest_path):
        logger.info("SKIP (valid JSON exists): %s", dest_path)
        return True
    if not is_json and _is_valid_binary(dest_path):
        size_mb = dest_path.stat().st_size / (1024 * 1024)
        logger.info("SKIP (valid binary %.1f MB exists): %s", size_mb, dest_path)
        return True

    from huggingface_hub import hf_hub_download

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info("Downloading %s :: %s -> %s", repo_id, remote_path, dest_path)
    cached_path = Path(
        hf_hub_download(
            repo_id=repo_id,
            filename=remote_path,
            local_dir=str(dest_path.parent / ".hf_cache_tmp"),
        )
    )
    shutil.copy2(cached_path, dest_path)
    tmp_root = dest_path.parent / ".hf_cache_tmp"
    if tmp_root.exists():
        shutil.rmtree(tmp_root, ignore_errors=True)

    valid = _is_valid_json(dest_path) if is_json else _is_valid_binary(dest_path)
    if not valid:
        raise RuntimeError(f"Downloaded file failed validation: {dest_path}")
    size_mb = dest_path.stat().st_size / (1024 * 1024)
    logger.info("OK (%.2f MB): %s", size_mb, dest_path.name)
    return True


def download_piper_voices(models_dir: Path) -> dict[str, bool]:
    """Download te, hi, en Piper ONNX + JSON voice models."""
    piper_dir = models_dir / "piper"
    results: dict[str, bool] = {}
    for lang, spec in PIPER_VOICES.items():
        try:
            ok_onnx = _download_hf_file(
                PIPER_REPO, spec["onnx_remote"], piper_dir / spec["onnx_local"], is_json=False
            )
            ok_json = _download_hf_file(
                PIPER_REPO, spec["json_remote"], piper_dir / spec["json_local"], is_json=True
            )
            results[f"piper_{lang}"] = ok_onnx and ok_json
        except Exception as exc:
            logger.error("Failed downloading Piper voice '%s': %s", lang, exc)
            results[f"piper_{lang}"] = False
    return results


def download_whisper_tiny(models_dir: Path) -> bool:
    """Download Systran/faster-whisper-tiny into models_dir/whisper-tiny."""
    whisper_dir = models_dir / "whisper-tiny"
    model_bin = whisper_dir / "model.bin"
    config_json = whisper_dir / "config.json"
    if _is_valid_binary(model_bin) and _is_valid_json(config_json):
        size_mb = model_bin.stat().st_size / (1024 * 1024)
        logger.info("SKIP (valid faster-whisper-tiny %.1f MB exists): %s", size_mb, whisper_dir)
        return True

    try:
        from huggingface_hub import snapshot_download

        whisper_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Downloading %s -> %s", WHISPER_REPO, whisper_dir)
        snapshot_download(
            repo_id=WHISPER_REPO,
            local_dir=str(whisper_dir),
        )
        if not _is_valid_binary(model_bin):
            raise RuntimeError(f"model.bin missing or invalid in {whisper_dir}")
        logger.info("OK: %s ready", WHISPER_REPO)
        return True
    except Exception as exc:
        logger.error("Failed downloading %s: %s", WHISPER_REPO, exc)
        return False


def download_qwen_slm(models_dir: Path) -> bool:
    """Download Qwen2.5-0.5B-Instruct Q4_K_M GGUF into models_dir/llm."""
    llm_dir = models_dir / "llm"
    dest = llm_dir / LLM_FILENAME
    try:
        return _download_hf_file(LLM_REPO, LLM_FILENAME, dest, is_json=False)
    except Exception as exc:
        logger.error("Failed downloading %s (%s): %s", LLM_REPO, LLM_FILENAME, exc)
        return False


def download_all_models(
    models_dir: Path | None = None,
    targets: set[str] | None = None,
) -> dict[str, Any]:
    """Download requested sovereign models (piper, whisper, llm) idempotently."""
    target_dir = resolve_models_dir(models_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Target MODELS_DIR: %s", target_dir)

    selected = targets or {"piper", "whisper", "llm"}
    status: dict[str, bool] = {}

    if "piper" in selected:
        status.update(download_piper_voices(target_dir))
    if "whisper" in selected:
        status["whisper_tiny"] = download_whisper_tiny(target_dir)
    if "llm" in selected:
        status["qwen_slm"] = download_qwen_slm(target_dir)

    logger.info("Download summary: %s", json.dumps(status))
    return {"models_dir": str(target_dir), "results": status}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Download sovereign Hugging Face voice & SLM models for Malaria Mukt Bharat."
    )
    parser.add_argument(
        "--models-dir",
        default=None,
        help="Override MODELS_DIR (defaults to $MODELS_DIR, /app/models, or backend/models).",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        choices=["piper", "whisper", "llm"],
        default=None,
        help="Optional subset of model groups to download.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any requested model fails to download.",
    )
    args = parser.parse_args(argv)

    try:
        import huggingface_hub  # noqa: F401
    except ImportError:
        logger.error("huggingface-hub is not installed. Run: pip install huggingface-hub")
        return 1

    summary = download_all_models(
        models_dir=args.models_dir,
        targets=set(args.only) if args.only else None,
    )
    results = summary["results"]
    if args.strict and not all(results.values()):
        return 1
    if not any(results.values()):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
