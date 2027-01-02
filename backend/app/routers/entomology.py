"""Entomological Surveillance & Larval Breeding Site Mapping endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import EntomologySite, utcnow
from app.schemas import EntomologySiteCreate, EntomologySiteOut, EntomologySiteUpdate

router = APIRouter(
    prefix="/api/entomology",
    tags=["Entomological Surveillance & Larval Breeding Sites"],
)


@router.get("", response_model=list[EntomologySiteOut])
def list_entomology_sites(
    district: str | None = None,
    block: str | None = None,
    habitat_type: str | None = None,
    vector_species: str | None = None,
    larval_density: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(EntomologySite)
    if district:
        q = q.filter(EntomologySite.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(EntomologySite.block == block)
    if habitat_type:
        q = q.filter(EntomologySite.habitat_type == habitat_type)
    if vector_species:
        q = q.filter(EntomologySite.vector_species == vector_species)
    if larval_density:
        q = q.filter(EntomologySite.larval_density == larval_density)
    if status:
        q = q.filter(EntomologySite.status == status)
    return q.order_by(EntomologySite.created_at.desc(), EntomologySite.id.desc()).all()


@router.post("", response_model=EntomologySiteOut, status_code=201)
def create_entomology_site(payload: EntomologySiteCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    uid = f"ENT-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = EntomologySite(site_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/{site_id}", response_model=EntomologySiteOut)
def update_entomology_site(
    site_id: int,
    payload: EntomologySiteUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(EntomologySite).filter(EntomologySite.id == site_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Entomology breeding site not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
