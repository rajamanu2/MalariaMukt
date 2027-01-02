"""ASHA / MPHW Digital Training & Refresher Certification Hub endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import TrainingCompletion, TrainingModule
from app.schemas import TrainingCompletionCreate, TrainingCompletionOut, TrainingModuleOut

router = APIRouter(
    prefix="/api/training",
    tags=["ASHA / MPHW Digital Training & Certification Hub"],
)


@router.get("")
def get_training_hub(
    role: str | None = None,
    block: str | None = None,
    db: Session = Depends(get_db),
):
    """Return bilingual (English + Telugu) NCVBDC 2025 training modules and completion records."""
    modules = db.query(TrainingModule).order_by(TrainingModule.id.asc()).all()
    if role:
        role_norm = role.strip().lower()
        modules = [
            m
            for m in modules
            if role_norm in {r.strip().lower() for r in m.target_roles.split(",") if r.strip()}
        ]

    comp_q = db.query(TrainingCompletion)
    if role:
        comp_q = comp_q.filter(TrainingCompletion.role == role.strip().lower())
    if block and block != "All Blocks (ASR)":
        comp_q = comp_q.filter(TrainingCompletion.block == block)
    completions = comp_q.order_by(
        TrainingCompletion.completed_at.desc(), TrainingCompletion.id.desc()
    ).all()

    total_completions = len(completions)
    certified_count = sum(1 for c in completions if c.certified)
    avg_score_pct = (
        round(sum(c.quiz_score_pct for c in completions) / total_completions, 1)
        if total_completions
        else 0.0
    )

    return {
        "modules": [TrainingModuleOut.model_validate(m) for m in modules],
        "completions": [TrainingCompletionOut.model_validate(c) for c in completions],
        "summary": {
            "total_modules": len(modules),
            "total_completions": total_completions,
            "certified_count": certified_count,
            "average_quiz_score_pct": avg_score_pct,
            "passing_threshold_pct": 70.0,
        },
    }


@router.post("/complete", response_model=TrainingCompletionOut, status_code=201)
def record_training_completion(
    payload: TrainingCompletionCreate,
    db: Session = Depends(get_db),
):
    mod = (
        db.query(TrainingModule)
        .filter(TrainingModule.module_code == payload.module_code)
        .first()
    )
    if not mod:
        raise HTTPException(
            status_code=404,
            detail=f"Training module '{payload.module_code}' not found",
        )

    uid = f"TRN-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    certified = payload.quiz_score_pct >= 70.0
    rec = TrainingCompletion(
        completion_uid=uid,
        staff_name=payload.staff_name,
        role=payload.role.strip().lower(),
        block=payload.block,
        district=payload.district,
        module_code=payload.module_code,
        quiz_score_pct=payload.quiz_score_pct,
        certified=certified,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
