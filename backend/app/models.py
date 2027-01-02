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
    location_shared: Mapped[bool] = mapped_column(Boolean, default=False)
    location_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    dpdp_consent_given: Mapped[bool] = mapped_column(Boolean, default=True)
    disease_type: Mapped[str] = mapped_column(String(64), default="Malaria", index=True)
    test_type: Mapped[str] = mapped_column(String(24))  # RDT | Microscopy | NS1 ELISA | IgM ELISA | Clinical
    species: Mapped[str] = mapped_column(String(32), index=True)  # Negative | P. vivax | P. falciparum | Mixed | etc.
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
    response_137: Mapped["CaseResponse137 | None"] = relationship(
        back_populates="case", uselist=False, cascade="all, delete-orphan"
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
    location_shared: Mapped[bool] = mapped_column(Boolean, default=False)
    location_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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
    location_shared: Mapped[bool] = mapped_column(Boolean, default=False)
    location_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    photo_file_name: Mapped[str] = mapped_column(String(200), default="")
    photo_stored_path: Mapped[str] = mapped_column(String(320), default="")
    photo_content_type: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(32), default="Reported", index=True)
    assigned_team: Mapped[str] = mapped_column(String(120), default="Unassigned")
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CaseResponse137(Base):
    """Mandatory 1-3-7 malaria case notification, investigation, and focus response SLA."""

    __tablename__ = "case_responses_137"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("malaria_cases.id"), unique=True, index=True)

    day1_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    day1_notified_by: Mapped[str] = mapped_column(String(100), default="")
    day1_within_sla: Mapped[bool] = mapped_column(Boolean, default=True)
    day1_notes: Mapped[str] = mapped_column(Text, default="")

    day3_investigated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    day3_investigated_by: Mapped[str] = mapped_column(String(100), default="")
    day3_travel_history: Mapped[str] = mapped_column(String(160), default="")
    day3_likely_source: Mapped[str] = mapped_column(String(160), default="")
    day3_classification_confirmed: Mapped[str] = mapped_column(String(32), default="")
    day3_within_sla: Mapped[bool] = mapped_column(Boolean, default=False)
    day3_notes: Mapped[str] = mapped_column(Text, default="")

    day7_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    day7_completed_by: Mapped[str] = mapped_column(String(100), default="")
    day7_racd_screened_households: Mapped[int] = mapped_column(Integer, default=0)
    day7_racd_slides_or_rdts: Mapped[int] = mapped_column(Integer, default=0)
    day7_vector_control_actions: Mapped[str] = mapped_column(Text, default="")
    day7_within_sla: Mapped[bool] = mapped_column(Boolean, default=False)
    day7_notes: Mapped[str] = mapped_column(Text, default="")

    overall_sla_status: Mapped[str] = mapped_column(String(32), default="Day 1 Done", index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    case: Mapped["MalariaCase"] = relationship(back_populates="response_137")


class FieldInspection(Base):
    """Official 9-Point Supervisory Field Inspection Checklist."""

    __tablename__ = "field_inspections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    phc_name: Mapped[str] = mapped_column(String(100), default="Paderu PHC")
    sub_center: Mapped[str] = mapped_column(String(100), default="")
    village: Mapped[str] = mapped_column(String(100), default="")

    inspector_role: Mapped[str] = mapped_column(String(32), index=True)
    inspector_name: Mapped[str] = mapped_column(String(120))
    inspected_staff_role: Mapped[str] = mapped_column(String(32), default="asha")
    inspected_staff_name: Mapped[str] = mapped_column(String(120), default="")
    inspection_date: Mapped[str] = mapped_column(String(20), index=True)

    household_coverage_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    fever_surveillance_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    testing_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    treatment_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    followup_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    llin_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    irs_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    registers_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    reporting_ok: Mapped[bool] = mapped_column(Boolean, default=False)

    score_out_of_9: Mapped[int] = mapped_column(Integer, default=0)
    compliance_pct: Mapped[float] = mapped_column(Float, default=0.0)
    observations: Mapped[str] = mapped_column(Text, default="")
    corrective_action: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="Needs Action", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WorkCalendarTask(Base):
    """Role-wise Daily / Weekly / Monthly field work calendar & pending alerts."""

    __tablename__ = "work_calendar_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    task_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    role: Mapped[str] = mapped_column(String(32), index=True)
    cadence: Mapped[str] = mapped_column(String(16), index=True)  # Daily | Weekly | Monthly
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text, default="")
    scheduled_day_hint: Mapped[str] = mapped_column(String(100), default="")
    due_date: Mapped[str] = mapped_column(String(20), index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    sub_center: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(24), default="Pending", index=True)
    priority: Mapped[str] = mapped_column(String(24), default="Normal")
    completed_by: Mapped[str] = mapped_column(String(120), default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class VectorControlLog(Base):
    """NCVBDC VC1-VC6 Vector Control & Friday Dry Day operational logs."""

    __tablename__ = "vector_control_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    record_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    format_code: Mapped[str] = mapped_column(String(8), index=True)  # VC1..VC6
    format_title: Mapped[str] = mapped_column(String(160))
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    phc_name: Mapped[str] = mapped_column(String(100), default="")
    village: Mapped[str] = mapped_column(String(100), default="")
    reporting_period: Mapped[str] = mapped_column(String(40), default="")
    target_units: Mapped[int] = mapped_column(Integer, default=0)
    covered_units: Mapped[int] = mapped_column(Integer, default=0)
    coverage_pct: Mapped[float] = mapped_column(Float, default=0.0)
    dry_day_observed: Mapped[bool] = mapped_column(Boolean, default=False)
    larvicide_used: Mapped[str] = mapped_column(String(100), default="")
    llin_distributed: Mapped[int] = mapped_column(Integer, default=0)
    irs_rooms_sprayed: Mapped[int] = mapped_column(Integer, default=0)
    submitted_by: Mapped[str] = mapped_column(String(120), default="")
    submitted_role: Mapped[str] = mapped_column(String(32), default="mphw")
    remarks: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CorrectiveAction(Base):
    """12-Point Monthly District Review corrective-action tracker (Sec. 8F)."""

    __tablename__ = "corrective_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    action_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    phc: Mapped[str] = mapped_column(String(100), default="Paderu PHC", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    observation: Mapped[str] = mapped_column(Text)
    assigned_to: Mapped[str] = mapped_column(String(120))
    due_date: Mapped[str] = mapped_column(String(20), index=True)
    status: Mapped[str] = mapped_column(String(24), default="Open", index=True)  # Open | In Progress | Closed
    closure_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class HouseholdRegister(Base):
    """Household Master Register & Fortnightly Active Surveillance (NCVBDC 26 Sept 2025 Advisory)."""

    __tablename__ = "household_registers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    village: Mapped[str] = mapped_column(String(100), index=True)
    habitation: Mapped[str] = mapped_column(String(100), index=True)
    head_of_household: Mapped[str] = mapped_column(String(120))
    members_count: Mapped[int] = mapped_column(Integer, default=4)
    llin_distributed: Mapped[int] = mapped_column(Integer, default=0)
    llin_sleeping_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_fortnightly_survey_date: Mapped[str] = mapped_column(String(20), default="")
    fever_cases_found: Mapped[int] = mapped_column(Integer, default=0)
    missed_habitation: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    surveyed_by: Mapped[str] = mapped_column(String(120), default="ASHA Worker")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class UrgentEscalation(Base):
    """Urgent Escalation & Severe Malaria / Death Audit tracker."""

    __tablename__ = "urgent_escalations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    escalation_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    severity: Mapped[str] = mapped_column(String(32), index=True)  # Severe Malaria | Malaria Death | Unusual Cluster
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    phc: Mapped[str] = mapped_column(String(100), default="Paderu PHC", index=True)
    village: Mapped[str] = mapped_column(String(100), default="")
    patient_name: Mapped[str] = mapped_column(String(120), default="")
    case_uid: Mapped[str] = mapped_column(String(40), default="", index=True)
    danger_signs: Mapped[str] = mapped_column(Text, default="")
    reported_by: Mapped[str] = mapped_column(String(120), default="")
    escalated_to: Mapped[str] = mapped_column(String(120), default="DMO & DM&HO")
    status: Mapped[str] = mapped_column(String(24), default="Open", index=True)  # Open | Acknowledged | Resolved
    audit_findings: Mapped[str] = mapped_column(Text, default="")
    referral_facility: Mapped[str] = mapped_column(String(140), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PhcMicroplan(Base):
    """PHC & Sub-Unit Malaria Elimination Microplan."""

    __tablename__ = "phc_microplans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    microplan_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    phc: Mapped[str] = mapped_column(String(100), index=True)
    subunit: Mapped[str] = mapped_column(String(100), default="")
    block: Mapped[str] = mapped_column(String(64), index=True)
    high_risk_villages_count: Mapped[int] = mapped_column(Integer, default=0)
    priority_villages: Mapped[str] = mapped_column(Text, default="")
    monthly_fever_target: Mapped[int] = mapped_column(Integer, default=0)
    monthly_rdt_target: Mapped[int] = mapped_column(Integer, default=0)
    irs_round1_date: Mapped[str] = mapped_column(String(20), default="")
    irs_round2_date: Mapped[str] = mapped_column(String(20), default="")
    llin_target: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(24), default="Active", index=True)  # Draft | Approved | Active
    prepared_by: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class LogisticsIndent(Base):
    """Extended Logistics, Spray Equipment & Manpower Indent Tracker."""

    __tablename__ = "logistics_indents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    indent_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    category: Mapped[str] = mapped_column(String(48), index=True)
    item_name: Mapped[str] = mapped_column(String(160))
    phc: Mapped[str] = mapped_column(String(100), default="Paderu PHC", index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    current_qty: Mapped[int] = mapped_column(Integer, default=0)
    required_qty: Mapped[int] = mapped_column(Integer, default=0)
    urgency: Mapped[str] = mapped_column(String(24), default="Normal", index=True)  # Normal | Urgent | Critical
    escalated_to: Mapped[str] = mapped_column(String(32), default="DMO", index=True)  # DM&HO | ITDA PO | DMO
    status: Mapped[str] = mapped_column(String(24), default="Pending", index=True)  # Pending | Approved | Dispatched
    remarks: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CrossNotification(Base):
    """Cross-Notification, Migrant Cases & Private Facility Reporting."""

    __tablename__ = "cross_notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    notification_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    record_type: Mapped[str] = mapped_column(String(48), index=True)  # Migrant Cross-Notification | Private Facility Report
    facility_or_source: Mapped[str] = mapped_column(String(160))
    origin_district_or_state: Mapped[str] = mapped_column(String(120), default="")
    current_block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    village: Mapped[str] = mapped_column(String(100), default="")
    patient_name: Mapped[str] = mapped_column(String(120))
    species: Mapped[str] = mapped_column(String(32), default="P. falciparum", index=True)
    test_type: Mapped[str] = mapped_column(String(24), default="RDT")
    reported_by: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(24), default="Pending", index=True)  # Pending | Verified | Notified
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EntomologySite(Base):
    """Entomological Surveillance & Larval Breeding Site Mapping."""

    __tablename__ = "entomology_sites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    site_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    village: Mapped[str] = mapped_column(String(100), index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    habitat_type: Mapped[str] = mapped_column(String(48), index=True)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    vector_species: Mapped[str] = mapped_column(String(48), index=True)
    larval_density: Mapped[str] = mapped_column(String(24), default="Moderate", index=True)  # Low | Moderate | High
    intervention: Mapped[str] = mapped_column(String(64), default="Pending")
    insecticide_susceptibility: Mapped[str] = mapped_column(String(120), default="Susceptible to Alpha-Cypermethrin 5%")
    surveyed_by: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(24), default="Active", index=True)  # Active | Treated | Cleared
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TrainingModule(Base):
    """Bilingual (English + Telugu) NCVBDC 2025 ASHA / MPHW Training Modules."""

    __tablename__ = "training_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    module_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    title_en: Mapped[str] = mapped_column(String(200))
    title_te: Mapped[str] = mapped_column(String(240))
    target_roles: Mapped[str] = mapped_column(String(160), default="asha,anm,mphw")
    duration_mins: Mapped[int] = mapped_column(Integer, default=20)
    summary_en: Mapped[str] = mapped_column(Text, default="")
    summary_te: Mapped[str] = mapped_column(Text, default="")
    key_points_en: Mapped[str] = mapped_column(Text, default="")
    key_points_te: Mapped[str] = mapped_column(Text, default="")
    guideline_ref: Mapped[str] = mapped_column(String(160), default="NCVBDC 2025")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TrainingCompletion(Base):
    """Staff completion & refresher certification record for NCVBDC training modules."""

    __tablename__ = "training_completions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    completion_uid: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    staff_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(32), index=True)
    block: Mapped[str] = mapped_column(String(64), default="Paderu", index=True)
    district: Mapped[str] = mapped_column(String(64), default="Alluri Sitharama Raju", index=True)
    module_code: Mapped[str] = mapped_column(String(40), index=True)
    quiz_score_pct: Mapped[float] = mapped_column(Float, default=0.0)
    certified: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OfflineSyncReceipt(Base):
    """Idempotency ledger for offline-first mobile batch sync."""

    __tablename__ = "offline_sync_receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_uuid: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    device_id: Mapped[str] = mapped_column(String(100), index=True)
    role: Mapped[str] = mapped_column(String(32), default="asha")
    entity_type: Mapped[str] = mapped_column(String(32), index=True)
    server_record_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    server_uid: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(24), default="synced")
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    """CERT-In 185-Day Security & Access Audit Trail (DPDP Act 2023)."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    event_uid: Mapped[str] = mapped_column(String(48), unique=True, index=True)
    actor_role: Mapped[str] = mapped_column(String(48), index=True)
    actor_name: Mapped[str] = mapped_column(String(160), default="")
    action: Mapped[str] = mapped_column(String(64), index=True)
    resource: Mapped[str] = mapped_column(String(160), index=True)
    details: Mapped[str] = mapped_column(Text, default="")
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
