export interface MalariaCase {
  id: number;
  case_uid: string;
  abha_id: string;
  patient_name: string;
  age_years: number;
  weight_kg: number;
  sex: string;
  pregnant: boolean;
  pregnancy_trimester: number;
  g6pd_deficient: boolean;
  severe_danger_signs: boolean;
  state: string;
  district: string;
  block: string;
  village: string;
  latitude: number;
  longitude: number;
  dpdp_consent_given: boolean;
  disease_type?: string;
  test_type: string;
  species: string;
  microscopy_slide_status: string;
  case_classification: string;
  regimen_name: string;
  regimen_notes: string;
  primaquine_blocked: boolean;
  primaquine_block_reason: string;
  pq_days_completed: number;
  pq_total_days: number;
  treatment_failure_72h: boolean;
  ihip_form_type: string;
  ihip_sync_status: string;
  clinical_state: string;
  reported_by: string;
  reported_by_role?: string;
  reported_by_level?: number;
  phone_number?: string;
  guardian_name?: string;
  habitation?: string;
  household_uid?: string;
  sub_center?: string;
  phc_name?: string;
  fever_onset_date?: string;
  symptoms_json?: string;
  vitals_json?: string;
  allergies_json?: string;
  g6pd_status?: "Untested" | "Normal" | "Deficient" | string;
  lactating_infant_lt6m?: boolean;
  comorbidities_json?: string;
  danger_signs_json?: string;
  rdt_lot_no?: string;
  slide_uid?: string;
  created_at: string;
}

export interface RRTAlert {
  id: number;
  alert_uid: string;
  district: string;
  block: string;
  village: string;
  latitude: number;
  longitude: number;
  case_count_1km: number;
  severity: string;
  status: string;
  assigned_team: string;
}

export interface StockItem {
  id: number;
  block: string;
  district: string;
  commodity: string;
  category: string;
  quantity_available: number;
  reorder_threshold: number;
  unit: string;
  irs_coverage_pct: number;
  low_stock: boolean;
}

export interface IhipSummary {
  m1_fever_cases_total: number;
  m2_microscopy_slides: number;
  m3_stock_items: number;
  m3_low_stock_alerts: number;
  m4_consolidated: {
    total_suspects_tested: number;
    total_positive: number;
    pf_cases: number;
    pv_cases: number;
    indigenous_cases: number;
    imported_cases: number;
    test_positivity_rate_pct: number;
    avg_14d_pq_adherence_pct: number;
    treatment_failures_72h: number;
  };
}

export interface CDSSRecommendation {
  regimen_name: string;
  regimen_notes: string;
  primaquine_blocked: boolean;
  primaquine_block_reason: string;
  pq_total_days: number;
  is_emergency_referral: boolean;
  diagnosis_icd10?: string;
  safety_warnings?: string[];
  line_items?: Record<string, unknown>[];
  clinical_advice?: string;
  followup_instructions?: string;
}

export interface RoleInfo {
  role: string;
  level: number;
  level_label: string;
  title: string;
  title_hi: string;
  title_te: string;
  auth_method: string;
  jurisdiction: string;
  demo_id: string;
  demo_name: string;
  default_block: string;
  accountability_summary: string;
}

export interface AuthSession {
  token: string;
  access_token?: string;
  token_type?: string;
  role: string;
  level: number;
  level_label?: string;
  role_title: string;
  user_name: string;
  identifier: string;
  district: string;
  block: string;
  sub_center: string;
  default_scope: "asr" | "india";
}

export interface IntegrationLog {
  id: number;
  case_id: number;
  case_uid: string;
  target_system: "IHIP-NCVBDC" | "ABDM-HIE-CM" | string;
  ack_id: string;
  status: string;
  payload_summary: string;
  created_at: string;
}

export interface IhipSyncResponse {
  ack_id: string;
  target_system: string;
  status: string;
  created_at: string;
  case: MalariaCase;
}

export interface AbdmPushResponse {
  ack_id: string;
  target_system: string;
  status: string;
  case_id: number;
  case_uid: string;
  created_at: string;
  bundle_summary: {
    bundle_id: string;
    resource_count: number;
    resource_types: string[];
    abha_id: string;
    profile: string;
  };
}

export interface PatientReport {
  id: number;
  case_id: number;
  report_type: string;
  file_name: string;
  content_type: string;
  clinical_findings: string;
  uploaded_by: string;
  uploader_role: string;
  ai_risk_level: string;
  ai_summary: string;
  ai_analysis_json?: string;
  sha256_hash?: string;
  created_at: string;
}

export interface CarePlanStep {
  id: number;
  case_id: number;
  day_label: string;
  title: string;
  instructions: string;
  category: string;
  completed: boolean;
  completed_by: string;
  completed_at: string | null;
  created_at: string;
}

export interface WeeklyReport {
  id: number;
  case_id: number;
  week_number: number;
  patient_state: string;
  fever_status: string;
  adherence_pct: number;
  parasite_clearance: string;
  notes: string;
  reported_by: string;
  uploader_role: string;
  created_at: string;
}

export interface ScheduledVisit {
  id: number;
  case_id: number;
  visit_type: string;
  scheduled_date: string;
  time_slot: string;
  facility_or_location: string;
  assigned_to: string;
  status: string;
  booked_by: string;
  notes: string;
  created_at: string;
}

export interface ProposedVisit {
  visit_type: string;
  scheduled_date: string;
  time_slot: string;
  facility_or_location: string;
  assigned_to: string;
  notes: string;
}

export interface AiScanResult {
  report_id: number;
  case_id: number;
  engine_mode: string;
  confidence_pct: number;
  extracted_species: string;
  biomarkers: string[];
  red_flags: string[];
  risk_level: string;
  recommended_state: string;
  summary: string;
  proposed_visits: ProposedVisit[];
}

export interface CaseResponse137 {
  id: number;
  case_id: number;
  day1_notified_at: string | null;
  day1_notified_by: string;
  day1_within_sla: boolean;
  day1_notes: string;
  day3_investigated_at: string | null;
  day3_investigated_by: string;
  day3_travel_history: string;
  day3_likely_source: string;
  day3_classification_confirmed: string;
  day3_within_sla: boolean;
  day3_notes: string;
  day7_completed_at: string | null;
  day7_completed_by: string;
  day7_racd_screened_households: number;
  day7_racd_slides_or_rdts: number;
  day7_vector_control_actions: string;
  day7_within_sla: boolean;
  day7_notes: string;
  overall_sla_status: string;
  updated_at: string;
}

export interface CaseResponse137Update {
  day1_notified_at?: string | null;
  day1_notified_by?: string | null;
  day1_notes?: string | null;
  day3_investigated_at?: string | null;
  day3_investigated_by?: string | null;
  day3_travel_history?: string | null;
  day3_likely_source?: string | null;
  day3_classification_confirmed?: "" | "Indigenous" | "Imported" | "Relapse" | null;
  day3_notes?: string | null;
  day7_completed_at?: string | null;
  day7_completed_by?: string | null;
  day7_racd_screened_households?: number | null;
  day7_racd_slides_or_rdts?: number | null;
  day7_vector_control_actions?: string | null;
  day7_notes?: string | null;
  mark_day1_done?: boolean;
  mark_day3_done?: boolean;
  mark_day7_done?: boolean;
}

export interface PatientDossier {
  case: MalariaCase;
  care_plan: CarePlanStep[];
  reports: PatientReport[];
  weekly_reports: WeeklyReport[];
  integration_logs: IntegrationLog[];
  schedules: ScheduledVisit[];
  response_137: CaseResponse137;
}

let _authToken: string | null =
  typeof window !== "undefined" ? sessionStorage.getItem("mm_auth_token") : null;

export function setAuthToken(token: string | null) {
  _authToken = token;
  if (typeof window !== "undefined") {
    if (token) sessionStorage.setItem("mm_auth_token", token);
    else sessionStorage.removeItem("mm_auth_token");
  }
}

export function getAuthToken(): string | null {
  return _authToken;
}

const fetch = (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
  const headers = new Headers(init?.headers);
  if (_authToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${_authToken}`);
  }
  return globalThis.fetch(input, { ...init, headers });
};

const json = async <T>(res: Response): Promise<T> => {
  if (!res.ok) {
    const raw = await res.text();
    let msg = "Service temporarily unavailable. Please try again.";
    try {
      const parsed = JSON.parse(raw);
      if (typeof parsed?.detail === "string" && parsed.detail.trim()) {
        msg = parsed.detail.trim();
      } else if (Array.isArray(parsed?.detail) && parsed.detail.length > 0) {
        msg = parsed.detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join("; ") || msg;
      }
    } catch {
      if (raw && !raw.startsWith("<")) msg = raw.slice(0, 220);
    }
    throw new Error(msg);
  }
  return res.json();
};

const ACRONYMS = new Set([
  "RDT", "ICMR", "NCVBDC", "IHIP", "ABDM", "G6PD", "CBC",
  "LLIN", "IRS", "ACT", "PQ", "WHO", "ASHA", "ANM", "PHC", "HB", "OCR",
]);

export function cleanUserText(raw: string): string {
  if (!raw) return "";
  return raw
    .replace(/\s*\[KB:\s*[^\]]+\]/g, "")
    .replace(/\s*\(Ref:\s*[^)]+\)/g, "")
    .replace(/\s*\(`(?:malaria_report_kb|knowledge_base|context|patient)\/[^`]+`\)/g, "")
    .replace(/[ \t]{2,}/g, " ")
    .trim();
}

