import { useEffect, useState } from "react";
import {
  AlertOctagon,
  Building2,
  CheckCircle2,
  Home,
  Plus,
  RefreshCw,
  Save,
  ShieldAlert,
} from "lucide-react";
import {
  api,
  AuthSession,
  CrossNotification,
  HouseholdRecord,
  HouseholdSummary,
  UrgentEscalation,
} from "../api";

interface Props {
  district?: string;
  session: AuthSession;
  initialSubTab?: "households" | "escalations" | "cross";
  onEscalationsChanged?: () => void;
}

const ASR_BLOCKS = [
  "Paderu",
  "Chintapalli",
  "Araku Valley",
  "Rampachodavaram",
  "G. Madugula",
  "Maredumilli",
];

const SEVERITY_BADGE: Record<string, string> = {
  "Malaria Death": "bg-[#7F1D1D] text-white",
  "Severe Malaria": "bg-[#C62828] text-white",
  "Unusual Cluster": "bg-[#D97706] text-white",
};

const ESC_STATUS_BADGE: Record<string, string> = {
  Open: "bg-[#FEE2E2] text-[#B91C1C]",
  Acknowledged: "bg-[#FEF3C7] text-[#92400E]",
  Resolved: "bg-[#DCFCE7] text-[#15803D]",
};

const CROSS_STATUS_BADGE: Record<string, string> = {
  Pending: "bg-[#FEF3C7] text-[#92400E]",
  Verified: "bg-[#E0F2FE] text-[#0369A1]",
  Notified: "bg-[#DCFCE7] text-[#15803D]",
};

