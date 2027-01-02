"""Role-wise Daily / Weekly / Monthly Work Calendar & Pending Alerts endpoints."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import WorkCalendarTask, utcnow
from app.schemas import WorkCalendarTaskCreate, WorkCalendarTaskOut, WorkCalendarTaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Role Work Calendar & Alerts"])


@router.get("/calendar")
def get_work_calendar(
    role: str | None = None,
    cadence: str | None = None,
    district: str | None = None,
    block: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(WorkCalendarTask)
    if role and role != "all":
        q = q.filter(WorkCalendarTask.role == role)
    if district:
        q = q.filter(WorkCalendarTask.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(WorkCalendarTask.block == block)

    base_tasks = q.order_by(WorkCalendarTask.due_date.asc(), WorkCalendarTask.id.asc()).all()
    pending_alerts_count = sum(1 for t in base_tasks if t.status in {"Pending", "In Progress", "Overdue"})
    overdue_count = sum(1 for t in base_tasks if t.status == "Overdue")
    cadence_summary = {
        "Daily": sum(1 for t in base_tasks if t.cadence == "Daily"),
        "Weekly": sum(1 for t in base_tasks if t.cadence == "Weekly"),
        "Monthly": sum(1 for t in base_tasks if t.cadence == "Monthly"),
    }
    alerts = [
        {
            "task_id": t.id,
            "task_uid": t.task_uid,
            "role": t.role,
            "cadence": t.cadence,
            "title": t.title,
            "due_date": t.due_date,
            "scheduled_day_hint": t.scheduled_day_hint,
            "status": t.status,
            "priority": t.priority,
            "block": t.block,
        }
        for t in base_tasks
        if t.status != "Completed" and (t.status == "Overdue" or t.priority in {"High", "Critical"})
    ]

    tasks = base_tasks
    if cadence:
        tasks = [t for t in tasks if t.cadence == cadence]
    if status:
        tasks = [t for t in tasks if t.status == status]

    return {
        "role": role or "all",
        "pending_alerts_count": pending_alerts_count,
        "overdue_count": overdue_count,
        "cadence_summary": cadence_summary,
        "tasks": [WorkCalendarTaskOut.model_validate(t) for t in tasks],
        "alerts": alerts,
    }


@router.post("/calendar", response_model=WorkCalendarTaskOut, status_code=201)
def create_calendar_task(payload: WorkCalendarTaskCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if not data.get("due_date"):
        data["due_date"] = date.today().isoformat()
    uid = f"TSK-{payload.role.upper()[:6]}-{uuid4().hex[:6].upper()}"
    task = WorkCalendarTask(
        task_uid=uid,
        **data,
        completed_at=utcnow() if data["status"] == "Completed" else None,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/calendar/{task_id}", response_model=WorkCalendarTaskOut)
def update_calendar_task(
    task_id: int,
    payload: WorkCalendarTaskUpdate,
    db: Session = Depends(get_db),
):
    task = db.query(WorkCalendarTask).filter(WorkCalendarTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Work calendar task not found")
    task.status = payload.status
    if payload.status == "Completed":
        task.completed_by = payload.completed_by or task.completed_by or "ASR Health Staff"
        task.completed_at = utcnow()
    else:
        if payload.completed_by:
            task.completed_by = payload.completed_by
        task.completed_at = None
    db.commit()
    db.refresh(task)
    return task
