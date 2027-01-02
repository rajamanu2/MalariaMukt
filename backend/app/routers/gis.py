"""GIS Foci, Patient Live GPS Sharing, RRT Clusters & Raju-Bhai-style Satellite/Street Map Embed."""

from __future__ import annotations

import html as _html
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MalariaCase, RRTAlert
from app.schemas import RRTDispatchRequest

router = APIRouter(prefix="/api/gis", tags=["GIS Foci & RRT"])


class PatientLocationPayload(BaseModel):
    abha_id: str = Field(..., min_length=4, max_length=32)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    enabled: bool = True
    patient_name: str | None = None
    village: str | None = None


@router.get("/patient-location")
def get_patient_location(abha_id: str, db: Session = Depends(get_db)):
    case = (
        db.query(MalariaCase)
        .filter(MalariaCase.abha_id == abha_id.strip())
        .order_by(MalariaCase.created_at.desc())
        .first()
    )
    if not case:
        return {
            "abha_id": abha_id.strip(),
            "found": False,
            "location_shared": False,
            "latitude": None,
            "longitude": None,
            "location_updated_at": None,
        }
    return {
        "abha_id": case.abha_id,
        "found": True,
        "case_uid": case.case_uid,
        "patient_name": case.patient_name,
        "village": case.village,
        "location_shared": bool(case.location_shared),
        "latitude": case.latitude,
        "longitude": case.longitude,
        "location_updated_at": case.location_updated_at.isoformat() if case.location_updated_at else None,
    }


@router.post("/patient-location")
def update_patient_location(payload: PatientLocationPayload, db: Session = Depends(get_db)):
    cases = (
        db.query(MalariaCase)
        .filter(MalariaCase.abha_id == payload.abha_id.strip())
        .order_by(MalariaCase.created_at.desc())
        .all()
    )
    if not cases:
        raise HTTPException(status_code=404, detail="No malaria case record found for this ABHA ID")

    now = datetime.now(timezone.utc)
    for c in cases:
        c.location_shared = bool(payload.enabled)
        if payload.enabled and payload.latitude is not None and payload.longitude is not None:
            c.latitude = float(payload.latitude)
            c.longitude = float(payload.longitude)
        c.location_updated_at = now
    db.commit()
    latest = cases[0]
    db.refresh(latest)
    return {
        "status": "updated",
        "abha_id": latest.abha_id,
        "case_uid": latest.case_uid,
        "patient_name": latest.patient_name,
        "location_shared": bool(latest.location_shared),
        "latitude": latest.latitude,
        "longitude": latest.longitude,
        "location_updated_at": latest.location_updated_at.isoformat() if latest.location_updated_at else None,
    }


@router.get("/foci")
def get_gis_foci(district: str | None = None, db: Session = Depends(get_db)):
    cq = db.query(MalariaCase)
    aq = db.query(RRTAlert)
    if district:
        cq = cq.filter(MalariaCase.district == district)
        aq = aq.filter(RRTAlert.district == district)
    cases = cq.all()
    alerts = aq.order_by(RRTAlert.created_at.desc()).all()
    return {
        "pins": [
            {
                "id": c.id,
                "case_uid": c.case_uid,
                "patient_name": c.patient_name,
                "village": c.village,
                "block": c.block,
                "district": c.district,
                "state": c.state,
                "latitude": c.latitude,
                "longitude": c.longitude,
                "location_shared": bool(c.location_shared),
                "location_updated_at": c.location_updated_at.isoformat() if c.location_updated_at else None,
                "species": c.species,
                "classification": c.case_classification,
                "regimen_name": c.regimen_name,
                "severe_danger_signs": c.severe_danger_signs,
            }
            for c in cases
        ],
        "rrt_alerts": [
            {
                "id": a.id,
                "alert_uid": a.alert_uid,
                "district": a.district,
                "block": a.block,
                "village": a.village,
                "latitude": a.latitude,
                "longitude": a.longitude,
                "case_count_1km": a.case_count_1km,
                "severity": a.severity,
                "status": a.status,
                "assigned_team": a.assigned_team,
            }
            for a in alerts
        ],
    }


