from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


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
    disease_type: str = Field("Malaria", max_length=64)
    test_type: str = Field(
        "RDT",
        pattern="^(RDT|Microscopy|NS1 ELISA|IgM ELISA|RT-PCR|rK39 RDT|Night Blood Smear|Stool/Clinical|Clinical)$",
    )
    species: str = Field(
        "Negative",
        pattern="^(Negative|P\\. vivax|P\\. falciparum|Mixed|DENV|CHIKV|JEV|W\\. bancrofti|L\\. donovani|ZIKV|ADD/Vibrio|Clinical)$",
    )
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
    disease_type: str = "Malaria"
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


class CaseResponse137Out(BaseModel):
    id: int
    case_id: int
    day1_notified_at: datetime | None = None
    day1_notified_by: str = ""
    day1_within_sla: bool = True
    day1_notes: str = ""
    day3_investigated_at: datetime | None = None
    day3_investigated_by: str = ""
    day3_travel_history: str = ""
    day3_likely_source: str = ""
    day3_classification_confirmed: str = ""
    day3_within_sla: bool = False
    day3_notes: str = ""
    day7_completed_at: datetime | None = None
    day7_completed_by: str = ""
    day7_racd_screened_households: int = 0
    day7_racd_slides_or_rdts: int = 0
    day7_vector_control_actions: str = ""
    day7_within_sla: bool = False
    day7_notes: str = ""
    overall_sla_status: str = "Day 1 Done"
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CaseResponse137Update(BaseModel):
    day1_notified_at: datetime | None = None
    day1_notified_by: str | None = None
    day1_notes: str | None = None
    day3_investigated_at: datetime | None = None
    day3_investigated_by: str | None = None
    day3_travel_history: str | None = None
    day3_likely_source: str | None = None
    day3_classification_confirmed: str | None = Field(None, pattern="^(|Indigenous|Imported|Relapse)$")
    day3_notes: str | None = None
    day7_completed_at: datetime | None = None
    day7_completed_by: str | None = None
    day7_racd_screened_households: int | None = Field(None, ge=0)
    day7_racd_slides_or_rdts: int | None = Field(None, ge=0)
    day7_vector_control_actions: str | None = None
    day7_notes: str | None = None
    mark_day1_done: bool = False
    mark_day3_done: bool = False
    mark_day7_done: bool = False


class FieldInspectionCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    block: str = "Paderu"
    phc_name: str = "Paderu PHC"
    sub_center: str = ""
    village: str = ""
    inspector_role: str = Field(..., min_length=2, max_length=32)
    inspector_name: str = Field(..., min_length=2, max_length=120)
    inspected_staff_role: str = "asha"
    inspected_staff_name: str = ""
    inspection_date: str | None = Field(None, pattern="^\\d{4}-\\d{2}-\\d{2}$")
    household_coverage_ok: bool = False
    fever_surveillance_ok: bool = False
    testing_ok: bool = False
    treatment_ok: bool = False
    followup_ok: bool = False
    llin_ok: bool = False
    irs_ok: bool = False
    registers_ok: bool = False
    reporting_ok: bool = False
    observations: str = ""
    corrective_action: str = ""


class FieldInspectionUpdate(BaseModel):
    household_coverage_ok: bool | None = None
    fever_surveillance_ok: bool | None = None
    testing_ok: bool | None = None
    treatment_ok: bool | None = None
    followup_ok: bool | None = None
    llin_ok: bool | None = None
    irs_ok: bool | None = None
    registers_ok: bool | None = None
    reporting_ok: bool | None = None
    observations: str | None = None
    corrective_action: str | None = None
    status: str | None = Field(None, pattern="^(Compliant|Needs Action|Critical Gap)$")


class FieldInspectionOut(BaseModel):
    id: int
    inspection_uid: str
    district: str
    block: str
    phc_name: str
    sub_center: str
    village: str
    inspector_role: str
    inspector_name: str
    inspected_staff_role: str
    inspected_staff_name: str
    inspection_date: str
    household_coverage_ok: bool
    fever_surveillance_ok: bool
    testing_ok: bool
    treatment_ok: bool
    followup_ok: bool
    llin_ok: bool
    irs_ok: bool
    registers_ok: bool
    reporting_ok: bool
    score_out_of_9: int
    compliance_pct: float
    observations: str
    corrective_action: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkCalendarTaskCreate(BaseModel):
    role: str = Field(..., min_length=2, max_length=32)
    cadence: str = Field(..., pattern="^(Daily|Weekly|Monthly)$")
    title: str = Field(..., min_length=2, max_length=180)
    description: str = ""
    scheduled_day_hint: str = ""
    due_date: str | None = Field(None, pattern="^\\d{4}-\\d{2}-\\d{2}$")
    district: str = "Alluri Sitharama Raju"
    block: str = "Paderu"
    sub_center: str = ""
    status: str = Field("Pending", pattern="^(Pending|In Progress|Completed|Overdue)$")
    priority: str = Field("Normal", pattern="^(Normal|High|Critical)$")


