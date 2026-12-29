from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MalariaCase, RRTAlert
from app.schemas import RRTDispatchRequest

router = APIRouter(prefix="/api/gis", tags=["GIS Foci & RRT"])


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
