import { useEffect, useState } from "react";
import {
  BarChart3,
  CheckCircle2,
  ClipboardList,
  Download,
  FileText,
  MapPin,
  Plus,
  Printer,
  RefreshCw,
  Save,
  TrendingDown,
} from "lucide-react";
import {
  api,
  AuthSession,
  CorrectiveAction,
  MonthlyDistrictReview,
  PhcMicroplan,
  SeasonalTrendsResponse,
} from "../api";

interface Props {
  district?: string;
  session: AuthSession;
}

const ASR_BLOCKS = [
  "Paderu",
  "Chintapalli",
  "Araku Valley",
  "Rampachodavaram",
  "G. Madugula",
  "Maredumilli",
];

const ACTION_STATUS_BADGE: Record<string, string> = {
  Open: "bg-[#FEE2E2] text-[#B91C1C]",
  "In Progress": "bg-[#FEF3C7] text-[#92400E]",
  Closed: "bg-[#DCFCE7] text-[#15803D]",
};

const MICROPLAN_STATUS_BADGE: Record<string, string> = {
  Draft: "bg-[#F1F5F9] text-[#475569]",
  Approved: "bg-[#E0F2FE] text-[#0369A1]",
  Active: "bg-[#DCFCE7] text-[#15803D]",
};

function agendaStatusBadge(status: string): string {
  const s = status.toLowerCase();
  if (s.includes("good") || s.includes("track") || s.includes("compliant") || s.includes("zero")) {
    return "bg-[#DCFCE7] text-[#15803D]";
  }
  if (s.includes("critical") || s.includes("alert") || s.includes("high") || s.includes("action")) {
    return "bg-[#FEE2E2] text-[#B91C1C]";
  }
  return "bg-[#FEF3C7] text-[#92400E]";
}

