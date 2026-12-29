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
}

export interface RoleInfo {
  role: string;
  level: number;
  title: string;
  title_hi: string;
  title_te: string;
  auth_method: string;
  jurisdiction: string;
  demo_id: string;
  demo_name: string;
  default_block: string;
}

export interface AuthSession {
  token: string;
  role: string;
  level: number;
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

export interface PatientDossier {
  case: MalariaCase;
  care_plan: CarePlanStep[];
  reports: PatientReport[];
  weekly_reports: WeeklyReport[];
  integration_logs: IntegrationLog[];
  schedules: ScheduledVisit[];
}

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

export const api = {
  listCases: (params?: {
    species?: string;
    classification?: string;
    ihip_form?: string;
    district?: string;
    block?: string;
    abha_id?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params?.species) qs.set("species", params.species);
    if (params?.classification) qs.set("classification", params.classification);
    if (params?.ihip_form) qs.set("ihip_form", params.ihip_form);
    if (params?.district) qs.set("district", params.district);
    if (params?.block) qs.set("block", params.block);
    if (params?.abha_id) qs.set("abha_id", params.abha_id);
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
  getGisFoci: (district?: string) =>
    fetch(`/api/gis/foci${district ? `?district=${encodeURIComponent(district)}` : ""}`).then((r) =>
      json<{ pins: MalariaCase[]; rrt_alerts: RRTAlert[] }>(r)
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
  listRoles: () => fetch("/api/auth/roles").then((r) => json<{ roles: RoleInfo[] }>(r)),
  sendOtp: (role: string, identifier: string) =>
    fetch("/api/auth/send-otp", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role, identifier }),
    }).then((r) => json<{ status: string; message: string; sandbox_otp: string }>(r)),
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
    }).then((r) => json<AuthSession>(r)),
  listChatSources: () => fetch("/api/chat/sources").then((r) => json<ChatSourcesInventory>(r)),
  sendChat: (
    message: string,
    opts?: { top_k?: number; abha_id?: string; patient_name?: string } | number
  ) => {
    const payload =
      typeof opts === "number"
        ? { message, top_k: opts }
        : {
            message,
            top_k: opts?.top_k ?? 4,
            ...(opts?.abha_id ? { abha_id: opts.abha_id } : {}),
            ...(opts?.patient_name ? { patient_name: opts.patient_name } : {}),
          };
    return fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => json<ChatResponse>(r));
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

export interface ChatResponse {
  answer: string;
  sources: ChatSource[];
  live_stats: ChatLiveStats;
}

export interface ChatSourcesInventory {
  total_files: number;
  total_chunks: number;
  folders: string[];
  files: { folder: string; file: string; bytes: number; chunks: number }[];
}
