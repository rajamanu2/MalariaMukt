from fastapi.testclient import TestClient
from app.icmr_cdss import compute_icmr_regimen
from app.main import app


def test_pv_radical_cure_and_contraindications():
    res = compute_icmr_regimen(
        age_years=25, weight_kg=60, pregnant=False, pregnancy_trimester=0,
        g6pd_deficient=False, severe_danger_signs=False, state="Odisha", species="P. vivax",
    )
    assert "Primaquine" in res.regimen_name
    assert res.primaquine_blocked is False
    assert res.pq_total_days == 14

    g6pd_res = compute_icmr_regimen(
        age_years=25, weight_kg=60, pregnant=False, pregnancy_trimester=0,
        g6pd_deficient=True, severe_danger_signs=False, state="Odisha", species="P. vivax",
    )
    assert g6pd_res.primaquine_blocked is True
    assert g6pd_res.pq_total_days == 0


def test_pf_ne_vs_rest_of_india_and_pregnancy():
    odisha = compute_icmr_regimen(
        age_years=30, weight_kg=55, pregnant=False, pregnancy_trimester=0,
        g6pd_deficient=False, severe_danger_signs=False, state="Odisha", species="P. falciparum",
    )
    assert "AS-SP" in odisha.regimen_name

    assam = compute_icmr_regimen(
        age_years=30, weight_kg=55, pregnant=False, pregnancy_trimester=0,
        g6pd_deficient=False, severe_danger_signs=False, state="Assam", species="P. falciparum",
    )
    assert "ACT-AL" in assam.regimen_name

    preg1 = compute_icmr_regimen(
        age_years=24, weight_kg=50, pregnant=True, pregnancy_trimester=1,
        g6pd_deficient=False, severe_danger_signs=False, state="Odisha", species="P. falciparum",
    )
    assert "Quinine" in preg1.regimen_name
    assert preg1.primaquine_blocked is True


def test_severe_malaria_referral():
    sev = compute_icmr_regimen(
        age_years=10, weight_kg=25, pregnant=False, pregnancy_trimester=0,
        g6pd_deficient=False, severe_danger_signs=True, state="Odisha", species="P. falciparum",
    )
    assert sev.is_emergency_referral is True
    assert "Artesunate IV/IM" in sev.regimen_name


def test_api_end_to_end():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert len(client.get("/api/cases").json()) >= 6
        summary = client.get("/api/ihip/summary").json()
        assert "m4_consolidated" in summary

        created = client.post(
            "/api/cases",
            json={
                "abha_id": "91-9988-7766-5544",
                "patient_name": "Kiran Oraon",
                "age_years": 22,
                "weight_kg": 52,
                "sex": "Male",
                "pregnant": False,
                "pregnancy_trimester": 0,
                "g6pd_deficient": False,
                "severe_danger_signs": False,
                "state": "Assam",
                "district": "Kokrajhar",
                "block": "Kachugaon",
                "village": "Gossaigaon East",
                "latitude": 26.463,
                "longitude": 90.089,
                "dpdp_consent_given": True,
                "test_type": "RDT",
                "species": "P. falciparum",
                "case_classification": "Indigenous",
                "reported_by": "ASHA Test",
            },
        )
        assert created.status_code == 201
        data = created.json()
        assert "ACT-AL" in data["regimen_name"]
        fhir = client.get(f"/api/cases/{data['id']}/fhir").json()
        assert fhir["resourceType"] == "Bundle"


def test_ihip_sync_abdm_push_and_integration_logs():
    with TestClient(app) as client:
        cases = client.get("/api/cases").json()
        assert len(cases) >= 1
        case_id = cases[0]["id"]

        sync_res = client.post(f"/api/cases/{case_id}/sync-ihip")
        assert sync_res.status_code == 200
        sync_data = sync_res.json()
        assert sync_data["ack_id"].startswith("IHIP-ACK-")
        assert sync_data["target_system"] == "IHIP-NCVBDC"
        assert sync_data["case"]["ihip_sync_status"] == "Synced"

        abdm_res = client.post(f"/api/cases/{case_id}/push-abdm")
        assert abdm_res.status_code == 200
        abdm_data = abdm_res.json()
        assert abdm_data["ack_id"].startswith("ABDM-TXN-")
        assert abdm_data["target_system"] == "ABDM-HIE-CM"
        assert abdm_data["bundle_summary"]["resource_count"] == 4
        assert "Patient" in abdm_data["bundle_summary"]["resource_types"]

        logs_res = client.get("/api/ihip/integration-logs")
        assert logs_res.status_code == 200
        logs = logs_res.json()
        assert len(logs) >= 2
        assert len(logs) <= 25
        ack_ids = {entry["ack_id"] for entry in logs}
        assert sync_data["ack_id"] in ack_ids
        assert abdm_data["ack_id"] in ack_ids

        assert client.post("/api/cases/999999/sync-ihip").status_code == 404
        assert client.post("/api/cases/999999/push-abdm").status_code == 404


