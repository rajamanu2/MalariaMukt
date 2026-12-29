"""Image quality control checks for citizen photo uploads."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi import HTTPException
from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

IMAGE_EXTS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".gif",
    ".tif",
    ".tiff",
    ".heic",
    ".heif",
}

MIN_SHORT_SIDE_PX = 480
MIN_MEAN_LUMA = 35.0
MAX_MEAN_LUMA = 235.0
MIN_LUMA_STDDEV = 8.0
MIN_EDGE_STDDEV = 10.0
EDGE_ANALYSIS_MAX_DIM = 1024


def is_image_upload(filename: str | None, content_type: str | None) -> bool:
    """Return True if the uploaded file appears to be an image."""
    if content_type and content_type.lower().startswith("image/"):
        return True
    if filename:
        return Path(filename).suffix.lower() in IMAGE_EXTS
    return False


def check_image_quality(raw_bytes: bytes) -> str | None:
    """Validate image bytes and return a user-facing error message, or None if acceptable."""
    if not raw_bytes:
        return "Photo is empty — please select or capture a photo and upload again."

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            img.load()
            width, height = img.size
            gray = img.convert("L")
    except (UnidentifiedImageError, OSError, ValueError):
        return "Photo could not be read — please upload a valid image file again."

    if min(width, height) < MIN_SHORT_SIDE_PX:
        return (
            f"Photo resolution is too low ({width}x{height}, minimum {MIN_SHORT_SIDE_PX}px "
            "on the shortest side) — please take a clearer photo and upload again."
        )

    gray_stat = ImageStat.Stat(gray)
    mean_luma = gray_stat.mean[0]
    luma_stddev = gray_stat.stddev[0]

    if mean_luma < MIN_MEAN_LUMA:
        return "Photo is too dark — please move to a brighter area and upload again."

    if mean_luma > MAX_MEAN_LUMA:
        return "Photo is too bright or overexposed — please avoid glare and upload again."

    if luma_stddev < MIN_LUMA_STDDEV:
        return "Photo appears blank or uniform — please capture the actual subject and upload again."

    # Normalize size for consistent edge-sharpness measurement across camera resolutions.
    analysis_img = gray.copy()
    if max(analysis_img.size) > EDGE_ANALYSIS_MAX_DIM:
        analysis_img.thumbnail((EDGE_ANALYSIS_MAX_DIM, EDGE_ANALYSIS_MAX_DIM), Image.Resampling.BILINEAR)

    edges = analysis_img.filter(ImageFilter.FIND_EDGES)
    ew, eh = edges.size
    if ew > 4 and eh > 4:
        # Exclude 2px filter border artifact from edge statistics.
        edges = edges.crop((2, 2, ew - 2, eh - 2))
    edge_stddev = ImageStat.Stat(edges).stddev[0]
    if edge_stddev < MIN_EDGE_STDDEV:
        return "Photo is too blurry — please hold steady and upload again."

    return None


def ensure_image_quality(raw_bytes: bytes) -> None:
    """Raise HTTP 422 if the image fails quality control."""
    error = check_image_quality(raw_bytes)
    if error is not None:
        raise HTTPException(status_code=422, detail=error)
