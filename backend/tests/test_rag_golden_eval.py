"""Golden clinical, multilingual (Telugu/Hindi), and admin upload RAG evaluation suite."""

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.rag_engine import _resolve_folder, invalidate_embedding_cache


def test_golden_clinical_dosing_2019_2025_and_asr_directory():
    with TestClient(app) as client:
        # 1. Pediatric <20 kg Artesunate dose
        r1 = client.post(
            "/api/chat",
            json={"message": "What is the severe malaria IV Artesunate dose for children weighing under 20 kg?"},
        )
        assert r1.status_code == 200
        b1 = r1.json()
        assert b1["intent"] != "off_topic_redirect"
        assert "3.0" in b1["answer"] or "2.4" in b1["answer"]
        assert any("icmr_pediatric_pregnancy_weight_dosing.md" in s.get("file", "") for s in b1.get("sources", []))

        # 2. 2019-2025 WHO HBHI exit
        r2 = client.post(
            "/api/chat",
            json={"message": "When did India exit the WHO High Burden to High Impact HBHI malaria group?"},
        )
        assert r2.status_code == 200
        b2 = r2.json()
        assert b2["intent"] != "off_topic_redirect"
        assert any("who_ncvbdc_india_2019_2025_elimination_update.md" in s.get("file", "") for s in b2.get("sources", []))

        # 3. ASR PHC Directory
        r3 = client.post(
            "/api/chat",
            json={"message": "Which Sub-Centres and referral hospitals serve Paderu and Chintapalli in ASR District?"},
        )
        assert r3.status_code == 200
        b3 = r3.json()
        assert b3["intent"] != "off_topic_redirect"
        assert any("asr_phc_subcenter_directory.md" in s.get("file", "") for s in b3.get("sources", []))


def test_multilingual_telugu_and_hindi_rag_queries():
    with TestClient(app) as client:
        te_fever = client.post("/api/chat", json={"message": "చలి జ్వరం ఉంటే ఏం చేయాలి?", "lang_code": "te"})
        assert te_fever.status_code == 200
        assert te_fever.json()["intent"] != "off_topic_redirect"
        assert te_fever.json()["sources"]

        te_ors = client.post("/api/chat", json={"message": "నీళ్ల విరేచనాలు ORS మోతాదు", "lang_code": "te"})
        assert te_ors.status_code == 200
        assert te_ors.json()["intent"] != "off_topic_redirect"

        hi_net = client.post("/api/chat", json={"message": "मच्छरदानी और शुक्रवार ड्राई डे के बारे में बताएं", "lang_code": "hi"})
        assert hi_net.status_code == 200
        assert hi_net.json()["intent"] != "off_topic_redirect"


def test_admin_circular_upload_and_immediate_retrieval():
    kb_dir = _resolve_folder("knowledge_base") or Path(__file__).resolve().parents[2] / "knowledge_base"
    uploaded_file = kb_dir / "custom_test_asr_circular.md"
    try:
        with TestClient(app) as client:
            res = client.post(
                "/api/chat/upload-knowledge",
                data={"folder": "knowledge_base", "uploaded_by": "Dr. R. Subba Rao", "role": "dmho"},
                files={"file": ("test_asr_circular.md", b"## Paderu Monsoon Camp\nSpecial 2027 Paderu tribal fever camp runs every Tuesday at Lothugedda SC.", "text/markdown")},
            )
            assert res.status_code == 201
            up = res.json()
            assert up["status"] == "indexed"
            assert up["file"] == "custom_test_asr_circular.md"
            assert up["chunks_added"] >= 1

            q = client.post("/api/chat", json={"message": "When does the Paderu tribal fever camp at Lothugedda SC run?"})
            assert q.status_code == 200
            qb = q.json()
            assert qb["intent"] != "off_topic_redirect"
            assert any(s.get("file") == "custom_test_asr_circular.md" for s in qb.get("sources", []))
    finally:
        if uploaded_file.exists():
            uploaded_file.unlink()
        invalidate_embedding_cache()