@router.get("/map-embed", response_class=HTMLResponse)
def get_gis_map_embed(
    district: str | None = Query(default=None),
    species: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Interactive Google Satellite + Street Leaflet outbreak map for DMHO, ASHA, and all officers."""
    data = get_gis_foci(district=district, db=db)
    pins = data["pins"]
    if species and species.strip():
        pins = [p for p in pins if p["species"].lower() == species.strip().lower()]
    alerts = data["rrt_alerts"]

    pins_json = json.dumps(pins, ensure_ascii=False)
    alerts_json = json.dumps(alerts, ensure_ascii=False)
    title_txt = _html.escape(district or "Alluri Sitharama Raju / National")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>Malaria Outbreak GIS Map - {title_txt}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html, body, #map {{ margin: 0; padding: 0; width: 100%; height: 100%; font-family: system-ui, -apple-system, sans-serif; }}
  .badge {{ display:inline-block; padding:2px 7px; border-radius:999px; font-size:11px; font-weight:700; color:#fff; }}
  .gps-live {{ background:#0d9488; }}
  .dir-btn {{ display:inline-block; margin-top:6px; padding:5px 10px; border-radius:8px; background:#1d4ed8; color:#fff; text-decoration:none; font-size:12px; font-weight:600; }}
</style>
</head>
<body>
<div id="map"></div>
<script>
const PINS = {pins_json};
const ALERTS = {alerts_json};
const centerLat = PINS.length ? PINS[0].latitude : 18.0815;
const centerLng = PINS.length ? PINS[0].longitude : 82.6652;
const map = L.map('map', {{ zoomControl: true }}).setView([centerLat, centerLng], 10);

const sat = L.tileLayer('https://mt1.google.com/vt/lyrs=y&x={{x}}&y={{y}}&z={{z}}', {{ maxZoom: 20, attribution: 'Google Satellite' }});
const street = L.tileLayer('https://mt1.google.com/vt/lyrs=m&x={{x}}&y={{y}}&z={{z}}', {{ maxZoom: 20, attribution: 'Google Streets' }});
sat.addTo(map);
L.control.layers({{ 'Satellite': sat, 'Street': street }}).addTo(map);

const speciesColor = (sp) => {{
  const s = (sp || '').toLowerCase();
  if (s.includes('falciparum')) return '#dc2626';
  if (s.includes('mixed')) return '#7c3aed';
  if (s.includes('vivax')) return '#f59e0b';
  return '#059669';
}};

const bounds = [];
PINS.forEach((p) => {{
  if (typeof p.latitude !== 'number' || typeof p.longitude !== 'number') return;
  bounds.push([p.latitude, p.longitude]);
  const color = speciesColor(p.species);
  if (p.location_shared) {{
    L.circleMarker([p.latitude, p.longitude], {{
      radius: 16, color: '#0d9488', fillColor: '#14b8a6', fillOpacity: 0.25, weight: 2
    }}).addTo(map);
  }}
  const marker = L.circleMarker([p.latitude, p.longitude], {{
    radius: 8, color: '#ffffff', fillColor: color, fillOpacity: 0.95, weight: 2
  }}).addTo(map);
  const gpsTag = p.location_shared ? ' <span class="badge gps-live">GPS Live</span>' : '';
  const dirUrl = 'https://www.google.com/maps/dir/?api=1&destination=' + p.latitude + ',' + p.longitude;
  marker.bindPopup(
    '<b>' + p.patient_name + '</b>' + gpsTag + '<br/>' +
    '<small>' + p.case_uid + ' · ' + p.village + ', ' + p.block + '</small><br/>' +
    '<span class="badge" style="background:' + color + '">' + p.species + '</span><br/>' +
    '<small>' + (p.regimen_name || '') + '</small><br/>' +
    '<a class="dir-btn" href="' + dirUrl + '" target="_blank">Google Maps Directions</a>'
  );
}});

ALERTS.forEach((a) => {{
  if (typeof a.latitude !== 'number' || typeof a.longitude !== 'number') return;
  L.circle([a.latitude, a.longitude], {{
    radius: 1000,
    color: a.status === 'Open' ? '#dc2626' : '#059669',
    fillColor: a.status === 'Open' ? '#ef4444' : '#10b981',
    fillOpacity: 0.14,
    weight: 1.5,
    dashArray: '4 4'
  }}).addTo(map).bindPopup('<b>' + a.alert_uid + '</b> (' + a.status + ')<br/>' + a.village + ' · ' + a.case_count_1km + ' cases in 1km');
}});

if (bounds.length > 1) {{
  map.fitBounds(bounds, {{ padding: [28, 28], maxZoom: 13 }});
}}
</script>
</body>
</html>"""
    return HTMLResponse(content=html_doc)


@router.patch("/rrt/{alert_id}")
def dispatch_rrt(alert_id: int, payload: RRTDispatchRequest, db: Session = Depends(get_db)):
    alert = db.query(RRTAlert).filter(RRTAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="RRT Alert not found")
    alert.assigned_team = payload.assigned_team
    alert.status = payload.status
    db.commit()
    db.refresh(alert)
    return alert
