import { useEffect, useState } from "react";
import { Activity, BookOpen, Lock, ShieldCheck, Upload } from "lucide-react";
import { api, ChatSourcesInventory, ComplianceAuditLog, IntegrationLog } from "../api";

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
  const [kbInfo, setKbInfo] = useState<ChatSourcesInventory | null>(null);
  const [kbFolder, setKbFolder] = useState<"knowledge_base" | "context">("knowledge_base");
  const [kbFile, setKbFile] = useState<File | null>(null);
  const [kbBusy, setKbBusy] = useState(false);
  const [kbStatus, setKbStatus] = useState<string | null>(null);

  const loadAll = () => {
    api.listIntegrationLogs().then(setLogs).catch(() => {});
    api.listChatSources().then(setKbInfo).catch(() => {});
    api
      .listComplianceAuditLogs(50)
      .then((res) => {
        setAuditLogs(res.logs);
        if (res.retention_policy) setRetentionPolicy(res.retention_policy);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleUploadKb = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!kbFile || kbBusy) return;
    setKbBusy(true);
    setKbStatus(null);
    try {
      const res = await api.uploadKnowledgeFile(kbFile, kbFolder);
      setKbStatus(
        `Indexed ${res.folder}/${res.file} (+${res.chunks_added} chunks). Total RAG corpus: ${res.total_files} files / ${res.total_chunks} chunks.`
      );
      setKbFile(null);
      loadAll();
    } catch (err) {
      setKbStatus(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setKbBusy(false);
    }
  };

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

      {/* RAG Knowledge Base & Government Circular Upload */}
      <div className="gov-card rounded border border-[#E2E8F0] bg-white p-5 shadow-xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-2.5">
          <div className="flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-[#1B3A6B]" />
            <h2 className="text-base font-bold text-[#0F172A]">
              RAG Knowledge Base &amp; Government Circular Upload
            </h2>
          </div>
          {kbInfo && (
            <span className="rounded-full bg-[#E8EEF7] px-3 py-0.5 text-[11px] font-bold text-[#1B3A6B]">
              {kbInfo.total_files} Indexed Files • {kbInfo.total_chunks} Semantic Chunks
            </span>
          )}
        </div>

        <form onSubmit={handleUploadKb} className="grid grid-cols-1 gap-3 rounded border border-[#E2E8F0] bg-[#F8FAFC] p-4 md:grid-cols-12 md:items-end">
          <div className="md:col-span-3">
            <label htmlFor="kb-folder" className="mb-1 block text-xs font-bold text-[#1E293B]">
              Target Folder
            </label>
            <select
              id="kb-folder"
              value={kbFolder}
              onChange={(e) => setKbFolder(e.target.value as "knowledge_base" | "context")}
              className="w-full rounded border border-[#CBD5E1] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#0F172A]"
            >
              <option value="knowledge_base">knowledge_base/ (Clinical &amp; WHO)</option>
              <option value="context">context/ (ASR District &amp; SOPs)</option>
            </select>
          </div>
          <div className="md:col-span-6">
            <label htmlFor="kb-file" className="mb-1 block text-xs font-bold text-[#1E293B]">
              Circular / Guideline (.pdf, .md, .txt, .csv)
            </label>
            <input
              id="kb-file"
              type="file"
              accept=".pdf,.md,.txt,.csv"
              onChange={(e) => setKbFile(e.target.files?.[0] ?? null)}
              className="w-full rounded border border-[#CBD5E1] bg-white px-2.5 py-1 text-xs text-[#334155]"
            />
          </div>
          <div className="md:col-span-3">
            <button
              type="submit"
              disabled={!kbFile || kbBusy}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded bg-[#1B3A6B] px-3 py-2 text-xs font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
            >
              <Upload className="h-3.5 w-3.5" />
              {kbBusy ? "Indexing..." : "Upload & Index to RAG"}
            </button>
          </div>
        </form>
        {kbStatus && (
          <p className="mt-2 rounded bg-[#ECFDF5] px-3 py-2 text-xs font-semibold text-[#15803D]">
            {kbStatus}
          </p>
        )}
      </div>
    </div>
  );
}