def test_newly_added_who_ncvbdc_icmr_resources_rag():
    with TestClient(app) as client:
        cases = [
            (
                "What are the WHO guidelines on RTS,S and R21/Matrix-M malaria vaccines and India's HBHI exit?",
                "who_malaria_vaccines_rtss_r21_and_hbhi_2024.md",
            ),
            (
                "When is platelet transfusion indicated in Dengue and what is the prophylactic cut-off under ICMR NCVBDC?",
                "icmr_ncvbdc_dengue_fluid_and_platelet_transfusion_protocol.md",
            ),
            (
                "What is the ICMR DHR treatment for Scrub Typhus and Leptospirosis in monsoon acute undifferentiated fever?",
                "icmr_dhr_monsoon_auf_scrub_typhus_leptospirosis_typhoid.md",
            ),
            (
                "How does NCVBDC monitor insecticide resistance bioassays and malaria microscopy QA blind cross-checking?",
                "ncvbdc_entomology_insecticide_resistance_and_microscopy_qa.md",
            ),
        ]
        for q, expected_file in cases:
            res = client.post("/api/chat", json={"message": q, "top_k": 4})
            assert res.status_code == 200
            body = res.json()
            assert body["intent"] != "off_topic_redirect"
            cited = {s.get("file", "") for s in body.get("sources", [])}
            assert expected_file in cited, f"Expected {expected_file}, got {cited}"


def test_voice_command_rag_interlink_and_disease_filter():
    with TestClient(app) as client:
        res = client.post(
            "/api/voice/command",
            json={
                "transcript": "What are the spoken triage guidelines for Dengue, JE/AES, and 104 helpline in ASR District?",
                "lang_code": "en",
                "disease": "Malaria",
                "top_k": 4,
                "include_audio": False,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["intent"] != "off_topic_redirect"
        assert body.get("sources"), "Voice command must return grounded RAG sources"
        assert body.get("spoken_text") or body.get("answer")

        res_quick = client.post(
            "/api/voice/command",
            json={
                "transcript": "Give me the ASR District 1-3-7 SLA, Friday Dry Day, and 104 108 14555 helpline quick reference",
                "lang_code": "en",
                "top_k": 4,
                "include_audio": False,
            },
        )
        assert res_quick.status_code == 200
        q_body = res_quick.json()
        cited = {s.get("file", "") for s in q_body.get("sources", [])}
        assert "voice_multidisease_asr_quick_reference.md" in cited, f"Got {cited}"


def test_deep_resistance_lf_je_and_stop_diarrhoea_rag():
    with TestClient(app) as client:
        cases = [
            (
                "What is the WHO 5% pfhrp2 deletion threshold for switching to pLDH RDTs and how are pfkelch13 mutations monitored in TES?",
                "who_icmr_malaria_drug_and_rdt_resistance_pfhrp2_tes.md",
            ),
            (
                "What is the NCVBDC IDA triple-drug MDA regimen for Lymphatic Filariasis and why is PKDL a reservoir for Kala-Azar?",
                "ncvbdc_filariasis_ida_mda_and_kala_azar_pkdl_elimination.md",
            ),
            (
                "What is the UIP SA 14-14-2 vaccine schedule for Japanese Encephalitis, mannitol ICP care in AES, and Zika fetal ultrasound guidance?",
                "ncvbdc_je_aes_icu_uip_vaccine_and_zika_pregnancy.md",
            ),
            (
                "What is the MoHFW STOP Diarrhoea Campaign Plan A B C ORS Zinc protocol and halazone water chlorination for cholera?",
                "mohfw_stop_diarrhoea_campaign_cholera_and_anemia_malaria.md",
            ),
        ]
        for q, expected_file in cases:
            res = client.post("/api/chat", json={"message": q, "top_k": 4})
            assert res.status_code == 200
            body = res.json()
            assert body["intent"] != "off_topic_redirect"
            cited = {s.get("file", "") for s in body.get("sources", [])}
            assert expected_file in cited, f"Expected {expected_file}, got {cited}"


def test_voice_command_rag_interlink_and_disease_filter():
    with TestClient(app) as client:
        res = client.post(
            "/api/voice/command",
            json={
                "transcript": "What are the spoken triage guidelines for Dengue, JE/AES, and 104 helpline in ASR District?",
                "lang_code": "en",
                "disease": "Malaria",
                "top_k": 4,
                "include_audio": False,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["intent"] != "off_topic_redirect"
        assert body.get("sources"), "Voice command must return grounded RAG sources"
        assert body.get("spoken_text") or body.get("answer")

        res_quick = client.post(
            "/api/voice/command",
            json={
                "transcript": "Give me the ASR District 1-3-7 SLA, Friday Dry Day, and 104 108 14555 helpline quick reference",
                "lang_code": "en",
                "top_k": 4,
                "include_audio": False,
            },
        )
        assert res_quick.status_code == 200
        q_body = res_quick.json()
        cited = {s.get("file", "") for s in q_body.get("sources", [])}
        assert "voice_multidisease_asr_quick_reference.md" in cited, f"Got {cited}"
