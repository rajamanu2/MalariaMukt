"""Tests for real report extraction, negation-aware analysis, non-medical rejection, and RAG KB grounding."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from pypdf import PdfWriter

from app.main import app
from app.models import MalariaCase
from app.rag_engine import list_knowledge_sources
from app.report_analyzer import analyze_medical_document

client = TestClient(app)


def _make_parrot_like_image() -> bytes:
    """Create a colorful synthetic non-medical image (green/red/yellow parrot colors, zero text)."""
    img = Image.new("RGB", (640, 640), (34, 139, 34))
    draw = ImageDraw.Draw(img)
    draw.ellipse((180, 120, 440, 460), fill=(220, 30, 30))
    draw.ellipse((240, 170, 360, 290), fill=(255, 215, 0))
    draw.polygon([(350, 220), (430, 250), (360, 280)], fill=(30, 30, 30))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _make_blank_pdf() -> bytes:
    """Create a minimal valid 1-page PDF (no text)."""
    writer = PdfWriter()
    writer.add_blank_page(width=400, height=400)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _pf_case() -> MalariaCase:
    return MalariaCase(
        id=99,
        case_uid="MLR-ASR-2026-099",
        abha_id="91-2814-6620-1104",
        patient_name="Killo Raju",
        age_years=29,
        weight_kg=54,
        sex="Male",
        pregnant=False,
        pregnancy_trimester=0,
        g6pd_deficient=False,
        severe_danger_signs=False,
        state="Andhra Pradesh",
        district="Alluri Sitharama Raju",
        block="Paderu",
        village="Chintalaveedhi",
        latitude=18.084,
        longitude=82.663,
        dpdp_consent_given=True,
        test_type="RDT",
        species="P. falciparum",
        microscopy_slide_status="Confirmed",
        case_classification="Indigenous",
        regimen_name="AS-SP (3d) + PQ",
        regimen_notes="",
        primaquine_blocked=False,
        primaquine_block_reason="",
        pq_days_completed=1,
        pq_total_days=1,
        treatment_failure_72h=False,
        ihip_form_type="M1",
        ihip_sync_status="Synced",
        clinical_state="Improving",
        reported_by="ASHA",
    )


def test_negative_malaria_report_not_marked_positive():
    txt = b"MALARIA ANTIGEN TEST (RDT)\nP. falciparum (Pf): NEGATIVE\nP. vivax (Pv): NEGATIVE\nNo MP seen.\n"
    res = analyze_medical_document("rdt_neg.txt", "text/plain", txt, case=_pf_case())
    assert res["is_valid_report"] is True
    assert res["extracted_species"] == "Negative"
    assert res["risk_level"] == "Low"
    assert "NEGATIVE" in res["summary"]
    assert "malaria_report_kb" in res["summary"]


def test_positive_pf_and_pv_detection():
    pf = analyze_medical_document("pf.txt", "text/plain", b"RDT: P. falciparum Positive (+2), Hb 9.5 g/dL")
    assert pf["extracted_species"] == "P. falciparum"
    assert pf["risk_level"] == "High"
    assert any("Hemoglobin: 9.5" in b for b in pf["biomarkers"])

    pv = analyze_medical_document("pv.txt", "text/plain", b"Microscopy: P. vivax trophozoites seen, G6PD Normal")
    assert pv["extracted_species"] == "P. vivax"
    assert pv["risk_level"] == "Moderate"
    assert "G6PD: Normal" in pv["biomarkers"]


def test_parrot_non_medical_image_rejected_honestly_even_with_pf_case():
    parrot = _make_parrot_like_image()
    res = analyze_medical_document(
        "parrot.jpg",
        "image/jpeg",
        parrot,
        notes="",
        report_type="RDT Report",
        case=_pf_case(),
    )
    assert res["is_valid_report"] is False
    assert res["extracted_species"] == "Not a Medical Report"
    assert res["risk_level"] == "Invalid"
    assert res["proposed_visits"] == []
    assert "Not a valid medical" in res["summary"]


def test_non_malaria_cbc_critical_hb():
    txt = b"Complete Blood Count (CBC)\nPatient: Test\nHemoglobin (Hb): 6.2 g/dL\nPlatelets: 42,000 /uL\n"
    res = analyze_medical_document("cbc.txt", "text/plain", txt, case=_pf_case())
    assert res["is_valid_report"] is True
    assert res["extracted_species"] == "Non-Malaria Medical Report"
    assert res["risk_level"] == "Critical"
    assert any("Severe Anemia" in rf for rf in res["red_flags"])
    assert any("Severe Thrombocytopenia" in rf for rf in res["red_flags"])


def test_malaria_report_kb_indexed_in_rag():
    sources = list_knowledge_sources()
    assert "malaria_report_kb" in sources["folders"]
    kb_files = [f["file"] for f in sources["files"] if f["folder"] == "malaria_report_kb"]
    assert len(kb_files) >= 6


def test_vault_accepts_pdf_and_jpeg_and_analyzes_immediately():
    pdf_bytes = _make_blank_pdf()
    r_pdf = client.post(
        "/api/vault/documents",
        data={
            "abha_id": "91-2814-6620-1104",
            "patient_name": "Killo Raju",
            "folder": "Lab & RDT",
            "title": "Negative RDT PDF",
            "notes": "Malaria RDT Negative, no parasites seen",
        },
        files={"file": ("neg_rdt.pdf", pdf_bytes, "application/pdf")},
    )
    assert r_pdf.status_code == 201
    doc_pdf = r_pdf.json()
    assert doc_pdf["ai_risk_level"] == "Low"
    assert "NEGATIVE" in doc_pdf["ai_summary"]
    client.delete(f"/api/vault/documents/{doc_pdf['id']}")

    parrot_bytes = _make_parrot_like_image()
    r_img = client.post(
        "/api/vault/documents",
        data={
            "abha_id": "91-2814-6620-1104",
            "patient_name": "Killo Raju",
            "folder": "Scan Reports",
            "title": "Parrot Photo",
            "notes": "",
        },
        files={"file": ("parrot.jpg", parrot_bytes, "image/jpeg")},
    )
    assert r_img.status_code == 201
    doc_img = r_img.json()
    assert doc_img["ai_risk_level"] == "Invalid"
    assert "Not a valid medical" in doc_img["ai_summary"]
    client.delete(f"/api/vault/documents/{doc_img['id']}")
