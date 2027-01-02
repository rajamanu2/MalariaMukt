"""Comprehensive tests for Wave 1 Sovereign LangGraph RAG, WiredChunkGraph, Vault Analysis, Voice API, and Privacy Policy."""

from __future__ import annotations

import io
from fastapi.testclient import TestClient
from PIL import Image

from app.database import SessionLocal
from app.embeddings_store import SovereignEmbeddingIndex, WiredChunkGraph
from app.main import app
from app.nlp_chunker import chunk_markdown_document, tokenize_clinical
from app.rag_engine import answer_query

client = TestClient(app)


def test_semantic_chunking_and_wired_graph_multihop(tmp_path):
    """Verify sentence/table-safe chunking + wired graph edge types + multi-hop spreading activation."""
    sample_md = (
        "# Clinical Protocol\n\n"
        "P. falciparum malaria requires ACT (AS-SP or AL) plus single-dose Primaquine. "
        "Check Hemoglobin and Platelets for severe anemia or thrombocytopenia.\n\n"
        "| Biomarker | Threshold | Action |\n"
        "| --- | --- | --- |\n"
        "| Hb | < 7 g/dL | Urgent referral |\n"
        "| Platelets | < 50,000 /uL | Monitor bleeding |\n\n"
        "Always check G6PD status before starting 14-day Primaquine for P. vivax radical cure. "
        "Record HL7 FHIR R4 Observation and DiagnosticReport under ABDM HPR practitioner ID."
    )
    chunks = chunk_markdown_document(
        "test_kb", "protocol.md", sample_md, target_min=160, target_max=240, overlap_chars=50
    )
    assert len(chunks) >= 2
    assert any("Hb | < 7 g/dL" in c.text for c in chunks)

    # Verify Telugu/Hindi clinical synonym normalization
    tokens_te = tokenize_clinical("నాకు జ్వరం ఉంది pf")
    assert "fever" in tokens_te
    assert "falciparum" in tokens_te

    # Verify WiredChunkGraph builds adjacency, entity, and semantic edges
    index = SovereignEmbeddingIndex(chunks, cache_dir=tmp_path)
    assert isinstance(index.graph, WiredChunkGraph)
    all_edge_types = {e.edge_type for edges in index.graph.edges.values() for e in edges}
    assert "NEXT_CHUNK" in all_edge_types
    assert "PREV_CHUNK" in all_edge_types
    assert "CLINICAL_ENTITY_LINK" in all_edge_types or "SEMANTIC_LINK" in all_edge_types

    # Verify multi-hop graph trace in answer_query
    db = SessionLocal()
    try:
        res = answer_query("P. falciparum treatment and G6PD Hb monitoring", db=db, lang_code="en")
        trace = res.get("graph_trace", {})
        assert len(trace.get("nodes_executed", [])) == 6
        assert trace.get("wired_hops", 0) >= 1
        assert len(trace.get("linked_topics", [])) >= 1
    finally:
        db.close()


def test_hl7_fhir_r4_hpr_icmr_linked_guidance():
    """Verify HL7 FHIR R4 / HPR / ICMR queries retrieve accurate linked guidance."""
    db = SessionLocal()
    try:
        res_fhir = answer_query("Explain HL7 FHIR R4 Malaria Profile and HPR practitioner ID", db=db, lang_code="en")
        combined = f"{res_fhir['answer']} {' '.join(s['file'] for s in res_fhir['sources'])}".lower()
        assert "fhir" in combined or "hpr" in combined or "abdm" in combined
        assert any("hl7_fhir_r4" in s["file"].lower() or "abdm" in s["file"].lower() for s in res_fhir["sources"])

        res_icmr = answer_query("ICMR malaria critical hemoglobin and platelet thresholds", db=db, lang_code="en")
        assert "7" in res_icmr["answer"] or "50,000" in res_icmr["answer"] or "icmr" in res_icmr["answer"].lower()
    finally:
        db.close()


def test_negative_and_non_medical_queries_have_no_prescription():
    """Verify negative, greeting, navigation, and prevention queries set prescription['applicable'] is False."""
    db = SessionLocal()
    try:
        for query in [
            "My malaria RDT test is negative, no parasites seen",
            "Hello namaste",
            "How to prevent mosquito breeding at home?",
            "Open vault",
        ]:
            res = answer_query(query, db=db, lang_code="en")
            assert res["prescription"]["applicable"] is False, f"Expected applicable=False for: {query}"
            assert res["prescription"]["regimen"] == ""
            assert res["prescription"]["dosage_summary"] == ""
    finally:
        db.close()


def test_positive_pf_pv_and_critical_hb_risk_and_rx():
    """Verify positive Pf / Pv / Critical Hb return accurate risk_metrics + distinctive prescription['applicable'] is True."""
    db = SessionLocal()
    try:
        pf = answer_query("Patient tested P. falciparum positive with fever", db=db, lang_code="en")
        assert pf["risk_metrics"]["risk_level"] in {"High", "Critical"}
        assert "falciparum" in pf["risk_metrics"]["species_status"].lower()
        assert pf["prescription"]["applicable"] is True
        assert "art" in pf["prescription"]["regimen"].lower() or "as-sp" in pf["prescription"]["regimen"].lower() or "act" in pf["prescription"]["regimen"].lower()

        pv = answer_query("Microscopy confirmed P. vivax positive, G6PD normal", db=db, lang_code="en")
        assert pv["risk_metrics"]["risk_level"] in {"Moderate", "High"}
        assert "vivax" in pv["risk_metrics"]["species_status"].lower()
        assert pv["prescription"]["applicable"] is True
        assert "chloroquine" in pv["prescription"]["regimen"].lower() or "primaquine" in pv["prescription"]["regimen"].lower()

        crit = answer_query("Malaria positive with Critical Hemoglobin Hb 5.8 g/dL", db=db, lang_code="en")
        assert crit["risk_metrics"]["risk_level"] == "Critical"
        assert crit["prescription"]["applicable"] is True
        assert pf["prescription"]["regimen"] != pv["prescription"]["regimen"]
    finally:
        db.close()