export function DistrictReviewView({ district, session }: Props) {
  const activeDistrict = district || "Alluri Sitharama Raju";
  const [subTab, setSubTab] = useState<"review" | "microplans">("review");
  const [review, setReview] = useState<MonthlyDistrictReview | null>(null);
  const [actions, setActions] = useState<CorrectiveAction[]>([]);
  const [actionStatusFilter, setActionStatusFilter] = useState("");
  const [microplans, setMicroplans] = useState<PhcMicroplan[]>([]);
  const [trends, setTrends] = useState<SeasonalTrendsResponse | null>(null);
  const [mpStatusFilter, setMpStatusFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Corrective Action form
  const [showActionForm, setShowActionForm] = useState(false);
  const [caPhc, setCaPhc] = useState("Paderu PHC");
  const [caBlock, setCaBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [caObservation, setCaObservation] = useState("");
  const [caAssignedTo, setCaAssignedTo] = useState("Medical Officer, Paderu PHC");
  const [caDueDate, setCaDueDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 14);
    return d.toISOString().slice(0, 10);
  });
  const [caBusy, setCaBusy] = useState(false);
  const [closureDrafts, setClosureDrafts] = useState<Record<number, string>>({});
  const [savingActionId, setSavingActionId] = useState<number | null>(null);

  // Microplan form
  const [showMpForm, setShowMpForm] = useState(false);
  const [mpPhc, setMpPhc] = useState("Paderu PHC");
  const [mpSubunit, setMpSubunit] = useState("Chintalaveedhi SC");
  const [mpBlock, setMpBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [mpHighRiskCount, setMpHighRiskCount] = useState(6);
  const [mpPriorityVillages, setMpPriorityVillages] = useState(
    "Chintalaveedhi, Modapalli, Vanjangi"
  );
  const [mpFeverTarget, setMpFeverTarget] = useState(450);
  const [mpRdtTarget, setMpRdtTarget] = useState(320);
  const [mpIrs1, setMpIrs1] = useState("2026-05-15");
  const [mpIrs2, setMpIrs2] = useState("2026-08-15");
  const [mpLlinTarget, setMpLlinTarget] = useState(1200);
  const [mpBusy, setMpBusy] = useState(false);
  const [savingMpId, setSavingMpId] = useState<number | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [rev, caList, mpList, trendData] = await Promise.all([
        api.getMonthlyReview(activeDistrict),
        api.listCorrectiveActions({
          district: activeDistrict,
          status: actionStatusFilter || undefined,
        }),
        api.listMicroplans({
          district: activeDistrict,
          status: mpStatusFilter || undefined,
        }),
        api.getSeasonalTrends(activeDistrict),
      ]);
      setReview(rev);
      setActions(caList);
      setMicroplans(mpList);
      setTrends(trendData);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load District Review data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, [activeDistrict, actionStatusFilter, mpStatusFilter]);

  const handleCreateAction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!caObservation.trim() || !caAssignedTo.trim()) return;
    setCaBusy(true);
    setError("");
    try {
      await api.createCorrectiveAction({
        district: activeDistrict,
        phc: caPhc,
        block: caBlock,
        observation: caObservation.trim(),
        assigned_to: caAssignedTo.trim(),
        due_date: caDueDate,
        status: "Open",
      });
      setCaObservation("");
      setShowActionForm(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create corrective action");
    } finally {
      setCaBusy(false);
    }
  };

  const handleUpdateAction = async (
    action: CorrectiveAction,
    nextStatus: "Open" | "In Progress" | "Closed"
  ) => {
    setSavingActionId(action.id);
    setError("");
    try {
      const notes =
        closureDrafts[action.id] !== undefined ? closureDrafts[action.id] : action.closure_notes;
      await api.updateCorrectiveAction(action.id, {
        status: nextStatus,
        closure_notes: notes,
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update corrective action");
    } finally {
      setSavingActionId(null);
    }
  };

  const handleCreateMicroplan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!mpPhc.trim()) return;
    setMpBusy(true);
    setError("");
    try {
      await api.createMicroplan({
        district: activeDistrict,
        phc: mpPhc.trim(),
        subunit: mpSubunit.trim(),
        block: mpBlock,
        high_risk_villages_count: mpHighRiskCount,
        priority_villages: mpPriorityVillages
          .split(",")
          .map((v) => v.trim())
          .filter(Boolean),
        monthly_fever_target: mpFeverTarget,
        monthly_rdt_target: mpRdtTarget,
        irs_round1_date: mpIrs1,
        irs_round2_date: mpIrs2,
        llin_target: mpLlinTarget,
        status: "Draft",
        prepared_by: session.user_name,
      });
      setShowMpForm(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create PHC microplan");
    } finally {
      setMpBusy(false);
    }
  };

  const handleMicroplanStatus = async (
    mp: PhcMicroplan,
    nextStatus: "Draft" | "Approved" | "Active"
  ) => {
    setSavingMpId(mp.id);
    setError("");
    try {
      await api.updateMicroplan(mp.id, { status: nextStatus });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update microplan status");
    } finally {
      setSavingMpId(null);
    }
  };

  const maxAnnual = trends
    ? Math.max(...Object.values(trends.annual_totals), 1)
    : 1;
  const maxMonthly = trends
    ? Math.max(...trends.monthly_trends.flatMap((m) => [m.y2022, m.y2024, m.y2026]), 1)
    : 1;

  return (
    <div className="space-y-5">
      {/* Print-Only Official Government of Andhra Pradesh / DMHO ASR Letterhead */}
      <div className="hidden border-b-2 border-[#1B3A6B] pb-3 text-center print:block">
        <div className="text-[11px] font-bold uppercase tracking-wider text-[#5A6B85]">
          Government of Andhra Pradesh • Health, Medical &amp; Family Welfare Department
        </div>
        <h1 className="mt-0.5 text-lg font-extrabold text-[#1B3A6B]">
          OFFICE OF THE DISTRICT MEDICAL &amp; HEALTH OFFICER (DM&amp;HO)
        </h1>
        <div className="text-xs font-bold text-[#0F172A]">
          Alluri Sitharama Raju (ASR) District, Paderu • National Center for Vector Borne Diseases Control (NCVBDC)
        </div>
        <div className="mt-1 text-[11px] font-semibold text-[#475569]">
          12-Point Monthly District Malaria Elimination Review Brief • Period: {review?.review_period || "Current Month"} • Generated: {new Date().toLocaleDateString()}
        </div>
      </div>

      {/* Header Banner */}
      <div className="gov-card rounded border-l-4 border-[#1B3A6B] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#1B3A6B]">
              District Governance Review, Corrective Actions &amp; PHC Microplans
            </h2>
            <p className="mt-0.5 text-xs text-[#475569]">
              {activeDistrict} District • {review?.mandate_reference || "DM&HO / ITDA PO Monthly 12-Point Malaria Elimination Review"}
            </p>
          </div>
          <div className="no-print flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void loadAll()}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded border border-[#B8C3D4] bg-[#F8FAFC] px-3 py-1.5 text-xs font-bold text-[#1B3A6B] hover:bg-[#EEF1F5]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
            <a
              href="/api/exports/monthly-review.csv"
              className="inline-flex items-center gap-1.5 rounded bg-[#15803D] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#166534]"
            >
              <Download className="h-3.5 w-3.5" />
              Export CSV
            </a>
            <button
              type="button"
              onClick={() => {
                setSubTab("review");
                setTimeout(() => window.print(), 100);
              }}
              className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#12284C]"
            >
              <Printer className="h-3.5 w-3.5 text-[#F7931E]" />
              Print / Export PDF
            </button>
          </div>
        </div>

        {/* Sub-tab switcher */}
        <div className="no-print mt-3 flex flex-wrap gap-2 border-t border-[#E2E8F0] pt-3">
          <button
            type="button"
            onClick={() => setSubTab("review")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold transition-colors ${
              subTab === "review"
                ? "bg-[#1B3A6B] text-white"
                : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
            }`}
          >
            <FileText className="h-3.5 w-3.5" />
            12-Point Monthly Review &amp; Actions ({actions.filter((a) => a.status !== "Closed").length} Open)
          </button>
          <button
            type="button"
            onClick={() => setSubTab("microplans")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold transition-colors ${
              subTab === "microplans"
                ? "bg-[#1B3A6B] text-white"
                : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
            }`}
          >
            <BarChart3 className="h-3.5 w-3.5" />
            PHC Microplans &amp; 5-Year Trends ({microplans.length})
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded border-l-4 border-[#C62828] bg-[#FEE2E2] p-3 text-xs font-semibold text-[#991B1B]">
          {error}
        </div>
      )}

      {subTab === "review" ? (
        <>
          {/* 12-Point Monthly District Review */}
          <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5">
              <div>
                <h3 className="text-sm font-bold text-[#1B3A6B]">
                  12-Point Monthly District Review Agenda — {review?.review_period || "Current Period"}
                </h3>
                <p className="text-[11px] text-[#64748B]">
                  Generated: {review?.generated_at ? new Date(review.generated_at).toLocaleString() : "—"} • Total Agenda Points: {review?.total_points ?? 12}
                </p>
              </div>
              <span className="rounded-full bg-[#E8EEF7] px-3 py-1 text-[11px] font-bold text-[#1B3A6B]">
                DM&amp;HO / District Collectorate Brief
              </span>
            </div>

            {review?.printable_summary && (
              <div className="mb-4 rounded border border-[#D0D7E2] bg-[#F8FAFC] p-3 text-xs leading-relaxed text-[#1E293B]">
                <div className="mb-1 text-[11px] font-bold uppercase tracking-wide text-[#1B3A6B]">
                  Executive Review Summary
                </div>
                {review.printable_summary}
              </div>
            )}

            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {review?.agenda_items.map((item) => (
                <div
                  key={item.point_number}
                  className="flex h-full flex-col justify-between rounded border border-[#E2E8F0] bg-[#FAFBFD] p-3"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#1B3A6B] text-[11px] font-extrabold text-white">
                        {item.point_number}
                      </span>
                      <h4 className="text-xs font-bold text-[#0F172A]">{item.title}</h4>
                    </div>
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold ${agendaStatusBadge(item.status)}`}
                    >
                      {item.status}
                    </span>
                  </div>
                  <div className="mt-2 rounded bg-white px-2.5 py-1.5 text-[11.5px] font-bold text-[#1B3A6B] border border-[#E2E8F0]">
                    {item.metric_summary}
                  </div>
                  <p className="mt-1.5 text-[11.5px] leading-snug text-[#475569]">{item.details}</p>
                  {item.action_required && (
                    <div className="mt-2 border-t border-dashed border-[#CBD5E1] pt-1.5 text-[11px] font-semibold text-[#92400E]">
                      Action Required: {item.action_required}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>

          {/* Corrective Action Tracker */}
          <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <ClipboardList className="h-4 w-4 text-[#F7931E]" />
                <h3 className="text-sm font-bold text-[#1B3A6B]">
                  Corrective-Action Tracker ({actions.length})
                </h3>
              </div>
              <div className="no-print flex flex-wrap items-center gap-2">
                <select
                  aria-label="Filter corrective action status"
                  value={actionStatusFilter}
                  onChange={(e) => setActionStatusFilter(e.target.value)}
                  className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
                >
                  <option value="">All Statuses</option>
                  <option value="Open">Open</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Closed">Closed</option>
                </select>
                <button
                  type="button"
                  onClick={() => setShowActionForm((s) => !s)}
                  className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Log Corrective Action
                </button>
              </div>
            </div>

            {showActionForm && (
              <form
                onSubmit={handleCreateAction}
                className="no-print mb-4 grid grid-cols-1 gap-3 rounded border border-[#B8C3D4] bg-[#F8FAFC] p-3 text-xs sm:grid-cols-2 lg:grid-cols-3"
              >
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Block / Mandal</label>
                  <select
                    value={caBlock}
                    onChange={(e) => setCaBlock(e.target.value)}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  >
                    {ASR_BLOCKS.map((b) => (
                      <option key={b} value={b}>
                        {b}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">PHC Name</label>
                  <input
                    value={caPhc}
                    onChange={(e) => setCaPhc(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                    placeholder="e.g., Paderu PHC"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Assigned Officer</label>
                  <input
                    value={caAssignedTo}
                    onChange={(e) => setCaAssignedTo(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                    placeholder="e.g., MO PHC / MTS"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Review Observation &amp; Corrective Directive</label>
                  <input
                    value={caObservation}
                    onChange={(e) => setCaObservation(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                    placeholder="Describe gap observed and mandatory corrective action..."
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Target Due Date</label>
                  <input
                    type="date"
                    value={caDueDate}
                    onChange={(e) => setCaDueDate(e.target.value)}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div className="flex items-end gap-2 sm:col-span-2 lg:col-span-3">
                  <button
                    type="submit"
                    disabled={caBusy}
                    className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C] disabled:opacity-60"
                  >
                    <Save className="h-3.5 w-3.5" />
                    {caBusy ? "Saving..." : "Save Action Item"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowActionForm(false)}
                    className="rounded border border-[#B8C3D4] bg-white px-3 py-1.5 font-semibold text-[#475569]"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}

            <div className="overflow-x-auto">
              <table className="w-full min-w-[780px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                    <th className="px-3 py-2">Action ID / PHC</th>
                    <th className="px-3 py-2">Observation</th>
                    <th className="px-3 py-2">Assigned To &amp; Due</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2">Closure Notes &amp; Transition</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF1F5]">
                  {actions.map((a) => (
                    <tr key={a.id} className="align-top hover:bg-[#F8FAFC]">
                      <td className="px-3 py-2.5">
                        <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                          {a.action_uid}
                        </div>
                        <div className="font-semibold text-[#0F172A]">{a.phc}</div>
                        <div className="text-[10.5px] text-[#64748B]">{a.block}</div>
                      </td>
                      <td className="px-3 py-2.5 text-[#1E293B]">{a.observation}</td>
                      <td className="px-3 py-2.5">
                        <div className="font-semibold text-[#0F172A]">{a.assigned_to}</div>
                        <div className="text-[10.5px] text-[#64748B]">Due: {a.due_date || "—"}</div>
                      </td>
                      <td className="px-3 py-2.5">
                        <span
                          className={`inline-block rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                            ACTION_STATUS_BADGE[a.status] || "bg-[#F1F5F9] text-[#334155]"
                          }`}
                        >
                          {a.status}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <input
                          value={closureDrafts[a.id] ?? a.closure_notes ?? ""}
                          onChange={(e) =>
                            setClosureDrafts((prev) => ({ ...prev, [a.id]: e.target.value }))
                          }
                          placeholder="Add verification / closure notes..."
                          className="mb-1.5 w-full rounded border border-[#CBD5E1] bg-white px-2 py-1 text-[11px]"
                        />
                        <div className="no-print flex flex-wrap gap-1">
                          {a.status !== "In Progress" && a.status !== "Closed" && (
                            <button
                              type="button"
                              disabled={savingActionId === a.id}
                              onClick={() => void handleUpdateAction(a, "In Progress")}
                              className="rounded bg-[#FEF3C7] px-2 py-0.5 text-[10.5px] font-bold text-[#92400E] hover:bg-[#FDE68A]"
                            >
                              Mark In Progress
                            </button>
                          )}
                          {a.status !== "Closed" && (
                            <button
                              type="button"
                              disabled={savingActionId === a.id}
                              onClick={() => void handleUpdateAction(a, "Closed")}
                              className="inline-flex items-center gap-1 rounded bg-[#138808] px-2 py-0.5 text-[10.5px] font-bold text-white hover:bg-[#0F6B06]"
                            >
                              <CheckCircle2 className="h-3 w-3" /> Close Action
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                  {actions.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-3 py-6 text-center text-[#64748B]">
                        No corrective actions match the selected filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      ) : (
        <>
          {/* 5-Year Seasonal Trends (2022–2026) */}
          {trends && (
            <section className="gov-card space-y-4 rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5">
                <div className="flex items-center gap-2">
                  <TrendingDown className="h-4 w-4 text-[#138808]" />
                  <h3 className="text-sm font-bold text-[#1B3A6B]">
                    5-Year Malaria Seasonal Trends (2022–2026) — {trends.district}
                  </h3>
                </div>
                <span className="rounded-full bg-[#DCFCE7] px-3 py-1 text-[11px] font-bold text-[#15803D]">
                  {trends.five_year_reduction_pct}% 5-Year Case Reduction
                </span>
              </div>

              {/* KPI Strip */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div className="text-[11px] font-semibold text-[#64748B]">Monsoon Peak</div>
                  <div className="mt-0.5 text-sm font-extrabold text-[#1B3A6B]">
                    {trends.monsoon_surge_summary.peak_months}
                  </div>
                  <div className="text-[10.5px] text-[#B91C1C] font-semibold">
                    {trends.monsoon_surge_summary.monsoon_share_pct}% of annual burden
                  </div>
                </div>
                <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div className="text-[11px] font-semibold text-[#64748B]">IRS Round 1 Window</div>
                  <div className="mt-0.5 text-sm font-extrabold text-[#138808]">
                    {trends.monsoon_surge_summary.irs_round1_window}
                  </div>
                  <div className="text-[10.5px] text-[#475569]">Pre-monsoon spray</div>
                </div>
                <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div className="text-[11px] font-semibold text-[#64748B]">IRS Round 2 Window</div>
                  <div className="mt-0.5 text-sm font-extrabold text-[#0369A1]">
                    {trends.monsoon_surge_summary.irs_round2_window}
                  </div>
                  <div className="text-[10.5px] text-[#475569]">Post-monsoon barrier</div>
                </div>
                <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div className="text-[11px] font-semibold text-[#64748B]">Active Microplans</div>
                  <div className="mt-0.5 text-sm font-extrabold text-[#1B3A6B]">
                    {trends.active_microplans_count} PHCs
                  </div>
                  <div className="text-[10.5px] text-[#475569]">
                    {trends.total_high_risk_villages_planned} high-risk villages planned
                  </div>
                </div>
              </div>

              {/* Annual Totals Bar Chart (2022–2026) */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 lg:items-stretch">
                <div className="flex h-full flex-col justify-between rounded border border-[#E2E8F0] bg-[#FAFBFD] p-3">
                  <h4 className="mb-3 text-xs font-bold text-[#1B3A6B]">
                    Annual Case Burden (2022–2026)
                  </h4>
                  <div className="space-y-2.5">
                    {trends.years.map((yr) => {
                      const val = trends.annual_totals[String(yr)] ?? 0;
                      const pct = Math.round((val / maxAnnual) * 100);
                      return (
                        <div key={yr} className="space-y-0.5">
                          <div className="flex justify-between text-[11px] font-bold">
                            <span className="text-[#1B3A6B]">{yr}</span>
                            <span className="text-[#0F172A]">{val.toLocaleString()} cases</span>
                          </div>
                          <div className="h-3 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                            <div
                              className={`h-full rounded-full ${
                                yr === 2026 ? "bg-[#138808]" : yr >= 2024 ? "bg-[#1B3A6B]" : "bg-[#F7931E]"
                              }`}
                              style={{ width: `${Math.max(pct, 4)}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                  <p className="mt-3 text-[11px] leading-snug text-[#475569]">
                    {trends.monsoon_surge_summary.advisory}
                  </p>
                </div>

                {/* Monthly Seasonal Comparison Chart (2022 vs 2024 vs 2026) */}
                <div className="rounded border border-[#E2E8F0] bg-[#FAFBFD] p-3 lg:col-span-2">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-xs font-bold text-[#1B3A6B]">
                      Monthly Seasonal Surge Comparison (2022 vs 2024 vs 2026)
                    </h4>
                    <div className="flex items-center gap-3 text-[10.5px] font-bold">
                      <span className="inline-flex items-center gap-1">
                        <span className="h-2.5 w-2.5 rounded-xs bg-[#F7931E]" /> 2022
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <span className="h-2.5 w-2.5 rounded-xs bg-[#1B3A6B]" /> 2024
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <span className="h-2.5 w-2.5 rounded-xs bg-[#138808]" /> 2026
                      </span>
                    </div>
                  </div>
                  <div className="grid grid-cols-12 items-end gap-1.5 pt-2" style={{ height: 170 }}>
                    {trends.monthly_trends.map((m) => {
                      const h22 = Math.max(Math.round((m.y2022 / maxMonthly) * 125), 3);
                      const h24 = Math.max(Math.round((m.y2024 / maxMonthly) * 125), 3);
                      const h26 = Math.max(Math.round((m.y2026 / maxMonthly) * 125), 3);
                      const isMonsoon = m.season.toLowerCase().includes("monsoon");
                      return (
                        <div
                          key={m.month}
                          title={`${m.month} (${m.season}): 2022=${m.y2022}, 2024=${m.y2024}, 2026=${m.y2026}`}
                          className={`flex flex-col items-center justify-end rounded-t px-0.5 pt-1 ${
                            isMonsoon ? "bg-[#FFF8E7]" : ""
                          }`}
                        >
                          <div className="flex items-end gap-[2px]">
                            <div
                              className="w-1.5 rounded-t bg-[#F7931E] sm:w-2"
                              style={{ height: h22 }}
                            />
                            <div
                              className="w-1.5 rounded-t bg-[#1B3A6B] sm:w-2"
                              style={{ height: h24 }}
                            />
                            <div
                              className="w-1.5 rounded-t bg-[#138808] sm:w-2"
                              style={{ height: h26 }}
                            />
                          </div>
                          <span className="mt-1 text-[9.5px] font-bold text-[#475569]">
                            {m.month.slice(0, 3)}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>

              {/* High-Risk Forest-Fringe Villages Table */}
              <div>
                <div className="mb-2 flex items-center gap-1.5">
                  <MapPin className="h-4 w-4 text-[#C62828]" />
                  <h4 className="text-xs font-bold text-[#1B3A6B]">
                    High-Risk Forest-Fringe Villages (API &amp; Vector Stratification)
                  </h4>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[720px] border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                        <th className="px-3 py-2">Village</th>
                        <th className="px-3 py-2">Block / PHC</th>
                        <th className="px-3 py-2">API / 1,000</th>
                        <th className="px-3 py-2">Dominant Vector</th>
                        <th className="px-3 py-2">Risk Tier</th>
                        <th className="px-3 py-2">Priority Intervention</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EEF1F5]">
                      {trends.high_risk_forest_fringe_villages.map((v) => (
                        <tr key={`${v.village}-${v.block}`} className="hover:bg-[#F8FAFC]">
                          <td className="px-3 py-2 font-bold text-[#0F172A]">{v.village}</td>
                          <td className="px-3 py-2">
                            {v.block} • <span className="text-[#475569]">{v.phc}</span>
                          </td>
                          <td className="px-3 py-2 font-extrabold text-[#B91C1C]">
                            {v.api_per_1000}
                          </td>
                          <td className="px-3 py-2 italic text-[#334155]">{v.dominant_vector}</td>
                          <td className="px-3 py-2">
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                v.risk_tier.toLowerCase().includes("critical") ||
                                v.risk_tier.toLowerCase().includes("very")
                                  ? "bg-[#FEE2E2] text-[#B91C1C]"
                                  : "bg-[#FEF3C7] text-[#92400E]"
                              }`}
                            >
                              {v.risk_tier}
                            </span>
                          </td>
                          <td className="px-3 py-2 text-[#334155]">{v.priority_action}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </section>
          )}

          {/* PHC Microplans Registry */}
          <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-[#1B3A6B]">
                PHC &amp; Sub-Unit Microplans ({microplans.length})
              </h3>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Filter microplans by status"
                  value={mpStatusFilter}
                  onChange={(e) => setMpStatusFilter(e.target.value)}
                  className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
                >
                  <option value="">All Statuses</option>
                  <option value="Draft">Draft</option>
                  <option value="Approved">Approved</option>
                  <option value="Active">Active</option>
                </select>
                <button
                  type="button"
                  onClick={() => setShowMpForm((s) => !s)}
                  className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
                >
                  <Plus className="h-3.5 w-3.5" />
                  New PHC Microplan
                </button>
              </div>
            </div>

            {showMpForm && (
              <form
                onSubmit={handleCreateMicroplan}
                className="mb-4 grid grid-cols-1 gap-3 rounded border border-[#B8C3D4] bg-[#F8FAFC] p-3 text-xs sm:grid-cols-2 lg:grid-cols-4"
              >
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Block</label>
                  <select
                    value={mpBlock}
                    onChange={(e) => setMpBlock(e.target.value)}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  >
                    {ASR_BLOCKS.map((b) => (
                      <option key={b} value={b}>
                        {b}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">PHC</label>
                  <input
                    value={mpPhc}
                    onChange={(e) => setMpPhc(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Sub-Unit / SC</label>
                  <input
                    value={mpSubunit}
                    onChange={(e) => setMpSubunit(e.target.value)}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">High-Risk Villages Count</label>
                  <input
                    type="number"
                    min={0}
                    value={mpHighRiskCount}
                    onChange={(e) => setMpHighRiskCount(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block font-bold text-[#1B3A6B]">
                    Priority Villages (comma-separated)
                  </label>
                  <input
                    value={mpPriorityVillages}
                    onChange={(e) => setMpPriorityVillages(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Monthly Fever Target</label>
                  <input
                    type="number"
                    min={0}
                    value={mpFeverTarget}
                    onChange={(e) => setMpFeverTarget(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Monthly RDT Target</label>
                  <input
                    type="number"
                    min={0}
                    value={mpRdtTarget}
                    onChange={(e) => setMpRdtTarget(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">IRS Round 1 Date</label>
                  <input
                    type="date"
                    value={mpIrs1}
                    onChange={(e) => setMpIrs1(e.target.value)}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">IRS Round 2 Date</label>
                  <input
                    type="date"
                    value={mpIrs2}
                    onChange={(e) => setMpIrs2(e.target.value)}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">LLIN Target</label>
                  <input
                    type="number"
                    min={0}
                    value={mpLlinTarget}
                    onChange={(e) => setMpLlinTarget(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div className="flex items-end gap-2">
                  <button
                    type="submit"
                    disabled={mpBusy}
                    className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C]"
                  >
                    <Save className="h-3.5 w-3.5" />
                    {mpBusy ? "Saving..." : "Save Microplan"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowMpForm(false)}
                    className="rounded border border-[#B8C3D4] bg-white px-3 py-1.5 font-semibold text-[#475569]"
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}

            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                    <th className="px-3 py-2">UID / PHC</th>
                    <th className="px-3 py-2">Priority Villages</th>
                    <th className="px-3 py-2">Monthly Targets</th>
                    <th className="px-3 py-2">IRS Schedule &amp; LLIN</th>
                    <th className="px-3 py-2">Status &amp; Workflow</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF1F5]">
                  {microplans.map((mp) => (
                    <tr key={mp.id} className="hover:bg-[#F8FAFC]">
                      <td className="px-3 py-2.5">
                        <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                          {mp.microplan_uid}
                        </div>
                        <div className="font-bold text-[#0F172A]">{mp.phc}</div>
                        <div className="text-[10.5px] text-[#64748B]">
                          {mp.block} • {mp.subunit}
                        </div>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="font-semibold text-[#0F172A]">
                          {mp.high_risk_villages_count} High-Risk Villages
                        </div>
                        <div className="text-[11px] text-[#475569]">{mp.priority_villages}</div>
                      </td>
                      <td className="px-3 py-2.5">
                        <div>Fever: <strong>{mp.monthly_fever_target}</strong></div>
                        <div>RDT: <strong>{mp.monthly_rdt_target}</strong></div>
                      </td>
                      <td className="px-3 py-2.5 text-[11px]">
                        <div>R1: <strong>{mp.irs_round1_date || "—"}</strong></div>
                        <div>R2: <strong>{mp.irs_round2_date || "—"}</strong></div>
                        <div>LLIN Target: <strong>{mp.llin_target.toLocaleString()}</strong></div>
                      </td>
                      <td className="px-3 py-2.5">
                        <span
                          className={`mb-1.5 inline-block rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                            MICROPLAN_STATUS_BADGE[mp.status] || "bg-[#F1F5F9] text-[#334155]"
                          }`}
                        >
                          {mp.status}
                        </span>
                        <div className="flex flex-wrap gap-1">
                          {mp.status === "Draft" && (
                            <button
                              type="button"
                              disabled={savingMpId === mp.id}
                              onClick={() => void handleMicroplanStatus(mp, "Approved")}
                              className="rounded bg-[#E0F2FE] px-2 py-0.5 text-[10.5px] font-bold text-[#0369A1] hover:bg-[#BAE6FD]"
                            >
                              Approve
                            </button>
                          )}
                          {mp.status !== "Active" && (
                            <button
                              type="button"
                              disabled={savingMpId === mp.id}
                              onClick={() => void handleMicroplanStatus(mp, "Active")}
                              className="rounded bg-[#138808] px-2 py-0.5 text-[10.5px] font-bold text-white hover:bg-[#0F6B06]"
                            >
                              Activate
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                  {microplans.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-3 py-6 text-center text-[#64748B]">
                        No PHC microplans found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {/* Print-Only Official Signature Footer Block */}
      <div className="hidden pt-8 print:block">
        <div className="grid grid-cols-2 gap-8 border-t border-[#94A3B8] pt-6 text-center text-xs text-[#0F172A]">
          <div>
            <div className="h-10" />
            <div className="font-bold">District Medical &amp; Health Officer (DM&amp;HO)</div>
            <div className="text-[11px] text-[#475569]">Alluri Sitharama Raju (ASR) District, Paderu</div>
          </div>
          <div>
            <div className="h-10" />
            <div className="font-bold">Project Officer, ITDA Paderu</div>
            <div className="text-[11px] text-[#475569]">Integrated Tribal Development Agency, ASR District</div>
          </div>
        </div>
      </div>
    </div>
  );
}