export function FieldOpsView({
  district,
  session,
  initialSubTab = "households",
  onEscalationsChanged,
}: Props) {
  const activeDistrict = district || "Alluri Sitharama Raju";
  const [subTab, setSubTab] = useState<"households" | "escalations" | "cross">(initialSubTab);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Sync subTab when parent explicitly navigates to escalations via red-alert banner
  useEffect(() => {
    setSubTab(initialSubTab);
  }, [initialSubTab]);

  // Households state
  const [households, setHouseholds] = useState<HouseholdRecord[]>([]);
  const [hhSummary, setHhSummary] = useState<HouseholdSummary | null>(null);
  const [hhBlock, setHhBlock] = useState("");
  const [missedOnly, setMissedOnly] = useState(false);
  const [showHhForm, setShowHhForm] = useState(false);
  const [hhNewBlock, setHhNewBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [hhVillage, setHhVillage] = useState("");
  const [hhHabitation, setHhHabitation] = useState("");
  const [hhHead, setHhHead] = useState("");
  const [hhMembers, setHhMembers] = useState(4);
  const [hhLlinDist, setHhLlinDist] = useState(2);
  const [hhLlinVerified, setHhLlinVerified] = useState(true);
  const [hhFeverFound, setHhFeverFound] = useState(0);
  const [hhMissed, setHhMissed] = useState(false);
  const [hhBusy, setHhBusy] = useState(false);

  // Escalations state
  const [escalations, setEscalations] = useState<UrgentEscalation[]>([]);
  const [escSeverityFilter, setEscSeverityFilter] = useState("");
  const [escStatusFilter, setEscStatusFilter] = useState("");
  const [showEscForm, setShowEscForm] = useState(false);
  const [escSeverity, setEscSeverity] = useState<
    "Severe Malaria" | "Malaria Death" | "Unusual Cluster"
  >("Severe Malaria");
  const [escBlock, setEscBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [escPhc, setEscPhc] = useState("Paderu PHC");
  const [escVillage, setEscVillage] = useState("");
  const [escPatient, setEscPatient] = useState("");
  const [escDangerSigns, setEscDangerSigns] = useState("");
  const [escReferral, setEscReferral] = useState("Area Hospital Paderu");
  const [escTarget, setEscTarget] = useState("DM&HO & DMO ASR");
  const [escBusy, setEscBusy] = useState(false);
  const [auditDrafts, setAuditDrafts] = useState<Record<number, string>>({});
  const [referralDrafts, setReferralDrafts] = useState<Record<number, string>>({});
  const [savingEscId, setSavingEscId] = useState<number | null>(null);

  // Cross-notifications state
  const [crossList, setCrossList] = useState<CrossNotification[]>([]);
  const [crossTypeFilter, setCrossTypeFilter] = useState("");
  const [crossStatusFilter, setCrossStatusFilter] = useState("");
  const [showCrossForm, setShowCrossForm] = useState(false);
  const [cnType, setCnType] = useState<
    "Migrant Cross-Notification" | "Private Facility Report"
  >("Migrant Cross-Notification");
  const [cnSource, setCnSource] = useState("");
  const [cnOrigin, setCnOrigin] = useState("Koraput, Odisha");
  const [cnBlock, setCnBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [cnVillage, setCnVillage] = useState("");
  const [cnPatient, setCnPatient] = useState("");
  const [cnSpecies, setCnSpecies] = useState("Pf");
  const [cnTestType, setCnTestType] = useState("Bivalent RDT");
  const [cnNotes, setCnNotes] = useState("");
  const [cnBusy, setCnBusy] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [hhRows, hhSum, escRows, cnRows] = await Promise.all([
        api.listHouseholds({
          district: activeDistrict,
          block: hhBlock || undefined,
          missed_only: missedOnly,
        }),
        api.getHouseholdsSummary({
          district: activeDistrict,
          block: hhBlock || undefined,
        }),
        api.listEscalations({
          district: activeDistrict,
          severity: escSeverityFilter || undefined,
          status: escStatusFilter || undefined,
        }),
        api.listCrossNotifications({
          district: activeDistrict,
          record_type: crossTypeFilter || undefined,
          status: crossStatusFilter || undefined,
        }),
      ]);
      setHouseholds(hhRows);
      setHhSummary(hhSum);
      setEscalations(escRows);
      setCrossList(cnRows);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load Field Ops data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, [
    activeDistrict,
    hhBlock,
    missedOnly,
    escSeverityFilter,
    escStatusFilter,
    crossTypeFilter,
    crossStatusFilter,
  ]);

  const handleCreateHousehold = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!hhVillage.trim() || !hhHabitation.trim() || !hhHead.trim()) return;
    setHhBusy(true);
    setError("");
    try {
      await api.createHousehold({
        district: activeDistrict,
        block: hhNewBlock,
        village: hhVillage.trim(),
        habitation: hhHabitation.trim(),
        head_of_household: hhHead.trim(),
        members_count: hhMembers,
        llin_distributed: hhLlinDist,
        llin_sleeping_verified: hhLlinVerified,
        last_fortnightly_survey_date: new Date().toISOString().slice(0, 10),
        fever_cases_found: hhFeverFound,
        missed_habitation: hhMissed,
        surveyed_by: session.user_name,
      });
      setHhVillage("");
      setHhHabitation("");
      setHhHead("");
      setShowHhForm(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save household record");
    } finally {
      setHhBusy(false);
    }
  };

  const handleToggleHousehold = async (
    hh: HouseholdRecord,
    patch: { llin_sleeping_verified?: boolean; missed_habitation?: boolean }
  ) => {
    setError("");
    try {
      await api.updateHousehold(hh.id, {
        ...patch,
        last_fortnightly_survey_date: new Date().toISOString().slice(0, 10),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update household");
    }
  };

  const handleCreateEscalation = async (e: React.FormEvent) => {
    e.preventDefault();
    setEscBusy(true);
    setError("");
    try {
      await api.createEscalation({
        severity: escSeverity,
        district: activeDistrict,
        block: escBlock,
        phc: escPhc.trim(),
        village: escVillage.trim(),
        patient_name: escPatient.trim(),
        danger_signs: escDangerSigns.trim(),
        reported_by: session.user_name,
        escalated_to: escTarget.trim(),
        referral_facility: escReferral.trim(),
        status: "Open",
      });
      setEscVillage("");
      setEscPatient("");
      setEscDangerSigns("");
      setShowEscForm(false);
      await loadAll();
      onEscalationsChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to log urgent escalation");
    } finally {
      setEscBusy(false);
    }
  };

  const handleUpdateEscalation = async (
    esc: UrgentEscalation,
    nextStatus: "Open" | "Acknowledged" | "Resolved"
  ) => {
    setSavingEscId(esc.id);
    setError("");
    try {
      await api.updateEscalation(esc.id, {
        status: nextStatus,
        audit_findings:
          auditDrafts[esc.id] !== undefined ? auditDrafts[esc.id] : esc.audit_findings,
        referral_facility:
          referralDrafts[esc.id] !== undefined ? referralDrafts[esc.id] : esc.referral_facility,
      });
      await loadAll();
      onEscalationsChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update escalation");
    } finally {
      setSavingEscId(null);
    }
  };

  const handleCreateCrossNotification = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cnSource.trim() || !cnPatient.trim()) return;
    setCnBusy(true);
    setError("");
    try {
      await api.createCrossNotification({
        district: activeDistrict,
        record_type: cnType,
        facility_or_source: cnSource.trim(),
        origin_district_or_state: cnOrigin.trim(),
        current_block: cnBlock,
        village: cnVillage.trim(),
        patient_name: cnPatient.trim(),
        species: cnSpecies,
        test_type: cnTestType,
        reported_by: session.user_name,
        status: "Pending",
        notes: cnNotes.trim(),
      });
      setCnSource("");
      setCnVillage("");
      setCnPatient("");
      setCnNotes("");
      setShowCrossForm(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create cross-notification");
    } finally {
      setCnBusy(false);
    }
  };

  const handleCrossStatus = async (
    item: CrossNotification,
    nextStatus: "Pending" | "Verified" | "Notified"
  ) => {
    setError("");
    try {
      await api.updateCrossNotification(item.id, { status: nextStatus });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update cross-notification");
    }
  };

  const openEscalationsCount = escalations.filter((e) => e.status === "Open").length;

  return (
    <div className="space-y-5">
      {/* Header & Sub-tabs */}
      <div className="gov-card rounded border-l-4 border-[#1B3A6B] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#1B3A6B]">
              Field Operations, Active Surveillance &amp; Urgent Escalations
            </h2>
            <p className="mt-0.5 text-xs text-[#475569]">
              {activeDistrict} District • Fortnightly House-to-House ACD, Severe/Death Audit &amp; Inter-District Cross-Notification
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadAll()}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded border border-[#B8C3D4] bg-[#F8FAFC] px-3 py-1.5 text-xs font-bold text-[#1B3A6B] hover:bg-[#EEF1F5]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>

        <div className="mt-3 flex flex-wrap gap-2 border-t border-[#E2E8F0] pt-3">
          <button
            type="button"
            onClick={() => setSubTab("households")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold ${
              subTab === "households"
                ? "bg-[#1B3A6B] text-white"
                : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
            }`}
          >
            <Home className="h-3.5 w-3.5" />
            Household Register ({hhSummary?.total_households ?? households.length})
          </button>
          <button
            type="button"
            onClick={() => setSubTab("escalations")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold ${
              subTab === "escalations"
                ? "bg-[#C62828] text-white"
                : "bg-[#FEE2E2] text-[#B91C1C] hover:bg-[#FECACA]"
            }`}
          >
            <AlertOctagon className="h-3.5 w-3.5" />
            Urgent Escalations &amp; Death Audit
            {openEscalationsCount > 0 && (
              <span className="rounded-full bg-white px-1.5 py-0.5 text-[10px] font-extrabold text-[#C62828]">
                {openEscalationsCount} Open
              </span>
            )}
          </button>
          <button
            type="button"
            onClick={() => setSubTab("cross")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold ${
              subTab === "cross"
                ? "bg-[#1B3A6B] text-white"
                : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
            }`}
          >
            <Building2 className="h-3.5 w-3.5" />
            Cross-Notifications &amp; Private ({crossList.length})
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded border-l-4 border-[#C62828] bg-[#FEE2E2] p-3 text-xs font-semibold text-[#991B1B]">
          {error}
        </div>
      )}

      {/* SUB-TAB 1: HOUSEHOLDS */}
      {subTab === "households" && (
        <div className="space-y-4">
          {hhSummary && (
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
              <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
                <div className="text-[11px] font-semibold text-[#64748B]">Total Households</div>
                <div className="mt-1 text-xl font-extrabold text-[#1B3A6B]">
                  {hhSummary.total_households}
                </div>
                <div className="text-[10.5px] text-[#475569]">
                  {hhSummary.surveyed_households} surveyed
                </div>
              </div>
              <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
                <div className="text-[11px] font-semibold text-[#64748B]">Fortnightly Coverage</div>
                <div className="mt-1 text-xl font-extrabold text-[#138808]">
                  {hhSummary.fortnightly_coverage_pct}%
                </div>
                <div className="text-[10.5px] text-[#475569]">Active surveillance</div>
              </div>
              <div className="gov-card rounded border-2 border-[#138808] bg-[#F0FDF4] p-3">
                <div className="text-[11px] font-bold text-[#15803D]">Actual LLIN Sleeping %</div>
                <div className="mt-1 text-xl font-extrabold text-[#15803D]">
                  {hhSummary.actual_llin_sleeping_pct}%
                </div>
                <div className="text-[10.5px] text-[#166534]">
                  {hhSummary.llin_sleeping_verified_count} verified • {hhSummary.total_llin_distributed} nets
                </div>
              </div>
              <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
                <div className="text-[11px] font-semibold text-[#64748B]">Missed Habitations</div>
                <div className="mt-1 text-xl font-extrabold text-[#C62828]">
                  {hhSummary.missed_habitations_count}
                </div>
                <div className="text-[10.5px] text-[#B91C1C]">Requires immediate mop-up</div>
              </div>
              <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
                <div className="text-[11px] font-semibold text-[#64748B]">Fever Cases Found</div>
                <div className="mt-1 text-xl font-extrabold text-[#D97706]">
                  {hhSummary.total_fever_cases_found}
                </div>
                <div className="text-[10.5px] text-[#475569]">Fortnightly ACD</div>
              </div>
            </div>
          )}

          <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[#1B3A6B]">
                  Household Master Register &amp; Fortnightly Active Surveillance
                </h3>
                {hhSummary?.advisory_reference && (
                  <p className="text-[11px] text-[#64748B]">{hhSummary.advisory_reference}</p>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Filter households by block"
                  value={hhBlock}
                  onChange={(e) => setHhBlock(e.target.value)}
                  className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
                >
                  <option value="">All ASR Blocks</option>
                  {ASR_BLOCKS.map((b) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
                </select>
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[#FCA5A5] bg-[#FEF2F2] px-2.5 py-1 text-xs font-bold text-[#B91C1C]">
                  <input
                    type="checkbox"
                    checked={missedOnly}
                    onChange={(e) => setMissedOnly(e.target.checked)}
                    className="accent-[#C62828]"
                  />
                  Missed Habitations Only
                </label>
                <button
                  type="button"
                  onClick={() => setShowHhForm((s) => !s)}
                  className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Household Survey
                </button>
              </div>
            </div>

            {showHhForm && (
              <form
                onSubmit={handleCreateHousehold}
                className="mb-4 grid grid-cols-1 gap-3 rounded border border-[#B8C3D4] bg-[#F8FAFC] p-3 text-xs sm:grid-cols-2 lg:grid-cols-4"
              >
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Block</label>
                  <select
                    value={hhNewBlock}
                    onChange={(e) => setHhNewBlock(e.target.value)}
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
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Village</label>
                  <input
                    value={hhVillage}
                    onChange={(e) => setHhVillage(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Habitation / Hamlet</label>
                  <input
                    value={hhHabitation}
                    onChange={(e) => setHhHabitation(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Head of Household</label>
                  <input
                    value={hhHead}
                    onChange={(e) => setHhHead(e.target.value)}
                    required
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Members</label>
                  <input
                    type="number"
                    min={1}
                    value={hhMembers}
                    onChange={(e) => setHhMembers(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">LLIN Distributed</label>
                  <input
                    type="number"
                    min={0}
                    value={hhLlinDist}
                    onChange={(e) => setHhLlinDist(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-bold text-[#1B3A6B]">Fever Cases Found</label>
                  <input
                    type="number"
                    min={0}
                    value={hhFeverFound}
                    onChange={(e) => setHhFeverFound(Number(e.target.value))}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                </div>
                <div className="flex flex-col justify-center gap-1.5">
                  <label className="inline-flex items-center gap-1.5 font-semibold text-[#15803D]">
                    <input
                      type="checkbox"
                      checked={hhLlinVerified}
                      onChange={(e) => setHhLlinVerified(e.target.checked)}
                    />
                    LLIN Nocturnal Sleeping Verified
                  </label>
                  <label className="inline-flex items-center gap-1.5 font-semibold text-[#B91C1C]">
                    <input
                      type="checkbox"
                      checked={hhMissed}
                      onChange={(e) => setHhMissed(e.target.checked)}
                    />
                    Flag as Missed Habitation
                  </label>
                </div>
                <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
                  <button
                    type="submit"
                    disabled={hhBusy}
                    className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C]"
                  >
                    <Save className="h-3.5 w-3.5" />
                    {hhBusy ? "Saving..." : "Save Household"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowHhForm(false)}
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
                    <th className="px-3 py-2">Household UID / Head</th>
                    <th className="px-3 py-2">Block / Village / Habitation</th>
                    <th className="px-3 py-2">Members &amp; Fever</th>
                    <th className="px-3 py-2">LLIN Usage</th>
                    <th className="px-3 py-2">Last Survey &amp; Status</th>
                    <th className="px-3 py-2">Quick Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF1F5]">
                  {households.map((hh) => (
                    <tr key={hh.id} className="hover:bg-[#F8FAFC]">
                      <td className="px-3 py-2.5">
                        <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                          {hh.household_uid}
                        </div>
                        <div className="font-bold text-[#0F172A]">{hh.head_of_household}</div>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="font-semibold text-[#0F172A]">{hh.village}</div>
                        <div className="text-[10.5px] text-[#64748B]">
                          {hh.habitation} • {hh.block}
                        </div>
                      </td>
                      <td className="px-3 py-2.5">
                        <div>{hh.members_count} members</div>
                        <div className="text-[10.5px] font-semibold text-[#D97706]">
                          Fever found: {hh.fever_cases_found}
                        </div>
                      </td>
                      <td className="px-3 py-2.5">
                        <div>{hh.llin_distributed} nets</div>
                        <span
                          className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            hh.llin_sleeping_verified
                              ? "bg-[#DCFCE7] text-[#15803D]"
                              : "bg-[#FEF3C7] text-[#92400E]"
                          }`}
                        >
                          {hh.llin_sleeping_verified ? "Sleeping Verified" : "Unverified"}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="text-[11px] text-[#334155]">
                          {hh.last_fortnightly_survey_date || "Not surveyed"}
                        </div>
                        {hh.missed_habitation ? (
                          <span className="inline-block rounded-full bg-[#FEE2E2] px-2 py-0.5 text-[10px] font-bold text-[#B91C1C]">
                            Missed Habitation
                          </span>
                        ) : (
                          <span className="inline-block rounded-full bg-[#DCFCE7] px-2 py-0.5 text-[10px] font-bold text-[#15803D]">
                            Covered
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="flex flex-wrap gap-1">
                          <button
                            type="button"
                            onClick={() =>
                              void handleToggleHousehold(hh, {
                                llin_sleeping_verified: !hh.llin_sleeping_verified,
                              })
                            }
                            className="rounded border border-[#B8C3D4] bg-white px-2 py-0.5 text-[10.5px] font-bold text-[#1B3A6B] hover:bg-[#EEF1F5]"
                          >
                            {hh.llin_sleeping_verified ? "Unverify LLIN" : "Verify LLIN"}
                          </button>
                          {hh.missed_habitation && (
                            <button
                              type="button"
                              onClick={() =>
                                void handleToggleHousehold(hh, { missed_habitation: false })
                              }
                              className="rounded bg-[#138808] px-2 py-0.5 text-[10.5px] font-bold text-white hover:bg-[#0F6B06]"
                            >
                              Mark Covered
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                  {households.length === 0 && (
                    <tr>
                      <td colSpan={6} className="px-3 py-6 text-center text-[#64748B]">
                        No household records match this filter.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {/* SUB-TAB 2: URGENT ESCALATIONS & DEATH AUDIT */}
      {subTab === "escalations" && (
        <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-[#C62828]" />
              <h3 className="text-sm font-bold text-[#1B3A6B]">
                Urgent Escalations, Severe Malaria Referrals &amp; Death Audit ({escalations.length})
              </h3>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Filter escalations by severity"
                value={escSeverityFilter}
                onChange={(e) => setEscSeverityFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Severities</option>
                <option value="Severe Malaria">Severe Malaria</option>
                <option value="Malaria Death">Malaria Death</option>
                <option value="Unusual Cluster">Unusual Cluster</option>
              </select>
              <select
                aria-label="Filter escalations by status"
                value={escStatusFilter}
                onChange={(e) => setEscStatusFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Statuses</option>
                <option value="Open">Open</option>
                <option value="Acknowledged">Acknowledged</option>
                <option value="Resolved">Resolved</option>
              </select>
              <button
                type="button"
                onClick={() => setShowEscForm((s) => !s)}
                className="inline-flex items-center gap-1 rounded bg-[#C62828] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#991B1B]"
              >
                <Plus className="h-3.5 w-3.5" />
                Raise Urgent Alert
              </button>
            </div>
          </div>

          {showEscForm && (
            <form
              onSubmit={handleCreateEscalation}
              className="mb-4 grid grid-cols-1 gap-3 rounded border border-[#FCA5A5] bg-[#FEF2F2] p-3 text-xs sm:grid-cols-2 lg:grid-cols-4"
            >
              <div>
                <label className="mb-1 block font-bold text-[#991B1B]">Severity</label>
                <select
                  value={escSeverity}
                  onChange={(e) =>
                    setEscSeverity(
                      e.target.value as "Severe Malaria" | "Malaria Death" | "Unusual Cluster"
                    )
                  }
                  className="w-full rounded border border-[#FCA5A5] bg-white px-2 py-1.5 font-semibold"
                >
                  <option value="Severe Malaria">Severe Malaria</option>
                  <option value="Malaria Death">Malaria Death</option>
                  <option value="Unusual Cluster">Unusual Cluster</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Block</label>
                <select
                  value={escBlock}
                  onChange={(e) => setEscBlock(e.target.value)}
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
                  value={escPhc}
                  onChange={(e) => setEscPhc(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Village</label>
                <input
                  value={escVillage}
                  onChange={(e) => setEscVillage(e.target.value)}
                  required
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Patient / Cluster Label</label>
                <input
                  value={escPatient}
                  onChange={(e) => setEscPatient(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  placeholder="Patient name or village cluster"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Referral Facility</label>
                <input
                  value={escReferral}
                  onChange={(e) => setEscReferral(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Escalated To</label>
                <input
                  value={escTarget}
                  onChange={(e) => setEscTarget(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#991B1B]">Danger Signs / Clinical Summary</label>
                <input
                  value={escDangerSigns}
                  onChange={(e) => setEscDangerSigns(e.target.value)}
                  required
                  placeholder="e.g., Altered sensorium, severe anemia, hyperparasitemia"
                  className="w-full rounded border border-[#FCA5A5] bg-white px-2 py-1.5"
                />
              </div>
              <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
                <button
                  type="submit"
                  disabled={escBusy}
                  className="inline-flex items-center gap-1 rounded bg-[#C62828] px-4 py-1.5 font-bold text-white hover:bg-[#991B1B]"
                >
                  <Save className="h-3.5 w-3.5" />
                  {escBusy ? "Escalating..." : "Broadcast Urgent Alert"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowEscForm(false)}
                  className="rounded border border-[#B8C3D4] bg-white px-3 py-1.5 font-semibold text-[#475569]"
                >
                  Cancel
                </button>
              </div>
            </form>
          )}

          <div className="space-y-3">
            {escalations.map((esc) => (
              <div
                key={esc.id}
                className={`rounded border p-3.5 ${
                  esc.status === "Open"
                    ? "border-[#FCA5A5] bg-[#FEF2F2]/60"
                    : "border-[#E2E8F0] bg-[#FAFBFD]"
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded px-2 py-0.5 text-[10.5px] font-extrabold ${
                        SEVERITY_BADGE[esc.severity] || "bg-[#1B3A6B] text-white"
                      }`}
                    >
                      {esc.severity}
                    </span>
                    <span className="font-mono text-xs font-bold text-[#1B3A6B]">
                      {esc.escalation_uid}
                    </span>
                    <span className="text-xs font-bold text-[#0F172A]">
                      {esc.patient_name || "Cluster Alert"} — {esc.village}, {esc.block} ({esc.phc})
                    </span>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                      ESC_STATUS_BADGE[esc.status] || "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    {esc.status}
                  </span>
                </div>

                <div className="mt-2 grid grid-cols-1 gap-2 text-xs md:grid-cols-2">
                  <div>
                    <span className="font-bold text-[#991B1B]">Danger Signs: </span>
                    <span className="text-[#1E293B]">{esc.danger_signs || "—"}</span>
                  </div>
                  <div>
                    <span className="font-bold text-[#1B3A6B]">Escalated To: </span>
                    <span className="text-[#1E293B]">
                      {esc.escalated_to} • Reported by {esc.reported_by}
                    </span>
                  </div>
                </div>

                <div className="mt-2.5 grid grid-cols-1 gap-2 text-xs md:grid-cols-2">
                  <div>
                    <label className="mb-0.5 block text-[10.5px] font-bold text-[#475569]">
                      Referral Facility
                    </label>
                    <input
                      value={referralDrafts[esc.id] ?? esc.referral_facility ?? ""}
                      onChange={(e) =>
                        setReferralDrafts((prev) => ({ ...prev, [esc.id]: e.target.value }))
                      }
                      className="w-full rounded border border-[#CBD5E1] bg-white px-2 py-1 text-xs"
                    />
                  </div>
                  <div>
                    <label className="mb-0.5 block text-[10.5px] font-bold text-[#475569]">
                      Audit Findings / Response Notes
                    </label>
                    <input
                      value={auditDrafts[esc.id] ?? esc.audit_findings ?? ""}
                      onChange={(e) =>
                        setAuditDrafts((prev) => ({ ...prev, [esc.id]: e.target.value }))
                      }
                      placeholder="Record verbal autopsy / clinical audit / RRT response findings..."
                      className="w-full rounded border border-[#CBD5E1] bg-white px-2 py-1 text-xs"
                    />
                  </div>
                </div>

                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-[#E2E8F0] pt-2">
                  <span className="text-[10.5px] text-[#64748B]">
                    Logged: {new Date(esc.created_at).toLocaleString()}
                    {esc.case_uid ? ` • Linked Case: ${esc.case_uid}` : ""}
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {esc.status === "Open" && (
                      <button
                        type="button"
                        disabled={savingEscId === esc.id}
                        onClick={() => void handleUpdateEscalation(esc, "Acknowledged")}
                        className="rounded bg-[#FEF3C7] px-2.5 py-1 text-[11px] font-bold text-[#92400E] hover:bg-[#FDE68A]"
                      >
                        Acknowledge Alert
                      </button>
                    )}
                    {esc.status !== "Resolved" && (
                      <button
                        type="button"
                        disabled={savingEscId === esc.id}
                        onClick={() => void handleUpdateEscalation(esc, "Resolved")}
                        className="inline-flex items-center gap-1 rounded bg-[#138808] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#0F6B06]"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Save Audit &amp; Resolve
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
            {escalations.length === 0 && (
              <div className="py-8 text-center text-xs text-[#64748B]">
                No escalations match the selected filters.
              </div>
            )}
          </div>
        </section>
      )}

      {/* SUB-TAB 3: CROSS-NOTIFICATION & PRIVATE FACILITY REPORTING */}
      {subTab === "cross" && (
        <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-[#1B3A6B]">
                Inter-District Migrant Cross-Notifications &amp; Private Facility Reports ({crossList.length})
              </h3>
              <p className="text-[11px] text-[#64748B]">
                Border surveillance with Odisha/Chhattisgarh &amp; mandatory private hospital/lab malaria notification
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Filter cross notifications by type"
                value={crossTypeFilter}
                onChange={(e) => setCrossTypeFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Record Types</option>
                <option value="Migrant Cross-Notification">Migrant Cross-Notification</option>
                <option value="Private Facility Report">Private Facility Report</option>
              </select>
              <select
                aria-label="Filter cross notifications by status"
                value={crossStatusFilter}
                onChange={(e) => setCrossStatusFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Statuses</option>
                <option value="Pending">Pending</option>
                <option value="Verified">Verified</option>
                <option value="Notified">Notified</option>
              </select>
              <button
                type="button"
                onClick={() => setShowCrossForm((s) => !s)}
                className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
              >
                <Plus className="h-3.5 w-3.5" />
                Log Notification
              </button>
            </div>
          </div>

          {showCrossForm && (
            <form
              onSubmit={handleCreateCrossNotification}
              className="mb-4 grid grid-cols-1 gap-3 rounded border border-[#B8C3D4] bg-[#F8FAFC] p-3 text-xs sm:grid-cols-2 lg:grid-cols-4"
            >
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Record Type</label>
                <select
                  value={cnType}
                  onChange={(e) =>
                    setCnType(
                      e.target.value as "Migrant Cross-Notification" | "Private Facility Report"
                    )
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  <option value="Migrant Cross-Notification">Migrant Cross-Notification</option>
                  <option value="Private Facility Report">Private Facility Report</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Facility / Source</label>
                <input
                  value={cnSource}
                  onChange={(e) => setCnSource(e.target.value)}
                  required
                  placeholder="e.g., Sri Sai Private Lab / Border Checkpost"
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Origin District / State</label>
                <input
                  value={cnOrigin}
                  onChange={(e) => setCnOrigin(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Current Block</label>
                <select
                  value={cnBlock}
                  onChange={(e) => setCnBlock(e.target.value)}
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
                <label className="mb-1 block font-bold text-[#1B3A6B]">Village</label>
                <input
                  value={cnVillage}
                  onChange={(e) => setCnVillage(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Patient Name</label>
                <input
                  value={cnPatient}
                  onChange={(e) => setCnPatient(e.target.value)}
                  required
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Species &amp; Test</label>
                <div className="flex gap-1.5">
                  <select
                    value={cnSpecies}
                    onChange={(e) => setCnSpecies(e.target.value)}
                    className="w-1/2 rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  >
                    <option value="Pf">Pf</option>
                    <option value="Pv">Pv</option>
                    <option value="Mixed">Mixed</option>
                  </select>
                  <select
                    value={cnTestType}
                    onChange={(e) => setCnTestType(e.target.value)}
                    className="w-1/2 rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  >
                    <option value="Bivalent RDT">RDT</option>
                    <option value="Microscopy">Microscopy</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Notes</label>
                <input
                  value={cnNotes}
                  onChange={(e) => setCnNotes(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div className="flex gap-2 sm:col-span-2 lg:col-span-4">
                <button
                  type="submit"
                  disabled={cnBusy}
                  className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C]"
                >
                  <Save className="h-3.5 w-3.5" />
                  {cnBusy ? "Saving..." : "Save Record"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowCrossForm(false)}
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
                  <th className="px-3 py-2">UID &amp; Type</th>
                  <th className="px-3 py-2">Patient &amp; Species</th>
                  <th className="px-3 py-2">Source / Origin</th>
                  <th className="px-3 py-2">Current Location</th>
                  <th className="px-3 py-2">Status &amp; Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF1F5]">
                {crossList.map((item) => (
                  <tr key={item.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-3 py-2.5">
                      <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                        {item.notification_uid}
                      </div>
                      <div className="text-[10.5px] font-semibold text-[#475569]">
                        {item.record_type}
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-bold text-[#0F172A]">{item.patient_name}</div>
                      <div className="text-[10.5px] text-[#B91C1C] font-semibold">
                        {item.species} • {item.test_type}
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-semibold text-[#0F172A]">{item.facility_or_source}</div>
                      <div className="text-[10.5px] text-[#64748B]">
                        Origin: {item.origin_district_or_state || "—"}
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <div>{item.village || "—"}</div>
                      <div className="text-[10.5px] text-[#64748B]">{item.current_block}</div>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`mb-1 inline-block rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                          CROSS_STATUS_BADGE[item.status] || "bg-[#F1F5F9] text-[#334155]"
                        }`}
                      >
                        {item.status}
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {item.status === "Pending" && (
                          <button
                            type="button"
                            onClick={() => void handleCrossStatus(item, "Verified")}
                            className="rounded bg-[#E0F2FE] px-2 py-0.5 text-[10.5px] font-bold text-[#0369A1] hover:bg-[#BAE6FD]"
                          >
                            Verify
                          </button>
                        )}
                        {item.status !== "Notified" && (
                          <button
                            type="button"
                            onClick={() => void handleCrossStatus(item, "Notified")}
                            className="rounded bg-[#138808] px-2 py-0.5 text-[10.5px] font-bold text-white hover:bg-[#0F6B06]"
                          >
                            Mark Notified
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {crossList.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-3 py-6 text-center text-[#64748B]">
                      No cross-notification or private facility records found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
