import { useEffect, useState } from "react";
import { PackageCheck } from "lucide-react";
import { api, StockItem } from "../api";

export function StockVectorView({ district }: { district?: string }) {
  const [items, setItems] = useState<StockItem[]>([]);
  const [editing, setEditing] = useState<Record<number, number>>({});

  const load = async () => {
    const data = await api.listStock(district);
    setItems(data);
  };

  useEffect(() => {
    load();
  }, [district]);

  const handleSave = async (item: StockItem) => {
    const qty = editing[item.id] ?? item.quantity_available;
    await api.updateStock(item.id, qty, item.irs_coverage_pct);
    await load();
  };

  return (
    <div className="space-y-4">
      <div className="gov-card flex items-center gap-2 rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
        <PackageCheck className="h-5 w-5 text-[#1B3A6B]" />
        <h2 className="text-base font-bold text-[#0F172A]">
          IHIP M3 — Antimalarial, RDT &amp; Vector Control (LLIN / IRS) Monitor
        </h2>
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
                Threshold: <strong>{item.reorder_threshold}</strong> {item.unit} • IRS Coverage:{" "}
                <strong>{item.irs_coverage_pct}%</strong>
              </div>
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
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
