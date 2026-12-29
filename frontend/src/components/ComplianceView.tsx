import { useEffect, useState } from "react";
import { Activity, ShieldCheck } from "lucide-react";
import { api, IntegrationLog } from "../api";

const CHECKLIST = [
  {
    pillar: "NCVBDC / IHIP-Malaria",
    item: "M1 (Fever/Case), M2 (Lab/Microscopy Loop), M3 (Stock), M4 (Consolidated CSV & ABER/TPR)",
    status: "Implemented in API & UI",
  },
  {
    pillar: "ICMR-NIMR CDSS Rules",
    item: "EDCT confirmation, Pv 14d PQ, Pf AS-SP vs NE ACT-AL geo-fence, Pregnancy & G6PD blocks, Severe IV Artesunate",
    status: "Enforced & Unit Tested",
  },
  {
    pillar: "ABDM (NHA)",
    item: "ABHA 14-digit Health ID + HL7 FHIR R4 Bundle (/api/cases/{id}/fhir) + Live HIE-CM Push",
    status: "Sandbox Ready",
  },
  {
    pillar: "DPDP Act, 2023",
    item: "Explicit bilingual patient consent gate before clinical submission + Data Principal audit trail",
    status: "Enforced in Form & Schema",
  },
  {
    pillar: "GIGW 3.0 & STQC",
    item: "3-Tier GoI Header, State Emblem, Skip-to-Main, A-/A/A+, High Contrast, EN/à¤¹à¤¿à¤‚à¤¦à¥€/à°¤à±†à°²à±à°—à±, Mandatory Policy Footer",
    status: "Active in Web Shell",
  },
  {
    pillar: "KVA 2 / MeghRaj (NIC) Hosting",
    item: "Dockerized FastAPI + PostgreSQL/PostGIS + Nginx deployment with India data residency & TLS 1.3",
    status: "Docker & Env Ready",
  },
];

export function ComplianceView() {
  const [logs, setLogs] = useState<IntegrationLog[]>([]);

  useEffect(() => {
    api.listIntegrationLogs().then(setLogs).catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      <div className="gov-card rounded border border-[#E2E8F0] bg-white p-5 shadow-xs">
        <div className="mb-4 flex items-center gap-2 border-b border-[#E2E8F0] pb-2.5">
          <ShieldCheck className="h-5 w-5 text-[#15803D]" />
          <h2 className="text-base font-bold text-[#0F172A]">
            Government Approval, ABDM, DPDP Act 2023 &amp; KVA 2 / MeghRaj Readiness
          </h2>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {CHECKLIST.map((row) => (
            <div key={row.pillar} className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase text-[#1B3A6B]">{row.pillar}</span>
                <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-[11px] font-bold text-[#15803D]">
                  {row.status}
                </span>
              </div>
              <p className="mt-1.5 text-xs text-[#334155]">{row.item}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="gov-card rounded border border-[#E2E8F0] bg-white p-5 shadow-xs">
        <div className="mb-3 flex items-center gap-2 border-b border-[#E2E8F0] pb-2.5">
          <Activity className="h-5 w-5 text-[#1B3A6B]" />
          <h3 className="text-base font-bold text-[#0F172A]">
            Live IHIP-NCVBDC &amp; ABDM HIE-CM Integration Audit Trail
          </h3>
        </div>
        {logs.length === 0 ? (
          <p className="text-xs text-[#64748B]">
            No gateway sync transactions yet. Open any case in IHIP M1–M4 Surveillance and click
            &ldquo;Sync to IHIP-NCVBDC&rdquo; or &ldquo;Push to ABDM HIE-CM&rdquo;.
          </p>
        ) : (
          <div className="space-y-2">
            {logs.map((log) => (
              <div
                key={log.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3 text-xs"
              >
                <div>
                  <span className="font-bold text-[#1B3A6B]">{log.case_uid}</span> •{" "}
                  <span className="font-semibold">{log.target_system}</span> •{" "}
                  <span className="font-mono text-[#334155]">{log.ack_id}</span>
                  <div className="mt-0.5 text-[11px] text-[#64748B]">{log.payload_summary}</div>
                </div>
                <span className="rounded-full bg-[#DCFCE7] px-2.5 py-0.5 text-[11px] font-bold text-[#15803D]">
                  {log.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
