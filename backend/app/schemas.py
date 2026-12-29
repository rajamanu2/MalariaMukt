from datetime import datetime
from pydantic import BaseModel, Field


class CaseCreate(BaseModel):
    abha_id: str = Field(..., min_length=10, max_length=20)
    patient_name: str = Field(..., min_length=2, max_length=120)
    age_years: float = Field(..., ge=0.0, le=120.0)
    weight_kg: float = Field(..., ge=2.0, le=200.0)
    sex: str = Field(..., pattern="^(Male|Female|Other)$")
    pregnant: bool = False
    pregnancy_trimester: int = Field(0, ge=0, le=3)
    g6pd_deficient: bool = False
    severe_danger_signs: bool = False
    state: str
    district: str
    block: str
    village: str
    latitude: float = Field(..., ge=6.0, le=38.0)
    longitude: float = Field(..., ge=68.0, le=98.0)
    dpdp_consent_given: bool = True
    test_type: str = Field(..., pattern="^(RDT|Microscopy)$")
    species: str = Field(..., pattern="^(Negative|P\\. vivax|P\\. falciparum|Mixed)$")
    case_classification: str = Field("Indigenous", pattern="^(Indigenous|Imported|Relapse)$")
    reported_by: str = "ASHA Worker"


class CaseOut(BaseModel):
    id: int
    case_uid: str
    abha_id: str
    patient_name: str
    age_years: float
    weight_kg: float
    sex: str
    pregnant: bool
    pregnancy_trimester: int
    g6pd_deficient: bool
    severe_danger_signs: bool
    state: str
    district: str
    block: str
    village: str
    latitude: float
    longitude: float
    dpdp_consent_given: bool
    test_type: str
    species: str
    microscopy_slide_status: str
    case_classification: str
    regimen_name: str
    regimen_notes: str
    primaquine_blocked: bool
    primaquine_block_reason: str
    pq_days_completed: int
    pq_total_days: int
    treatment_failure_72h: bool
    ihip_form_type: str
    ihip_sync_status: str
    clinical_state: str
    reported_by: str
    created_at: datetime

    class Config:
        from_attributes = True


class CDSSPreviewRequest(BaseModel):
    age_years: float = Field(..., ge=0.0, le=120.0)
    weight_kg: float = Field(..., ge=2.0, le=200.0)
    pregnant: bool = False
    pregnancy_trimester: int = Field(0, ge=0, le=3)
    g6pd_deficient: bool = False
    severe_danger_signs: bool = False
    state: str
    species: str


class CDSSRecommendation(BaseModel):
    regimen_name: str
    regimen_notes: str
    primaquine_blocked: bool
    primaquine_block_reason: str
    pq_total_days: int
    is_emergency_referral: bool


class RRTDispatchRequest(BaseModel):
    assigned_team: str = Field(..., min_length=2, max_length=120)
    status: str = Field("Dispatched", pattern="^(Open|Dispatched|Resolved)$")


class StockUpdateRequest(BaseModel):
    quantity_available: int = Field(..., ge=0)
    irs_coverage_pct: float | None = Field(None, ge=0.0, le=100.0)


class PatientReportOut(BaseModel):
    id: int
    case_id: int
    report_type: str
    file_name: str
    content_type: str
    clinical_findings: str
    uploaded_by: str
    uploader_role: str
    ai_risk_level: str = ""
    ai_summary: str = ""
    created_at: datetime

    class Config:
        from_attributes = True


class CarePlanStepCreate(BaseModel):
    day_label: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=2, max_length=160)
    instructions: str = Field(..., min_length=2)
    category: str = Field("Medication", pattern="^(Medication|Diagnostic|Follow-Up|Referral|Vector Prevention)$")


class CarePlanStepOut(BaseModel):
    id: int
    case_id: int
    day_label: str
    title: str
    instructions: str
    category: str
    completed: bool
    completed_by: str
    completed_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True


class CarePlanToggleRequest(BaseModel):
    completed: bool
    completed_by: str = "Health Worker"


class WeeklyReportCreate(BaseModel):
    week_number: int = Field(..., ge=1, le=52)
    patient_state: str = Field(..., pattern="^(Under Treatment|Improving|Cured|Treatment Failure|Referred)$")
    fever_status: str = Field("Afebrile", pattern="^(Afebrile|Low-Grade Fever|High Fever)$")
    adherence_pct: int = Field(100, ge=0, le=100)
    parasite_clearance: str = Field("Pending", pattern="^(Pending|Cleared|Persistent)$")
    notes: str = ""
    reported_by: str = "ANM / PHC MO"
    uploader_role: str = "anm"


class WeeklyReportOut(BaseModel):
    id: int
    case_id: int
    week_number: int
    patient_state: str
    fever_status: str
    adherence_pct: int
    parasite_clearance: str
    notes: str
    reported_by: str
    uploader_role: str
    created_at: datetime

    class Config:
        from_attributes = True


class ClinicalStateUpdate(BaseModel):
    clinical_state: str = Field(..., pattern="^(Under Treatment|Improving|Cured|Treatment Failure|Referred)$")
    microscopy_slide_status: str | None = Field(None, pattern="^(Pending|Confirmed|Concordant|Not Required)$")


class ConsentUpdate(BaseModel):
    dpdp_consent_given: bool


class ScheduledVisitCreate(BaseModel):
    visit_type: str = Field(..., min_length=2, max_length=64)
    scheduled_date: str = Field(..., pattern="^\\d{4}-\\d{2}-\\d{2}$")
    time_slot: str = "09:00 AM - 11:00 AM"
    facility_or_location: str = Field(..., min_length=2, max_length=120)
    assigned_to: str = "Village ASHA / ANM"
    booked_by: str = "Health Worker"
    notes: str = ""


class ScheduledVisitOut(BaseModel):
    id: int
    case_id: int
    visit_type: str
    scheduled_date: str
    time_slot: str
    facility_or_location: str
    assigned_to: str
    status: str
    booked_by: str
    notes: str
    created_at: datetime

    class Config:
        from_attributes = True


class ScheduledVisitStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Scheduled|Completed|Missed|Cancelled)$")


class AutoBookRequest(BaseModel):
    visits: list[ScheduledVisitCreate]
    recommended_state: str | None = None
    booked_by: str = "AI Auto-Scheduler"


class VaultDocumentOut(BaseModel):
    id: int
    source: str = "vault"  # vault | case_report
    abha_id: str
    patient_name: str
    case_id: int | None = None
    folder: str
    title: str
    notes: str = ""
    file_name: str
    content_type: str
    file_url: str
    ai_risk_level: str = ""
    ai_summary: str = ""
    synced_to_rag: bool = True
    created_at: datetime


class HazardReportOut(BaseModel):
    id: int
    report_uid: str
    reporter_abha: str
    reporter_name: str
    reporter_role: str
    hazard_type: str
    severity: str
    description: str
    district: str
    block: str
    village: str
    address_hint: str
    latitude: float
    longitude: float
    photo_file_name: str = ""
    photo_url: str = ""
    status: str
    assigned_team: str
    resolution_notes: str = ""
    created_at: datetime
    updated_at: datetime


class HazardStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Reported|Assigned|In Progress|Cleaned)$")
    assigned_team: str | None = None
    resolution_notes: str | None = None
