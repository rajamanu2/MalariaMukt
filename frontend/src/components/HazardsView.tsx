import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ExternalLink, MapPin, RefreshCw, Wrench } from "lucide-react";
import { api, HazardReport } from "../api";

const STATUSES = ["Reported", "Assigned", "In Progress", "Cleaned"];

export function HazardsView({ district }: { district?: string }) {
  const [items, setItems] = useState<HazardReport[]>([]);
  const [filterStatus, setFilterStatus] = useState<string>("All");
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [drafts, setDrafts] = useState<Record<number, { status: string; assigned_team: string; resolution_notes: string }>>({});
  const [msg, setMsg] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.listHazards({ district });
      setItems(data);
      const nextDrafts: Record<number, { status: string; assigned_team: string; resolution_notes: string }> = {};
      data.forEach((h) => {
        nextDrafts[h.id] = {
          status: h.status === "Reported" ? "Assigned" : h.status,
          assigned_team:
            h.assigned_team === "Pending Assignment"
              ? `${h.block || "ASR"} Sanitation & Larvicide Team`
              : h.assigned_team,
          resolution_notes: h.resolution_notes || "",
        };
      });
      setDrafts(nextDrafts);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [district]);

  const save = async (h: HazardReport) => {
    const d = drafts[h.id];
    if (!d) return;
    setSavingId(h.id);
    setMsg("");
    try {
      await api.updateHazard(h.id, {
        status: d.status,
        assigned_team: d.assigned_team,
        resolution_notes: d.resolution_notes,
      });
      setMsg(`${h.report_uid} updated to ${d.status}.`);
      await load();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Could not update report.");
    } finally {
      setSavingId(null);
    }
  };

  const shown = filterStatus === "All" ? items : items.filter((i) => i.status === filterStatus);
  const openCount = items.filter((i) => i.status === "Reported" || i.status === "Assigned").length;
  const inProgCount = items.filter((i) => i.status === "In Progress").length;
  const cleanedCount = items.filter((i) => i.status === "Cleaned").length;

  return (
    <div className="space-y-4">
      <div className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-[16px] font-bold text-[#1B3A6B]">Citizen Danger &amp; Cleanup Reports</h2>
            <p className="text-[12px] text-[#5A6B85]">
              Stagnant water, mosquito breeding, and sanitation alerts submitted by citizens.
            </p>
          </div>
          <button
            type="button"
            onClick={load}
            className="inline-flex items-center gap-1 rounded border border-[#1B3A6B] px-3 py-1.5 text-[12px] font-bold text-[#1B3A6B] hover:bg-[#E8EEF7]"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ["Total Reports", items.length, "bg-[#1B3A6B]"],
            ["Open / Assigned", openCount, "bg-[#C0392B]"],
            ["In Progress", inProgCount, "bg-[#D35400]"],
            ["Cleaned", cleanedCount, "bg-[#138808]"],
          ].map(([label, val, bg]) => (
            <div key={label as string} className={`rounded p-3 text-white ${bg}`}>
              <div className="text-[11px] font-semibold uppercase opacity-90">{label}</div>
              <div className="mt-1 text-[22px] font-extrabold leading-none">{val}</div>
            </div>
          ))}
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {["All", ...STATUSES].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setFilterStatus(st)}
              className={`rounded-full border px-3 py-1 text-[11px] font-bold ${
                filterStatus === st
                  ? "border-[#1B3A6B] bg-[#1B3A6B] text-white"
                  : "border-[#CBD5E1] bg-[#F8FAFC] text-[#334155] hover:border-[#F7931E]"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        {msg && (
          <div className="mt-3 rounded border-l-4 border-[#138808] bg-[#F0FDF4] px-3 py-2 text-[12px] font-semibold text-[#14532D]">
            {msg}
          </div>
        )}
      </div>

      {loading ? (
        <div className="gov-card rounded border border-[#D0D7E2] bg-white p-6 text-[12px] text-[#5A6B85]">
          Loading cleanup reports...
        </div>
      ) : shown.length === 0 ? (
        <div className="gov-card rounded border border-[#D0D7E2] bg-white p-6 text-[12px] text-[#5A6B85]">
          No cleanup reports in this view.
        </div>
      ) : (
        <div className="space-y-3">
          {shown.map((h) => {
            const d = drafts[h.id] ?? {
              status: h.status,
              assigned_team: h.assigned_team,
              resolution_notes: h.resolution_notes,
            };
            const sevColor =
              h.severity === "Critical" || h.severity === "High"
                ? "bg-[#FEE2E2] text-[#B91C1C]"
                : "bg-[#FEF3C7] text-[#92400E]";
            const stColor =
              h.status === "Cleaned"
                ? "bg-[#DCFCE7] text-[#15803D]"
                : h.status === "In Progress"
                  ? "bg-[#E0F2FE] text-[#0369A1]"
                  : "bg-[#FEE2E2] text-[#B91C1C]";

            return (
              <div key={h.id} className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <AlertTriangle className="h-4 w-4 text-[#C62828]" />
                      <span className="text-[14px] font-bold text-[#1B3A6B]">
                        {h.report_uid} · {h.hazard_type}
                      </span>
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${sevColor}`}>
                        {h.severity} Urgency
                      </span>
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${stColor}`}>
                        {h.status}
                      </span>
                    </div>
                    <p className="mt-1 text-[12px] text-[#475569]">
                      Reported by <strong>{h.reporter_name}</strong> ({h.reporter_abha}) · {h.village}, {h.block},{" "}
                      {h.district}
                    </p>
                    {h.address_hint && (
                      <p className="mt-0.5 text-[12px] font-semibold text-[#334155]">Spot: {h.address_hint}</p>
                    )}
                    {h.description && <p className="mt-1 text-[12px] text-[#475569]">{h.description}</p>}
                  </div>
                  <a
                    href={`https://www.google.com/maps/dir/?api=1&destination=${h.latitude},${h.longitude}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex shrink-0 items-center gap-1 rounded border border-[#1B3A6B] px-2.5 py-1 text-[11px] font-bold text-[#1B3A6B] hover:bg-[#EFF6FF]"
                  >
                    <MapPin className="h-3.5 w-3.5" />
                    Directions ({h.latitude.toFixed(4)}, {h.longitude.toFixed(4)})
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>

                {h.photo_url && (
                  <div className="mt-3">
                    <img
                      src={h.photo_url}
                      alt={h.hazard_type}
                      className="max-h-56 rounded border border-[#CBD5E1] object-cover"
                    />
                  </div>
                )}

                <div className="mt-3 grid grid-cols-1 gap-2 border-t border-[#E2E8F0] pt-3 sm:grid-cols-4">
                  <select
                    value={d.status}
                    onChange={(e) =>
                      setDrafts((prev) => ({ ...prev, [h.id]: { ...d, status: e.target.value } }))
                    }
                    className="rounded border border-[#B8C3D4] px-2 py-1.5 text-[12px] font-semibold"
                  >
                    {STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                  <input
                    type="text"
                    value={d.assigned_team}
                    onChange={(e) =>
                      setDrafts((prev) => ({ ...prev, [h.id]: { ...d, assigned_team: e.target.value } }))
                    }
                    placeholder="Assigned cleanup team"
                    className="rounded border border-[#B8C3D4] px-2.5 py-1.5 text-[12px]"
                  />
                  <input
                    type="text"
                    value={d.resolution_notes}
                    onChange={(e) =>
                      setDrafts((prev) => ({ ...prev, [h.id]: { ...d, resolution_notes: e.target.value } }))
                    }
                    placeholder="Cleanup / larvicide notes"
                    className="rounded border border-[#B8C3D4] px-2.5 py-1.5 text-[12px]"
                  />
                  <button
                    type="button"
                    disabled={savingId === h.id}
                    onClick={() => save(h)}
                    className="inline-flex items-center justify-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-[12px] font-bold text-white hover:bg-[#0F6B06] disabled:opacity-50"
                  >
                    {d.status === "Cleaned" ? <CheckCircle2 className="h-3.5 w-3.5" /> : <Wrench className="h-3.5 w-3.5" />}
                    {savingId === h.id ? "Saving..." : "Update"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
