import { useEffect, useState } from "react";
import { CheckCircle2, ClipboardCheck, Download, Filter, Plus, Save } from "lucide-react";
import { api, AuthSession, FieldInspection } from "../api";

interface Props {
  district?: string;
  session: AuthSession;
}

const ASR_BLOCKS = ["Paderu", "Chintapalli", "Araku Valley", "Rampachodavaram", "Maredumilli", "G. Madugula"];

const CHECKPOINTS: {
  key: keyof Pick<
    FieldInspection,
    | "household_coverage_ok"
    | "fever_surveillance_ok"
    | "testing_ok"
    | "treatment_ok"
    | "followup_ok"
    | "llin_ok"
    | "irs_ok"
    | "registers_ok"
    | "reporting_ok"
  >;
  num: number;
  label: string;
  detail: string;
}[] = [
  { key: "household_coverage_ok", num: 1, label: "Household Coverage", detail: "Fortnightly house-to-house ACD (26 Sep 2025 advisory)" },
  { key: "fever_surveillance_ok", num: 2, label: "Fever Surveillance", detail: "Active/passive fever screening & RDT within 24h" },
  { key: "testing_ok", num: 3, label: "Testing Quality", detail: "RDT / microscopy quality & M1/M2 slide logging" },
  { key: "treatment_ok", num: 4, label: "Treatment", detail: "ICMR CDSS regimen, weight/age dosing & G6PD/pregnancy checks" },
  { key: "followup_ok", num: 5, label: "Follow-Up & 1–3–7", detail: "72h check, 14-day PQ DOT & 1–3–7 SLA adherence" },
  { key: "llin_ok", num: 6, label: "LLIN Bed Nets", detail: "Net availability, nocturnal use & shade-drying IEC" },
  { key: "irs_ok", num: 7, label: "IRS Compliance", detail: "Spray round coverage & wall-integrity compliance" },
  { key: "registers_ok", num: 8, label: "Registers & Dry Day", detail: "M1–M4, VC1–VC6, Friday Dry Day & stock registers" },
  { key: "reporting_ok", num: 9, label: "IHIP Reporting", detail: "Timely IHIP Form S/P/L & supervisory feedback" },
];

const STATUS_BADGE: Record<string, string> = {
  Compliant: "bg-[#DCFCE7] text-[#15803D]",
  "Needs Action": "bg-[#FEF3C7] text-[#92400E]",
  "Critical Gap": "bg-[#FEE2E2] text-[#BA1A1A]",
};