export function friendlySourceLabel(folder: string, file: string, section = ""): string {
  if (folder.startsWith("patient/")) {
    return section || "Your Health Record";
  }
  const base = file
    .split("/")
    .pop()!
    .replace(/\.[^.]+$/, "")
    .replace(/^\d+[_-]+/, "")
    .replace(/[_-]+/g, " ")
    .trim();
  if (!base) return section || "Malaria Health Guide";
  return base
    .split(/\s+/)
    .map((w) => {
      const up = w.toUpperCase();
      return ACRONYMS.has(up) ? up : w.charAt(0).toUpperCase() + w.slice(1).toLowerCase();
    })
    .join(" ");
}

export interface VaultDocument {
  id: number;
  source: string;
  abha_id: string;
  patient_name: string;
  case_id: number | null;
  folder: string;
  title: string;
  notes: string;
  file_name: string;
  content_type: string;
  file_url: string;
  ai_risk_level: string;
  ai_summary: string;
  synced_to_rag: boolean;
  created_at: string;
}

export interface VaultFolderCount {
  name: string;
  count: number;
}

export interface VaultResponse {
  abha_id: string;
  patient_name: string;
  folder_path: string;
  folders: VaultFolderCount[];
  documents: VaultDocument[];
}

export interface HazardReport {
  id: number;
  report_uid: string;
  reporter_abha: string;
  reporter_name: string;
  reporter_role: string;
  hazard_type: string;
  severity: string;
  description: string;
  district: string;
  block: string;
  village: string;
  address_hint: string;
  latitude: number;
  longitude: number;
  photo_file_name: string;
  photo_url: string;
  status: string;
  assigned_team: string;
  resolution_notes: string;
  created_at: string;
  updated_at: string;
}

export interface HazardStatusUpdate {
  status: string;
  assigned_team?: string;
  resolution_notes?: string;
}

export interface FieldInspection {
  id: number;
  inspection_uid: string;
  district: string;
  block: string;
  phc_name: string;
  sub_center: string;
  village: string;
  inspector_role: string;
  inspector_name: string;
  inspected_staff_role: string;
  inspected_staff_name: string;
  inspection_date: string;
  household_coverage_ok: boolean;
  fever_surveillance_ok: boolean;
  testing_ok: boolean;
  treatment_ok: boolean;
  followup_ok: boolean;
  llin_ok: boolean;
  irs_ok: boolean;
  registers_ok: boolean;
  reporting_ok: boolean;
  score_out_of_9: number;
  compliance_pct: number;
  observations: string;
  corrective_action: string;
  status: "Compliant" | "Needs Action" | "Critical Gap" | string;
  created_at: string;
}

export interface FieldInspectionCreate {
  district?: string;
  block: string;
  phc_name: string;
  sub_center?: string;
  village?: string;
  inspector_role: string;
  inspector_name: string;
  inspected_staff_role: string;
  inspected_staff_name?: string;
  inspection_date?: string;
  household_coverage_ok: boolean;
  fever_surveillance_ok: boolean;
  testing_ok: boolean;
  treatment_ok: boolean;
  followup_ok: boolean;
  llin_ok: boolean;
  irs_ok: boolean;
  registers_ok: boolean;
  reporting_ok: boolean;
  observations?: string;
  corrective_action?: string;
}

export interface FieldInspectionUpdate {
  household_coverage_ok?: boolean;
  fever_surveillance_ok?: boolean;
  testing_ok?: boolean;
  treatment_ok?: boolean;
  followup_ok?: boolean;
  llin_ok?: boolean;
  irs_ok?: boolean;
  registers_ok?: boolean;
  reporting_ok?: boolean;
  observations?: string;
  corrective_action?: string;
  status?: "Compliant" | "Needs Action" | "Critical Gap";
}

export interface WorkCalendarTask {
  id: number;
  task_uid: string;
  role: string;
  cadence: "Daily" | "Weekly" | "Monthly" | string;
  title: string;
  description: string;
  scheduled_day_hint: string;
  due_date: string;
  district: string;
  block: string;
  sub_center: string;
  status: "Pending" | "In Progress" | "Completed" | "Overdue" | string;
  priority: "Normal" | "High" | "Critical" | string;
  completed_by: string;
  completed_at: string | null;
  created_at: string;
}

export interface WorkCalendarAlert {
  task_id: number;
  task_uid: string;
  role: string;
  cadence: string;
  title: string;
  due_date: string;
  scheduled_day_hint: string;
  status: string;
  priority: string;
  block: string;
}

export interface WorkCalendarResponse {
  role: string;
  pending_alerts_count: number;
  overdue_count: number;
  cadence_summary: Record<"Daily" | "Weekly" | "Monthly", number>;
  tasks: WorkCalendarTask[];
  alerts: WorkCalendarAlert[];
}

export interface WorkCalendarTaskCreate {
  role: string;
  cadence: "Daily" | "Weekly" | "Monthly";
  title: string;
  description?: string;
  scheduled_day_hint?: string;
  due_date?: string;
  district?: string;
  block?: string;
  sub_center?: string;
  status?: "Pending" | "In Progress" | "Completed" | "Overdue";
  priority?: "Normal" | "High" | "Critical";
}

export interface WorkCalendarTaskUpdate {
  status: "Pending" | "In Progress" | "Completed" | "Overdue";
  completed_by?: string;
}

export interface PhcRankingRow {
  rank: number;
  phc_name: string;
  block: string;
  district: string;
  composite_score: number;
  surveillance_coverage_pct: number;
  testing_quality_pct: number;
  treatment_quality_pct: number;
  timeliness_137_pct: number;
  vector_control_pct: number;
  mortality_zero_score: number;
  cases_tested: number;
  positives: number;
  tpr_pct: number;
  trend_label: string;
  evaluation_note: string;
}

export interface PhcRankingResponse {
  district: string;
  methodology_note: string;
  phcs: PhcRankingRow[];
}

export interface StaffKpiMetric {
  metric: string;
  target: number;
  actual: number;
  unit: string;
  status: "On Track" | "Watch" | "Action Needed" | string;
}

export interface StaffRoleKpis {
  role: string;
  level: number;
  title: string;
  composite_score: number;
  sla_137_pct: number;
  inspection_avg_score: number;
  pending_tasks: number;
  kpis: StaffKpiMetric[];
}

export interface StaffKpisResponse {
  district: string;
  evaluation_principle: string;
  roles: StaffRoleKpis[];
}

export interface VectorControlFormatMeta {
  format_code: "VC1" | "VC2" | "VC3" | "VC4" | "VC5" | "VC6" | string;
  format_title: string;
  frequency: string;
  responsible_roles: string[];
  description: string;
}

export interface VectorControlLog {
  id: number;
  record_uid: string;
  format_code: string;
  format_title: string;
  district: string;
  block: string;
  phc_name: string;
  village: string;
  reporting_period: string;
  target_units: number;
  covered_units: number;
  coverage_pct: number;
  dry_day_observed: boolean;
  larvicide_used: string;
  llin_distributed: number;
  irs_rooms_sprayed: number;
  submitted_by: string;
  submitted_role: string;
  remarks: string;
  created_at: string;
}

export interface VectorControlFormatsResponse {
  formats_meta: VectorControlFormatMeta[];
  records: VectorControlLog[];
}

export interface VectorControlLogCreate {
  format_code: "VC1" | "VC2" | "VC3" | "VC4" | "VC5" | "VC6";
  district?: string;
  block: string;
  phc_name?: string;
  village?: string;
  reporting_period?: string;
  target_units: number;
  covered_units: number;
  dry_day_observed: boolean;
  larvicide_used?: string;
  llin_distributed?: number;
  irs_rooms_sprayed?: number;
  submitted_by?: string;
  submitted_role?: string;
  remarks?: string;
}

// 1. Governance: 12-Point Monthly District Review & Corrective Actions
export interface MonthlyReviewAgendaItem {
  point_number: number;
  title: string;
  status: string;
  metric_summary: string;
  details: string | Record<string, unknown>;
  action_required: string;
}

export interface MonthlyDistrictReview {
  district: string;
  review_period: string;
  generated_at: string;
  mandate_reference: string;
  total_points: number;
  agenda_items: MonthlyReviewAgendaItem[];
  printable_summary: string;
}

export interface CorrectiveAction {
  id: number;
  action_uid: string;
  district: string;
  phc: string;
  block: string;
  observation: string;
  assigned_to: string;
  due_date: string;
  status: "Open" | "In Progress" | "Closed" | string;
  closure_notes: string;
  created_at: string;
  updated_at: string;
}

