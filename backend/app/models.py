from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MalariaCase(Base):
    __tablename__ = "malaria_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_uid: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    abha_id: Mapped[str] = mapped_column(String(20), index=True)
    patient_name: Mapped[str] = mapped_column(String(120))
    age_years: Mapped[float] = mapped_column(Float)
    weight_kg: Mapped[float] = mapped_column(Float)
    sex: Mapped[str] = mapped_column(String(16))
    pregnant: Mapped[bool] = mapped_column(Boolean, default=False)
    pregnancy_trimester: Mapped[int] = mapped_column(Integer, default=0)  # 0=NA, 1, 2, 3
    g6pd_deficient: Mapped[bool] = mapped_column(Boolean, default=False)
    severe_danger_signs: Mapped[bool] = mapped_column(Boolean, default=False)

    state: Mapped[str] = mapped_column(String(64), index=True)
    district: Mapped[str] = mapped_column(String(64), index=True)
    block: Mapped[str] = mapped_column(String(64), index=True)
    village: Mapped[str] = mapped_column(String(80))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)

    dpdp_consent_given: Mapped[bool] = mapped_column(Boolean, default=True)
    test_type: Mapped[str] = mapped_column(String(24))  # RDT | Microscopy
    species: Mapped[str] = mapped_column(String(32), index=True)  # Negative | P. vivax | P. falciparum | Mixed
    microscopy_slide_status: Mapped[str] = mapped_column(String(32), default="Not Required")  # Pending | Confirmed | Concordant | Not Required
    case_classification: Mapped[str] = mapped_column(String(24), default="Indigenous")  # Indigenous | Imported | Relapse

    regimen_name: Mapped[str] = mapped_column(String(120))
    regimen_notes: Mapped[str] = mapped_column(Text)
    primaquine_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    primaquine_block_reason: Mapped[str] = mapped_column(String(200), default="")
    pq_days_completed: Mapped[int] = mapped_column(Integer, default=0)
    pq_total_days: Mapped[int] = mapped_column(Integer, default=0)
    treatment_failure_72h: Mapped[bool] = mapped_column(Boolean, default=False)

    ihip_form_type: Mapped[str] = mapped_column(String(16), default="M1")  # M1 | M2
    ihip_sync_status: Mapped[str] = mapped_column(String(24), default="Synced")  # Pending | Synced
    clinical_state: Mapped[str] = mapped_column(String(32), default="Under Treatment", index=True)
    reported_by: Mapped[str] = mapped_column(String(80), default="ASHA Worker")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    followups: Mapped[list["FollowUpLog"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    integration_logs: Mapped[list["IntegrationLog"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    reports: Mapped[list["PatientReport"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    care_plan: Mapped[list["CarePlanStep"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    weekly_reports: Mapped[list["WeeklyReport"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    schedules: Mapped[list["ScheduledVisit"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    citizen_documents: Mapped[list["CitizenDocument"]] = relationship(
        back_populates="case"
    )


class FollowUpLog(Base):
    __tablename__ = "followup_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("malaria_cases.id"), index=True)
    day_number: Mapped[int] = mapped_column(Integer)
    dose_taken: Mapped[bool] = mapped_column(Boolean, default=True)
    fever_present: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(String(200), default="")
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="followups")


class RRTAlert(Base):
    __tablename__ = "rrt_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alert_uid: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64))
    block: Mapped[str] = mapped_column(String(64))
    village: Mapped[str] = mapped_column(String(80))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    case_count_1km: Mapped[int] = mapped_column(Integer)
    severity: Mapped[str] = mapped_column(String(24))  # High | Critical
    status: Mapped[str] = mapped_column(String(24), default="Open")  # Open | Dispatched | Resolved
    assigned_team: Mapped[str] = mapped_column(String(120), default="Unassigned")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class StockItem(Base):
    __tablename__ = "stock_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    block: Mapped[str] = mapped_column(String(64), index=True)
    district: Mapped[str] = mapped_column(String(64))
    commodity: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(32))  # Diagnostic | Antimalarial | VectorControl
    quantity_available: Mapped[int] = mapped_column(Integer)
    reorder_threshold: Mapped[int] = mapped_column(Integer)
    unit: Mapped[str] = mapped_column(String(24))
    irs_coverage_pct: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class IntegrationLog(Base):
    __tablename__ = "integration_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_id: Mapped[int | None] = mapped_column(ForeignKey("malaria_cases.id"), nullable=True, index=True)
    case_uid: Mapped[str] = mapped_column(String(32), index=True)
    target_system: Mapped[str] = mapped_column(String(32), index=True)  # IHIP-NCVBDC | ABDM-HIE-CM
    ack_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="Synced")
    payload_summary: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="integration_logs")


class PatientReport(Base):
    __tablename__ = "patient_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("malaria_cases.id"), index=True)
    report_type: Mapped[str] = mapped_column(String(64))
    file_name: Mapped[str] = mapped_column(String(200))
    stored_path: Mapped[str] = mapped_column(String(300))
    content_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream")
    clinical_findings: Mapped[str] = mapped_column(Text, default="")
    uploaded_by: Mapped[str] = mapped_column(String(100), default="ASHA Worker")
    uploader_role: Mapped[str] = mapped_column(String(32), default="anm")
    ai_risk_level: Mapped[str] = mapped_column(String(24), default="")
    ai_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="reports")


class CarePlanStep(Base):
    __tablename__ = "care_plan_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("malaria_cases.id"), index=True)
    day_label: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(160))
    instructions: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(32), default="Medication")
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_by: Mapped[str] = mapped_column(String(100), default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="care_plan")


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("malaria_cases.id"), index=True)
    week_number: Mapped[int] = mapped_column(Integer)
    patient_state: Mapped[str] = mapped_column(String(32))
    fever_status: Mapped[str] = mapped_column(String(32), default="Afebrile")
    adherence_pct: Mapped[int] = mapped_column(Integer, default=100)
    parasite_clearance: Mapped[str] = mapped_column(String(32), default="Pending")
    notes: Mapped[str] = mapped_column(Text, default="")
    reported_by: Mapped[str] = mapped_column(String(100), default="ANM")
    uploader_role: Mapped[str] = mapped_column(String(32), default="anm")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="weekly_reports")


class ScheduledVisit(Base):
    __tablename__ = "scheduled_visits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("malaria_cases.id"), index=True)
    visit_type: Mapped[str] = mapped_column(String(64))
    scheduled_date: Mapped[str] = mapped_column(String(20), index=True)
    time_slot: Mapped[str] = mapped_column(String(32), default="09:00 AM - 11:00 AM")
    facility_or_location: Mapped[str] = mapped_column(String(120))
    assigned_to: Mapped[str] = mapped_column(String(100), default="Village ASHA / ANM")
    status: Mapped[str] = mapped_column(String(24), default="Scheduled")
    booked_by: Mapped[str] = mapped_column(String(100), default="AI Auto-Scheduler")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="schedules")


class CitizenDocument(Base):
    """Patient-owned folder / gallery vault document, linked to ABHA ID & RAG."""

    __tablename__ = "citizen_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    abha_id: Mapped[str] = mapped_column(String(20), index=True)
    patient_name: Mapped[str] = mapped_column(String(120))
    case_id: Mapped[int | None] = mapped_column(ForeignKey("malaria_cases.id"), nullable=True, index=True)
    folder: Mapped[str] = mapped_column(String(48), default="Scan Reports")
    title: Mapped[str] = mapped_column(String(160))
    notes: Mapped[str] = mapped_column(Text, default="")
    file_name: Mapped[str] = mapped_column(String(200))
    stored_path: Mapped[str] = mapped_column(String(320))
    content_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream")
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    ai_risk_level: Mapped[str] = mapped_column(String(24), default="")
    ai_summary: Mapped[str] = mapped_column(Text, default="")
    synced_to_rag: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    case: Mapped["MalariaCase | None"] = relationship(back_populates="citizen_documents")


class HazardReport(Base):
    """Citizen or field-worker environmental danger report (stagnant water / mosquito breeding / garbage)."""

    __tablename__ = "hazard_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_uid: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    reporter_abha: Mapped[str] = mapped_column(String(20), index=True)
    reporter_name: Mapped[str] = mapped_column(String(120))
    reporter_role: Mapped[str] = mapped_column(String(32), default="citizen")
    hazard_type: Mapped[str] = mapped_column(String(64))
    severity: Mapped[str] = mapped_column(String(24), default="Medium")
    description: Mapped[str] = mapped_column(Text, default="")
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu")
    village: Mapped[str] = mapped_column(String(80), default="")
    address_hint: Mapped[str] = mapped_column(String(200), default="")
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    photo_file_name: Mapped[str] = mapped_column(String(200), default="")
    photo_stored_path: Mapped[str] = mapped_column(String(320), default="")
    photo_content_type: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(32), default="Reported", index=True)
    assigned_team: Mapped[str] = mapped_column(String(120), default="Unassigned")
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
