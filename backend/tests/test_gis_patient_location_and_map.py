"""Tests for patient live GPS location sharing and Raju-Bhai-style /api/gis/map-embed."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_patient_location_sharing_and_gis_map_embed():
    with TestClient(app) as client:
        # 1. Enable live location for seeded patient Killo Raju (ABHA 91-2814-6620-1104)
        res_post = client.post(
            "/api/gis/patient-location",
            json={
                "abha_id": "91-2814-6620-1104",
                "latitude": 18.0912,
                "longitude": 82.6714,
                "enabled": True,
            },
        )
        assert res_post.status_code == 200
        body = res_post.json()
        assert body["location_shared"] is True
        assert abs(body["latitude"] - 18.0912) < 1e-4
        assert abs(body["longitude"] - 82.6714) < 1e-4

        # 2. Verify GET /api/gis/patient-location
        res_get = client.get("/api/gis/patient-location?abha_id=91-2814-6620-1104")
        assert res_get.status_code == 200
        assert res_get.json()["location_shared"] is True

        # 3. Verify GET /api/gis/foci reflects location_shared
        res_foci = client.get("/api/gis/foci")
        assert res_foci.status_code == 200
        pins = res_foci.json()["pins"]
        killo_pins = [p for p in pins if p["patient_name"] == "Killo Raju"]
        assert killo_pins and killo_pins[0]["location_shared"] is True

        # 4. Verify interactive Satellite/Street HTML map embed
        res_map = client.get("/api/gis/map-embed")
        assert res_map.status_code == 200
        assert "leaflet" in res_map.text.lower()
        assert "Killo Raju" in res_map.text
        assert "GPS Live" in res_map.text

        # 5. Disable location sharing cleanly
        res_off = client.post(
            "/api/gis/patient-location",
            json={"abha_id": "91-2814-6620-1104", "enabled": False},
        )
        assert res_off.status_code == 200
        assert res_off.json()["location_shared"] is False
