import { useEffect, useState } from "react";
import { Bug, CheckCircle2, Download, Droplets, PackageCheck, Plus } from "lucide-react";
import {
  api,
  AuthSession,
  StockItem,
  VectorControlFormatMeta,
  VectorControlLog,
} from "../api";

interface Props {
  district?: string;
  session?: AuthSession;
}

const ASR_BLOCKS = [
  "Paderu",
  "Chintapalli",
  "Araku Valley",
  "Rampachodavaram",
  "Maredumilli",
  "G. Madugula",
];

const VC_CODES = ["VC1", "VC2", "VC3", "VC4", "VC5", "VC6"] as const;

export function StockVectorView({ district, session }: Props) {
  const canEditStock = !session || session.level >= 3;
  const [items, setItems] = useState<StockItem[]>([]);
  const [editing, setEditing] = useState<Record<number, number>>({});

  // VC1-VC6 state
  const [formatsMeta, setFormatsMeta] = useState<VectorControlFormatMeta[]>([]);
  const [vcLogs, setVcLogs] = useState<VectorControlLog[]>([]);
  const [vcFilter, setVcFilter] = useState<string>("");
  const [showVcForm, setShowVcForm] = useState(false);
  const [savingVc, setSavingVc] = useState(false);
  const [vcError, setVcError] = useState("");

  // VC Create form state
  const [formatCode, setFormatCode] = useState<"VC1" | "VC2" | "VC3" | "VC4" | "VC5" | "VC6">("VC1");
  const [vcBlock, setVcBlock] = useState(
    session && ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [vcPhc, setVcPhc] = useState("Paderu PHC");
  const [vcVillage, setVcVillage] = useState("");
  const [reportingPeriod, setReportingPeriod] = useState(() =>
    new Date().toISOString().slice(0, 7)
  );
  const [targetUnits, setTargetUnits] = useState(100);
  const [coveredUnits, setCoveredUnits] = useState(90);
  const [dryDayObserved, setDryDayObserved] = useState(true);
  const [larvicideUsed, setLarvicideUsed] = useState("Source Reduction / Temephos");
  const [llinDistributed, setLlinDistributed] = useState(0);
  const [irsRoomsSprayed, setIrsRoomsSprayed] = useState(0);
  const [vcRemarks, setVcRemarks] = useState("");

  const loadStock = async () => {
    const data = await api.listStock(district);
    setItems(data);
  };

  const loadVc = async () => {
    try {
      const res = await api.listVectorControlFormats({
        format_code: vcFilter || undefined,
        district,
      });
      setFormatsMeta(res.formats_meta);
      setVcLogs(res.records);
    } catch (e) {
      setVcError(e instanceof Error ? e.message : "Failed to load VC1–VC6 logs");
    }
  };

  useEffect(() => {
    loadStock();
  }, [district]);

  useEffect(() => {
    loadVc();
  }, [district, vcFilter]);

  const handleSave = async (item: StockItem) => {
    const qty = editing[item.id] ?? item.quantity_available;
    await api.updateStock(item.id, qty, item.irs_coverage_pct);
    await loadStock();
  };

  const liveCoveragePct =
    targetUnits > 0 ? Math.min(100, Math.round((coveredUnits / targetUnits) * 1000) / 10) : 0;

  const handleCreateVc = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingVc(true);
    setVcError("");
    try {
      await api.createVectorControlLog({
        format_code: formatCode,
        district: district || "Alluri Sitharama Raju",
        block: vcBlock,
        phc_name: vcPhc,
        village: vcVillage,
        reporting_period: reportingPeriod,
        target_units: Number(targetUnits) || 0,
        covered_units: Number(coveredUnits) || 0,
        dry_day_observed: dryDayObserved,
        larvicide_used: larvicideUsed,
        llin_distributed: Number(llinDistributed) || 0,
        irs_rooms_sprayed: Number(irsRoomsSprayed) || 0,
        submitted_by: session?.user_name || "ASR Health Staff",
        submitted_role: session?.role || "mphw",
        remarks: vcRemarks,
      });
      setShowVcForm(false);
      setVcVillage("");
      setVcRemarks("");
      await loadVc();
    } catch (err) {
      setVcError(err instanceof Error ? err.message : "Failed to submit VC format log");
    } finally {
      setSavingVc(false);
    }
  };

  const selectedMeta = formatsMeta.find((m) => m.format_code === formatCode);

  return (
    <div className="space-y-6">
      {/* Section 1: IHIP M3 Stock & IRS Monitor */}
      <section className="space-y-4">
        <div className="gov-card flex flex-wrap items-center justify-between gap-2 rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
          <div className="flex items-center gap-2">
            <PackageCheck className="h-5 w-5 text-[#1B3A6B]" />
            <h2 className="text-base font-bold text-[#0F172A]">
              IHIP M3 — Antimalarial, RDT &amp; Vector Control (LLIN / IRS) Monitor
            </h2>
          </div>
          {!canEditStock && (
            <span className="rounded bg-[#FEF3C7] px-2.5 py-1 text-[11px] font-bold text-[#92400E]">
              Read-Only Stock View (Level 3+ can update balances)
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {items.map((item) => (
            <div
              key={item.id}
              className="gov-card rounded border border-[#E2E8F0] bg-white p-4 shadow-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-xs font-bold uppercase text-[#64748B]">
                    {item.district} — {item.block}
                  </div>
                  <div className="mt-0.5 text-sm font-bold text-[#1B3A6B]">{item.commodity}</div>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                    item.low_stock
                      ? "bg-[#FEE2E2] text-[#BA1A1A]"
                      : "bg-[#DCFCE7] text-[#15803D]"
                  }`}
                >
                  {item.low_stock ? "LOW STOCK" : "ADEQUATE"}
                </span>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-[#F1F5F9] pt-3 text-xs">
                <div className="text-[#475569]">
                  Available: <strong>{item.quantity_available}</strong> {item.unit} • Threshold:{" "}
                  <strong>{item.reorder_threshold}</strong> • IRS Coverage:{" "}
                  <strong>{item.irs_coverage_pct}%</strong>
                </div>
                {canEditStock && (
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      min={0}
                      aria-label={`Quantity for ${item.commodity}`}
                      value={editing[item.id] ?? item.quantity_available}
                      onChange={(e) =>
                        setEditing((p) => ({ ...p, [item.id]: Number(e.target.value) }))
                      }
                      className="w-24 rounded-lg border border-[#94A3B8] px-2.5 py-1 text-xs font-semibold"
                    />
                    <button
                      type="button"
                      onClick={() => handleSave(item)}
                      className="rounded-lg bg-[#1B3A6B] px-3 py-1.5 font-bold text-white hover:bg-[#12284C]"
                    >
                      Update
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Section 2: NCVBDC M1-M4 / VC1-VC6 Vector Control Formats */}
      <section className="space-y-4">
        <div className="gov-card rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Bug className="h-5 w-5 text-[#0E7C86]" />
              <div>
                <h2 className="text-base font-bold text-[#0F172A]">
                  NCVBDC M1–M4 / VC1–VC6 Vector Control Formats &amp; Friday Dry Day Register
                </h2>
                <p className="text-xs text-[#475569]">
                  Official VC1–VC6 line-lists, Temephos anti-larval, IRS room spray, LLIN saturation &amp; Friday Dry Day compliance (26 Sep 2025 advisory)
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <a
                href="/api/exports/vc-formats.csv"
                className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-3 py-2 text-xs font-bold text-white hover:bg-[#12284C]"
              >
                <Download className="h-3.5 w-3.5" />
                Export CSV
              </a>
              <button
                type="button"
                onClick={() => setShowVcForm((s) => !s)}
                className="inline-flex items-center gap-1.5 rounded bg-[#138808] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#0F6B06]"
              >
                <Plus className="h-3.5 w-3.5" />
                {showVcForm ? "Close VC Form" : "Submit VC1–VC6 Log"}
              </button>
            </div>
          </div>

          {/* Format filter chips */}
          <div className="mt-3 flex flex-wrap gap-2 border-t border-[#F1F5F9] pt-3">
            <button
              type="button"
              onClick={() => setVcFilter("")}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                vcFilter === ""
                  ? "bg-[#1B3A6B] text-white"
                  : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#334155]"
              }`}
            >
              All Formats (VC1–VC6)
            </button>
            {VC_CODES.map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => {
                  setVcFilter(code);
                  setFormatCode(code);
                }}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold ${
                  vcFilter === code
                    ? "bg-[#0E7C86] text-white"
                    : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#334155]"
                }`}
              >
                {code}
              </button>
            ))}
          </div>
        </div>

        {/* VC1-VC6 Reference Metadata Grid */}
        {formatsMeta.length > 0 && (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {formatsMeta
              .filter((m) => !vcFilter || m.format_code === vcFilter)
              .map((m) => (
                <div
                  key={m.format_code}
                  className="gov-card rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded bg-[#1B3A6B] px-2 py-0.5 text-[10px] font-bold text-white">
                      {m.format_code}
                    </span>
                    <span className="text-[10.5px] font-semibold text-[#0E7C86]">
                      {m.frequency}
                    </span>
                  </div>
                  <div className="mt-1.5 font-bold text-[#0F172A]">{m.format_title}</div>
                  <p className="mt-1 text-[11px] text-[#475569]">{m.description}</p>
                </div>
              ))}
          </div>
        )}

        {vcError && (
          <div className="rounded border-l-4 border-[#C0392B] bg-[#FDEDEC] p-3 text-xs font-semibold text-[#922B21]">
            {vcError}
          </div>
        )}

        {/* VC1-VC6 Submission Form */}
        {showVcForm && (
          <form
            onSubmit={handleCreateVc}
            className="gov-card space-y-3 rounded border-2 border-[#0E7C86] bg-white p-4 text-xs shadow-sm"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2">
              <div className="font-bold text-[#1B3A6B]">
                Submit NCVBDC Vector Control Format ({formatCode})
              </div>
              <div className="flex items-center gap-2">
                <div className="h-2.5 w-28 overflow-hidden rounded-full bg-[#E2E8F0]">
                  <div
                    className="h-full bg-[#138808]"
                    style={{ width: `${liveCoveragePct}%` }}
                  />
                </div>
                <span className="font-bold text-[#138808]">{liveCoveragePct}% Coverage</span>
              </div>
            </div>

            {selectedMeta && (
              <div className="rounded bg-[#F8FAFC] px-3 py-2 text-[11px] text-[#334155]">
                <strong>{selectedMeta.format_title}</strong> — {selectedMeta.description}
              </div>
            )}

            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-4">
              <div>
                <label className="mb-1 block font-semibold">Format Code</label>
                <select
                  aria-label="VC Format Code"
                  value={formatCode}
                  onChange={(e) =>
                    setFormatCode(
                      e.target.value as "VC1" | "VC2" | "VC3" | "VC4" | "VC5" | "VC6"
                    )
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                >
                  {VC_CODES.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-semibold">Mandal / Block</label>
                <select
                  aria-label="VC Block"
                  value={vcBlock}
                  onChange={(e) => {
                    setVcBlock(e.target.value);
                    setVcPhc(`${e.target.value} PHC`);
                  }}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                >
                  {ASR_BLOCKS.map((b) => (
                    <option key={b}>{b}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-semibold">PHC Name</label>
                <input
                  value={vcPhc}
                  onChange={(e) => setVcPhc(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold">Village / Habitation</label>
                <input
                  placeholder="e.g. Chintalaveedhi"
                  value={vcVillage}
                  onChange={(e) => setVcVillage(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
              <div>
                <label className="mb-1 block font-semibold">Period (YYYY-MM)</label>
                <input
                  value={reportingPeriod}
                  onChange={(e) => setReportingPeriod(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold">Target Units</label>
                <input
                  type="number"
                  min={0}
                  value={targetUnits}
                  onChange={(e) => setTargetUnits(Number(e.target.value))}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold">Covered Units</label>
                <input
                  type="number"
                  min={0}
                  value={coveredUnits}
                  onChange={(e) => setCoveredUnits(Number(e.target.value))}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold">LLIN Distributed</label>
                <input
                  type="number"
                  min={0}
                  value={llinDistributed}
                  onChange={(e) => setLlinDistributed(Number(e.target.value))}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold">IRS Rooms Sprayed</label>
                <input
                  type="number"
                  min={0}
                  value={irsRoomsSprayed}
                  onChange={(e) => setIrsRoomsSprayed(Number(e.target.value))}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-1.5"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              <label className="flex items-center gap-2 rounded border border-[#BAE6FD] bg-[#F0F9FF] px-3 py-2 font-bold text-[#0369A1]">
                <input
                  type="checkbox"
                  checked={dryDayObserved}
                  onChange={(e) => setDryDayObserved(e.target.checked)}
                  className="h-4 w-4 accent-[#0E7C86]"
                />
                Friday Dry Day Observed
              </label>
              <input
                placeholder="Larvicide / Bio-control (e.g. Temephos / Gambusia)"
                value={larvicideUsed}
                onChange={(e) => setLarvicideUsed(e.target.value)}
                className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
              <input
                placeholder="Operational remarks"
                value={vcRemarks}
                onChange={(e) => setVcRemarks(e.target.value)}
                className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
              />
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={savingVc}
                className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-4 py-2 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                {savingVc ? "Submitting…" : "Save VC Format Record"}
              </button>
            </div>
          </form>
        )}

        {/* Submitted VC1-VC6 Records */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {vcLogs.map((log) => (
            <article
              key={log.id}
              className="gov-card rounded border border-[#E2E8F0] bg-white p-4 text-xs shadow-xs"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded bg-[#1B3A6B] px-2 py-0.5 text-[10px] font-bold text-white">
                      {log.format_code}
                    </span>
                    <span className="font-bold text-[#1B3A6B]">{log.record_uid}</span>
                    <span className="rounded bg-[#F1F5F9] px-2 py-0.5 text-[10px] font-semibold text-[#334155]">
                      {log.reporting_period}
                    </span>
                  </div>
                  <div className="mt-1 font-semibold text-[#0F172A]">
                    {log.block} • {log.phc_name || "PHC"}
                    {log.village ? ` • ${log.village}` : ""}
                  </div>
                </div>
                {log.dry_day_observed && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-[10px] font-bold text-[#15803D]">
                    <Droplets className="h-3 w-3" /> Friday Dry Day ✓
                  </span>
                )}
              </div>

              <div className="mt-2.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-[#475569]">
                    Coverage: <strong>{log.covered_units}</strong> / {log.target_units} units
                  </span>
                  <span className="font-extrabold text-[#138808]">{log.coverage_pct}%</span>
                </div>
                <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-[#E2E8F0]">
                  <div
                    className="h-full bg-[#138808]"
                    style={{ width: `${Math.min(100, log.coverage_pct)}%` }}
                  />
                </div>
              </div>

              <div className="mt-2.5 flex flex-wrap gap-2 text-[11px] text-[#475569]">
                {log.larvicide_used && (
                  <span className="rounded bg-[#F8FAFC] px-2 py-0.5">
                    Larvicide: <strong>{log.larvicide_used}</strong>
                  </span>
                )}
                {log.llin_distributed > 0 && (
                  <span className="rounded bg-[#F8FAFC] px-2 py-0.5">
                    LLIN: <strong>{log.llin_distributed}</strong>
                  </span>
                )}
                {log.irs_rooms_sprayed > 0 && (
                  <span className="rounded bg-[#F8FAFC] px-2 py-0.5">
                    IRS Rooms: <strong>{log.irs_rooms_sprayed}</strong>
                  </span>
                )}
              </div>

              {log.remarks && <p className="mt-2 text-[#334155]">{log.remarks}</p>}
              <p className="mt-1 text-[10.5px] text-[#64748B]">
                Submitted by {log.submitted_by || "ASR Staff"} ({log.submitted_role})
              </p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
