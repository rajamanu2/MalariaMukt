import { useEffect, useState } from "react";
import { Activity, Lock, ShieldCheck } from "lucide-react";
import { api, ComplianceAuditLog, IntegrationLog } from "../api";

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
    item: "3-Tier GoI Header, State Emblem, Skip-to-Main, A-/A/A+, High Contrast, EN/हिंदी/తెలుగు, Mandatory Policy Footer",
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
  const [auditLogs, setAuditLogs] = useState<ComplianceAuditLog[]>([]);
  const [retentionPolicy, setRetentionPolicy] = useState("CERT-In 185-Day Audit Log & DPDP Act 2023");

  useEffect(() => {
    api.listIntegrationLogs().then(setLogs).catch(() => {});
    api
      .listComplianceAuditLogs(50)
      .then((res) => {
        setAuditLogs(res.logs);
        if (res.retention_policy) setRetentionPolicy(res.retention_policy);
      })
      .catch(() => {});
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
            <div key={row.pillar} className="flex h-full flex-col justify-between rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4">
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

      {/* CERT-In 185-Day Security & Access Audit Trail */}
      <div className="gov-card rounded border border-[#E2E8F0] bg-white p-5 shadow-xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5">
          <div className="flex items-center gap-2">
            <Lock className="h-5 w-5 text-[#1B3A6B]" />
            <h3 className="text-base font-bold text-[#0F172A]">
              CERT-In 185-Day Security &amp; Access Audit Trail ({auditLogs.length})
            </h3>
          </div>
          <span className="rounded-full bg-[#E8EEF7] px-2.5 py-0.5 text-[11px] font-bold text-[#1B3A6B]">
            {retentionPolicy}
          </span>
        </div>
        {auditLogs.length === 0 ? (
          <p className="text-xs text-[#64748B]">
            No security audit events logged yet. Logins, case entries, urgent escalations, and statutory CSV exports are recorded automatically.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                  <th className="px-3 py-2">Event UID &amp; Timestamp</th>
                  <th className="px-3 py-2">Actor</th>
                  <th className="px-3 py-2">Action</th>
                  <th className="px-3 py-2">Resource &amp; Details</th>
                  <th className="px-3 py-2">IP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF1F5]">
                {auditLogs.map((ev) => (
                  <tr key={ev.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-3 py-2">
                      <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                        {ev.event_uid}
                      </div>
                      <div className="text-[10.5px] text-[#64748B]">
                        {new Date(ev.created_at).toLocaleString()}
                      </div>
                    </td>
                    <td className="px-3 py-2">
                      <div className="font-semibold text-[#0F172A]">{ev.actor_name}</div>
                      <div className="text-[10.5px] uppercase text-[#64748B]">{ev.actor_role}</div>
                    </td>
                    <td className="px-3 py-2">
                      <span className="rounded-full bg-[#EFF6FF] px-2 py-0.5 text-[10.5px] font-bold text-[#1B3A6B]">
                        {ev.action}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <div className="font-mono text-[11px] text-[#334155]">{ev.resource}</div>
                      {ev.details && (
                        <div className="text-[10.5px] text-[#64748B]">{ev.details}</div>
                      )}
                    </td>
                    <td className="px-3 py-2 font-mono text-[11px] text-[#475569]">
                      {ev.ip_address}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
