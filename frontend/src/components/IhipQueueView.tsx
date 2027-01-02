import { useEffect, useState } from "react";
import { Download, FolderOpen, MapPin, PlusCircle } from "lucide-react";
import { api, AuthSession, IhipSummary, MalariaCase } from "../api";
import { PatientDossierModal } from "./PatientDossierModal";

interface Props {
  district?: string;
  session: AuthSession;
  summary: IhipSummary | null;
  onRefresh: () => void;
}

const STATE_BADGE: Record<string, string> = {
  "Under Treatment": "bg-[#FEF3C7] text-[#92400E]",
  Improving: "bg-[#E0F2FE] text-[#0369A1]",
  Cured: "bg-[#DCFCE7] text-[#15803D]",
  "Treatment Failure": "bg-[#FEE2E2] text-[#BA1A1A]",
  Referred: "bg-[#FEE2E2] text-[#BA1A1A]",
};

const DISEASE_FILTER_OPTIONS = [
  "Malaria",
  "Dengue",
  "Chikungunya",
  "Yellow Fever",
  "Japanese Encephalitis (JE/AES)",
  "Lymphatic Filariasis",
  "Kala-Azar",
  "Zika",
  "Diarrhea (ADD)",
];

export function IhipQueueView({ district, session, summary, onRefresh }: Props) {
  const isLocalRole = session.role !== "citizen" && session.level <= 6;
  const hasBlockFilter =
    isLocalRole && !!session.block && session.block !== "All Blocks" && session.block !== "All Blocks (ASR)";
  const [tab, setTab] = useState<"ALL" | "M1" | "M2" | "M4">(
    session.role === "phc_mo" ? "M2" : "ALL"
  );
  const [blockScoped, setBlockScoped] = useState<boolean>(hasBlockFilter);
  const [classificationFilter, setClassificationFilter] = useState("");
  const [diseaseFilter, setDiseaseFilter] = useState("");
  const [cases, setCases] = useState<MalariaCase[]>([]);
  const [dossierCaseId, setDossierCaseId] = useState<number | null>(null);

  const loadCases = async () => {
    const params: {
      classification?: string;
      ihip_form?: string;
      district?: string;
      block?: string;
      disease_type?: string;
    } = {};
    if (classificationFilter) params.classification = classificationFilter;
    if (diseaseFilter) params.disease_type = diseaseFilter;
    if (tab === "M1" || tab === "M2") params.ihip_form = tab;
    if (district) params.district = district;
    if (blockScoped && hasBlockFilter) {
      params.block = session.block;
    }
    const rows = await api.listCases(params);
    setCases(rows);
  };

  useEffect(() => {
    loadCases();
  }, [tab, classificationFilter, diseaseFilter, summary, district, blockScoped]);

  const handleLogDose = async (caseId: number) => {
    await api.logFollowup(caseId, false);
    await loadCases();
    onRefresh();
  };

  const m4 = summary?.m4_consolidated;

  return (
    <div className="space-y-5">
      {/* Filter & Export Bar */}
      <div className="gov-card flex flex-wrap items-center justify-between gap-3 rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center gap-2">
          {(["ALL", "M1", "M2", "M4"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setTab(t)}
              className={`rounded-lg px-3.5 py-2 text-xs font-bold transition-colors ${
                tab === t
                  ? "bg-[#1B3A6B] text-white"
                  : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#334155] hover:bg-white"
              }`}
            >
              {t === "ALL" && "All Suspects & Cases"}
              {t === "M1" && "M1: ASHA/MPW Register"}
              {t === "M2" && "M2: Lab / Microscopy"}
              {t === "M4" && "M4: Monthly Summary"}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {hasBlockFilter && (
            <button
              type="button"
              onClick={() => setBlockScoped((b) => !b)}
              className={`rounded-lg px-3 py-2 text-xs font-bold ${
                blockScoped
                  ? "bg-[#F7931E] text-white"
                  : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#1B3A6B]"
              }`}
            >
              {blockScoped ? `Mandal: ${session.block} (Filtered)` : "Showing All District"}
            </button>
          )}

          <select
            aria-label="Filter by Disease"
            value={diseaseFilter}
            onChange={(e) => setDiseaseFilter(e.target.value)}
            className="rounded-lg border border-[#94A3B8] bg-white px-3 py-2 text-xs font-semibold text-[#1B3A6B]"
          >
            <option value="">All Diseases</option>
            {DISEASE_FILTER_OPTIONS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by Case Classification"
            value={classificationFilter}
            onChange={(e) => setClassificationFilter(e.target.value)}
            className="rounded-lg border border-[#94A3B8] bg-white px-3 py-2 text-xs font-medium"
          >
            <option value="">All Classifications</option>
            <option value="Indigenous">Indigenous</option>
            <option value="Imported">Imported</option>
            <option value="Relapse">Relapse</option>
          </select>

          <a
            href="/api/ihip/export/m4.csv"
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#15803D] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#166534]"
          >
            <Download className="h-3.5 w-3.5" /> Export M4 CSV
          </a>
        </div>
      </div>

      {/* M4 Consolidated Summary or Card-Based Surveillance Grid */}
      {tab === "M4" && m4 ? (
        <div className="gov-card rounded border border-[#E2E8F0] bg-white p-6 shadow-xs">
          <h3 className="text-base font-bold text-[#1B3A6B]">
            IHIP M4 Monthly Consolidated Surveillance Summary
          </h3>
          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4">
              <div className="text-xs font-semibold text-[#64748B]">Suspects Tested (ABER Base)</div>
              <div className="mt-1 text-2xl font-bold text-[#1B3A6B]">
                {m4.total_suspects_tested}
              </div>
            </div>
            <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4">
              <div className="text-xs font-semibold text-[#64748B]">Total Positive / TPR</div>
              <div className="mt-1 text-2xl font-bold text-[#BA1A1A]">
                {m4.total_positive} ({m4.test_positivity_rate_pct}%)
              </div>
            </div>
            <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4">
              <div className="text-xs font-semibold text-[#64748B]">Indigenous vs Imported</div>
              <div className="mt-1 text-2xl font-bold text-[#0F172A]">
                {m4.indigenous_cases} / {m4.imported_cases}
              </div>
            </div>
            <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4">
              <div className="text-xs font-semibold text-[#64748B]">72h Treatment Failures</div>
              <div className="mt-1 text-2xl font-bold text-[#BA1A1A]">
                {m4.treatment_failures_72h}
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {cases.map((c) => {
            const pct =
              c.pq_total_days > 0
                ? Math.round((c.pq_days_completed / c.pq_total_days) * 100)
                : 0;
            return (
              <article
                key={c.id}
                className="gov-card flex flex-col justify-between rounded border border-[#E2E8F0] bg-white p-4 shadow-xs transition-shadow hover:shadow-sm"
              >
                <div>
                  <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#F1F5F9] pb-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-bold text-[#1B3A6B]">{c.case_uid}</span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${
                            !c.disease_type || c.disease_type === "Malaria"
                              ? "bg-[#E8EEF7] text-[#1B3A6B]"
                              : "bg-[#FCE7F3] text-[#9D174D]"
                          }`}
                        >
                          {c.disease_type || "Malaria"}
                        </span>
                        <span className="rounded-full bg-[#EFF6FF] px-2.5 py-0.5 text-[11px] font-bold text-[#1B3A6B]">
                          {c.ihip_form_type} ({c.ihip_sync_status})
                        </span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                            STATE_BADGE[c.clinical_state] ?? "bg-[#F1F5F9] text-[#334155]"
                          }`}
                        >
                          {c.clinical_state}
                        </span>
                      </div>
                      <div className="mt-0.5 text-xs font-semibold text-[#0F172A]">
                        {c.patient_name} • ABHA: <span className="text-[#475569]">{c.abha_id}</span>
                      </div>
                    </div>

                    <div className="flex items-center gap-1.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          c.species === "Negative"
                            ? "bg-[#DCFCE7] text-[#15803D]"
                            : c.species === "P. falciparum"
                              ? "bg-[#FEE2E2] text-[#BA1A1A]"
                              : "bg-[#FEF3C7] text-[#92400E]"
                        }`}
                      >
                        {c.species}
                      </span>
                      <span className="rounded-full border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-0.5 text-[11px] font-semibold text-[#334155]">
                        {c.case_classification}
                      </span>
                    </div>
                  </div>

                  <div className="mt-3 space-y-2 text-xs text-[#334155]">
                    <div className="flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5 text-[#64748B]" />
                      <span>
                        {c.village}, {c.block}, {c.district}, {c.state} ({c.test_type} •{" "}
                        {c.microscopy_slide_status})
                      </span>
                    </div>
                    <div className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-2.5">
                      <div className="font-bold text-[#0F172A]">{c.regimen_name}</div>
                      {c.primaquine_blocked && (
                        <div className="mt-0.5 font-bold text-[#BA1A1A]">
                          Guardrail: {c.primaquine_block_reason}
                        </div>
                      )}
                      {c.treatment_failure_72h && (
                        <div className="mt-0.5 font-bold text-[#BA1A1A]">
                          72h Treatment Failure Flagged
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#F1F5F9] pt-3">
                  <div className="flex items-center gap-2 text-xs">
                    {c.pq_total_days > 0 ? (
                      <>
                        <div className="h-2 w-24 overflow-hidden rounded-full bg-[#E2E8F0]">
                          <div className="h-full bg-[#15803D]" style={{ width: `${pct}%` }} />
                        </div>
                        <span className="font-bold text-[#334155]">
                          PQ {c.pq_days_completed}/{c.pq_total_days}d
                        </span>
                        {c.pq_days_completed < c.pq_total_days && (
                          <button
                            type="button"
                            onClick={() => handleLogDose(c.id)}
                            className="inline-flex items-center gap-0.5 rounded-md border border-[#1B3A6B] px-2 py-0.5 text-[11px] font-bold text-[#1B3A6B] hover:bg-[#EFF6FF]"
                          >
                            <PlusCircle className="h-3 w-3" /> +1d
                          </button>
                        )}
                      </>
                    ) : (
                      <span className="text-[#64748B]">PQ Not Applicable</span>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() => setDossierCaseId(c.id)}
                    className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#12284C]"
                  >
                    <FolderOpen className="h-3.5 w-3.5" /> Patient Dossier &amp; Care Plan
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <PatientDossierModal
        caseId={dossierCaseId}
        session={session}
        onClose={() => setDossierCaseId(null)}
        onUpdated={() => {
          loadCases();
          onRefresh();
        }}
      />
    </div>
  );
}
