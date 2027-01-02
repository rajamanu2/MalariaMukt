import { useEffect, useState } from "react";
import {
  Activity,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  Clock3,
  Download,
  FileUp,
  Pill,
  Plus,
  Send,
  ShieldAlert,
  Sparkles,
  UserCheck,
  X,
} from "lucide-react";
import {
  AbdmPushResponse,
  AiScanResult,
  api,
  AuthSession,
  CaseResponse137Update,
  IhipSyncResponse,
  PatientDossier,
} from "../api";

interface Props {
  caseId: number | null;
  session: AuthSession;
  onClose: () => void;
  onUpdated: () => void;
}

interface FhirBundleShape {
  id: string;
  entry?: Array<{
    resource: {
      resourceType: string;
      code?: { coding?: Array<{ code?: string; display?: string }> };
    };
  }>;
}

const STATE_BADGE: Record<string, string> = {
  "Under Treatment": "bg-[#FEF3C7] text-[#92400E]",
  Improving: "bg-[#E0F2FE] text-[#0369A1]",
  Cured: "bg-[#DCFCE7] text-[#15803D]",
  "Treatment Failure": "bg-[#FEE2E2] text-[#BA1A1A]",
  Referred: "bg-[#FEE2E2] text-[#BA1A1A]",
};

export function PatientDossierModal({ caseId, session, onClose, onUpdated }: Props) {
  const isStaff = session.role !== "citizen";
  const canClinicalOverride = isStaff && session.level >= 6;
  const [tab, setTab] = useState<"care" | "sla137" | "reports" | "schedules" | "weekly" | "interop">("care");
  const [dossier, setDossier] = useState<PatientDossier | null>(null);
  const [fhirBundle, setFhirBundle] = useState<FhirBundleShape | null>(null);
  const [error, setError] = useState("");

  // Care plan add state
  const [cpDay, setCpDay] = useState("Day 14");
  const [cpTitle, setCpTitle] = useState("");
  const [cpInst, setCpInst] = useState("");
  const [cpCat, setCpCat] = useState("Follow-Up");

  // Report upload & AI scan state
  const [repType, setRepType] = useState("RDT Photo");
  const [repFindings, setRepFindings] = useState("");
  const [repFile, setRepFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [scanningId, setScanningId] = useState<number | null>(null);
  const [aiScan, setAiScan] = useState<AiScanResult | null>(null);
  const [autoBooking, setAutoBooking] = useState(false);

  // Manual schedule booking state
  const [schType, setSchType] = useState("72-Hour Fever Check");
  const [schDate, setSchDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [schSlot, setSchSlot] = useState("09:00 AM - 11:00 AM");
  const [schLoc, setSchLoc] = useState("");
  const [schWorker, setSchWorker] = useState("");
  const [bookingManual, setBookingManual] = useState(false);

  // Weekly report state
  const [wkNum, setWkNum] = useState(1);
  const [wkState, setWkState] = useState("Improving");
  const [wkFever, setWkFever] = useState("Afebrile");
  const [wkAdh, setWkAdh] = useState(100);
  const [wkClear, setWkClear] = useState("Cleared");
  const [wkNotes, setWkNotes] = useState("");
  const [savingWeekly, setSavingWeekly] = useState(false);

  // M2 / Clinical state override (PHC MO+)
  const [overrideState, setOverrideState] = useState("Under Treatment");
  const [overrideSlide, setOverrideSlide] = useState("Confirmed");

  // Interop state
  const [ihipReceipt, setIhipReceipt] = useState<IhipSyncResponse | null>(null);
  const [abdmReceipt, setAbdmReceipt] = useState<AbdmPushResponse | null>(null);
  const [syncingIhip, setSyncingIhip] = useState(false);
  const [pushingAbdm, setPushingAbdm] = useState(false);

  // 1-3-7 Case Response SLA state
  const [d1By, setD1By] = useState("");
  const [d1Notes, setD1Notes] = useState("");
  const [d3By, setD3By] = useState("");
  const [d3Travel, setD3Travel] = useState("");
  const [d3Source, setD3Source] = useState("");
  const [d3Class, setD3Class] = useState<"" | "Indigenous" | "Imported" | "Relapse">("");
  const [d3Notes, setD3Notes] = useState("");
  const [d7By, setD7By] = useState("");
  const [d7Households, setD7Households] = useState(0);
  const [d7Slides, setD7Slides] = useState(0);
  const [d7Vector, setD7Vector] = useState("");
  const [d7Notes, setD7Notes] = useState("");
  const [markD1Done, setMarkD1Done] = useState(false);
  const [markD3Done, setMarkD3Done] = useState(false);
  const [markD7Done, setMarkD7Done] = useState(false);
  const [saving137, setSaving137] = useState(false);
  const [saved137Msg, setSaved137Msg] = useState("");

  const loadDossier = async () => {
    if (!caseId) return;
    setError("");
    try {
      const [d, f] = await Promise.all([api.getDossier(caseId), api.getFhir(caseId)]);
      setDossier(d);
      setFhirBundle(f as FhirBundleShape);
      setOverrideState(d.case.clinical_state);
      setOverrideSlide(d.case.microscopy_slide_status);
      setSchLoc(`${d.case.village} SC / ${d.case.block} PHC`);
      setSchWorker(d.case.reported_by || "Village ASHA / ANM");
      const maxWk = d.weekly_reports.reduce((m, w) => Math.max(m, w.week_number), 0);
      setWkNum(maxWk + 1);
      if (d.response_137) {
        const r = d.response_137;
        setD1By(r.day1_notified_by || d.case.reported_by || session.user_name);
        setD1Notes(r.day1_notes || "");
        setD3By(r.day3_investigated_by || "");
        setD3Travel(r.day3_travel_history || "");
        setD3Source(r.day3_likely_source || "");
        setD3Class(
          (r.day3_classification_confirmed as "" | "Indigenous" | "Imported" | "Relapse") || ""
        );
        setD3Notes(r.day3_notes || "");
        setD7By(r.day7_completed_by || "");
        setD7Households(r.day7_racd_screened_households || 0);
        setD7Slides(r.day7_racd_slides_or_rdts || 0);
        setD7Vector(r.day7_vector_control_actions || "");
        setD7Notes(r.day7_notes || "");
        setMarkD1Done(Boolean(r.day1_notified_at));
        setMarkD3Done(Boolean(r.day3_investigated_at));
        setMarkD7Done(Boolean(r.day7_completed_at));
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load patient dossier");
    }
  };

  useEffect(() => {
    if (caseId) {
      setTab("care");
      setIhipReceipt(null);
      setAbdmReceipt(null);
      setAiScan(null);
      setSaved137Msg("");
      loadDossier();
    }
  }, [caseId]);

  if (!caseId || !dossier) return null;

  const c = dossier.case;
  const completedCount = dossier.care_plan.filter((s) => s.completed).length;
  const cpPct = dossier.care_plan.length
    ? Math.round((completedCount / dossier.care_plan.length) * 100)
    : 0;
  const obsCoding = fhirBundle?.entry?.find((e) => e.resource.resourceType === "Observation")
    ?.resource.code?.coding?.[0];
  const condCoding = fhirBundle?.entry?.find((e) => e.resource.resourceType === "Condition")
    ?.resource.code?.coding?.[0];

  const handleToggleStep = async (stepId: number, current: boolean) => {
    await api.toggleCarePlanStep(c.id, stepId, !current, session.user_name);
    await loadDossier();
    onUpdated();
  };

  const handleAddStep = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cpTitle.trim() || !cpInst.trim()) return;
    await api.addCarePlanStep(c.id, {
      day_label: cpDay,
      title: cpTitle,
      instructions: cpInst,
      category: cpCat,
    });
    setCpTitle("");
    setCpInst("");
    await loadDossier();
    onUpdated();
  };

  const handleUploadReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!repFile) {
      setError("Please select a report file (image, PDF, or text) to upload.");
      return;
    }
    setUploading(true);
    setError("");
    try {
      await api.uploadReport(c.id, {
        report_type: repType,
        clinical_findings: repFindings,
        uploaded_by: session.user_name,
        uploader_role: session.role,
        file: repFile,
      });
      setRepFindings("");
      setRepFile(null);
      await loadDossier();
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleAddWeekly = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingWeekly(true);
    setError("");
    try {
      await api.addWeeklyReport(c.id, {
        week_number: wkNum,
        patient_state: wkState,
        fever_status: wkFever,
        adherence_pct: wkAdh,
        parasite_clearance: wkClear,
        notes: wkNotes,
        reported_by: session.user_name,
        uploader_role: session.role,
      });
      setWkNotes("");
      await loadDossier();
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save weekly report");
    } finally {
      setSavingWeekly(false);
    }
  };

  const handleOverrideState = async () => {
    await api.updateClinicalState(c.id, overrideState, overrideSlide);
    await loadDossier();
    onUpdated();
  };

  const handleSave137 = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving137(true);
    setError("");
    setSaved137Msg("");
    try {
      const resp137 = dossier.response_137;
      const includeDay3 =
        markD3Done ||
        Boolean(resp137?.day3_investigated_at) ||
        Boolean(d3By.trim() || d3Travel.trim() || d3Source.trim() || d3Class);
      const includeDay7 =
        markD7Done ||
        Boolean(resp137?.day7_completed_at) ||
        Boolean(
          d7By.trim() ||
            Number(d7Households) > 0 ||
            Number(d7Slides) > 0 ||
            d7Vector.trim() ||
            d7Notes.trim()
        );

      const payload: CaseResponse137Update = {
        day1_notified_by: d1By,
        day1_notes: d1Notes,
        mark_day1_done: markD1Done,
      };

      if (includeDay3) {
        payload.day3_investigated_by = d3By.trim() || (markD3Done ? session.user_name : "");
        payload.day3_travel_history = d3Travel;
        payload.day3_likely_source = d3Source;
        payload.day3_classification_confirmed = d3Class || null;
        payload.day3_notes = d3Notes;
        payload.mark_day3_done = markD3Done;
      }

      if (includeDay7) {
        payload.day7_completed_by = d7By.trim() || (markD7Done ? session.user_name : "");
        payload.day7_racd_screened_households = Number(d7Households) || 0;
        payload.day7_racd_slides_or_rdts = Number(d7Slides) || 0;
        payload.day7_vector_control_actions = d7Vector;
        payload.day7_notes = d7Notes;
        payload.mark_day7_done = markD7Done;
      }

      await api.updateResponse137(c.id, payload);
      setSaved137Msg("1–3–7 Case Response SLA updated.");
      await loadDossier();
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update 1-3-7 SLA");
    } finally {
      setSaving137(false);
    }
  };

  const handleAiScan = async (reportId: number) => {
    setScanningId(reportId);
    setError("");
    try {
      const res = await api.scanReport(c.id, reportId);
      setAiScan(res);
      await loadDossier();
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI scan failed");
    } finally {
      setScanningId(null);
    }
  };

  const handleAutoBook = async () => {
    if (!aiScan) return;
    setAutoBooking(true);
    setError("");
    try {
      await api.autoBookSchedules(c.id, {
        visits: aiScan.proposed_visits,
        recommended_state: aiScan.recommended_state,
        booked_by: `AI Auto-Scheduler (Approved by ${session.user_name})`,
      });
      await loadDossier();
      onUpdated();
      setTab("schedules");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Auto-booking failed");
    } finally {
      setAutoBooking(false);
    }
  };

  const handleManualBook = async (e: React.FormEvent) => {
    e.preventDefault();
    setBookingManual(true);
    setError("");
    try {
      await api.bookSchedule(c.id, {
        visit_type: schType,
        scheduled_date: schDate,
        time_slot: schSlot,
        facility_or_location: schLoc,
        assigned_to: schWorker,
        booked_by: session.user_name,
        notes: "Booked via NCVBDC Portal",
      });
      await loadDossier();
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Booking failed");
    } finally {
      setBookingManual(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="dossier-title"
      className="fixed inset-0 z-[1300] flex items-center justify-center bg-black/60 p-3 sm:p-4"
    >
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded border border-[#94A3B8] bg-white shadow-xl">
        {/* Header */}
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 bg-[#1B3A6B] px-5 py-3.5 text-white">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h3 id="dossier-title" className="text-base font-bold">
                Patient Clinical Dossier — {c.case_uid} ({c.patient_name})
              </h3>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                  STATE_BADGE[c.clinical_state] ?? "bg-white text-[#1B3A6B]"
                }`}
              >
                {c.clinical_state}
              </span>
            </div>
            <p className="mt-0.5 text-[11px] text-[#CBD5E1]">
              ABHA: {c.abha_id} • {c.species} ({c.test_type}) • {c.village}, {c.block}, {c.district}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dossier"
            className="shrink-0 rounded bg-white/15 p-1.5 hover:bg-white/25"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* 6 Dossier Tabs */}
        <div className="flex shrink-0 flex-wrap border-b border-[#D0D7E2] bg-[#F8FAFC] px-4">
          {(
            [
              ["care", `Care Plan (${completedCount}/${dossier.care_plan.length})`],
              ["sla137", `1–3–7 SLA (${dossier.response_137?.overall_sla_status || "Day 1 Done"})`],
              ["reports", `Uploaded Reports (${dossier.reports.length})`],
              ["schedules", `Schedule & Visits (${dossier.schedules.length})`],
              ["weekly", `Weekly Reports & State (${dossier.weekly_reports.length})`],
              ["interop", "ABDM / IHIP FHIR Sync"],
            ] as const
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setTab(k)}
              className={`border-b-2 px-4 py-2.5 text-xs font-bold ${
                tab === k
                  ? "border-[#F7931E] bg-white text-[#1B3A6B]"
                  : "border-transparent text-[#5A6B85] hover:text-[#1B3A6B]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-5 text-xs">
          {error && (
            <div className="rounded border-l-4 border-[#C0392B] bg-[#FDEDEC] p-2.5 font-semibold text-[#922B21]">
              {error}
            </div>
          )}

          {/* TAB 1: CARE PLAN */}
          {tab === "care" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3">
                <div>
                  <div className="font-bold text-[#1B3A6B]">
                    ICMR-NCVBDC Care Plan — {c.regimen_name}
                  </div>
                  <div className="text-[#475569]">{c.regimen_notes}</div>
                </div>
                <div className="flex items-center gap-2">
                  <div className="h-2.5 w-28 overflow-hidden rounded-full bg-[#E2E8F0]">
                    <div className="h-full bg-[#138808]" style={{ width: `${cpPct}%` }} />
                  </div>
                  <span className="font-bold text-[#138808]">{cpPct}% Complete</span>
                </div>
              </div>

              <div className="space-y-2">
                {dossier.care_plan.map((step) => (
                  <div
                    key={step.id}
                    className={`flex items-start gap-3 rounded border p-3 ${
                      step.completed
                        ? "border-[#BBF7D0] bg-[#F0FDF4]"
                        : "border-[#D0D7E2] bg-white"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={step.completed}
                      disabled={!isStaff}
                      onChange={() => handleToggleStep(step.id, step.completed)}
                      aria-label={`Mark ${step.title} completed`}
                      className="mt-0.5 h-4 w-4 accent-[#138808]"
                    />
                    <div className="flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded bg-[#E8EEF7] px-2 py-0.5 text-[10px] font-bold text-[#1B3A6B]">
                          {step.day_label}
                        </span>
                        <span className="font-bold text-[#0F172A]">{step.title}</span>
                        <span className="rounded bg-[#F1F5F9] px-2 py-0.5 text-[10px] text-[#475569]">
                          {step.category}
                        </span>
                      </div>
                      <p className="mt-1 text-[#334155]">{step.instructions}</p>
                      {step.completed && step.completed_by && (
                        <p className="mt-1 text-[11px] font-semibold text-[#15803D]">
                          Completed by {step.completed_by}
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {canClinicalOverride && (
                <form
                  onSubmit={handleAddStep}
                  className="rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3.5"
                >
                  <div className="mb-2 font-bold text-[#1B3A6B]">
                    + Add Custom Care Plan Step (PHC MO / District Officer L6+)
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                    <input
                      required
                      placeholder="Day Label (e.g. Day 14)"
                      value={cpDay}
                      onChange={(e) => setCpDay(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <input
                      required
                      placeholder="Step Title"
                      value={cpTitle}
                      onChange={(e) => setCpTitle(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <select
                      value={cpCat}
                      onChange={(e) => setCpCat(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    >
                      <option>Medication</option>
                      <option>Diagnostic</option>
                      <option>Follow-Up</option>
                      <option>Referral</option>
                      <option>Vector Prevention</option>
                    </select>
                  </div>
                  <div className="mt-2 flex gap-2">
                    <input
                      required
                      placeholder="Clinical instructions for ASHA / ANM / Patient"
                      value={cpInst}
                      onChange={(e) => setCpInst(e.target.value)}
                      className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <button
                      type="submit"
                      className="inline-flex shrink-0 items-center gap-1 rounded bg-[#1B3A6B] px-3 py-1.5 font-bold text-white hover:bg-[#12284C]"
                    >
                      <Plus className="h-3.5 w-3.5" /> Add Step
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}

          {/* TAB 1B: 1-3-7 CASE RESPONSE SLA */}
          {tab === "sla137" && dossier.response_137 && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3.5">
                <div className="flex items-center gap-2">
                  <Clock3 className="h-4 w-4 text-[#1B3A6B]" />
                  <div>
                    <div className="font-bold text-[#1B3A6B]">
                      Mandatory 1–3–7 Case Response SLA Tracker
                    </div>
                    <div className="text-[11px] text-[#475569]">
                      Day 1 Notification (&le;24h) • Day 3 Investigation (&le;72h) • Day 7 Focus Response (&le;7d)
                    </div>
                  </div>
                </div>
                <span
                  className={`rounded-full px-3 py-1 text-[11px] font-bold ${
                    dossier.response_137.overall_sla_status === "Completed (1-3-7)"
                      ? "bg-[#DCFCE7] text-[#15803D]"
                      : dossier.response_137.overall_sla_status === "Overdue"
                        ? "bg-[#FEE2E2] text-[#BA1A1A]"
                        : "bg-[#FEF3C7] text-[#92400E]"
                  }`}
                >
                  SLA: {dossier.response_137.overall_sla_status}
                </span>
              </div>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                {/* Day 1 Card */}
                <div className="rounded border border-[#D0D7E2] bg-white p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-[#1B3A6B]">Day 1 (&le;24h) Notification</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        dossier.response_137.day1_within_sla
                          ? "bg-[#DCFCE7] text-[#15803D]"
                          : "bg-[#FEE2E2] text-[#BA1A1A]"
                      }`}
                    >
                      {dossier.response_137.day1_notified_at
                        ? dossier.response_137.day1_within_sla
                          ? "Within 24h SLA"
                          : "Delayed"
                        : "Pending"}
                    </span>
                  </div>
                  <p className="mt-1.5 text-[11px] text-[#475569]">
                    By: <strong>{dossier.response_137.day1_notified_by || "—"}</strong>
                  </p>
                  <p className="text-[11px] text-[#64748B]">
                    At:{" "}
                    {dossier.response_137.day1_notified_at
                      ? new Date(dossier.response_137.day1_notified_at).toLocaleString()
                      : "Pending"}
                  </p>
                  {dossier.response_137.day1_notes && (
                    <p className="mt-1 text-[11px] text-[#334155]">{dossier.response_137.day1_notes}</p>
                  )}
                </div>

                {/* Day 3 Card */}
                <div className="rounded border border-[#D0D7E2] bg-white p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-[#1B3A6B]">Day 3 (&le;72h) Investigation</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        dossier.response_137.day3_investigated_at
                          ? dossier.response_137.day3_within_sla
                            ? "bg-[#DCFCE7] text-[#15803D]"
                            : "bg-[#FEE2E2] text-[#BA1A1A]"
                          : "bg-[#FEF3C7] text-[#92400E]"
                      }`}
                    >
                      {dossier.response_137.day3_investigated_at
                        ? dossier.response_137.day3_within_sla
                          ? "Within 72h SLA"
                          : "Delayed"
                        : "Pending"}
                    </span>
                  </div>
                  <p className="mt-1.5 text-[11px] text-[#475569]">
                    Classification:{" "}
                    <strong>{dossier.response_137.day3_classification_confirmed || c.case_classification}</strong>
                  </p>
                  <p className="text-[11px] text-[#475569]">
                    Travel: <strong>{dossier.response_137.day3_travel_history || "Not recorded"}</strong>
                  </p>
                  <p className="text-[11px] text-[#475569]">
                    Likely Source: <strong>{dossier.response_137.day3_likely_source || "Not recorded"}</strong>
                  </p>
                  {dossier.response_137.day3_notes && (
                    <p className="mt-1 text-[11px] text-[#334155]">{dossier.response_137.day3_notes}</p>
                  )}
                </div>

                {/* Day 7 Card */}
                <div className="rounded border border-[#D0D7E2] bg-white p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-[#1B3A6B]">Day 7 (&le;7d) Focus Response</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        dossier.response_137.day7_completed_at
                          ? dossier.response_137.day7_within_sla
                            ? "bg-[#DCFCE7] text-[#15803D]"
                            : "bg-[#FEE2E2] text-[#BA1A1A]"
                          : "bg-[#FEF3C7] text-[#92400E]"
                      }`}
                    >
                      {dossier.response_137.day7_completed_at
                        ? dossier.response_137.day7_within_sla
                          ? "Within 7d SLA"
                          : "Delayed"
                        : "Pending"}
                    </span>
                  </div>
                  <p className="mt-1.5 text-[11px] text-[#475569]">
                    RACD Screened: <strong>{dossier.response_137.day7_racd_screened_households} HH</strong> •{" "}
                    <strong>{dossier.response_137.day7_racd_slides_or_rdts} Slides/RDTs</strong>
                  </p>
                  <p className="text-[11px] text-[#475569]">
                    Actions: <strong>{dossier.response_137.day7_vector_control_actions || "Pending"}</strong>
                  </p>
                  {dossier.response_137.day7_notes && (
                    <p className="mt-1 text-[11px] text-[#334155]">{dossier.response_137.day7_notes}</p>
                  )}
                </div>
              </div>

              {saved137Msg && (
                <div className="rounded border-l-4 border-[#138808] bg-[#F0FDF4] p-2.5 font-semibold text-[#15803D]">
                  {saved137Msg}
                </div>
              )}

              {isStaff && (
                <form
                  onSubmit={handleSave137}
                  className="space-y-3 rounded border border-[#D0D7E2] bg-[#F8FAFC] p-4"
                >
                  <div className="font-bold text-[#1B3A6B]">
                    Update 1–3–7 Response Log (Staff Accountability)
                  </div>

                  {/* Day 1 fields */}
                  <div className="rounded border border-[#E2E8F0] bg-white p-3">
                    <div className="mb-2 flex items-center justify-between">
                      <span className="font-bold text-[#0F172A]">Day 1 — Notification (&le;24h)</span>
                      <label className="flex items-center gap-1.5 font-semibold text-[#15803D]">
                        <input
                          type="checkbox"
                          checked={markD1Done}
                          onChange={(e) => setMarkD1Done(e.target.checked)}
                          className="accent-[#138808]"
                        />
                        Mark Day 1 Complete
                      </label>
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <input
                        placeholder="Notified By (ASHA / ANM)"
                        value={d1By}
                        onChange={(e) => setD1By(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                      <input
                        placeholder="Day-1 notification notes"
                        value={d1Notes}
                        onChange={(e) => setD1Notes(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                    </div>
                  </div>

                  {/* Day 3 fields */}
                  <div className="rounded border border-[#E2E8F0] bg-white p-3">
                    <div className="mb-2 flex items-center justify-between">
                      <span className="font-bold text-[#0F172A]">Day 3 — Case Investigation (&le;72h)</span>
                      <label className="flex items-center gap-1.5 font-semibold text-[#15803D]">
                        <input
                          type="checkbox"
                          checked={markD3Done}
                          onChange={(e) => setMarkD3Done(e.target.checked)}
                          className="accent-[#138808]"
                        />
                        Mark Day 3 Complete
                      </label>
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <input
                        placeholder="Investigated By (MTS / HS / MO)"
                        value={d3By}
                        onChange={(e) => setD3By(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                      <select
                        aria-label="Confirmed Classification"
                        value={d3Class}
                        onChange={(e) =>
                          setD3Class(e.target.value as "" | "Indigenous" | "Imported" | "Relapse")
                        }
                        className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                      >
                        <option value="">Select Confirmed Classification…</option>
                        <option value="Indigenous">Indigenous</option>
                        <option value="Imported">Imported</option>
                        <option value="Relapse">Relapse</option>
                      </select>
                      <input
                        placeholder="Travel History (e.g. None (Local) / Forest / Interstate)"
                        value={d3Travel}
                        onChange={(e) => setD3Travel(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                      <input
                        placeholder="Likely Source (e.g. Local Stream / Odisha Border)"
                        value={d3Source}
                        onChange={(e) => setD3Source(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                    </div>
                    <input
                      placeholder="Day-3 investigation notes"
                      value={d3Notes}
                      onChange={(e) => setD3Notes(e.target.value)}
                      className="mt-2 w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                    />
                  </div>

                  {/* Day 7 fields */}
                  <div className="rounded border border-[#E2E8F0] bg-white p-3">
                    <div className="mb-2 flex items-center justify-between">
                      <span className="font-bold text-[#0F172A]">Day 7 — Focus Response &amp; RACD (&le;7d)</span>
                      <label className="flex items-center gap-1.5 font-semibold text-[#15803D]">
                        <input
                          type="checkbox"
                          checked={markD7Done}
                          onChange={(e) => setMarkD7Done(e.target.checked)}
                          className="accent-[#138808]"
                        />
                        Mark Day 7 Complete
                      </label>
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                      <input
                        placeholder="Completed By (MPHW / MTS)"
                        value={d7By}
                        onChange={(e) => setD7By(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                      <div>
                        <label className="block text-[10px] font-semibold text-[#475569]">
                          RACD Households Screened
                        </label>
                        <input
                          type="number"
                          min={0}
                          value={d7Households}
                          onChange={(e) => setD7Households(Number(e.target.value))}
                          className="w-full rounded border border-[#B8C3D4] px-2.5 py-1"
                        />
                      </div>
                      <div>
                        <label className="block text-[10px] font-semibold text-[#475569]">
                          Slides / RDTs Collected
                        </label>
                        <input
                          type="number"
                          min={0}
                          value={d7Slides}
                          onChange={(e) => setD7Slides(Number(e.target.value))}
                          className="w-full rounded border border-[#B8C3D4] px-2.5 py-1"
                        />
                      </div>
                    </div>
                    <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <input
                        placeholder="Focal Vector Control Actions (IRS / LLIN / Friday Dry Day / Temephos)"
                        value={d7Vector}
                        onChange={(e) => setD7Vector(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                      <input
                        placeholder="Day-7 focus response notes"
                        value={d7Notes}
                        onChange={(e) => setD7Notes(e.target.value)}
                        className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
                      />
                    </div>
                  </div>

                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={saving137}
                      className="rounded bg-[#1B3A6B] px-4 py-2 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
                    >
                      {saving137 ? "Saving 1–3–7 SLA…" : "Save 1–3–7 Response"}
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}

          {/* TAB 2: UPLOADED REPORTS */}
          {tab === "reports" && (
            <div className="space-y-4">
              {isStaff && (
                <form
                  onSubmit={handleUploadReport}
                  className="rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3.5"
                >
                  <div className="mb-2 flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <FileUp className="h-4 w-4" /> Upload Patient Diagnostic / Field Report
                  </div>
                  <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                    <select
                      value={repType}
                      onChange={(e) => setRepType(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    >
                      <option>RDT Photo</option>
                      <option>Microscopy Slide Report</option>
                      <option>Lab CBC / G6PD Report</option>
                      <option>Discharge Summary</option>
                      <option>Weekly Field Report</option>
                    </select>
                    <input
                      type="file"
                      onChange={(e) => setRepFile(e.target.files?.[0] ?? null)}
                      className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-[11px]"
                    />
                  </div>
                  <div className="mt-2 flex gap-2">
                    <input
                      placeholder="Clinical findings / notes (e.g. Pf ring stage +2, Hb 11.4)"
                      value={repFindings}
                      onChange={(e) => setRepFindings(e.target.value)}
                      className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <button
                      type="submit"
                      disabled={uploading}
                      className="shrink-0 rounded bg-[#138808] px-3.5 py-1.5 font-bold text-white hover:bg-[#0F6B06] disabled:opacity-50"
                    >
                      {uploading ? "Uploading..." : "Upload Report"}
                    </button>
                  </div>
                </form>
              )}

              <div className="space-y-2">
                {dossier.reports.length === 0 ? (
                  <p className="text-[#64748B]">No reports uploaded for this patient yet.</p>
                ) : (
                  dossier.reports.map((r) => (
                    <div
                      key={r.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-white p-3"
                    >
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-[#E8EEF7] px-2 py-0.5 text-[10px] font-bold text-[#1B3A6B]">
                            {r.report_type}
                          </span>
                          <span className="font-bold text-[#0F172A]">{r.file_name}</span>
                          {r.ai_risk_level && (
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                r.ai_risk_level === "Critical" || r.ai_risk_level === "High"
                                  ? "bg-[#FEE2E2] text-[#BA1A1A]"
                                  : "bg-[#DCFCE7] text-[#15803D]"
                              }`}
                            >
                              AI Risk: {r.ai_risk_level}
                            </span>
                          )}
                        </div>
                        {r.clinical_findings && (
                          <p className="mt-1 text-[#334155]">{r.clinical_findings}</p>
                        )}
                        {r.ai_summary && (
                          <p className="mt-1 text-[11px] font-medium text-[#1B3A6B]">
                            {r.ai_summary}
                          </p>
                        )}
                        <p className="mt-0.5 text-[11px] text-[#64748B]">
                          Uploaded by {r.uploaded_by} ({r.uploader_role})
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          disabled={scanningId === r.id}
                          onClick={() => handleAiScan(r.id)}
                          className="inline-flex items-center gap-1 rounded bg-[#F7931E] px-3 py-1.5 font-bold text-white hover:bg-[#E0800F] disabled:opacity-50"
                        >
                          <Sparkles className="h-3.5 w-3.5" />
                          {scanningId === r.id ? "Scanning..." : "AI Scan Report"}
                        </button>
                        <a
                          href={`/api/cases/${c.id}/reports/${r.id}/file`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded border border-[#1B3A6B] px-3 py-1.5 font-bold text-[#1B3A6B] hover:bg-[#EFF6FF]"
                        >
                          <Download className="h-3.5 w-3.5" /> View / Download
                        </a>
                      </div>
                    </div>
                  ))
                )}
              </div>

              {aiScan && (
                <div className="rounded border-2 border-[#F7931E] bg-[#FFFBEB] p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#FDE68A] pb-2">
                    <div className="flex items-center gap-2 font-bold text-[#1B3A6B]">
                      <Sparkles className="h-4 w-4 text-[#D97706]" />
                      <span>
                        {aiScan.engine_mode} — Confidence {aiScan.confidence_pct}%
                      </span>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                        aiScan.risk_level === "Critical" || aiScan.risk_level === "High"
                          ? "bg-[#BA1A1A] text-white"
                          : "bg-[#15803D] text-white"
                      }`}
                    >
                      Risk: {aiScan.risk_level} • Recommended State: {aiScan.recommended_state}
                    </span>
                  </div>

                  <p className="mt-2 text-[#0F172A]">{aiScan.summary}</p>
                  {aiScan.biomarkers.length > 0 && (
                    <p className="mt-1 text-[#334155]">
                      <strong>Biomarkers:</strong> {aiScan.biomarkers.join(" | ")}
                    </p>
                  )}
                  {aiScan.red_flags.length > 0 && (
                    <p className="mt-1 font-bold text-[#BA1A1A]">
                      Red Flags: {aiScan.red_flags.join(" • ")}
                    </p>
                  )}

                  <div className="mt-3 rounded border border-[#E2E8F0] bg-white p-3">
                    <div className="font-bold text-[#1B3A6B]">
                      AI Proposed Follow-Up Schedule ({aiScan.proposed_visits.length} Visits):
                    </div>
                    <ul className="mt-1.5 space-y-1 text-[#334155]">
                      {aiScan.proposed_visits.map((pv, i) => (
                        <li key={i}>
                          • <strong>{pv.scheduled_date}</strong> ({pv.time_slot}) —{" "}
                          <strong>{pv.visit_type}</strong> at {pv.facility_or_location}
                        </li>
                      ))}
                    </ul>
                    {isStaff && (
                      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[11px] text-[#64748B]">
                          Clinical Decision-Assist: requires ANM / PHC MO approval before booking.
                        </span>
                        <button
                          type="button"
                          disabled={autoBooking}
                          onClick={handleAutoBook}
                          className="inline-flex items-center gap-1.5 rounded bg-[#138808] px-3.5 py-1.5 font-bold text-white hover:bg-[#0F6B06] disabled:opacity-50"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          {autoBooking ? "Booking..." : "Approve & Auto-Book Schedule"}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 3: SCHEDULE & VISITS */}
          {tab === "schedules" && (
            <div className="space-y-4">
              {isStaff && (
                <form
                  onSubmit={handleManualBook}
                  className="rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3.5"
                >
                  <div className="mb-2 flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <CalendarClock className="h-4 w-4" /> + Book Follow-Up Appointment / Field Visit
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                    <input
                      required
                      placeholder="Visit Type (e.g. 72h Fever Check)"
                      value={schType}
                      onChange={(e) => setSchType(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <input
                      required
                      type="date"
                      value={schDate}
                      onChange={(e) => setSchDate(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <select
                      value={schSlot}
                      onChange={(e) => setSchSlot(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    >
                      <option>Immediate (STAT)</option>
                      <option>09:00 AM - 11:00 AM</option>
                      <option>10:00 AM - 01:00 PM</option>
                      <option>02:00 PM - 05:00 PM</option>
                    </select>
                  </div>
                  <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-3">
                    <input
                      required
                      placeholder="Facility / Sub-Center"
                      value={schLoc}
                      onChange={(e) => setSchLoc(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <input
                      required
                      placeholder="Assigned ASHA / ANM / MO"
                      value={schWorker}
                      onChange={(e) => setSchWorker(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <button
                      type="submit"
                      disabled={bookingManual}
                      className="rounded bg-[#1B3A6B] px-3 py-1.5 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
                    >
                      {bookingManual ? "Booking..." : "Book Visit"}
                    </button>
                  </div>
                </form>
              )}

              <div className="space-y-2">
                {dossier.schedules.length === 0 ? (
                  <p className="text-[#64748B]">
                    No visits scheduled yet. Run AI Scan on any uploaded report or book manually above.
                  </p>
                ) : (
                  dossier.schedules.map((v) => (
                    <div
                      key={v.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-white p-3"
                    >
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-[#1B3A6B] px-2 py-0.5 text-[10px] font-bold text-white">
                            {v.scheduled_date}
                          </span>
                          <span className="font-bold text-[#0F172A]">{v.visit_type}</span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                              v.status === "Completed"
                                ? "bg-[#DCFCE7] text-[#15803D]"
                                : v.status === "Missed"
                                  ? "bg-[#FEE2E2] text-[#BA1A1A]"
                                  : "bg-[#FEF3C7] text-[#92400E]"
                            }`}
                          >
                            {v.status}
                          </span>
                        </div>
                        <p className="mt-1 text-[#334155]">
                          {v.time_slot} • {v.facility_or_location} • Assigned:{" "}
                          <strong>{v.assigned_to}</strong>
                        </p>
                        <p className="mt-0.5 text-[11px] text-[#64748B]">
                          Booked by {v.booked_by} {v.notes ? `• ${v.notes}` : ""}
                        </p>
                      </div>
                      {isStaff && v.status === "Scheduled" && (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={async () => {
                              await api.updateScheduleStatus(c.id, v.id, "Completed");
                              await loadDossier();
                              onUpdated();
                            }}
                            className="rounded bg-[#138808] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#0F6B06]"
                          >
                            Mark Completed
                          </button>
                          <button
                            type="button"
                            onClick={async () => {
                              await api.updateScheduleStatus(c.id, v.id, "Missed");
                              await loadDossier();
                              onUpdated();
                            }}
                            className="rounded border border-[#BA1A1A] px-2.5 py-1 text-[11px] font-bold text-[#BA1A1A] hover:bg-[#FEF2F2]"
                          >
                            Missed
                          </button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* TAB 3: WEEKLY REPORTS & STATE */}
          {tab === "weekly" && (
            <div className="space-y-4">
              {canClinicalOverride && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-[#FFF8E7] p-3">
                  <span className="font-bold text-[#5A3A00]">
                    PHC MO / District Officer Quick Update (Clinical State &amp; M2 Microscopy, L6+):
                  </span>
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      aria-label="Clinical State"
                      value={overrideState}
                      onChange={(e) => setOverrideState(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2 py-1"
                    >
                      <option>Under Treatment</option>
                      <option>Improving</option>
                      <option>Cured</option>
                      <option>Treatment Failure</option>
                      <option>Referred</option>
                    </select>
                    <select
                      aria-label="Microscopy Slide Status"
                      value={overrideSlide}
                      onChange={(e) => setOverrideSlide(e.target.value)}
                      className="rounded border border-[#B8C3D4] bg-white px-2 py-1"
                    >
                      <option>Pending</option>
                      <option>Confirmed</option>
                      <option>Concordant</option>
                      <option>Not Required</option>
                    </select>
                    <button
                      type="button"
                      onClick={handleOverrideState}
                      className="rounded bg-[#1B3A6B] px-3 py-1 font-bold text-white hover:bg-[#12284C]"
                    >
                      Save State
                    </button>
                  </div>
                </div>
              )}

              {isStaff && (
                <form
                  onSubmit={handleAddWeekly}
                  className="rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3.5"
                >
                  <div className="mb-2 flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <CalendarClock className="h-4 w-4" /> Submit Weekly Patient Progress Report
                  </div>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                    <div>
                      <label className="block text-[11px] font-semibold">Week #</label>
                      <input
                        type="number"
                        min={1}
                        max={52}
                        value={wkNum}
                        onChange={(e) => setWkNum(Number(e.target.value))}
                        className="mt-0.5 w-full rounded border border-[#B8C3D4] bg-white px-2 py-1"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold">Patient State</label>
                      <select
                        value={wkState}
                        onChange={(e) => setWkState(e.target.value)}
                        className="mt-0.5 w-full rounded border border-[#B8C3D4] bg-white px-2 py-1"
                      >
                        <option>Under Treatment</option>
                        <option>Improving</option>
                        <option>Cured</option>
                        <option>Treatment Failure</option>
                        <option>Referred</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold">Fever Status</label>
                      <select
                        value={wkFever}
                        onChange={(e) => setWkFever(e.target.value)}
                        className="mt-0.5 w-full rounded border border-[#B8C3D4] bg-white px-2 py-1"
                      >
                        <option>Afebrile</option>
                        <option>Low-Grade Fever</option>
                        <option>High Fever</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold">Adherence %</label>
                      <input
                        type="number"
                        min={0}
                        max={100}
                        value={wkAdh}
                        onChange={(e) => setWkAdh(Number(e.target.value))}
                        className="mt-0.5 w-full rounded border border-[#B8C3D4] bg-white px-2 py-1"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold">Parasite Clearance</label>
                      <select
                        value={wkClear}
                        onChange={(e) => setWkClear(e.target.value)}
                        className="mt-0.5 w-full rounded border border-[#B8C3D4] bg-white px-2 py-1"
                      >
                        <option>Pending</option>
                        <option>Cleared</option>
                        <option>Persistent</option>
                      </select>
                    </div>
                  </div>
                  <div className="mt-2 flex gap-2">
                    <input
                      placeholder="Weekly clinical observations & follow-up notes"
                      value={wkNotes}
                      onChange={(e) => setWkNotes(e.target.value)}
                      className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <button
                      type="submit"
                      disabled={savingWeekly}
                      className="shrink-0 rounded bg-[#138808] px-3.5 py-1.5 font-bold text-white hover:bg-[#0F6B06]"
                    >
                      {savingWeekly ? "Saving..." : "Log Weekly Report"}
                    </button>
                  </div>
                </form>
              )}

              <div className="space-y-2">
                {dossier.weekly_reports.length === 0 ? (
                  <p className="text-[#64748B]">No weekly reports logged yet.</p>
                ) : (
                  dossier.weekly_reports.map((w) => (
                    <div key={w.id} className="rounded border border-[#D0D7E2] bg-white p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="rounded bg-[#1B3A6B] px-2 py-0.5 text-[11px] font-bold text-white">
                            Week {w.week_number}
                          </span>
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                              STATE_BADGE[w.patient_state] ?? "bg-[#F1F5F9]"
                            }`}
                          >
                            {w.patient_state}
                          </span>
                        </div>
                        <span className="text-[11px] text-[#64748B]">
                          Fever: <strong>{w.fever_status}</strong> • Adherence:{" "}
                          <strong>{w.adherence_pct}%</strong> • Clearance:{" "}
                          <strong>{w.parasite_clearance}</strong>
                        </span>
                      </div>
                      {w.notes && <p className="mt-1.5 text-[#334155]">{w.notes}</p>}
                      <p className="mt-1 text-[11px] text-[#64748B]">
                        Reported by {w.reported_by} ({w.uploader_role})
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* TAB 4: ABDM / IHIP FHIR R4 SYNC */}
          {tab === "interop" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3.5">
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-[#E8EEF7] px-2.5 py-1 font-bold text-[#1B3A6B]">
                    IHIP Form {c.ihip_form_type} ({c.ihip_sync_status})
                  </span>
                  <span className="rounded-full bg-[#DCFCE7] px-2.5 py-1 font-bold text-[#15803D]">
                    ABHA Linked
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={syncingIhip}
                    onClick={async () => {
                      setSyncingIhip(true);
                      try {
                        const res = await api.syncIhip(c.id);
                        setIhipReceipt(res);
                        await loadDossier();
                        onUpdated();
                      } finally {
                        setSyncingIhip(false);
                      }
                    }}
                    className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-3.5 py-2 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
                  >
                    <Send className="h-3.5 w-3.5" />
                    {syncingIhip ? "Syncing..." : "Sync to IHIP-NCVBDC"}
                  </button>
                  <button
                    type="button"
                    disabled={pushingAbdm}
                    onClick={async () => {
                      setPushingAbdm(true);
                      try {
                        const res = await api.pushAbdm(c.id);
                        setAbdmReceipt(res);
                        await loadDossier();
                        onUpdated();
                      } finally {
                        setPushingAbdm(false);
                      }
                    }}
                    className="inline-flex items-center gap-1.5 rounded bg-[#138808] px-3.5 py-2 font-bold text-white hover:bg-[#0F6B06] disabled:opacity-50"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {pushingAbdm ? "Pushing..." : "Push to ABDM HIE-CM"}
                  </button>
                </div>
              </div>

              {(ihipReceipt || abdmReceipt) && (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {ihipReceipt && (
                    <div className="rounded border border-[#86EFAC] bg-[#F0FDF4] p-3">
                      <div className="font-bold text-[#15803D]">IHIP-NCVBDC SYNCED</div>
                      <div className="mt-1">
                        Ack ID: <strong>{ihipReceipt.ack_id}</strong>
                      </div>
                    </div>
                  )}
                  {abdmReceipt && (
                    <div className="rounded border border-[#93C5FD] bg-[#EFF6FF] p-3">
                      <div className="font-bold text-[#1B3A6B]">ABDM HIE-CM PUSHED</div>
                      <div className="mt-1">
                        Txn ID: <strong>{abdmReceipt.ack_id}</strong>
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded border border-[#D0D7E2] bg-white p-3.5">
                  <div className="flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <UserCheck className="h-4 w-4" /> Patient &amp; ABHA Card
                  </div>
                  <p className="mt-1.5 text-[#334155]">
                    <strong>{c.patient_name}</strong> ({c.sex}, {c.age_years}y, {c.weight_kg}kg)
                  </p>
                  <p className="text-[#475569]">ABHA: {c.abha_id}</p>
                </div>
                <div className="rounded border border-[#D0D7E2] bg-white p-3.5">
                  <div className="flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <Activity className="h-4 w-4" /> Observation (SNOMED CT)
                  </div>
                  <p className="mt-1.5 text-[#334155]">
                    {obsCoding?.code ?? "440564004"} — {obsCoding?.display ?? c.test_type}
                  </p>
                  <p className="font-bold text-[#0F172A]">Result: {c.species}</p>
                </div>
                <div className="rounded border border-[#D0D7E2] bg-white p-3.5">
                  <div className="flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <ClipboardCheck className="h-4 w-4" /> Condition (ICD-10)
                  </div>
                  <p className="mt-1.5 text-[#334155]">
                    {condCoding?.code ?? "B54"} — {condCoding?.display ?? "Malaria"}
                  </p>
                  <p className="text-[#475569]">Classification: {c.case_classification}</p>
                </div>
                <div className="rounded border border-[#D0D7E2] bg-white p-3.5">
                  <div className="flex items-center gap-1.5 font-bold text-[#1B3A6B]">
                    <Pill className="h-4 w-4" /> MedicationRequest
                  </div>
                  <p className="mt-1.5 font-bold text-[#0F172A]">{c.regimen_name}</p>
                  {c.primaquine_blocked && (
                    <p className="mt-1 flex items-center gap-1 font-bold text-[#BA1A1A]">
                      <ShieldAlert className="h-3.5 w-3.5" /> {c.primaquine_block_reason}
                    </p>
                  )}
                </div>
              </div>

              {fhirBundle && (
                <details className="rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3">
                  <summary className="cursor-pointer font-bold text-[#1B3A6B]">
                    View Raw HL7 FHIR R4 Payload (Auditor Only)
                  </summary>
                  <pre className="mt-2 max-h-56 overflow-auto rounded bg-white p-3 text-[11px]">
                    {JSON.stringify(fhirBundle, null, 2)}
                  </pre>
                </details>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