class WorkCalendarTaskUpdate(BaseModel):
    status: str = Field(..., pattern="^(Pending|In Progress|Completed|Overdue)$")
    completed_by: str = ""


class WorkCalendarTaskOut(BaseModel):
    id: int
    task_uid: str
    role: str
    cadence: str
    title: str
    description: str
    scheduled_day_hint: str
    due_date: str
    district: str
    block: str
    sub_center: str
    status: str
    priority: str
    completed_by: str
    completed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VectorControlLogCreate(BaseModel):
    format_code: str = Field(..., pattern="^VC[1-6]$")
    district: str = "Alluri Sitharama Raju"
    block: str = "Paderu"
    phc_name: str = ""
    village: str = ""
    reporting_period: str = ""
    target_units: int = Field(0, ge=0)
    covered_units: int = Field(0, ge=0)
    dry_day_observed: bool = False
    larvicide_used: str = ""
    llin_distributed: int = Field(0, ge=0)
    irs_rooms_sprayed: int = Field(0, ge=0)
    submitted_by: str = ""
    submitted_role: str = "mphw"
    remarks: str = ""


class VectorControlLogOut(BaseModel):
    id: int
    record_uid: str
    format_code: str
    format_title: str
    district: str
    block: str
    phc_name: str
    village: str
    reporting_period: str
    target_units: int
    covered_units: int
    coverage_pct: float
    dry_day_observed: bool
    larvicide_used: str
    llin_distributed: int
    irs_rooms_sprayed: int
    submitted_by: str
    submitted_role: str
    remarks: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 1. Governance: 12-Point Monthly District Review & Corrective Actions ---


class CorrectiveActionCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    phc: str = "Paderu PHC"
    block: str = "Paderu"
    observation: str = Field(..., min_length=3)
    assigned_to: str = Field(..., min_length=2)
    due_date: str = ""
    status: Literal["Open", "In Progress", "Closed"] = "Open"
    closure_notes: str = ""


class CorrectiveActionUpdate(BaseModel):
    observation: str | None = None
    assigned_to: str | None = None
    phc: str | None = None
    block: str | None = None
    due_date: str | None = None
    status: Literal["Open", "In Progress", "Closed"] | None = None
    closure_notes: str | None = None


class CorrectiveActionOut(BaseModel):
    id: int
    action_uid: str
    district: str
    phc: str
    block: str
    observation: str
    assigned_to: str
    due_date: str
    status: str
    closure_notes: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 2. Household Master Register & Fortnightly Active Surveillance ---


class HouseholdCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    block: str = "Paderu"
    village: str = Field(..., min_length=2)
    habitation: str = Field(..., min_length=2)
    head_of_household: str = Field(..., min_length=2)
    members_count: int = Field(4, ge=1, le=50)
    llin_distributed: int = Field(0, ge=0, le=50)
    llin_sleeping_verified: bool = False
    last_fortnightly_survey_date: str = ""
    fever_cases_found: int = Field(0, ge=0, le=50)
    missed_habitation: bool = False
    surveyed_by: str = "ASHA Worker"


class HouseholdUpdate(BaseModel):
    block: str | None = None
    village: str | None = None
    habitation: str | None = None
    head_of_household: str | None = None
    members_count: int | None = Field(None, ge=1, le=50)
    llin_distributed: int | None = Field(None, ge=0, le=50)
    llin_sleeping_verified: bool | None = None
    last_fortnightly_survey_date: str | None = None
    fever_cases_found: int | None = Field(None, ge=0, le=50)
    missed_habitation: bool | None = None
    surveyed_by: str | None = None


class HouseholdOut(BaseModel):
    id: int
    household_uid: str
    district: str
    block: str
    village: str
    habitation: str
    head_of_household: str
    members_count: int
    llin_distributed: int
    llin_sleeping_verified: bool
    last_fortnightly_survey_date: str
    fever_cases_found: int
    missed_habitation: bool
    surveyed_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 3. Urgent Escalation & Severe Case / Death Audit ---