def test_vault_document_analysis_endpoint():
    """Verify GET /api/vault/documents/{id}/analysis returns structured risk_metrics, prescription, what_should_be_done."""
    # Upload a positive Pf text report
    upload = client.post(
        "/api/vault/documents",
        data={
            "abha_id": "91-2814-6620-1104",
            "patient_name": "Killo Raju",
            "folder": "Lab & RDT",
            "title": "Pf Positive RDT",
            "notes": "RDT: P. falciparum Positive (+2), Hb 6.4 g/dL",
        },
        files={"file": ("pf_report.txt", b"MALARIA RDT: P. falciparum Positive\nHemoglobin (Hb): 6.4 g/dL\n", "text/plain")},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["id"]

    res = client.get(f"/api/vault/documents/{doc_id}/analysis")
    assert res.status_code == 200
    body = res.json()
    assert body["doc_id"] == doc_id
    assert body["is_valid_report"] is True
    assert body["risk_metrics"]["risk_level"] in {"High", "Critical"}
    assert body["prescription"]["applicable"] is True
    assert isinstance(body["what_should_be_done"], list) and len(body["what_should_be_done"]) >= 1

    # Upload a non-medical image (solid color) and verify prescription["applicable"] is False
    img = Image.new("RGB", (200, 200), (20, 120, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    bad_upload = client.post(
        "/api/vault/documents",
        data={
            "abha_id": "91-2814-6620-1104",
            "patient_name": "Killo Raju",
            "folder": "Scan Reports",
            "title": "Random Photo",
            "notes": "",
        },
        files={"file": ("leaf.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert bad_upload.status_code == 201
    bad_id = bad_upload.json()["id"]
    bad_analysis = client.get(f"/api/vault/documents/{bad_id}/analysis")
    assert bad_analysis.status_code == 200
    assert bad_analysis.json()["prescription"]["applicable"] is False


def test_voice_command_multilingual_and_actions():
    """Verify POST /api/voice/command handles English/Telugu/Hindi commands with client_action & spoken_text."""
    # 1. Open vault
    r_nav = client.post("/api/voice/command", json={"transcript": "Open vault", "lang_code": "en", "current_screen": "home"})
    assert r_nav.status_code == 200
    d_nav = r_nav.json()
    assert d_nav["client_action"]["type"] == "NAVIGATE"
    assert d_nav["client_action"]["target"] == "vault"
    assert d_nav["spoken_text"]
    assert d_nav["prescription"]["applicable"] is False

    # 2. Telugu fever report
    r_te = client.post(
        "/api/voice/command",
        json={"transcript": "నాకు జ్వరం ఉంది", "lang_code": "te", "abha_id": "91-2814-6620-1104", "current_screen": "home"},
    )
    assert r_te.status_code == 200
    d_te = r_te.json()
    assert d_te["client_action"]["type"] == "REPORT_FEVER"
    assert d_te["spoken_text"]

    # 3. Took dose
    r_dose = client.post(
        "/api/voice/command",
        json={"transcript": "Took dose", "lang_code": "en", "abha_id": "91-2814-6620-1104", "current_screen": "cases"},
    )
    assert r_dose.status_code == 200
    d_dose = r_dose.json()
    assert d_dose["client_action"]["type"] == "LOG_DOSE"
    assert d_dose["spoken_text"]

    # 4. Go back
    r_back = client.post("/api/voice/command", json={"transcript": "Go back", "lang_code": "hi", "current_screen": "vault"})
    assert r_back.status_code == 200
    d_back = r_back.json()
    assert d_back["client_action"]["type"] == "GO_BACK"
    assert d_back["spoken_text"]


def test_voice_config_and_privacy_policy_endpoints():
    """Verify GET /api/voice/config (23 locales, zero external API keys) and GET /privacy-policy return HTTP 200."""
    cfg_res = client.get("/api/voice/config")
    assert cfg_res.status_code == 200
    cfg = cfg_res.json()
    assert cfg["mode"] == "sovereign_on_device_plus_langgraph"
    assert cfg["external_api_key_required"] is False
    assert cfg["barge_in_supported"] is True
    assert len(cfg["supported_locales"]) == 23
    bcp47_codes = {item["bcp47"] for item in cfg["supported_locales"]}
    for required in ("te-IN", "hi-IN", "ta-IN", "kn-IN", "ml-IN", "mr-IN", "bn-IN", "gu-IN", "or-IN", "pa-IN", "as-IN", "ur-IN", "en-IN"):
        assert required in bcp47_codes

    pp_res = client.get("/privacy-policy")
    assert pp_res.status_code == 200
    assert "text/html" in pp_res.headers.get("content-type", "")
    assert "DPDP" in pp_res.text
    assert "GIGW 3.0" in pp_res.text
    assert "ABHA ID" in pp_res.text
    assert "Health Vault" in pp_res.text
