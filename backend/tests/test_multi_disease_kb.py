"""Tests for multi-disease NCVBDC/ICMR/IDSP knowledge base, Disease Catalog API, case disease_type, and RAG chat."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import _ensure_schema_migrations, app
from app.seed import seed_database


@pytest.fixture
def isolated_client(tmp_path: Path):
    db_path = tmp_path / "test_multi_disease.db"
    test_engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine, future=True
    )
    Base.metadata.create_all(bind=test_engine)
    _ensure_schema_migrations(test_engine)

    seed_db = TestingSessionLocal()
    try:
        seed_database(seed_db)
    finally:
        seed_db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    prev_overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(prev_overrides)
        test_engine.dispose()


def test_get_diseases_catalog(isolated_client: TestClient):
    res = isolated_client.get("/api/diseases")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 9
    diseases = body["diseases"]
    names = {d["name"] for d in diseases}
    assert names == {
        "Malaria",
        "Dengue",
        "Chikungunya",
        "Yellow Fever",
        "Japanese Encephalitis (JE/AES)",
        "Lymphatic Filariasis",
        "Kala-Azar",
        "Zika",
        "Diarrhea (ADD)",
    }
    required_keys = {
        "code",
        "name",
        "category",
        "vector",
        "key_symptoms",
        "diagnostic_test",
        "primary_treatment",
        "danger_signs",
        "program",
    }
    for d in diseases:
        assert required_keys.issubset(d.keys())
        assert all(bool(d[k]) for k in required_keys)


def test_cases_disease_type_create_and_filter(isolated_client: TestClient):
    dengue_res = isolated_client.post(
        "/api/cases",
        json={
            "abha_id": "91-3344-5566-7788",
            "patient_name": "Killo Ramesh",
            "age_years": 26,
            "weight_kg": 58,
            "sex": "Male",
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Paderu",
            "village": "Chintalaveedhi",
            "latitude": 18.084,
            "longitude": 82.662,
            "disease_type": "Dengue",
            "test_type": "NS1 ELISA",
            "species": "DENV",
            "reported_by": "ASHA Satyavati",
        },
    )
    assert dengue_res.status_code == 201
    dengue_case = dengue_res.json()
    assert dengue_case["disease_type"] == "Dengue"
    assert "NSAID" in dengue_case["regimen_notes"] or "Paracetamol" in dengue_case["regimen_notes"]

    add_res = isolated_client.post(
        "/api/cases",
        json={
            "abha_id": "91-3344-5566-8899",
            "patient_name": "Korra Rani",
            "age_years": 4,
            "weight_kg": 14,
            "sex": "Female",
            "state": "Andhra Pradesh",
            "district": "Alluri Sitharama Raju",
            "block": "Chintapalli",
            "village": "Lothugedda",
            "latitude": 17.872,
            "longitude": 82.354,
            "disease_type": "Diarrhea (ADD)",
            "test_type": "Stool/Clinical",
            "species": "ADD/Vibrio",
            "reported_by": "ASHA Padmavathi",
        },
    )
    assert add_res.status_code == 201
    add_case = add_res.json()
    assert add_case["disease_type"] == "Diarrhea (ADD)"
    assert "ORS" in add_case["regimen_notes"]

    # Filter by disease_type
    filtered = isolated_client.get("/api/cases?disease_type=Dengue")
    assert filtered.status_code == 200
    rows = filtered.json()
    assert len(rows) == 1
    assert rows[0]["case_uid"] == dengue_case["case_uid"]


@pytest.mark.parametrize(
    ("disease", "question", "expected_kb_file"),
    [
        (
            "Dengue",
            "What are the Dengue warning signs, NS1 testing window, and why are NSAIDs contraindicated?",
            "ncvbdc_dengue_clinical_guidelines.md",
        ),
        (
            "Yellow Fever",
            "What are the MoHFW Yellow Fever travel vaccination certificate 10-day validity rules and danger signs?",
            "ncvbdc_chikungunya_zika_yellow_fever.md",
        ),
        (
            "Chikungunya",
            "How is Chikungunya fever and severe polyarthralgia diagnosed and treated under NCVBDC?",
            "ncvbdc_chikungunya_zika_yellow_fever.md",
        ),
        (
            "Zika",
            "What are the Zika virus precautions in pregnancy and microcephaly surveillance guidelines?",
            "ncvbdc_chikungunya_zika_yellow_fever.md",
        ),
        (
            "Japanese Encephalitis (JE/AES)",
            "What are the danger signs of Japanese Encephalitis AES and UIP JE vaccine schedule?",
            "ncvbdc_je_aes_and_filariasis_kala_azar.md",
        ),
        (
            "Lymphatic Filariasis",
            "Explain Lymphatic Filariasis MDA DEC Albendazole IDA and MMDP limb washing.",
            "ncvbdc_je_aes_and_filariasis_kala_azar.md",
        ),
        (
            "Kala-Azar",
            "How is Kala-Azar diagnosed with rK39 RDT and treated with single-dose Liposomal Amphotericin B?",
            "ncvbdc_je_aes_and_filariasis_kala_azar.md",
        ),
        (
            "Diarrhea (ADD)",
            "What is the ICMR ORS and 14-day Zinc dosage and Plan A B C dehydration protocol for Diarrhea ADD?",
            "icmr_idsp_diarrhea_and_febrile_syndromes.md",
        ),
    ],
)
def test_chat_multi_disease_rag_grounding(
    isolated_client: TestClient,
    disease: str,
    question: str,
    expected_kb_file: str,
):
    res = isolated_client.post(
        "/api/chat",
        json={"message": question, "disease": disease, "top_k": 4},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] != "off_topic_redirect", f"Unexpected off_topic_redirect for {disease}"
    assert body["answer"], f"Empty answer for {disease}"
    cited_files = {s.get("file", "") for s in body.get("sources", [])}
    assert expected_kb_file in cited_files, (
        f"Expected {expected_kb_file} in sources for {disease}, got {cited_files}"
    )


def test_chat_sources_include_four_new_kb_files(isolated_client: TestClient):
    res = isolated_client.get("/api/chat/sources")
    assert res.status_code == 200
    data = res.json()
    indexed = {f["file"] for f in data["files"]}
    for fname in (
        "ncvbdc_dengue_clinical_guidelines.md",
        "ncvbdc_chikungunya_zika_yellow_fever.md",
        "ncvbdc_je_aes_and_filariasis_kala_azar.md",
        "icmr_idsp_diarrhea_and_febrile_syndromes.md",
        "who_kaggle_malaria_india_sear_timeseries.md",
        "who_kaggle_malaria_global_dataset_summary.md",
        "kaggle_notebooks_eda_insights.md",
    ):
        assert fname in indexed


def test_kaggle_who_malaria_dataset_rag_grounding(isolated_client: TestClient):
    q1 = isolated_client.post(
        "/api/chat",
        json={"message": "How many malaria cases were reported in India from 2000 onwards in the WHO dataset?", "top_k": 4},
    )
    assert q1.status_code == 200
    b1 = q1.json()
    assert b1["intent"] != "off_topic_redirect"
    assert any("who_kaggle_malaria_india_sear_timeseries.md" in s.get("file", "") for s in b1.get("sources", []))

    q2 = isolated_client.post(
        "/api/chat",
        json={"message": "Which countries have the highest global malaria burden in 2017 in the WHO Kaggle dataset?", "top_k": 4},
    )
    assert q2.status_code == 200
    b2 = q2.json()
    assert b2["intent"] != "off_topic_redirect"
    assert any("who_kaggle_malaria_global_dataset_summary.md" in s.get("file", "") for s in b2.get("sources", []))