export function InspectionsView({ district, session }: Props) {
  const [inspections, setInspections] = useState<FieldInspection[]>([]);
  const [filterBlock, setFilterBlock] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Form state
  const [block, setBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [phcName, setPhcName] = useState("Paderu PHC");
  const [subCenter, setSubCenter] = useState("Chintalaveedhi SC");
  const [village, setVillage] = useState("");
  const [inspectedRole, setInspectedRole] = useState("asha");
  const [inspectedName, setInspectedName] = useState("");
  const [inspDate, setInspDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [checks, setChecks] = useState<Record<string, boolean>>({
    household_coverage_ok: true,
    fever_surveillance_ok: true,
    testing_ok: true,
    treatment_ok: true,
    followup_ok: true,
    llin_ok: true,
    irs_ok: true,
    registers_ok: true,
    reporting_ok: true,
  });
  const [observations, setObservations] = useState("");
  const [correctiveAction, setCorrectiveAction] = useState("");

  // Inline edit state for corrective actions
  const [editAction, setEditAction] = useState<Record<number, string>>({});
  const [editStatus, setEditStatus] = useState<Record<number, "Compliant" | "Needs Action" | "Critical Gap">>({});
  const [savingId, setSavingId] = useState<number | null>(null);

  const load = async () => {
    setError("");
    try {
      const rows = await api.listInspections({
        district,
        block: filterBlock || undefined,
        status: filterStatus || undefined,
      });
      setInspections(rows);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load inspections");
    }
  };

  useEffect(() => {
    load();
  }, [district, filterBlock, filterStatus]);

  const liveScore = CHECKPOINTS.reduce((acc, cp) => acc + (checks[cp.key] ? 1 : 0), 0);
  const livePct = Math.round((liveScore / 9) * 1000) / 10;
  const liveStatus: "Compliant" | "Needs Action" | "Critical Gap" =
    liveScore >= 8 ? "Compliant" : liveScore >= 5 ? "Needs Action" : "Critical Gap";

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.createInspection({
        district: district || "Alluri Sitharama Raju",
        block,
        phc_name: phcName,
        sub_center: subCenter,
        village,
        inspector_role: session.role,
        inspector_name: session.user_name,
        inspected_staff_role: inspectedRole,
        inspected_staff_name: inspectedName,
        inspection_date: inspDate,
        household_coverage_ok: checks.household_coverage_ok,
        fever_surveillance_ok: checks.fever_surveillance_ok,
        testing_ok: checks.testing_ok,
        treatment_ok: checks.treatment_ok,
        followup_ok: checks.followup_ok,
        llin_ok: checks.llin_ok,
        irs_ok: checks.irs_ok,
        registers_ok: checks.registers_ok,
        reporting_ok: checks.reporting_ok,
        observations,
        corrective_action: correctiveAction,
      });
      setShowForm(false);
      setVillage("");
      setInspectedName("");
      setObservations("");
      setCorrectiveAction("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save inspection");
    } finally {
      setBusy(false);
    }
  };

  const handleUpdateAction = async (insp: FieldInspection) => {
    setSavingId(insp.id);
    setError("");
    try {
      await api.updateInspection(insp.id, {
        corrective_action: editAction[insp.id] ?? insp.corrective_action,
        status:
          editStatus[insp.id] ??
          (insp.status as "Compliant" | "Needs Action" | "Critical Gap"),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update inspection");
    } finally {
      setSavingId(null);
    }
  };

  const compliantCount = inspections.filter((i) => i.status === "Compliant").length;
  const needsActionCount = inspections.filter((i) => i.status === "Needs Action").length;
  const criticalCount = inspections.filter((i) => i.status === "Critical Gap").length;

  return (
    <div className="space-y-4">
      {/* Header & Summary */}
      <div className="gov-card rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <ClipboardCheck className="h-5 w-5 text-[#1B3A6B]" />
            <div>
              <h2 className="text-base font-bold text-[#0F172A]">
                9-Point Supervisory Field Inspection Checklist
              </h2>
              <p className="text-xs text-[#475569]">
                Supportive supervision across ACD, 24h testing, CDSS treatment, 1–3–7 follow-up, LLIN, IRS, Friday Dry Day registers &amp; IHIP reporting
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <a
              href="/api/exports/inspections.csv"
              className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-3 py-2 text-xs font-bold text-white hover:bg-[#12284C]"
            >
              <Download className="h-3.5 w-3.5" />
              Export CSV
            </a>
            {session.level >= 3 && (
              <button
                type="button"
                onClick={() => setShowForm((s) => !s)}
                className="inline-flex items-center gap-1.5 rounded bg-[#138808] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#0F6B06]"
              >
                <Plus className="h-3.5 w-3.5" />
                {showForm ? "Close Checklist Form" : "New 9-Point Inspection"}
              </button>
            )}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
            <div className="text-[11px] font-semibold text-[#64748B]">Total Inspections</div>
            <div className="mt-0.5 text-xl font-extrabold text-[#1B3A6B]">{inspections.length}</div>
          </div>
          <div className="rounded border border-[#BBF7D0] bg-[#F0FDF4] p-3">
            <div className="text-[11px] font-semibold text-[#15803D]">Compliant (&ge;8/9)</div>
            <div className="mt-0.5 text-xl font-extrabold text-[#15803D]">{compliantCount}</div>
          </div>
          <div className="rounded border border-[#FDE68A] bg-[#FFFBEB] p-3">
            <div className="text-[11px] font-semibold text-[#92400E]">Needs Action (5–7/9)</div>
            <div className="mt-0.5 text-xl font-extrabold text-[#92400E]">{needsActionCount}</div>
          </div>
          <div className="rounded border border-[#FECACA] bg-[#FEF2F2] p-3">
            <div className="text-[11px] font-semibold text-[#BA1A1A]">Critical Gap (&le;4/9)</div>
            <div className="mt-0.5 text-xl font-extrabold text-[#BA1A1A]">{criticalCount}</div>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded border-l-4 border-[#C0392B] bg-[#FDEDEC] p-3 text-xs font-semibold text-[#922B21]">
          {error}
        </div>
      )}

      {/* New Inspection Form */}
      {session.level >= 3 && showForm && (
        <form
          onSubmit={handleCreate}
          className="gov-card space-y-4 rounded border-2 border-[#1B3A6B] bg-white p-5 text-xs shadow-sm"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-3">
            <div className="text-sm font-bold text-[#1B3A6B]">
              Submit New 9-Point Field Inspection
            </div>
            <div className="flex items-center gap-2">
              <span className="rounded bg-[#E8EEF7] px-2.5 py-1 font-bold text-[#1B3A6B]">
                Live Score: {liveScore} / 9 ({livePct}%)
              </span>
              <span className={`rounded-full px-2.5 py-1 font-bold ${STATUS_BADGE[liveStatus]}`}>
                {liveStatus}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Mandal / Block</label>
              <select
                value={block}
                onChange={(e) => {
                  setBlock(e.target.value);
                  setPhcName(`${e.target.value} PHC`);
                }}
                className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
              >
                {ASR_BLOCKS.map((b) => (
                  <option key={b}>{b}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">PHC Name</label>
              <input
                required
                value={phcName}
                onChange={(e) => setPhcName(e.target.value)}
                className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Sub-Centre</label>
              <input
                value={subCenter}
                onChange={(e) => setSubCenter(e.target.value)}
                className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Village / Habitation</label>
              <input
                placeholder="e.g. Chintalaveedhi"
                value={village}
                onChange={(e) => setVillage(e.target.value)}
                className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Inspected Staff Role</label>
              <select
                value={inspectedRole}
                onChange={(e) => setInspectedRole(e.target.value)}
                className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
              >
                <option value="asha">ASHA (L1)</option>
                <option value="anm">ANM (L2)</option>
                <option value="mphw">MPHW / MPHA(M) (L2)</option>
                <option value="health_supervisor">Health Supervisor (L3)</option>
                <option value="mts">MTS (L4)</option>
                <option value="mpheo">MPHEO (L5)</option>
                <option value="phc_mo">PHC MO (L6)</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Inspected Staff Name &amp; Date</label>
              <div className="flex gap-2">
                <input
                  placeholder="Staff Name"
                  value={inspectedName}
                  onChange={(e) => setInspectedName(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
                <input
                  type="date"
                  value={inspDate}
                  onChange={(e) => setInspDate(e.target.value)}
                  className="rounded border border-[#B8C3D4] px-2 py-1.5"
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {CHECKPOINTS.map((cp) => (
              <label
                key={cp.key}
                className={`flex cursor-pointer items-start gap-2.5 rounded border p-2.5 transition-colors ${
                  checks[cp.key]
                    ? "border-[#86EFAC] bg-[#F0FDF4]"
                    : "border-[#FECACA] bg-[#FEF2F2]"
                }`}
              >
                <input
                  type="checkbox"
                  checked={checks[cp.key]}
                  onChange={(e) =>
                    setChecks((prev) => ({ ...prev, [cp.key]: e.target.checked }))
                  }
                  className="mt-0.5 h-4 w-4 accent-[#138808]"
                />
                <div>
                  <div className="font-bold text-[#0F172A]">
                    {cp.num}. {cp.label}
                  </div>
                  <div className="text-[11px] text-[#475569]">{cp.detail}</div>
                </div>
              </label>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Field Observations</label>
              <input
                placeholder="Key findings during supportive visit"
                value={observations}
                onChange={(e) => setObservations(e.target.value)}
                className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-[#334155]">Corrective Action Plan</label>
              <input
                placeholder="Follow-up support & timeline"
                value={correctiveAction}
                onChange={(e) => setCorrectiveAction(e.target.value)}
                className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded border border-[#CBD5E1] px-4 py-2 font-bold text-[#334155]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-4 py-2 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              {busy ? "Saving…" : "Submit 9-Point Inspection"}
            </button>
          </div>
        </form>
      )}

      {/* Filters */}
      <div className="gov-card flex flex-wrap items-center justify-between gap-3 rounded border border-[#E2E8F0] bg-white p-3 text-xs shadow-xs">
        <div className="flex items-center gap-2 font-bold text-[#1B3A6B]">
          <Filter className="h-4 w-4" /> Filter Inspections
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filter inspections by block"
            value={filterBlock}
            onChange={(e) => setFilterBlock(e.target.value)}
            className="rounded border border-[#94A3B8] bg-white px-2.5 py-1.5 font-medium"
          >
            <option value="">All Mandals / Blocks</option>
            {ASR_BLOCKS.map((b) => (
              <option key={b}>{b}</option>
            ))}
          </select>
          <select
            aria-label="Filter inspections by status"
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="rounded border border-[#94A3B8] bg-white px-2.5 py-1.5 font-medium"
          >
            <option value="">All Statuses</option>
            <option value="Compliant">Compliant</option>
            <option value="Needs Action">Needs Action</option>
            <option value="Critical Gap">Critical Gap</option>
          </select>
        </div>
      </div>

      {/* Inspection Cards */}
      <div className="space-y-3">
        {inspections.map((insp) => (
          <article
            key={insp.id}
            className="gov-card rounded border border-[#E2E8F0] bg-white p-4 text-xs shadow-xs"
          >
            <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#F1F5F9] pb-2.5">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-[#1B3A6B]">{insp.inspection_uid}</span>
                  <span className="rounded bg-[#E8EEF7] px-2 py-0.5 text-[10px] font-bold text-[#1B3A6B]">
                    {insp.inspection_date}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                      STATUS_BADGE[insp.status] ?? "bg-[#F1F5F9] text-[#334155]"
                    }`}
                  >
                    {insp.status}
                  </span>
                </div>
                <div className="mt-1 font-semibold text-[#0F172A]">
                  {insp.phc_name} ({insp.block}) • {insp.sub_center || "SC"}
                  {insp.village ? ` • ${insp.village}` : ""}
                </div>
                <div className="text-[11px] text-[#64748B]">
                  Inspector: <strong>{insp.inspector_name}</strong> ({insp.inspector_role}) • Staff:{" "}
                  <strong>{insp.inspected_staff_name || insp.inspected_staff_role}</strong>
                </div>
              </div>

              <div className="text-right">
                <div className="text-lg font-extrabold text-[#1B3A6B]">
                  {insp.score_out_of_9} / 9
                </div>
                <div className="text-[11px] font-semibold text-[#475569]">
                  {insp.compliance_pct}% Compliance
                </div>
              </div>
            </div>

            {/* 9 Checkpoints Chips */}
            <div className="mt-3 flex flex-wrap gap-1.5">
              {CHECKPOINTS.map((cp) => {
                const ok = Boolean(insp[cp.key]);
                return (
                  <span
                    key={cp.key}
                    className={`rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                      ok
                        ? "bg-[#DCFCE7] text-[#15803D]"
                        : "bg-[#FEE2E2] text-[#BA1A1A]"
                    }`}
                  >
                    {ok ? "✓" : "✕"} {cp.num}. {cp.label}
                  </span>
                );
              })}
            </div>

            {insp.observations && (
              <p className="mt-2.5 text-[#334155]">
                <strong>Observations:</strong> {insp.observations}
              </p>
            )}

            {/* Corrective Action Update */}
            <div className="mt-3 flex flex-wrap items-center gap-2 rounded border border-[#E2E8F0] bg-[#F8FAFC] p-2.5">
              <input
                aria-label={`Corrective action for ${insp.inspection_uid}`}
                placeholder="Update corrective action..."
                value={editAction[insp.id] ?? insp.corrective_action}
                onChange={(e) =>
                  setEditAction((prev) => ({ ...prev, [insp.id]: e.target.value }))
                }
                className="min-w-[200px] flex-1 rounded border border-[#B8C3D4] bg-white px-2.5 py-1"
              />
              <select
                aria-label={`Status for ${insp.inspection_uid}`}
                value={editStatus[insp.id] ?? insp.status}
                onChange={(e) =>
                  setEditStatus((prev) => ({
                    ...prev,
                    [insp.id]: e.target.value as "Compliant" | "Needs Action" | "Critical Gap",
                  }))
                }
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1"
              >
                <option value="Compliant">Compliant</option>
                <option value="Needs Action">Needs Action</option>
                <option value="Critical Gap">Critical Gap</option>
              </select>
              <button
                type="button"
                disabled={savingId === insp.id}
                onClick={() => handleUpdateAction(insp)}
                className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-3 py-1 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
              >
                <Save className="h-3 w-3" />
                {savingId === insp.id ? "Saving…" : "Update Action"}
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
