"""Tests for image quality control and upload validation."""

from __future__ import annotations

import io
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFilter

from app.image_qc import check_image_quality
from app.main import app


def _to_bytes(img: Image.Image, fmt: str = "JPEG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=90)
    return buf.getvalue()


def _make_sharp_image(size: tuple[int, int] = (640, 480)) -> Image.Image:
    """Create a synthetic high-contrast textured image that mimics a clear photo."""
    img = Image.new("RGB", size, (130, 135, 140))
    draw = ImageDraw.Draw(img)
    w, h = size
    for x in range(20, w - 20, 40):
        draw.rectangle([x, 40, x + 20, h - 40], fill=(35, 45, 55), outline=(230, 230, 230), width=2)
    for y in range(60, h - 60, 50):
        draw.line([(10, y), (w - 10, y)], fill=(210, 60, 60), width=3)
    return img


def test_accepts_clear_photo():
    raw = _to_bytes(_make_sharp_image((640, 480)))
    assert check_image_quality(raw) is None


def test_rejects_empty_and_corrupt_bytes():
    err_empty = check_image_quality(b"")
    assert err_empty is not None
    assert "empty" in err_empty.lower()

    err_corrupt = check_image_quality(b"not-a-valid-image-payload-12345")
    assert err_corrupt is not None
    assert "could not be read" in err_corrupt.lower()


def test_rejects_low_resolution():
    raw = _to_bytes(_make_sharp_image((320, 240)))
    err = check_image_quality(raw)
    assert err is not None
    assert "resolution" in err.lower()


def test_rejects_too_dark():
    img = Image.new("RGB", (640, 480), (10, 10, 10))
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 100, 300, 300], fill=(28, 28, 28))
    err = check_image_quality(_to_bytes(img))
    assert err is not None
    assert "dark" in err.lower()


def test_rejects_too_bright():
    img = Image.new("RGB", (640, 480), (248, 248, 248))
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 100, 300, 300], fill=(238, 238, 238))
    err = check_image_quality(_to_bytes(img))
    assert err is not None
    assert "bright" in err.lower()


def test_rejects_blank_uniform_image():
    img = Image.new("RGB", (640, 480), (128, 128, 128))
    err = check_image_quality(_to_bytes(img))
    assert err is not None
    assert "blank" in err.lower() or "uniform" in err.lower()


def test_rejects_blurry_image():
    sharp = _make_sharp_image((640, 480))
    blurry = sharp.filter(ImageFilter.GaussianBlur(radius=8))
    err = check_image_quality(_to_bytes(blurry))
    assert err is not None
    assert "blurry" in err.lower()


def test_vault_allows_text_and_pdf_and_validates_images():
    with TestClient(app) as client:
        # Text file bypasses image QC
        resp_txt = client.post(
            "/api/vault/documents",
            data={
                "abha_id": "91-0000-0000-0001",
                "patient_name": "Test Patient",
                "folder": "Lab & RDT",
                "title": "RDT Notes",
            },
            files={"file": ("notes.txt", b"P. vivax negative", "text/plain")},
        )
        assert resp_txt.status_code == 201, resp_txt.text
        doc_id = resp_txt.json()["id"]
        client.delete(f"/api/vault/documents/{doc_id}")

        # PDF bypasses image QC
        resp_pdf = client.post(
            "/api/vault/documents",
            data={
                "abha_id": "91-0000-0000-0001",
                "patient_name": "Test Patient",
                "folder": "Lab & RDT",
                "title": "Lab PDF",
            },
            files={"file": ("report.pdf", b"%PDF-1.4\n%fake\n", "application/pdf")},
        )
        assert resp_pdf.status_code == 201, resp_pdf.text
        client.delete(f"/api/vault/documents/{resp_pdf.json()['id']}")

        # Any image format is accepted in vault and analyzed honestly (non-medical/unreadable -> Invalid)
        blurry_bytes = _to_bytes(_make_sharp_image((640, 480)).filter(ImageFilter.GaussianBlur(radius=8)))
        resp_any = client.post(
            "/api/vault/documents",
            data={
                "abha_id": "91-0000-0000-0001",
                "patient_name": "Test Patient",
                "folder": "Lab & RDT",
                "title": "Unreadable Scan",
            },
            files={"file": ("rdt.jpg", blurry_bytes, "image/jpeg")},
        )
        assert resp_any.status_code == 201, resp_any.text
        assert resp_any.json()["ai_risk_level"] == "Invalid"
        client.delete(f"/api/vault/documents/{resp_any.json()['id']}")

        # Clear image is accepted
        good_bytes = _to_bytes(_make_sharp_image((640, 480)))
        resp_ok = client.post(
            "/api/vault/documents",
            data={
                "abha_id": "91-0000-0000-0001",
                "patient_name": "Test Patient",
                "folder": "Lab & RDT",
                "title": "Clear RDT",
            },
            files={"file": ("rdt_ok.jpg", good_bytes, "image/jpeg")},
        )
        assert resp_ok.status_code == 201, resp_ok.text
        client.delete(f"/api/vault/documents/{resp_ok.json()['id']}")


def test_hazards_validates_photo_and_allows_no_photo():
    with TestClient(app) as client:
        # Low-res photo rejected with HTTP 422
        low_res = _to_bytes(_make_sharp_image((320, 240)))
        resp_bad = client.post(
            "/api/hazards",
            data={
                "reporter_abha": "91-0000-0000-0001",
                "reporter_name": "Test Citizen",
                "hazard_type": "Stagnant Water",
                "description": "Puddle near drain",
                "latitude": "20.2961",
                "longitude": "85.8245",
            },
            files={"photo": ("small.jpg", low_res, "image/jpeg")},
        )
        assert resp_bad.status_code == 422
        assert "resolution" in resp_bad.json()["detail"].lower()

        # Clear photo accepted
        good_bytes = _to_bytes(_make_sharp_image((640, 480)))
        resp_ok = client.post(
            "/api/hazards",
            data={
                "reporter_abha": "91-0000-0000-0001",
                "reporter_name": "Test Citizen",
                "hazard_type": "Stagnant Water",
                "description": "Puddle near drain",
                "latitude": "20.2961",
                "longitude": "85.8245",
            },
            files={"photo": ("clear.jpg", good_bytes, "image/jpeg")},
        )
        assert resp_ok.status_code == 201, resp_ok.text
        assert resp_ok.json()["photo_url"] is not None

        # Hazard without photo still accepted
        resp_no_photo = client.post(
            "/api/hazards",
            data={
                "reporter_abha": "91-0000-0000-0001",
                "reporter_name": "Test Citizen",
                "hazard_type": "Blocked Drain",
                "description": "Drain clogged",
                "latitude": "20.2961",
                "longitude": "85.8245",
            },
        )
        assert resp_no_photo.status_code == 201, resp_no_photo.text
