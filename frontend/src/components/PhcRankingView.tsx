import { useEffect, useState } from "react";
import { Award, BarChart3, Download, ShieldCheck, TrendingUp, Users } from "lucide-react";
import { api, AuthSession, PhcRankingResponse, StaffKpisResponse } from "../api";

interface Props {
  district?: string;
  session: AuthSession;
}

const TREND_BADGE: Record<string, string> = {
  Improving: "bg-[#DCFCE7] text-[#15803D]",
  Stable: "bg-[#E0F2FE] text-[#0369A1]",
  "Needs Support": "bg-[#FEF3C7] text-[#92400E]",
};

const KPI_BADGE: Record<string, string> = {
  "On Track": "bg-[#DCFCE7] text-[#15803D]",
  Watch: "bg-[#FEF3C7] text-[#92400E]",
  "Action Needed": "bg-[#FEE2E2] text-[#BA1A1A]",
};

export function PhcRankingView({ district, session }: Props) {
  const [ranking, setRanking] = useState<PhcRankingResponse | null>(null);
  const [staffKpis, setStaffKpis] = useState<StaffKpisResponse | null>(null);
  const [roleFilter, setRoleFilter] = useState<string>("all");
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    Promise.all([
      api.getPhcRanking(district),
      api.getStaffKpis({
        role: roleFilter === "all" ? undefined : roleFilter,
        district,
      }),
    ])
      .then(([phcData, kpiData]) => {
        setRanking(phcData);
        setStaffKpis(kpiData);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load analytics"));
  }, [district, roleFilter]);

  return (
    <div className="space-y-5">
      {/* Non-Punitive Methodology Banner */}
      <div className="gov-card rounded border-l-4 border-[#1B3A6B] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#138808]" />
            <div>
              <h2 className="text-base font-bold text-[#0F172A]">
                DMO Non-Punitive PHC Ranking &amp; 10-Role Staff KPI Scorecard
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-[#334155]">
                {ranking?.methodology_note ||
                  "Ranked across coverage, testing quality, treatment quality, 1–3–7 timeliness, zero mortality, vector control (LLIN/IRS/Friday Dry Day), and trends — never judged solely on case count changes."}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-[#DCFCE7] px-3 py-1 text-[11px] font-bold text-[#15803D]">
              Supportive Supervision Model
            </span>
            <a
              href="/api/exports/phc-scorecard.csv"
              className="inline-flex items-center gap-1.5 rounded bg-[#15803D] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#166534]"
            >
              <Download className="h-3.5 w-3.5" />
              Export CSV
            </a>
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded border-l-4 border-[#C0392B] bg-[#FDEDEC] p-3 text-xs font-semibold text-[#922B21]">
          {error}
        </div>
      )}

      {/* PHC Ranking Scorecard Table */}
      <section className="gov-card rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Award className="h-5 w-5 text-[#F7931E]" />
            <h3 className="text-sm font-bold text-[#1B3A6B]">
              PHC Composite Performance Ranking ({ranking?.district || "Alluri Sitharama Raju"})
            </h3>
          </div>
          <span className="text-[11px] font-semibold text-[#64748B]">
            Weights: Coverage 20% • Testing 15% • Treatment 20% • 1–3–7 20% • Vector 15% • Zero Mortality 10%
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                <th className="px-3 py-2">Rank</th>
                <th className="px-3 py-2">PHC / Mandal</th>
                <th className="px-3 py-2">Composite</th>
                <th className="px-3 py-2">ACD Cov.</th>
                <th className="px-3 py-2">Testing</th>
                <th className="px-3 py-2">Treatment</th>
                <th className="px-3 py-2">1–3–7 SLA</th>
                <th className="px-3 py-2">Vector Ctrl</th>
                <th className="px-3 py-2">Zero Mortality</th>
                <th className="px-3 py-2">Tested / Pos (TPR)</th>
                <th className="px-3 py-2">Trend</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EEF1F5]">
              {ranking?.phcs.map((phc) => (
                <tr key={phc.phc_name} className="hover:bg-[#F8FAFC]">
                  <td className="px-3 py-2.5 font-extrabold text-[#1B3A6B]">#{phc.rank}</td>
                  <td className="px-3 py-2.5">
                    <div className="font-bold text-[#0F172A]">{phc.phc_name}</div>
                    <div className="text-[10.5px] text-[#64748B]">{phc.evaluation_note}</div>
                  </td>
                  <td className="px-3 py-2.5">
                    <span className="rounded bg-[#1B3A6B] px-2 py-0.5 font-extrabold text-white">
                      {phc.composite_score}%
                    </span>
                  </td>
                  <td className="px-3 py-2.5 font-semibold">{phc.surveillance_coverage_pct}%</td>
                  <td className="px-3 py-2.5 font-semibold">{phc.testing_quality_pct}%</td>
                  <td className="px-3 py-2.5 font-semibold">{phc.treatment_quality_pct}%</td>
                  <td className="px-3 py-2.5 font-semibold">{phc.timeliness_137_pct}%</td>
                  <td className="px-3 py-2.5 font-semibold">{phc.vector_control_pct}%</td>
                  <td className="px-3 py-2.5 font-semibold text-[#15803D]">
                    {phc.mortality_zero_score}%
                  </td>
                  <td className="px-3 py-2.5">
                    {phc.cases_tested} / {phc.positives} ({phc.tpr_pct}%)
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                        TREND_BADGE[phc.trend_label] ?? "bg-[#F1F5F9] text-[#334155]"
                      }`}
                    >
                      <TrendingUp className="h-3 w-3" /> {phc.trend_label}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Role-wise KPI Drill-down */}
      <section className="space-y-3">
        <div className="gov-card flex flex-wrap items-center justify-between gap-3 rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-[#1B3A6B]" />
            <div>
              <h3 className="text-sm font-bold text-[#1B3A6B]">
                Role-Wise Staff Accountability KPIs (10 ASR Roles Across 8 Levels)
              </h3>
              <p className="text-[11px] text-[#475569]">
                {staffKpis?.evaluation_principle ||
                  "Supportive multi-metric KPIs aligned to each staff tier."}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <BarChart3 className="h-4 w-4 text-[#64748B]" />
            <select
              aria-label="Filter Role KPIs"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              className="rounded border border-[#94A3B8] bg-white px-2.5 py-1.5 font-semibold text-[#1B3A6B]"
            >
              <option value="all">All 10 ASR Staff Roles</option>
              <option value="asha">L1 · ASHA</option>
              <option value="anm">L2 · ANM</option>
              <option value="mphw">L2 · MPHW / MPHA(M)</option>
              <option value="health_supervisor">L3 · Health Supervisor</option>
              <option value="mts">L4 · MTS</option>
              <option value="mpheo">L5 · MPHEO</option>
              <option value="phc_mo">L6 · Medical Officer (PHC)</option>
              <option value="dvbd_consultant">L7 · DVBD Consultant</option>
              <option value="dmo">L7 · DMO</option>
              <option value="dmho">L8 · DM&amp;HO</option>
            </select>
            {session.role !== "citizen" && session.role !== "state_ncvbdc" && (
              <button
                type="button"
                onClick={() => setRoleFilter(session.role)}
                className="rounded border border-[#1B3A6B] px-2.5 py-1.5 font-bold text-[#1B3A6B] hover:bg-[#EFF6FF]"
              >
                My Role
              </button>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {staffKpis?.roles.map((r) => (
            <article
              key={r.role}
              className={`gov-card rounded border bg-white p-4 text-xs shadow-xs ${
                r.role === session.role ? "border-2 border-[#F7931E]" : "border-[#E2E8F0]"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#F1F5F9] pb-2.5">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-[#1B3A6B] px-2 py-0.5 text-[10px] font-bold text-white">
                      Level {r.level}
                    </span>
                    {r.role === session.role && (
                      <span className="rounded bg-[#F7931E] px-2 py-0.5 text-[10px] font-bold text-white">
                        Your Role
                      </span>
                    )}
                  </div>
                  <h4 className="mt-1 text-[13px] font-bold text-[#0F172A]">{r.title}</h4>
                </div>
                <div className="text-right">
                  <div className="text-lg font-extrabold text-[#1B3A6B]">{r.composite_score}%</div>
                  <div className="text-[10px] font-semibold text-[#64748B]">Role Score</div>
                </div>
              </div>

              <div className="mt-2.5 grid grid-cols-3 gap-2 rounded bg-[#F8FAFC] p-2 text-center">
                <div>
                  <div className="text-[10px] text-[#64748B]">1–3–7 SLA</div>
                  <div className="font-bold text-[#0F172A]">{r.sla_137_pct}%</div>
                </div>
                <div>
                  <div className="text-[10px] text-[#64748B]">9-Pt Avg</div>
                  <div className="font-bold text-[#0F172A]">{r.inspection_avg_score} / 9</div>
                </div>
                <div>
                  <div className="text-[10px] text-[#64748B]">Pending Tasks</div>
                  <div className="font-bold text-[#D97706]">{r.pending_tasks}</div>
                </div>
              </div>

              <div className="mt-3 space-y-2">
                {r.kpis.map((k) => (
                  <div
                    key={k.metric}
                    className="flex items-center justify-between gap-2 rounded border border-[#EEF1F5] px-2.5 py-2"
                  >
                    <div className="min-w-0">
                      <div className="font-semibold text-[#0F172A]">{k.metric}</div>
                      <div className="text-[10.5px] text-[#64748B]">
                        Target: {k.target}
                        {k.unit}
                      </div>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className="font-extrabold text-[#1B3A6B]">
                        {k.actual}
                        {k.unit}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          KPI_BADGE[k.status] ?? "bg-[#F1F5F9] text-[#334155]"
                        }`}
                      >
                        {k.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