class UrgentEscalationCreate(BaseModel):
    severity: Literal["Severe Malaria", "Malaria Death", "Unusual Cluster"]
    district: str = "Alluri Sitharama Raju"
    block: str = "Paderu"
    phc: str = "Paderu PHC"
    village: str = ""
    patient_name: str = ""
    case_uid: str = ""
    danger_signs: str = ""
    reported_by: str = ""
    escalated_to: str = "DMO & DM&HO"
    status: Literal["Open", "Acknowledged", "Resolved"] = "Open"
    audit_findings: str = ""
    referral_facility: str = ""


class UrgentEscalationUpdate(BaseModel):
    severity: Literal["Severe Malaria", "Malaria Death", "Unusual Cluster"] | None = None
    escalated_to: str | None = None
    status: Literal["Open", "Acknowledged", "Resolved"] | None = None
    danger_signs: str | None = None
    audit_findings: str | None = None
    referral_facility: str | None = None


class UrgentEscalationOut(BaseModel):
    id: int
    escalation_uid: str
    severity: str
    district: str
    block: str
    phc: str
    village: str
    patient_name: str
    case_uid: str
    danger_signs: str
    reported_by: str
    escalated_to: str
    status: str
    audit_findings: str
    referral_facility: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 4. PHC & Sub-Unit Microplan ---


class PhcMicroplanCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    phc: str = Field(..., min_length=2)
    subunit: str = ""
    block: str = "Paderu"
    high_risk_villages_count: int = Field(0, ge=0)
    priority_villages: str | list[str] = ""
    monthly_fever_target: int = Field(0, ge=0)
    monthly_rdt_target: int = Field(0, ge=0)
    irs_round1_date: str = ""
    irs_round2_date: str = ""
    llin_target: int = Field(0, ge=0)
    status: Literal["Draft", "Approved", "Active"] = "Active"
    prepared_by: str = ""


class PhcMicroplanUpdate(BaseModel):
    subunit: str | None = None
    high_risk_villages_count: int | None = Field(None, ge=0)
    priority_villages: str | list[str] | None = None
    monthly_fever_target: int | None = Field(None, ge=0)
    monthly_rdt_target: int | None = Field(None, ge=0)
    irs_round1_date: str | None = None
    irs_round2_date: str | None = None
    llin_target: int | None = Field(None, ge=0)
    status: Literal["Draft", "Approved", "Active"] | None = None
    prepared_by: str | None = None


class PhcMicroplanOut(BaseModel):
    id: int
    microplan_uid: str
    district: str
    phc: str
    subunit: str
    block: str
    high_risk_villages_count: int
    priority_villages: str
    monthly_fever_target: int
    monthly_rdt_target: int
    irs_round1_date: str
    irs_round2_date: str
    llin_target: int
    status: str
    prepared_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 5. Extended Logistics, Spray Equipment & Manpower Indents ---


class LogisticsIndentCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    category: Literal[
        "IRS Insecticide",
        "Spray Pumps & PPE",
        "IEC/BCC Materials",
        "Lab & Transport",
        "Manpower Vacancy",
    ]
    item_name: str = Field(..., min_length=2)
    phc: str = "Paderu PHC"
    block: str = "Paderu"
    current_qty: int = Field(0, ge=0)
    required_qty: int = Field(1, ge=0)
    urgency: Literal["Normal", "Urgent", "Critical"] = "Normal"
    escalated_to: Literal["DM&HO", "ITDA PO", "DMO"] = "DMO"
    status: Literal["Pending", "Approved", "Dispatched"] = "Pending"
    remarks: str = ""


class LogisticsIndentUpdate(BaseModel):
    current_qty: int | None = Field(None, ge=0)
    required_qty: int | None = Field(None, ge=0)
    urgency: Literal["Normal", "Urgent", "Critical"] | None = None
    escalated_to: Literal["DM&HO", "ITDA PO", "DMO"] | None = None
    status: Literal["Pending", "Approved", "Dispatched"] | None = None
    remarks: str | None = None


class LogisticsIndentOut(BaseModel):
    id: int
    indent_uid: str
    district: str
    category: str
    item_name: str
    phc: str
    block: str
    current_qty: int
    required_qty: int
    urgency: str
    escalated_to: str
    status: str
    remarks: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 6. Cross-Notification, Migrant Cases & Private Facility Reporting ---


class CrossNotificationCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    record_type: Literal["Migrant Cross-Notification", "Private Facility Report"]
    facility_or_source: str = Field(..., min_length=2)
    origin_district_or_state: str = ""
    current_block: str = "Paderu"
    village: str = ""
    patient_name: str = Field(..., min_length=2)
    species: str = "P. falciparum"
    test_type: str = "RDT"
    reported_by: str = ""
    status: Literal["Pending", "Verified", "Notified"] = "Pending"
    notes: str = ""


class CrossNotificationUpdate(BaseModel):
    origin_district_or_state: str | None = None
    current_block: str | None = None
    village: str | None = None
    species: str | None = None
    test_type: str | None = None
    status: Literal["Pending", "Verified", "Notified"] | None = None
    notes: str | None = None


class CrossNotificationOut(BaseModel):
    id: int
    notification_uid: str
    district: str
    record_type: str
    facility_or_source: str
    origin_district_or_state: str
    current_block: str
    village: str
    patient_name: str
    species: str
    test_type: str
    reported_by: str
    status: str
    notes: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 7. Entomological Surveillance & Larval Breeding Site Mapping ---


class EntomologySiteCreate(BaseModel):
    district: str = "Alluri Sitharama Raju"
    village: str = Field(..., min_length=2)
    block: str = "Paderu"
    habitat_type: Literal[
        "Perennial Stream",
        "Stagnant Pool",
        "Check Dam",
        "Paddy Field",
        "Domestic Container",
    ]
    latitude: float
    longitude: float
    vector_species: Literal["An. fluviatilis", "An. culicifacies", "Mixed"]
    larval_density: Literal["Low", "Moderate", "High"] = "Moderate"
    intervention: Literal[
        "Temephos Larvicide",
        "Gambusia Fish",
        "Source Reduction",
        "Pending",
    ] = "Pending"
    insecticide_susceptibility: str = "Susceptible to Alpha-Cypermethrin 5%"
    surveyed_by: str = ""
    status: Literal["Active", "Treated", "Cleared"] = "Active"


class EntomologySiteUpdate(BaseModel):
    larval_density: Literal["Low", "Moderate", "High"] | None = None
    intervention: Literal[
        "Temephos Larvicide",
        "Gambusia Fish",
        "Source Reduction",
        "Pending",
    ] | None = None
    insecticide_susceptibility: str | None = None
    status: Literal["Active", "Treated", "Cleared"] | None = None


class EntomologySiteOut(BaseModel):
    id: int
    site_uid: str
    district: str
    village: str
    block: str
    habitat_type: str
    latitude: float
    longitude: float
    vector_species: str
    larval_density: str
    intervention: str
    insecticide_susceptibility: str
    surveyed_by: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 8. ASHA / MPHW Digital Training & Refresher Certification Hub ---


class TrainingModuleOut(BaseModel):
    id: int
    module_code: str
    title_en: str
    title_te: str
    target_roles: str
    duration_mins: int
    summary_en: str
    summary_te: str
    key_points_en: str
    key_points_te: str
    guideline_ref: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TrainingCompletionCreate(BaseModel):
    staff_name: str = Field(..., min_length=2)
    role: str = Field(..., min_length=2)
    block: str = "Paderu"
    district: str = "Alluri Sitharama Raju"
    module_code: str = Field(..., min_length=2)
    quiz_score_pct: float = Field(..., ge=0.0, le=100.0)


class TrainingCompletionOut(BaseModel):
    id: int
    completion_uid: str
    staff_name: str
    role: str
    block: str
    district: str
    module_code: str
    quiz_score_pct: float
    certified: bool
    completed_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- 9. Offline-First Batch Sync ---


class OfflineSyncItem(BaseModel):
    client_uuid: str = Field(..., min_length=3)
    entity_type: Literal["case", "inspection", "household", "escalation"]
    payload: dict


class OfflineSyncBatchRequest(BaseModel):
    device_id: str = Field(..., min_length=2)
    role: str = "asha"
    items: list[OfflineSyncItem]


class OfflineSyncItemResult(BaseModel):
    client_uuid: str
    entity_type: str
    status: Literal["synced", "duplicate", "failed"]
    server_record_id: int | None = None
    server_uid: str = ""
    message: str = ""


class OfflineSyncBatchResponse(BaseModel):
    device_id: str
    synced_count: int
    duplicate_count: int
    failed_count: int
    results: list[OfflineSyncItemResult]