export interface CorrectiveActionCreate {
  district?: string;
  phc?: string;
  block?: string;
  observation: string;
  assigned_to: string;
  due_date?: string;
  status?: "Open" | "In Progress" | "Closed";
  closure_notes?: string;
}

export interface CorrectiveActionUpdate {
  observation?: string;
  assigned_to?: string;
  phc?: string;
  block?: string;
  due_date?: string;
  status?: "Open" | "In Progress" | "Closed";
  closure_notes?: string;
}

// 2. Households: Master Register & Fortnightly Active Surveillance
export interface HouseholdRecord {
  id: number;
  household_uid: string;
  district: string;
  block: string;
  village: string;
  habitation: string;
  head_of_household: string;
  members_count: number;
  llin_distributed: number;
  llin_sleeping_verified: boolean;
  last_fortnightly_survey_date: string;
  fever_cases_found: number;
  missed_habitation: boolean;
  surveyed_by: string;
  created_at: string;
  updated_at: string;
}

export interface HouseholdCreate {
  district?: string;
  block?: string;
  village: string;
  habitation: string;
  head_of_household: string;
  members_count?: number;
  llin_distributed?: number;
  llin_sleeping_verified?: boolean;
  last_fortnightly_survey_date?: string;
  fever_cases_found?: number;
  missed_habitation?: boolean;
  surveyed_by?: string;
}

export interface HouseholdUpdate {
  district?: string;
  block?: string;
  village?: string;
  habitation?: string;
  head_of_household?: string;
  members_count?: number;
  llin_distributed?: number;
  llin_sleeping_verified?: boolean;
  last_fortnightly_survey_date?: string;
  fever_cases_found?: number;
  missed_habitation?: boolean;
  surveyed_by?: string;
}

export interface MissedHabitationItem {
  id: number;
  household_uid: string;
  block: string;
  village: string;
  habitation: string;
  head_of_household: string;
  last_fortnightly_survey_date: string;
}

export interface HouseholdSummary {
  district: string;
  block: string;
  total_households: number;
  surveyed_households: number;
  fortnightly_coverage_pct: number;
  missed_habitations_count: number;
  missed_habitations: MissedHabitationItem[];
  total_llin_distributed: number;
  llin_sleeping_verified_count: number;
  actual_llin_sleeping_pct: number;
  total_fever_cases_found: number;
  advisory_reference: string;
}

// 3. Urgent Escalations & Severe Case / Death Audit
export interface UrgentEscalation {
  id: number;
  escalation_uid: string;
  severity: "Severe Malaria" | "Malaria Death" | "Unusual Cluster" | string;
  district: string;
  block: string;
  phc: string;
  village: string;
  patient_name: string;
  case_uid: string;
  danger_signs: string;
  reported_by: string;
  escalated_to: string;
  status: "Open" | "Acknowledged" | "Resolved" | string;
  audit_findings: string;
  referral_facility: string;
  created_at: string;
  updated_at: string;
}

export interface UrgentEscalationCreate {
  severity: "Severe Malaria" | "Malaria Death" | "Unusual Cluster";
  district?: string;
  block?: string;
  phc?: string;
  village?: string;
  patient_name?: string;
  case_uid?: string;
  danger_signs?: string;
  reported_by?: string;
  escalated_to?: string;
  status?: "Open" | "Acknowledged" | "Resolved";
  audit_findings?: string;
  referral_facility?: string;
}

export interface UrgentEscalationUpdate {
  severity?: "Severe Malaria" | "Malaria Death" | "Unusual Cluster";
  escalated_to?: string;
  status?: "Open" | "Acknowledged" | "Resolved";
  danger_signs?: string;
  audit_findings?: string;
  referral_facility?: string;
}

// 4. PHC Microplans & 5-Year Seasonal Trends
export interface PhcMicroplan {
  id: number;
  microplan_uid: string;
  district: string;
  phc: string;
  subunit: string;
  block: string;
  high_risk_villages_count: number;
  priority_villages: string;
  monthly_fever_target: number;
  monthly_rdt_target: number;
  irs_round1_date: string;
  irs_round2_date: string;
  llin_target: number;
  status: "Draft" | "Approved" | "Active" | string;
  prepared_by: string;
  created_at: string;
  updated_at: string;
}

export interface PhcMicroplanCreate {
  district?: string;
  phc: string;
  subunit?: string;
  block?: string;
  high_risk_villages_count?: number;
  priority_villages: string | string[];
  monthly_fever_target?: number;
  monthly_rdt_target?: number;
  irs_round1_date?: string;
  irs_round2_date?: string;
  llin_target?: number;
  status?: "Draft" | "Approved" | "Active";
  prepared_by?: string;
}

export interface PhcMicroplanUpdate {
  subunit?: string;
  block?: string;
  high_risk_villages_count?: number;
  priority_villages?: string | string[];
  monthly_fever_target?: number;
  monthly_rdt_target?: number;
  irs_round1_date?: string;
  irs_round2_date?: string;
  llin_target?: number;
  status?: "Draft" | "Approved" | "Active";
  prepared_by?: string;
}

export interface SeasonalMonthPoint {
  month: string;
  y2022: number;
  y2023: number;
  y2024: number;
  y2025: number;
  y2026: number;
  season: string;
}

export interface ForestFringeVillage {
  village: string;
  block: string;
  phc: string;
  api_per_1000: number;
  dominant_vector: string;
  risk_tier: string;
  priority_action: string;
}

export interface SeasonalTrendsResponse {
  district: string;
  years: number[];
  annual_totals: Record<string, number>;
  five_year_reduction_pct: number;
  monthly_trends: SeasonalMonthPoint[];
  monsoon_surge_summary: {
    peak_months: string;
    monsoon_share_pct: number;
    irs_round1_window: string;
    irs_round2_window: string;
    advisory: string;
  };
  high_risk_forest_fringe_villages: ForestFringeVillage[];
  active_microplans_count: number;
  total_high_risk_villages_planned: number;
}

// 5. Extended Logistics, Spray Equipment & Manpower Indents
export interface LogisticsIndent {
  id: number;
  indent_uid: string;
  district: string;
  category:
    | "IRS Insecticide"
    | "Spray Pumps & PPE"
    | "IEC/BCC Materials"
    | "Lab & Transport"
    | "Manpower Vacancy"
    | string;
  item_name: string;
  phc: string;
  block: string;
  current_qty: number;
  required_qty: number;
  urgency: "Normal" | "Urgent" | "Critical" | string;
  escalated_to: "DM&HO" | "ITDA PO" | "DMO" | string;
  status: "Pending" | "Approved" | "Dispatched" | string;
  remarks: string;
  created_at: string;
  updated_at: string;
}

export interface LogisticsIndentCreate {
  district?: string;
  category:
    | "IRS Insecticide"
    | "Spray Pumps & PPE"
    | "IEC/BCC Materials"
    | "Lab & Transport"
    | "Manpower Vacancy";
  item_name: string;
  phc?: string;
  block?: string;
  current_qty?: number;
  required_qty?: number;
  urgency?: "Normal" | "Urgent" | "Critical";
  escalated_to?: "DM&HO" | "ITDA PO" | "DMO";
  status?: "Pending" | "Approved" | "Dispatched";
  remarks?: string;
}

export interface LogisticsIndentUpdate {
  current_qty?: number;
  required_qty?: number;
  urgency?: "Normal" | "Urgent" | "Critical";
  escalated_to?: "DM&HO" | "ITDA PO" | "DMO";
  status?: "Pending" | "Approved" | "Dispatched";
  remarks?: string;
}

