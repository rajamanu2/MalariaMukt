"""Environmental Danger / Vector Cleanup reporting endpoints (live camera + GPS)."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.image_qc import ensure_image_quality
from app.models import HazardReport, utcnow
from app.schemas import HazardReportOut, HazardStatusUpdate

router = APIRouter(prefix="/api/hazards", tags=["Environmental Danger & Cleanup Reports"])

HAZARDS_DIR = Path(__file__).resolve().parents[2] / "uploads" / "hazards"


def _to_out(h: HazardReport) -> HazardReportOut:
    return HazardReportOut(
        id=h.id,
        report_uid=h.report_uid,
        reporter_abha=h.reporter_abha,
        reporter_name=h.reporter_name,
        reporter_role=h.reporter_role,
        hazard_type=h.hazard_type,
        severity=h.severity,
        description=h.description,
        district=h.district,
        block=h.block,
        village=h.village,
        address_hint=h.address_hint,
        latitude=h.latitude,
        longitude=h.longitude,
        photo_file_name=h.photo_file_name,
        photo_url=f"/api/hazards/{h.id}/photo" if h.photo_stored_path else "",
        status=h.status,
        assigned_team=h.assigned_team,
        resolution_notes=h.resolution_notes,
        created_at=h.created_at,
        updated_at=h.updated_at,
    )


@router.get("", response_model=list[HazardReportOut])
def list_hazards(
    district: str | None = None,
    abha_id: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(HazardReport)
    if district:
        q = q.filter(HazardReport.district == district)
    if abha_id:
        q = q.filter(HazardReport.reporter_abha == abha_id)
    if status:
        q = q.filter(HazardReport.status == status)
    items = q.order_by(HazardReport.created_at.desc()).all()
    return [_to_out(h) for h in items]


@router.post("", response_model=HazardReportOut, status_code=201)
async def create_hazard(
    reporter_abha: str = Form(...),
    reporter_name: str = Form(...),
    reporter_role: str = Form("citizen"),
    hazard_type: str = Form(...),
    severity: str = Form("Medium"),
    description: str = Form(""),
    district: str = Form("Alluri Sitharama Raju"),
    block: str = Form("Paderu"),
    village: str = Form(""),
    address_hint: str = Form(""),
    latitude: float = Form(...),
    longitude: float = Form(...),
    photo: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    count = db.query(HazardReport).count()
    report_uid = f"HZD-ASR-2026-{count + 1:03d}"

    photo_file_name = ""
    photo_stored_path = ""
    photo_content_type = ""
    if photo is not None and photo.filename:
        photo_bytes = await photo.read()
        ensure_image_quality(photo_bytes)
        HAZARDS_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = Path(photo.filename).name
        dest = HAZARDS_DIR / f"{report_uid}_{uuid4().hex[:8]}_{safe_name}"
        dest.write_bytes(photo_bytes)
        photo_file_name = safe_name
        photo_stored_path = str(dest)
        photo_content_type = photo.content_type or "image/jpeg"

    rec = HazardReport(
        report_uid=report_uid,
        reporter_abha=reporter_abha.strip(),
        reporter_name=reporter_name.strip(),
        reporter_role=reporter_role.strip() or "citizen",
        hazard_type=hazard_type.strip(),
        severity=severity.strip() or "Medium",
        description=description.strip(),
        district=district.strip() or "Alluri Sitharama Raju",
        block=block.strip() or "Paderu",
        village=village.strip(),
        address_hint=address_hint.strip(),
        latitude=latitude,
        longitude=longitude,
        photo_file_name=photo_file_name,
        photo_stored_path=photo_stored_path,
        photo_content_type=photo_content_type,
        status="Reported",
        assigned_team="Pending Assignment",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return _to_out(rec)


@router.get("/{hazard_id}/photo")
def get_hazard_photo(hazard_id: int, db: Session = Depends(get_db)):
    rec = db.query(HazardReport).filter(HazardReport.id == hazard_id).first()
    if not rec or not rec.photo_stored_path:
        raise HTTPException(status_code=404, detail="Hazard photo not found")
    path = Path(rec.photo_stored_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Photo file missing on disk")
    return FileResponse(
        path=str(path),
        media_type=rec.photo_content_type or "image/jpeg",
        filename=rec.photo_file_name or "hazard.jpg",
    )


@router.patch("/{hazard_id}", response_model=HazardReportOut)
def update_hazard_status(
    hazard_id: int,
    payload: HazardStatusUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(HazardReport).filter(HazardReport.id == hazard_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Hazard report not found")
    rec.status = payload.status
    if payload.assigned_team is not None:
        rec.assigned_team = payload.assigned_team.strip() or rec.assigned_team
    if payload.resolution_notes is not None:
        rec.resolution_notes = payload.resolution_notes.strip()
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return _to_out(rec)