def test_patient_dossier_reports_care_plan_and_weekly_state():
    with TestClient(app) as client:
        asr_cases = client.get("/api/cases?district=Alluri+Sitharama+Raju").json()
        assert len(asr_cases) >= 5
        case_id = asr_cases[0]["id"]

        dossier = client.get(f"/api/cases/{case_id}/dossier")
        assert dossier.status_code == 200
        d_json = dossier.json()
        assert len(d_json["care_plan"]) >= 2

        # Upload a real report file
        up_res = client.post(
            f"/api/cases/{case_id}/reports",
            data={
                "report_type": "Lab CBC / G6PD Report",
                "clinical_findings": "Hb 11.2 g/dL, G6PD Normal",
                "uploaded_by": "Dr. K. Venkata Rao",
                "uploader_role": "phc_mo",
            },
            files={"file": ("g6pd_lab.txt", b"G6PD Normal; Hb 11.2 g/dL", "text/plain")},
        )
        assert up_res.status_code == 201
        report_id = up_res.json()["id"]

        dl_res = client.get(f"/api/cases/{case_id}/reports/{report_id}/file")
        assert dl_res.status_code == 200
        assert b"G6PD Normal" in dl_res.content

        # Add & toggle a Care Plan step
        step_res = client.post(
            f"/api/cases/{case_id}/care-plan",
            json={
                "day_label": "Day 14",
                "title": "Final Clearance Slide",
                "instructions": "Repeat blood smear at PHC to confirm parasite clearance.",
                "category": "Diagnostic",
            },
        )
        assert step_res.status_code == 201
        step_id = step_res.json()["id"]

        tog_res = client.patch(
            f"/api/cases/{case_id}/care-plan/{step_id}",
            json={"completed": True, "completed_by": "ANM Satyavati"},
        )
        assert tog_res.status_code == 200
        assert tog_res.json()["completed"] is True

        # Submit Weekly Report & confirm clinical_state updates
        wk_res = client.post(
            f"/api/cases/{case_id}/weekly-reports",
            json={
                "week_number": 2,
                "patient_state": "Cured",
                "fever_status": "Afebrile",
                "adherence_pct": 100,
                "parasite_clearance": "Cleared",
                "notes": "Patient afebrile, full recovery.",
                "reported_by": "Dr. K. Venkata Rao",
                "uploader_role": "phc_mo",
            },
        )
        assert wk_res.status_code == 201
        updated_dossier = client.get(f"/api/cases/{case_id}/dossier").json()
        assert updated_dossier["case"]["clinical_state"] == "Cured"

        # Update DPDP consent
        consent_res = client.patch(
            f"/api/cases/{case_id}/consent",
            json={"dpdp_consent_given": False},
        )
        assert consent_res.status_code == 200
        assert consent_res.json()["dpdp_consent_given"] is False


def test_ai_report_scan_and_schedule_booking():
    with TestClient(app) as client:
        asr_cases = client.get("/api/cases?district=Alluri+Sitharama+Raju").json()
        case_id = asr_cases[0]["id"]

        up_res = client.post(
            f"/api/cases/{case_id}/reports",
            data={
                "report_type": "Lab CBC / G6PD Report",
                "clinical_findings": "P. falciparum +2, Hb 6.4 g/dL, G6PD deficient",
                "uploaded_by": "PHC Lab Tech",
                "uploader_role": "phc_mo",
            },
            files={"file": ("critical_lab.txt", b"P. falciparum +2\nHb 6.4 g/dL\nG6PD deficient", "text/plain")},
        )
        assert up_res.status_code == 201
        report_id = up_res.json()["id"]

        scan_res = client.post(f"/api/cases/{case_id}/reports/{report_id}/ai-scan")
        assert scan_res.status_code == 200
        scan = scan_res.json()
        assert scan["risk_level"] == "Critical"
        assert scan["recommended_state"] == "Referred"
        assert len(scan["red_flags"]) >= 2
        assert len(scan["proposed_visits"]) >= 1

        book_res = client.post(
            f"/api/cases/{case_id}/schedules/auto-book",
            json={
                "visits": scan["proposed_visits"],
                "recommended_state": scan["recommended_state"],
                "booked_by": "AI Auto-Scheduler (Verified by PHC MO)",
            },
        )
        assert book_res.status_code == 201
        booked = book_res.json()
        assert len(booked) >= 1

        dossier = client.get(f"/api/cases/{case_id}/dossier").json()
        assert dossier["case"]["clinical_state"] == "Referred"
        assert len(dossier["schedules"]) >= 1

        upd_res = client.patch(
            f"/api/cases/{case_id}/schedules/{booked[0]['id']}",
            json={"status": "Completed"},
        )
        assert upd_res.status_code == 200
        assert upd_res.json()["status"] == "Completed"


def test_abdm_status_and_async_bridge_callback():
    with TestClient(app) as client:
        st = client.get("/api/abdm/status")
        assert st.status_code == 200
        s_json = st.json()
        assert "abdm" in s_json and "ihip" in s_json
        assert "/api/abdm/bridge/v0.5/callback" in s_json["abdm"]["bridge_callback_url"]

        cb = client.post(
            "/api/abdm/bridge/v0.5/callback",
            json={
                "requestId": "req-test-001",
                "eventType": "on-confirm",
                "case_uid": "MLR-ASR-2026-001",
            },
        )
        assert cb.status_code == 202
        cb_json = cb.json()
        assert cb_json["status"] == "accepted"
        assert cb_json["ack_id"].startswith("ABDM-CB-")

        logs = client.get("/api/ihip/integration-logs").json()
        assert any(entry["ack_id"] == cb_json["ack_id"] for entry in logs)


def test_rag_chatbot_and_knowledge_sources():
    with TestClient(app) as client:
        src_res = client.get("/api/chat/sources")
        assert src_res.status_code == 200
        src = src_res.json()
        assert src["total_files"] >= 5
        folders = {f["folder"] for f in src["files"]}
        assert "context" in folders
        assert "knowledge_base" in folders

        chat_res = client.post(
            "/api/chat",
            json={"message": "What is the ICMR treatment for Plasmodium vivax and ASR district status?"},
        )
        assert chat_res.status_code == 200
        data = chat_res.json()
        assert "Chloroquine" in data["answer"] or "Primaquine" in data["answer"]
        assert len(data["sources"]) >= 1
        assert "total_cases" in data["live_stats"]