// 6. Cross-Notification & Private Facility Reporting
export interface CrossNotification {
  id: number;
  notification_uid: string;
  district: string;
  record_type: "Migrant Cross-Notification" | "Private Facility Report" | string;
  facility_or_source: string;
  origin_district_or_state: string;
  current_block: string;
  village: string;
  patient_name: string;
  species: string;
  test_type: string;
  reported_by: string;
  status: "Pending" | "Verified" | "Notified" | string;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface CrossNotificationCreate {
  district?: string;
  record_type: "Migrant Cross-Notification" | "Private Facility Report";
  facility_or_source: string;
  origin_district_or_state?: string;
  current_block?: string;
  village?: string;
  patient_name: string;
  species?: string;
  test_type?: string;
  reported_by?: string;
  status?: "Pending" | "Verified" | "Notified";
  notes?: string;
}

export interface CrossNotificationUpdate {
  origin_district_or_state?: string;
  current_block?: string;
  village?: string;
  species?: string;
  test_type?: string;
  status?: "Pending" | "Verified" | "Notified";
  notes?: string;
}

// 7. Entomological Surveillance & Larval Breeding Sites
export interface EntomologySite {
  id: number;
  site_uid: string;
  district: string;
  village: string;
  block: string;
  habitat_type:
    | "Perennial Stream"
    | "Stagnant Pool"
    | "Check Dam"
    | "Paddy Field"
    | "Domestic Container"
    | string;
  latitude: number;
  longitude: number;
  vector_species: "An. fluviatilis" | "An. culicifacies" | "Mixed" | string;
  larval_density: "Low" | "Moderate" | "High" | string;
  intervention:
    | "Temephos Larvicide"
    | "Gambusia Fish"
    | "Source Reduction"
    | "Pending"
    | string;
  insecticide_susceptibility: string;
  surveyed_by: string;
  status: "Active" | "Treated" | "Cleared" | string;
  created_at: string;
  updated_at: string;
}

export interface EntomologySiteCreate {
  district?: string;
  village: string;
  block?: string;
  habitat_type:
    | "Perennial Stream"
    | "Stagnant Pool"
    | "Check Dam"
    | "Paddy Field"
    | "Domestic Container";
  latitude: number;
  longitude: number;
  vector_species: "An. fluviatilis" | "An. culicifacies" | "Mixed";
  larval_density?: "Low" | "Moderate" | "High";
  intervention?: "Temephos Larvicide" | "Gambusia Fish" | "Source Reduction" | "Pending";
  insecticide_susceptibility?: string;
  surveyed_by?: string;
  status?: "Active" | "Treated" | "Cleared";
}

export interface EntomologySiteUpdate {
  larval_density?: "Low" | "Moderate" | "High";
  intervention?: "Temephos Larvicide" | "Gambusia Fish" | "Source Reduction" | "Pending";
  insecticide_susceptibility?: string;
  status?: "Active" | "Treated" | "Cleared";
}

// 8. Bilingual EN/TE ASHA & MPHW 2025 Training & Refresher Hub
export interface TrainingModule {
  id: number;
  module_code: string;
  title_en: string;
  title_te: string;
  target_roles: string;
  duration_mins: number;
  summary_en: string;
  summary_te: string;
  key_points_en: string[];
  key_points_te: string[];
  guideline_ref: string;
  created_at: string;
}

export interface TrainingCompletion {
  id: number;
  completion_uid: string;
  staff_name: string;
  role: string;
  block: string;
  district: string;
  module_code: string;
  quiz_score_pct: number;
  certified: boolean;
  completed_at: string;
}

export interface TrainingHubResponse {
  modules: TrainingModule[];
  completions: TrainingCompletion[];
  summary: {
    total_modules: number;
    total_completions: number;
    certified_count: number;
    average_quiz_score_pct: number;
    passing_threshold_pct: number;
  };
}

export interface TrainingCompleteCreate {
  staff_name: string;
  role: string;
  block?: string;
  district?: string;
  module_code: string;
  quiz_score_pct: number;
}

// 9. Offline Batch Sync
export interface SyncBatchItem {
  client_uuid: string;
  entity_type: "case" | "inspection" | "household" | "escalation" | "followup" | "vector_control";
  payload: Record<string, unknown>;
  captured_at?: string | null;
}

export interface SyncBatchRequest {
  device_id: string;
  role?: string;
  items: SyncBatchItem[];
}

export interface SyncBatchItemResult {
  client_uuid: string;
  entity_type: string;
  status: "synced" | "duplicate" | "failed" | string;
  server_record_id: number | null;
  server_uid: string | null;
  message: string;
}

export interface SyncBatchResponse {
  device_id: string;
  synced_count: number;
  duplicate_count: number;
  failed_count: number;
  results: SyncBatchItemResult[];
}

// 10. Multi-Disease NCVBDC / IDSP Catalog
export interface DiseaseInfo {
  code: string;
  name: string;
  category: string;
  vector: string;
  key_symptoms: string;
  diagnostic_test: string;
  primary_treatment: string;
  danger_signs: string;
  program: string;
}

export interface DiseaseCatalogResponse {
  total: number;
  diseases: DiseaseInfo[];
}

// 11. CERT-In 185-Day Compliance & Security Audit Log
export interface ComplianceAuditLog {
  id: number;
  event_uid: string;
  actor_role: string;
  actor_name: string;
  action: string;
  resource: string;
  details: string;
  ip_address: string;
  created_at: string;
}

export interface ComplianceAuditLogsResponse {
  total: number;
  retention_policy: string;
  logs: ComplianceAuditLog[];
}

export const api = {
  listCases: (params?: {
    species?: string;
    classification?: string;
    ihip_form?: string;
    district?: string;
    block?: string;
    abha_id?: string;
    disease_type?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.species) qs.set("species", params.species);
    if (params?.classification) qs.set("classification", params.classification);
    if (params?.ihip_form) qs.set("ihip_form", params.ihip_form);
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.abha_id) qs.set("abha_id", params.abha_id);
    if (params?.disease_type) qs.set("disease_type", params.disease_type);
    const q = qs.toString();
    return fetch(`/api/cases${q ? `?${q}` : ""}`).then((r) => json<MalariaCase[]>(r));
  },
  previewCdss: (body: Record<string, unknown>) =>
    fetch("/api/cases/cdss-preview", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CDSSRecommendation>(r)),
  createCase: (body: Record<string, unknown>) =>
    fetch("/api/cases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<MalariaCase>(r)),
  logFollowup: (caseId: number, feverPresent = false) =>
    fetch(`/api/cases/${caseId}/followup?dose_taken=true&fever_present=${feverPresent}`, {
      method: "POST",
    }).then((r) => json<MalariaCase>(r)),
  getFhir: (caseId: number) => fetch(`/api/cases/${caseId}/fhir`).then((r) => json<unknown>(r)),
  getDossier: (caseId: number) =>
    fetch(`/api/cases/${caseId}/dossier`).then((r) => json<PatientDossier>(r)),
  uploadReport: (
    caseId: number,
    data: {
      report_type: string;
      clinical_findings: string;
      uploaded_by: string;
      uploader_role: string;
      file: File;
    }
  ) => {
    const fd = new FormData();
    fd.append("report_type", data.report_type);
    fd.append("clinical_findings", data.clinical_findings);
    fd.append("uploaded_by", data.uploaded_by);
    fd.append("uploader_role", data.uploader_role);
    fd.append("file", data.file);
    return fetch(`/api/cases/${caseId}/reports`, { method: "POST", body: fd }).then((r) =>
      json<PatientReport>(r)
    );
  },
  addCarePlanStep: (
    caseId: number,
    body: { day_label: string; title: string; instructions: string; category: string }
  ) =>
    fetch(`/api/cases/${caseId}/care-plan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CarePlanStep>(r)),
  toggleCarePlanStep: (caseId: number, stepId: number, completed: boolean, completed_by: string) =>
    fetch(`/api/cases/${caseId}/care-plan/${stepId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ completed, completed_by }),
    }).then((r) => json<CarePlanStep>(r)),
  addWeeklyReport: (
    caseId: number,
    body: {
      week_number: number;
      patient_state: string;
      fever_status: string;
      adherence_pct: number;
      parasite_clearance: string;
      notes: string;
      reported_by: string;
      uploader_role: string;
    }
  ) =>
    fetch(`/api/cases/${caseId}/weekly-reports`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<WeeklyReport>(r)),
  updateClinicalState: (
    caseId: number,
    clinical_state: string,
    microscopy_slide_status?: string
  ) =>
    fetch(`/api/cases/${caseId}/clinical-state`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ clinical_state, microscopy_slide_status }),
    }).then((r) => json<MalariaCase>(r)),
  updateConsent: (caseId: number, dpdp_consent_given: boolean) =>
    fetch(`/api/cases/${caseId}/consent`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dpdp_consent_given }),
    }).then((r) => json<MalariaCase>(r)),
  scanReport: (caseId: number, reportId: number) =>
    fetch(`/api/cases/${caseId}/reports/${reportId}/ai-scan`, { method: "POST" }).then((r) =>
      json<AiScanResult>(r)
    ),
  bookSchedule: (
    caseId: number,
    body: {
      visit_type: string;
      scheduled_date: string;
      time_slot: string;
      facility_or_location: string;
      assigned_to: string;
      booked_by: string;
      notes: string;
    }
  ) =>
    fetch(`/api/cases/${caseId}/schedules`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<ScheduledVisit>(r)),
  autoBookSchedules: (
    caseId: number,
    body: { visits: ProposedVisit[]; recommended_state?: string; booked_by: string }
  ) =>
    fetch(`/api/cases/${caseId}/schedules/auto-book`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<ScheduledVisit[]>(r)),
  updateScheduleStatus: (caseId: number, visitId: number, status: string) =>
    fetch(`/api/cases/${caseId}/schedules/${visitId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }).then((r) => json<ScheduledVisit>(r)),
  syncIhip: (caseId: number) =>
    fetch(`/api/cases/${caseId}/sync-ihip`, { method: "POST" }).then((r) => json<IhipSyncResponse>(r)),
  pushAbdm: (caseId: number) =>
    fetch(`/api/cases/${caseId}/push-abdm`, { method: "POST" }).then((r) => json<AbdmPushResponse>(r)),
  listIntegrationLogs: () =>
    fetch("/api/ihip/integration-logs").then((r) => json<IntegrationLog[]>(r)),
  listComplianceAuditLogs: (limit = 50) =>
    fetch(`/api/compliance/audit-logs?limit=${limit}`).then((r) =>
      json<ComplianceAuditLogsResponse>(r)
    ),
  getGisFoci: (district?: string) =>
    fetch(`/api/gis/foci${district ? `?district=${encodeURIComponent(district)}` : ""}`).then((r) =>
      json<{ pins: (MalariaCase & { location_shared?: boolean; location_updated_at?: string | null })[]; rrt_alerts: RRTAlert[] }>(r)
    ),
  getPatientLocation: (abhaId: string) =>
    fetch(`/api/gis/patient-location?abha_id=${encodeURIComponent(abhaId)}`).then((r) =>
      json<{
        abha_id: string;
        found: boolean;
        location_shared: boolean;
        latitude: number | null;
        longitude: number | null;
        location_updated_at?: string | null;
      }>(r)
    ),
  updatePatientLocation: (payload: {
    abha_id: string;
    latitude?: number | null;
    longitude?: number | null;
    enabled: boolean;
  }) =>
    fetch("/api/gis/patient-location", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) =>
      json<{
        status: string;
        abha_id: string;
        location_shared: boolean;
        latitude: number | null;
        longitude: number | null;
        location_updated_at?: string | null;
      }>(r)
    ),
  dispatchRrt: (alertId: number, assignedTeam: string, status = "Dispatched") =>
    fetch(`/api/gis/rrt/${alertId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ assigned_team: assignedTeam, status }),
    }).then((r) => json<RRTAlert>(r)),
  getIhipSummary: (district?: string) =>
    fetch(`/api/ihip/summary${district ? `?district=${encodeURIComponent(district)}` : ""}`).then(
      (r) => json<IhipSummary>(r)
    ),
  listStock: (district?: string) =>
    fetch(`/api/inventory${district ? `?district=${encodeURIComponent(district)}` : ""}`).then(
      (r) => json<StockItem[]>(r)
    ),
  updateStock: (id: number, quantity_available: number, irs_coverage_pct?: number) =>
    fetch(`/api/inventory/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quantity_available, irs_coverage_pct }),
    }).then((r) => json<StockItem>(r)),
  listRoles: () =>
    fetch("/api/auth/roles").then((r) =>
      json<{ roles: RoleInfo[]; environment?: string; allow_sandbox_otp?: boolean }>(r)
    ),
  sendOtp: (role: string, identifier: string) =>
    fetch("/api/auth/send-otp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role, identifier }),
    }).then((r) => json<{ status: string; message: string; sandbox_otp?: string }>(r)),
  login: (body: {
    role: string;
    identifier: string;
    otp: string;
    district: string;
    block: string;
    sub_center: string;
  }) =>
    fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })
      .then((r) => json<AuthSession>(r))
      .then((session) => {
        setAuthToken(session.access_token || session.token || null);
        return session;
      }),
  listDiseases: () =>
    fetch("/api/diseases").then((r) => json<DiseaseCatalogResponse>(r)),
  listChatSources: () => fetch("/api/chat/sources").then((r) => json<ChatSourcesInventory>(r)),
  uploadKnowledgeFile: (
    file: File,
    folder: "knowledge_base" | "context" = "knowledge_base",
    uploadedBy = "DMHO / Officer",
    role = "dmho"
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("folder", folder);
    fd.append("uploaded_by", uploadedBy);
    fd.append("role", role);
    return fetch("/api/chat/upload-knowledge", {
      method: "POST",
      body: fd,
    }).then((r) =>
      json<{
        status: string;
        folder: string;
        file: string;
        chunks_added: number;
        total_files: number;
        total_chunks: number;
      }>(r)
    );
  },
  sendChat: (
    message: string,
    opts?:
      | {
          top_k?: number;
          abha_id?: string;
          patient_name?: string;
          doc_id?: number;
          doc_source?: "vault" | "case_report" | string;
          lang_code?: string;
          role?: string;
          current_screen?: string;
          disease?: string;
        }
      | number,
    disease?: string
  ) => {
    const payload =
      typeof opts === "number"
        ? { message, top_k: opts, ...(disease ? { disease } : {}) }
        : {
            message,
            top_k: opts?.top_k ?? 4,
            ...(opts?.abha_id ? { abha_id: opts.abha_id } : {}),
            ...(opts?.patient_name ? { patient_name: opts.patient_name } : {}),
            ...(opts?.doc_id !== undefined ? { doc_id: opts.doc_id } : {}),
            ...(opts?.doc_source ? { doc_source: opts.doc_source } : {}),
            ...(opts?.lang_code ? { lang_code: opts.lang_code } : {}),
            ...(opts?.role ? { role: opts.role } : {}),
            ...(opts?.current_screen ? { current_screen: opts.current_screen } : {}),
            ...(opts?.disease || disease ? { disease: opts?.disease || disease } : {}),
          };
    return fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => json<ChatResponse>(r));
  },
  getVaultAnalysis: (docId: number, langCode?: string) =>
    fetch(
      `/api/vault/documents/${docId}/analysis${langCode ? `?lang_code=${encodeURIComponent(langCode)}` : ""}`
    ).then((r) => json<VaultAnalysisDetail>(r)),
  getCaseReportAnalysis: (caseId: number, reportId: number, langCode?: string) =>
    fetch(
      `/api/cases/${caseId}/reports/${reportId}/analysis${langCode ? `?lang_code=${encodeURIComponent(langCode)}` : ""}`
    ).then((r) => json<VaultAnalysisDetail>(r)),
  vaultFileUrl: (docId: number, download = false) =>
    `/api/vault/documents/${docId}/file?download=${download ? "1" : "0"}`,
  caseReportFileUrl: (caseId: number, reportId: number, download = false) =>
    `/api/cases/${caseId}/reports/${reportId}/file?download=${download ? "1" : "0"}`,
  getVoiceConfig: () => fetch("/api/voice/config").then((r) => json<VoiceConfig>(r)),
  sendVoiceCommand: (payload: VoiceCommandPayload) =>
    fetch("/api/voice/command", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ include_audio: false, ...payload }),
    }).then((r) => json<ChatResponse>(r)),
  voiceCommand: (payload: VoiceCommandPayload) =>
    fetch("/api/voice/command", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ include_audio: false, ...payload }),
    }).then((r) => json<ChatResponse>(r)),
  fetchVoiceGreeting: (opts?: {
    abha_id?: string;
    patient_name?: string;
    lang_code?: string;
    include_audio?: boolean;
    role?: string;
    level?: number;
    district?: string;
    block?: string;
    sub_center?: string;
    role_title?: string;
  }) => {
    const p = new URLSearchParams();
    if (opts?.abha_id) p.set("abha_id", opts.abha_id);
    if (opts?.patient_name) p.set("patient_name", opts.patient_name);
    p.set("lang_code", opts?.lang_code || "te");
    p.set("include_audio", String(opts?.include_audio ?? true));
    if (opts?.role) p.set("role", opts.role);
    if (opts?.level !== undefined) p.set("level", String(opts.level));
    if (opts?.district) p.set("district", opts.district);
    if (opts?.block) p.set("block", opts.block);
    if (opts?.sub_center) p.set("sub_center", opts.sub_center);
    if (opts?.role_title) p.set("role_title", opts.role_title);
    return fetch(`/api/voice/greeting?${p.toString()}`).then((r) =>
      json<{
        greeting: string;
        spoken_text: string;
        lang_code: string;
        patient_name: string;
        tts_audio_b64?: string | null;
        tts_mime?: string | null;
      }>(r)
    );
  },
  getLiveVoiceWsUrl: (opts?: {
    abha_id?: string;
    patient_name?: string;
    lang?: string;
    role?: string;
    level?: number;
    district?: string;
    block?: string;
    sub_center?: string;
    role_title?: string;
  }) => {
    const proto = typeof window !== "undefined" && window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = typeof window !== "undefined" ? window.location.host : "localhost:8000";
    const p = new URLSearchParams();
    if (opts?.abha_id) p.set("abha_id", opts.abha_id);
    if (opts?.patient_name) p.set("patient_name", opts.patient_name);
    p.set("lang", opts?.lang || "te");
    if (opts?.role) p.set("role", opts.role);
    if (opts?.level !== undefined) p.set("level", String(opts.level));
    if (opts?.district) p.set("district", opts.district);
    if (opts?.block) p.set("block", opts.block);
    if (opts?.sub_center) p.set("sub_center", opts.sub_center);
    if (opts?.role_title) p.set("role_title", opts.role_title);
    return `${proto}//${host}/api/voice/live?${p.toString()}`;
  },
  voiceAudioCommand: async (
    audioBlob: Blob,
    lang = "en",
    opts?: {
      patient_id?: string;
      abha_id?: string;
      patient_name?: string;
      session_id?: string;
      role?: string;
      level?: number;
      district?: string;
      block?: string;
      sub_center?: string;
      role_title?: string;
      current_screen?: string;
      history?: { role: string; text: string }[];
      filename?: string;
    }
  ): Promise<ChatResponse> => {
    const fd = new FormData();
    const ext = audioBlob.type.includes("wav")
      ? "wav"
      : audioBlob.type.includes("ogg")
        ? "ogg"
        : "webm";
    fd.append("audio", audioBlob, opts?.filename || `voice.${ext}`);
    fd.append("lang", lang);
    if (opts?.patient_id) fd.append("patient_id", opts.patient_id);
    if (opts?.abha_id) fd.append("abha_id", opts.abha_id);
    if (opts?.patient_name) fd.append("patient_name", opts.patient_name);
    if (opts?.session_id) fd.append("session_id", opts.session_id);
    fd.append("role", opts?.role || "citizen");
    if (opts?.level !== undefined) fd.append("level", String(opts.level));
    if (opts?.district) fd.append("district", opts.district);
    if (opts?.block) fd.append("block", opts.block);
    if (opts?.sub_center) fd.append("sub_center", opts.sub_center);
    if (opts?.role_title) fd.append("role_title", opts.role_title);
    fd.append("current_screen", opts?.current_screen || "home");
    if (opts?.history && opts.history.length > 0) {
      fd.append("history", JSON.stringify(opts.history));
    }
    const res = await fetch("/api/voice/audio-command", { method: "POST", body: fd });
    const data = await json<ChatResponse & { reply?: string }>(res);
    return {
      ...data,
      answer: data.answer ?? data.reply ?? "",
      sources: data.sources ?? [],
      live_stats: data.live_stats ?? {
        total_cases: 0,
        asr_cases: 0,
        pf_cases: 0,
        pv_cases: 0,
        active_rrt_alerts: 0,
        low_stock_items: 0,
      },
      tts_audio_b64: data.tts_audio_b64 ?? null,
      tts_mime: data.tts_mime ?? "audio/wav",
      transcript: data.transcript ?? "",
    };
  },
  voiceTts: async (text: string, lang = "en", signal?: AbortSignal): Promise<Blob | null> => {
    const clean = text.trim();
    if (!clean) return null;
    try {
      const res = await fetch("/api/voice/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: clean, lang_code: lang }),
        signal,
      });
      if (!res.ok) return null;
      const blob = await res.blob();
      return blob.size > 0 ? blob : null;
    } catch {
      return null;
    }
  },
  listVault: (abha_id: string, folder?: string) => {
    const qs = new URLSearchParams({ abha_id });
    if (folder) qs.set("folder", folder);
    return fetch(`/api/vault/documents?${qs.toString()}`).then((r) => json<VaultResponse>(r));
  },
  uploadVault: (data: {
    abha_id: string;
    patient_name: string;
    folder: string;
    title: string;
    notes: string;
    file: File;
  }) => {
    const fd = new FormData();
    fd.append("abha_id", data.abha_id);
    fd.append("patient_name", data.patient_name);
    fd.append("folder", data.folder);
    fd.append("title", data.title);
    fd.append("notes", data.notes);
    fd.append("file", data.file);
    return fetch("/api/vault/documents", { method: "POST", body: fd }).then((r) =>
      json<VaultDocument>(r)
    );
  },
  deleteVault: (docId: number) =>
    fetch(`/api/vault/documents/${docId}`, { method: "DELETE" }).then((r) =>
      json<{ status: string; id: number }>(r)
    ),
  listHazards: (params?: { district?: string; abha_id?: string; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.abha_id) qs.set("abha_id", params.abha_id);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/hazards${q ? `?${q}` : ""}`).then((r) => json<HazardReport[]>(r));
  },
  createHazard: (fd: FormData) =>
    fetch("/api/hazards", { method: "POST", body: fd }).then((r) => json<HazardReport>(r)),
  updateHazard: (id: number, body: HazardStatusUpdate) =>
    fetch(`/api/hazards/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<HazardReport>(r)),

  // 1-3-7 Case Response SLA
  getResponse137: (caseId: number) =>
    fetch(`/api/cases/${caseId}/response-137`).then((r) => json<CaseResponse137>(r)),
  putResponse137: (caseId: number, body: CaseResponse137Update) =>
    fetch(`/api/cases/${caseId}/response-137`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CaseResponse137>(r)),
  updateResponse137: (caseId: number, body: CaseResponse137Update) =>
    fetch(`/api/cases/${caseId}/response-137`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CaseResponse137>(r)),

  // 9-Point Supervisory Field Inspections
  listInspections: (params?: {
    district?: string;
    block?: string;
    inspector_role?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.inspector_role) qs.set("inspector_role", params.inspector_role);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/inspections${q ? `?${q}` : ""}`).then((r) => json<FieldInspection[]>(r));
  },
  createInspection: (body: FieldInspectionCreate) =>
    fetch("/api/inspections", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<FieldInspection>(r)),
  updateInspection: (inspectionId: number, body: FieldInspectionUpdate) =>
    fetch(`/api/inspections/${inspectionId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<FieldInspection>(r)),

  // Role Daily / Weekly / Monthly Work Calendar
  getWorkCalendar: (params?: {
    role?: string;
    cadence?: string;
    district?: string;
    block?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.role) qs.set("role", params.role);
    if (params?.cadence) qs.set("cadence", params.cadence);
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/tasks/calendar${q ? `?${q}` : ""}`).then((r) =>
      json<WorkCalendarResponse>(r)
    );
  },
  createCalendarTask: (body: WorkCalendarTaskCreate) =>
    fetch("/api/tasks/calendar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<WorkCalendarTask>(r)),
  updateCalendarTask: (taskId: number, body: WorkCalendarTaskUpdate) =>
    fetch(`/api/tasks/calendar/${taskId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<WorkCalendarTask>(r)),

  // DMO PHC Ranking & Staff KPIs
  getPhcRanking: (district?: string) =>
    fetch(`/api/analytics/phc-ranking${district ? `?district=${encodeURIComponent(district)}` : ""}`).then(
      (r) => json<PhcRankingResponse>(r)
    ),
  getStaffKpis: (params?: { role?: string; district?: string; block?: string }) => {
    const qs = new URLSearchParams();
    if (params?.role) qs.set("role", params.role);
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    const q = qs.toString();
    return fetch(`/api/analytics/staff-kpis${q ? `?${q}` : ""}`).then((r) =>
      json<StaffKpisResponse>(r)
    );
  },

  // NCVBDC VC1-VC6 Vector Control Formats
  listVectorControlFormats: (params?: {
    format_code?: string;
    district?: string;
    block?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.format_code) qs.set("format_code", params.format_code);
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    const q = qs.toString();
    return fetch(`/api/vector-control/formats${q ? `?${q}` : ""}`).then((r) =>
      json<VectorControlFormatsResponse>(r)
    );
  },
  createVectorControlLog: (body: VectorControlLogCreate) =>
    fetch("/api/vector-control/formats", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<VectorControlLog>(r)),

  // 1. Governance: 12-Point Monthly District Review & Corrective Actions
  getMonthlyReview: (district?: string) =>
    fetch(
      `/api/governance/monthly-review${district ? `?district=${encodeURIComponent(district)}` : ""}`
    ).then((r) => json<MonthlyDistrictReview>(r)),
  listCorrectiveActions: (params?: { district?: string; phc?: string; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.phc) qs.set("phc", params.phc);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/governance/corrective-actions${q ? `?${q}` : ""}`).then((r) =>
      json<CorrectiveAction[]>(r)
    );
  },
  createCorrectiveAction: (body: CorrectiveActionCreate) =>
    fetch("/api/governance/corrective-actions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CorrectiveAction>(r)),
  updateCorrectiveAction: (id: number, body: CorrectiveActionUpdate) =>
    fetch(`/api/governance/corrective-actions/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CorrectiveAction>(r)),

  // 2. Households: Master Register & Fortnightly Active Surveillance
  listHouseholds: (params?: {
    district?: string;
    block?: string;
    village?: string;
    missed_only?: boolean;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.village) qs.set("village", params.village);
    if (params?.missed_only) qs.set("missed_only", "true");
    const q = qs.toString();
    return fetch(`/api/households${q ? `?${q}` : ""}`).then((r) => json<HouseholdRecord[]>(r));
  },
  getHouseholdsSummary: (params?: { district?: string; block?: string }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    const q = qs.toString();
    return fetch(`/api/households/summary${q ? `?${q}` : ""}`).then((r) =>
      json<HouseholdSummary>(r)
    );
  },
  createHousehold: (body: HouseholdCreate) =>
    fetch("/api/households", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<HouseholdRecord>(r)),
  updateHousehold: (id: number, body: HouseholdUpdate) =>
    fetch(`/api/households/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<HouseholdRecord>(r)),

  // 3. Urgent Escalations & Severe Case / Death Audit
  listEscalations: (params?: {
    district?: string;
    block?: string;
    phc?: string;
    severity?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.phc) qs.set("phc", params.phc);
    if (params?.severity) qs.set("severity", params.severity);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/escalations${q ? `?${q}` : ""}`).then((r) => json<UrgentEscalation[]>(r));
  },
  createEscalation: (body: UrgentEscalationCreate) =>
    fetch("/api/escalations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<UrgentEscalation>(r)),
  updateEscalation: (id: number, body: UrgentEscalationUpdate) =>
    fetch(`/api/escalations/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<UrgentEscalation>(r)),

  // 4. PHC Microplans & 5-Year Seasonal Trends
  listMicroplans: (params?: {
    district?: string;
    block?: string;
    phc?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.phc) qs.set("phc", params.phc);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/microplans${q ? `?${q}` : ""}`).then((r) => json<PhcMicroplan[]>(r));
  },
  createMicroplan: (body: PhcMicroplanCreate) =>
    fetch("/api/microplans", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<PhcMicroplan>(r)),
  updateMicroplan: (id: number, body: PhcMicroplanUpdate) =>
    fetch(`/api/microplans/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<PhcMicroplan>(r)),
  getSeasonalTrends: (district?: string) =>
    fetch(
      `/api/microplans/seasonal-trends${district ? `?district=${encodeURIComponent(district)}` : ""}`
    ).then((r) => json<SeasonalTrendsResponse>(r)),

  // 5. Extended Logistics, Spray Equipment & Manpower Indents
  listIndents: (params?: {
    district?: string;
    category?: string;
    block?: string;
    phc?: string;
    urgency?: string;
    escalated_to?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.category) qs.set("category", params.category);
    if (params?.block) qs.set("block", params.block);
    if (params?.phc) qs.set("phc", params.phc);
    if (params?.urgency) qs.set("urgency", params.urgency);
    if (params?.escalated_to) qs.set("escalated_to", params.escalated_to);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/indents${q ? `?${q}` : ""}`).then((r) => json<LogisticsIndent[]>(r));
  },
  createIndent: (body: LogisticsIndentCreate) =>
    fetch("/api/indents", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<LogisticsIndent>(r)),
  updateIndent: (id: number, body: LogisticsIndentUpdate) =>
    fetch(`/api/indents/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<LogisticsIndent>(r)),

  // 6. Cross-Notification & Private Facility Reporting
  listCrossNotifications: (params?: {
    district?: string;
    record_type?: string;
    current_block?: string;
    species?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.record_type) qs.set("record_type", params.record_type);
    if (params?.current_block) qs.set("current_block", params.current_block);
    if (params?.species) qs.set("species", params.species);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/cross-notifications${q ? `?${q}` : ""}`).then((r) =>
      json<CrossNotification[]>(r)
    );
  },
  createCrossNotification: (body: CrossNotificationCreate) =>
    fetch("/api/cross-notifications", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CrossNotification>(r)),
  updateCrossNotification: (id: number, body: CrossNotificationUpdate) =>
    fetch(`/api/cross-notifications/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<CrossNotification>(r)),

  // 7. Entomological Surveillance & Larval Breeding Sites
  listEntomologySites: (params?: {
    district?: string;
    block?: string;
    habitat_type?: string;
    vector_species?: string;
    larval_density?: string;
    status?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.habitat_type) qs.set("habitat_type", params.habitat_type);
    if (params?.vector_species) qs.set("vector_species", params.vector_species);
    if (params?.larval_density) qs.set("larval_density", params.larval_density);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return fetch(`/api/entomology${q ? `?${q}` : ""}`).then((r) => json<EntomologySite[]>(r));
  },
  createEntomologySite: (body: EntomologySiteCreate) =>
    fetch("/api/entomology", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<EntomologySite>(r)),
  updateEntomologySite: (id: number, body: EntomologySiteUpdate) =>
    fetch(`/api/entomology/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<EntomologySite>(r)),

  // 8. Bilingual EN/TE ASHA & MPHW 2025 Training & Refresher Hub
  getTrainingHub: (params?: { role?: string; block?: string }) => {
    const qs = new URLSearchParams();
    if (params?.role) qs.set("role", params.role);
    if (params?.block) qs.set("block", params.block);
    const q = qs.toString();
    return fetch(`/api/training${q ? `?${q}` : ""}`).then((r) => json<TrainingHubResponse>(r));
  },
  completeTraining: (body: TrainingCompleteCreate) =>
    fetch("/api/training/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<TrainingCompletion>(r)),

  // 9. Offline Batch Sync
  syncBatch: (body: SyncBatchRequest) =>
    fetch("/api/sync/batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<SyncBatchResponse>(r)),

  // 10. Master Geography & Facility Hierarchy (12 Phase-1 / 22 ASR Mandals)
  getMasterHierarchy: (district = "Alluri Sitharama Raju", phase1Only = false) => {
    const qs = new URLSearchParams({ district });
    if (phase1Only) qs.set("phase1_only", "true");
    return fetch(`/api/master/hierarchy?${qs.toString()}`).then((r) => json<MasterHierarchy>(r));
  },
  importMasterCsv: (params: {
    dataset_type: "mandals" | "facilities" | "habitations" | "staff" | "stock";
    dry_run?: boolean;
    file?: File;
    csv_text?: string;
  }) => {
    const fd = new FormData();
    fd.append("dataset_type", params.dataset_type);
    fd.append("dry_run", String(params.dry_run ?? true));
    if (params.file) fd.append("file", params.file);
    if (params.csv_text) fd.append("csv_text", params.csv_text);
    return fetch("/api/master/import-csv", { method: "POST", body: fd }).then((r) =>
      json<MasterCsvImportResult>(r)
    );
  },

  // 11. L1-L9 Clinical Notes & Pinned Notices
  listCaseNotes: (caseId: number) =>
    fetch(`/api/cases/${caseId}/notes`).then((r) => json<PatientClinicalNote[]>(r)),
  createCaseNote: (caseId: number, body: PatientClinicalNoteCreate) =>
    fetch(`/api/cases/${caseId}/notes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<PatientClinicalNote>(r)),
  ackCaseNote: (caseId: number, noteId: number, acknowledged_by = "") =>
    fetch(`/api/cases/${caseId}/notes/${noteId}/ack`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ acknowledged_by }),
    }).then((r) => json<PatientClinicalNote>(r)),

  // 12. Digital e-Prescription Engine & PDF
  previewPrescription: (caseId: number, body: PrescriptionPreviewRequest = {}) =>
    fetch(`/api/cases/${caseId}/prescriptions/preview`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<PrescriptionPreview>(r)),
  createPrescription: (caseId: number, body: PrescriptionCreate) =>
    fetch(`/api/cases/${caseId}/prescriptions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<Prescription>(r)),
  signPrescription: (rxId: number, body: PrescriptionSignRequest) =>
    fetch(`/api/prescriptions/${rxId}/sign`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<Prescription>(r)),
  dispensePrescription: (rxId: number, body: PrescriptionDispenseRequest) =>
    fetch(`/api/prescriptions/${rxId}/dispense`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<Prescription>(r)),
  listPrescriptions: (caseId: number) =>
    fetch(`/api/cases/${caseId}/prescriptions`).then((r) => json<Prescription[]>(r)),
  prescriptionPdfUrl: (caseId: number, opts?: { download?: boolean; rxId?: number }) => {
    const base = opts?.rxId
      ? `/api/prescriptions/${opts.rxId}/pdf`
      : `/api/cases/${caseId}/prescription.pdf`;
    return `${base}?download=${opts?.download ? "1" : "0"}`;
  },
  verifyPrescription: (rxUid: string) =>
    fetch(`/api/prescriptions/verify/${encodeURIComponent(rxUid)}`).then((r) =>
      json<Record<string, unknown>>(r)
    ),

  // 13. Cross-Tier Record Routing ("Send to Related Records")
  routeCaseRecords: (caseId: number, body: RecordRoutingRequest) =>
    fetch(`/api/cases/${caseId}/route`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => json<RecordRouting[]>(r)),
  listCaseRoutings: (caseId: number) =>
    fetch(`/api/cases/${caseId}/routings`).then((r) => json<RecordRouting[]>(r)),
};

export interface ChatSource {
  folder: string;
  file: string;
  section: string;
  score: number;
  snippet: string;
}

export interface ChatLiveStats {
  total_cases: number;
  asr_cases: number;
  pf_cases: number;
  pv_cases: number;
  active_rrt_alerts: number;
  low_stock_items: number;
}

export interface RiskMetrics {
  risk_level: string;
  species_status: string;
  urgency: string;
  biomarkers: string[];
  red_flags: string[];
}

export interface PrescriptionGuidance {
  applicable: boolean;
  regimen: string;
  dosage_summary: string;
  safety_checks: string[];
  next_steps: string[];
}

export interface ClientAction {
  type: string;
  target?: string;
  doc_id?: number;
  lang_code?: string;
  number?: string;
}

export interface GraphTrace {
  nodes_executed: string[];
  wired_hops: number;
  linked_topics: string[];
  graph_edges: Record<string, number>;
}

export interface VaultAnalysisDetail {
  doc_id: number;
  title: string;
  folder: string;
  file_name: string;
  is_valid_report: boolean;
  summary: string;
  engine_mode?: string;
  confidence_pct?: number;
  document_category?: string;
  extracted_text_preview?: string;
  structured_biomarkers?: {
    name: string;
    value: string;
    unit?: string;
    reference_range?: string;
    status?: string;
  }[];
  explanations?: {
    en?: string;
    te?: string;
    hi?: string;
    [lang: string]: string | undefined;
  };
  qc_warning?: string;
  duplicate_warning?: string;
  risk_metrics: RiskMetrics;
  prescription: PrescriptionGuidance;
  what_should_be_done: string[];
  linked_knowledge?: { title?: string; snippet?: string; source?: string }[];
}

export interface VoiceLocale {
  code: string;
  bcp47: string;
  name: string;
  native_name: string;
}

export interface VoiceConfig {
  mode: string;
  external_api_key_required: boolean;
  barge_in_supported: boolean;
  supported_locales: VoiceLocale[];
  command_examples: { lang: string; command: string; action: string }[];
}

export interface VoiceCommandPayload {
  transcript: string;
  lang_code?: string;
  abha_id?: string;
  patient_id?: string;
  session_id?: string;
  patient_name?: string;
  role?: string;
  level?: number;
  district?: string;
  block?: string;
  sub_center?: string;
  role_title?: string;
  doc_id?: number;
  current_screen?: string;
  include_audio?: boolean;
  disease?: string;
  top_k?: number;
  history?: { role: string; text: string }[];
}

export interface ChatResponse {
  answer: string;
  reply?: string;
  spoken_text?: string;
  transcript?: string;
  tts_audio_b64?: string | null;
  tts_mime?: string | null;
  lang_code?: string;
  intent?: string;
  client_action?: ClientAction | null;
  risk_metrics?: RiskMetrics;
  prescription?: PrescriptionGuidance;
  what_should_be_done?: string[];
  graph_trace?: GraphTrace;
  sources: ChatSource[];
  live_stats: ChatLiveStats;
}

export interface ChatSourcesInventory {
  total_files: number;
  total_chunks: number;
  folders: string[];
  files: { folder: string; file: string; bytes: number; chunks: number }[];
}

// --- Master Geography & Facilities ---
export interface MasterHabitation {
  id: number;
  lgd_village_code: string;
  village_name: string;
  habitation_name: string;
  sub_center_id: number | null;
  sub_center_name: string;
  mandal_name: string;
  district_name: string;
  population: number;
  target_households: number;
  forest_fringe_flag: boolean;
  lat: number;
  lng: number;
}

export interface MasterFacility {
  id: number;
  hfr_id: string;
  name: string;
  facility_type: string;
  mandal_id: number | null;
  mandal_name: string;
  district_name: string;
  parent_phc_id: number | null;
  parent_phc_name: string;
  lat: number;
  lng: number;
  is_active: boolean;
}

export interface MasterMandal {
  id: number;
  lgd_state_code: string;
  state_name: string;
  lgd_district_code: string;
  district_name: string;
  lgd_mandal_code: string;
  name: string;
  is_pilot_phase1: boolean;
  latitude: number;
  longitude: number;
  phcs: MasterFacility[];
  sub_centers: MasterFacility[];
  habitations: MasterHabitation[];
}

export interface MasterHierarchy {
  district: string;
  state: string;
  lgd_district_code: string;
  total_mandals: number;
  phase1_mandals_count: number;
  total_phcs: number;
  total_sub_centers: number;
  total_habitations: number;
  mandals: MasterMandal[];
  phase1_blocks: string[];
  all_blocks: string[];
  sub_centers_by_block: Record<string, string[]>;
  phcs_by_block: Record<string, string[]>;
}

export interface MasterCsvImportResult {
  status: string;
  dataset_type: string;
  dry_run: boolean;
  total_rows: number;
  valid_rows: number;
  error_rows: number;
  inserted_count: number;
  updated_count: number;
  errors: { row: number; error: string }[];
}

// --- L1-L9 Clinical Notes & Pinned Notices ---
export type ClinicalNoteType =
  | "SOAP"
  | "Vitals"
  | "LabVerification"
  | "SupervisoryNotice"
  | "MOOrder"
  | "Referral"
  | "AuditDirective"
  | "FieldScreening"
  | "DOTFollowUp";

export interface PatientClinicalNoteCreate {
  note_type?: ClinicalNoteType;
  subjective?: string;
  objective?: string;
  assessment?: string;
  plan?: string;
  free_text?: string;
  vitals_snapshot_json?: string;
  priority?: "Normal" | "High" | "Critical";
  pinned_notice?: boolean;
  author_name?: string;
  author_role?: string;
  author_level?: number;
  author_hpr_id?: string;
  target_role?: string;
}

export interface PatientClinicalNote {
  id: number;
  note_uid: string;
  case_id: number;
  note_type: ClinicalNoteType | string;
  subjective: string;
  objective: string;
  assessment: string;
  plan: string;
  free_text: string;
  vitals_snapshot_json: string;
  priority: "Normal" | "High" | "Critical" | string;
  pinned_notice: boolean;
  author_name: string;
  author_role: string;
  author_level: number;
  author_hpr_id: string;
  target_role: string;
  acknowledged_by: string;
  acknowledged_at: string | null;
  created_at: string;
}

// --- Digital e-Prescription Engine ---
export interface PrescriptionItemInput {
  seq_no?: number;
  category?: "Antimalarial" | "Supportive" | "Emergency";
  drug_name: string;
  generic_name?: string;
  strength?: string;
  form?: string;
  dose_text?: string;
  frequency_pattern?: string;
  duration_days?: number;
  total_quantity?: string;
  route?: string;
  instructions?: string;
  dot_supervised?: boolean;
}

export interface PrescriptionItem extends Required<PrescriptionItemInput> {
  id: number;
  prescription_id: number;
}

export interface PrescriptionPreviewRequest {
  language?: "en" | "te" | "hi";
  override_allergies?: string[];
  override_g6pd_status?: string;
  override_lactating_infant_lt6m?: boolean;
}

export interface PrescriptionPreview {
  case_id: number;
  case_uid: string;
  diagnosis_icd10: string;
  diagnosis_text: string;
  cdss_regimen_name: string;
  primaquine_blocked: boolean;
  primaquine_block_reason: string;
  is_emergency_referral: boolean;
  safety_warnings: string[];
  clinical_advice: string;
  followup_instructions: string;
  referral_facility: string;
  items: PrescriptionItemInput[];
}

export interface PrescriptionCreate {
  diagnosis_icd10?: string;
  diagnosis_text?: string;
  cdss_regimen_name?: string;
  safety_warnings?: string[];
  clinical_advice?: string;
  followup_instructions?: string;
  referral_facility?: string;
  language?: "en" | "te" | "hi";
  created_by_name?: string;
  created_by_role?: string;
  sign_immediately?: boolean;
  signed_by_name?: string;
  signed_by_hpr_id?: string;
  signed_by_reg_no?: string;
  facility_hfr_id?: string;
  override_reason?: string;
  items: PrescriptionItemInput[];
}

export interface PrescriptionSignRequest {
  signed_by_name?: string;
  signed_by_hpr_id?: string;
  signed_by_reg_no?: string;
  facility_hfr_id?: string;
}

export interface PrescriptionDispenseRequest {
  dispensed_by?: string;
  batch_notes?: string;
}

export interface Prescription {
  id: number;
  rx_uid: string;
  case_id: number;
  version: number;
  status: "Draft" | "Signed" | "Dispensed" | "Cancelled" | string;
  diagnosis_icd10: string;
  diagnosis_text: string;
  cdss_regimen_name: string;
  safety_warnings_json: string;
  clinical_advice: string;
  followup_instructions: string;
  referral_facility: string;
  language: string;
  created_by_name: string;
  created_by_role: string;
  signed_by_name: string;
  signed_by_hpr_id: string;
  signed_by_reg_no: string;
  facility_hfr_id: string;
  signed_at: string | null;
  signature_hash: string;
  dispensed_by: string;
  dispensed_at: string | null;
  pdf_stored_path: string;
  created_at: string;
  items: PrescriptionItem[];
}

// --- Cross-Tier Record Routing ---
export type RoutingChannel =
  | "CITIZEN_VAULT"
  | "ASHA_PQ_DOT"
  | "SUBCENTRE_RACD"
  | "IHIP_S"
  | "IHIP_P"
  | "IHIP_L"
  | "ABDM_FHIR"
  | "ESCALATION_L7_DMO"
  | "ESCALATION_L8_DMHO"
  | "ESCALATION_L9_STATE";

export interface RecordRoutingRequest {
  prescription_id?: number | null;
  targets: RoutingChannel[];
  remarks?: string;
  priority?: "Normal" | "High" | "Critical";
  routed_by_name?: string;
  routed_by_role?: string;
  routed_by_level?: number;
}

export interface RecordRouting {
  id: number;
  routing_uid: string;
  case_id: number;
  prescription_id: number | null;
  target_channel: RoutingChannel | string;
  target_role: string;
  target_record_type: string;
  target_record_id: string;
  status: "Sent" | "Queued" | "Acknowledged" | "Failed" | string;
  ack_ref: string;
  routed_by_name: string;
  routed_by_role: string;
  routed_by_level: number;
  remarks: string;
  created_at: string;
  acknowledged_at: string | null;
}
