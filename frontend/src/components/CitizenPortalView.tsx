import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CalendarClock,
  Camera,
  Check,
  CheckCircle2,
  Download,
  ExternalLink,
  FileCheck2,
  FileText,
  FolderOpen,
  MapPin,
  Navigation,
  Pill,
  ShieldCheck,
  Sparkles,
  Thermometer,
  Trash2,
  Upload,
} from "lucide-react";
import {
  api,
  AuthSession,
  cleanUserText,
  HazardReport,
  PatientDossier,
  VaultDocument,
} from "../api";

type CitizenTab = "overview" | "vault" | "hazard";

const VAULT_FOLDERS = [
  "Scan Reports",
  "Lab & RDT",
  "Microscopy",
  "Prescriptions",
  "CBC / G6PD",
  "Other",
];
const HAZARD_TYPES = [
  "Stagnant Water",
  "Mosquito Breeding",
  "Garbage Dump",
  "Blocked Drain",
  "Overgrown Bush",
  "Other",
];
const SEVERITIES = ["Low", "Medium", "High", "Critical"];

export function CitizenPortalView({ session }: { session: AuthSession }) {
  const [tab, setTab] = useState<CitizenTab>("overview");
  const [dossier, setDossier] = useState<PatientDossier | null>(null);
  const [loading, setLoading] = useState(true);
  const [updatingConsent, setUpdatingConsent] = useState(false);
  const [doseMsg, setDoseMsg] = useState("");
  const [doseBusy, setDoseBusy] = useState(false);

  // Health Vault state
  const [vaultDocs, setVaultDocs] = useState<VaultDocument[]>([]);
  const [vaultFolders, setVaultFolders] = useState<{ name: string; count: number }[]>([]);
  const [selectedFolder, setSelectedFolder] = useState<string>("All");
  const [vaultBusy, setVaultBusy] = useState(false);
  const [vaultFile, setVaultFile] = useState<File | null>(null);
  const [uploadFolder, setUploadFolder] = useState(VAULT_FOLDERS[0]);
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadNotes, setUploadNotes] = useState("");
  const [vaultStatus, setVaultStatus] = useState("");
  const [invalidWarningDoc, setInvalidWarningDoc] = useState<VaultDocument | null>(null);

  // Report Danger state
  const [hazardMode, setHazardMode] = useState<"new" | "list">("new");
  const [myHazards, setMyHazards] = useState<HazardReport[]>([]);
  const [hazardType, setHazardType] = useState(HAZARD_TYPES[0]);
  const [severity, setSeverity] = useState("High");
  const [village, setVillage] = useState("Chintalaveedhi");
  const [landmark, setLandmark] = useState("");
  const [description, setDescription] = useState("");
  const [lat, setLat] = useState<number | null>(null);
  const [lon, setLon] = useState<number | null>(null);
  const [gpsStatus, setGpsStatus] = useState("Tap 'Use Live GPS' to attach exact location");
  const [hazardPhoto, setHazardPhoto] = useState<File | null>(null);
  const [hazardPhotoPreview, setHazardPhotoPreview] = useState<string>("");
  const [hazardBusy, setHazardBusy] = useState(false);
  const [hazardMsg, setHazardMsg] = useState("");
  const [hazardErr, setHazardErr] = useState("");

  const loadCitizenRecord = async () => {
    setLoading(true);
    try {
      let rows = await api.listCases({ abha_id: session.identifier });
      if (rows.length === 0) {
        rows = await api.listCases({ district: "Alluri Sitharama Raju" });
      }
      if (rows.length > 0) {
        const d = await api.getDossier(rows[0].id);
        setDossier(d);
      }
    } catch {
      // Keep portal usable for Vault & Danger reporting even if no case exists
    } finally {
      setLoading(false);
    }
  };

  const loadVault = async () => {
    try {
      const res = await api.listVault(session.identifier);
      setVaultDocs(res.documents);
      setVaultFolders(res.folders);
    } catch {
      // ignore transient load failure
    }
  };

  const loadHazards = async () => {
    try {
      const list = await api.listHazards({ abha_id: session.identifier });
      setMyHazards(list);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadCitizenRecord();
    loadVault();
    loadHazards();
  }, [session.identifier]);

  const handleToggleConsent = async () => {
    if (!dossier) return;
    setUpdatingConsent(true);
    try {
      await api.updateConsent(dossier.case.id, !dossier.case.dpdp_consent_given);
      await loadCitizenRecord();
    } finally {
      setUpdatingConsent(false);
    }
  };

  const handleLogFollowup = async (feverPresent: boolean) => {
    if (!dossier) return;
    setDoseBusy(true);
    setDoseMsg("");
    try {
      await api.logFollowup(dossier.case.id, feverPresent);
      setDoseMsg(
        feverPresent
          ? "Fever reported. Your ASHA / ANM will contact you shortly."
          : "Dose recorded. Well done!"
      );
      await loadCitizenRecord();
    } catch (e) {
      setDoseMsg(e instanceof Error ? e.message : "Could not record update.");
    } finally {
      setDoseBusy(false);
    }
  };

  const handleVaultUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!vaultFile) return;
    setVaultBusy(true);
    setVaultStatus("");
    setInvalidWarningDoc(null);
    try {
      const title = uploadTitle.trim() || vaultFile.name.replace(/\.[^.]+$/, "");
      const created = await api.uploadVault({
        abha_id: session.identifier,
        patient_name: session.user_name,
        folder: uploadFolder,
        title,
        notes: uploadNotes.trim(),
        file: vaultFile,
      });
      // Instant reflection in UI
      setVaultDocs((prev) => [created, ...prev.filter((d) => !(d.source === created.source && d.id === created.id))]);
      setSelectedFolder("All");
      setVaultFile(null);
      setUploadTitle("");
      setUploadNotes("");
      if (created.ai_risk_level.toLowerCase() === "invalid") {
        setInvalidWarningDoc(created);
      } else {
        setVaultStatus(`Saved "${created.title}" to ${uploadFolder} & analyzed by AI.`);
      }
      loadVault();
    } catch (err) {
      setVaultStatus(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setVaultBusy(false);
    }
  };

  const handleDeleteVaultDoc = async (docId: number) => {
    setVaultBusy(true);
    try {
      await api.deleteVault(docId);
      setVaultDocs((prev) => prev.filter((d) => !(d.source === "vault" && d.id === docId)));
      if (invalidWarningDoc?.id === docId) setInvalidWarningDoc(null);
      setVaultStatus("Document removed from your Health Vault.");
      loadVault();
    } catch (err) {
      setVaultStatus(err instanceof Error ? err.message : "Could not delete document.");
    } finally {
      setVaultBusy(false);
    }
  };

  const requestLiveGps = () => {
    if (!navigator.geolocation) {
      setGpsStatus("Browser GPS unavailable — using ASR default location (18.0840, 82.6630)");
      return;
    }
    setGpsStatus("Fetching live GPS coordinates...");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude);
        setLon(pos.coords.longitude);
        setGpsStatus(
          `Live GPS locked: ${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(5)}`
        );
      },
      () => {
        setGpsStatus("Location permission denied — using ASR default (18.0840, 82.6630)");
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleSubmitHazard = async (e: React.FormEvent) => {
    e.preventDefault();
    setHazardBusy(true);
    setHazardMsg("");
    setHazardErr("");
    try {
      const fd = new FormData();
      fd.append("reporter_abha", session.identifier);
      fd.append("reporter_name", session.user_name);
      fd.append("reporter_role", session.role);
      fd.append("hazard_type", hazardType);
      fd.append("severity", severity);
      fd.append("description", description.trim());
      fd.append("district", session.district || "Alluri Sitharama Raju");
      fd.append("block", session.block || "Paderu");
      fd.append("village", village.trim());
      fd.append("address_hint", landmark.trim());
      fd.append("latitude", String(lat ?? 18.084));
      fd.append("longitude", String(lon ?? 82.663));
      if (hazardPhoto) {
        fd.append("photo", hazardPhoto);
      }
      const created = await api.createHazard(fd);
      setHazardMsg(`Reported ${created.report_uid}! Cleanup team has been notified.`);
      setHazardPhoto(null);
      setHazardPhotoPreview("");
      setDescription("");
      setLandmark("");
      await loadHazards();
      setHazardMode("list");
    } catch (err) {
      setHazardErr(err instanceof Error ? err.message : "Could not submit report.");
    } finally {
      setHazardBusy(false);
    }
  };

  const filteredDocs =
    selectedFolder === "All" ? vaultDocs : vaultDocs.filter((d) => d.folder === selectedFolder);

  const c = dossier?.case;
  const completedSteps = dossier?.care_plan.filter((s) => s.completed).length ?? 0;

  return (
    <div className="space-y-5">
      {/* Citizen Sub-Navigation Tabs (synced with Android) */}
      <div className="gov-card flex flex-wrap items-center justify-between gap-3 rounded border border-[#D0D7E2] bg-white p-3 shadow-sm">
        <div className="flex flex-wrap gap-2">
          {[
            { id: "overview" as const, label: "Health Card & Treatment", icon: FileCheck2 },
            { id: "vault" as const, label: `Health Vault (${vaultDocs.length})`, icon: FolderOpen },
            { id: "hazard" as const, label: `Report Danger (${myHazards.length})`, icon: AlertTriangle },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-1.5 rounded px-3.5 py-2 text-xs font-bold transition-colors ${
                  active
                    ? "bg-[#1B3A6B] text-white"
                    : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#1B3A6B] hover:border-[#F7931E]"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </div>
        <div className="text-[11px] font-semibold text-[#5A6B85]">
          ABHA ID: <strong className="text-[#1B3A6B]">{session.identifier}</strong>
        </div>
      </div>

      {/* TAB 1: Overview & Treatment */}
      {tab === "overview" && (
        <>
          {loading ? (
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-6 text-xs text-[#5A6B85]">
              Loading your ABHA Malaria Health Record...
            </div>
          ) : !dossier || !c ? (
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-6 text-xs text-[#5A6B85]">
              No malaria screening records found for ABHA ID {session.identifier}. You can still upload
              lab scans in <strong>Health Vault</strong> or report stagnant water in{" "}
              <strong>Report Danger</strong>.
            </div>
          ) : (
            <div className="space-y-5">
              {/* Citizen Health Card & Live Clinical State */}
              <div className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#EEF1F5] pb-3">
                  <div>
                    <h2 className="text-base font-bold text-[#1B3A6B]">
                      Citizen ABHA Malaria Health Card — {c.patient_name}
                    </h2>
                    <p className="mt-1 text-xs text-[#475569]">
                      ABHA ID: <strong>{c.abha_id}</strong> • {c.village}, {c.block}, {c.district}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="rounded-full bg-[#E8EEF7] px-3 py-1 text-xs font-bold text-[#1B3A6B]">
                      State: {c.clinical_state}
                    </span>
                    <span className="rounded-full bg-[#DCFCE7] px-3 py-1 text-xs font-bold text-[#15803D]">
                      IHIP {c.ihip_sync_status}
                    </span>
                  </div>
                </div>

                <div className="mt-4 rounded border border-[#D0D7E2] bg-[#F8FAFC] p-4 text-xs">
                  <div className="flex items-center gap-2 font-bold text-[#0F172A]">
                    <FileCheck2 className="h-4 w-4 text-[#1B3A6B]" />
                    <span>
                      {c.case_uid} — {c.species} ({c.test_type})
                    </span>
                  </div>
                  <p className="mt-2 text-[#334155]">
                    <strong>Prescribed ICMR Regimen:</strong> {c.regimen_name}
                  </p>
                  <p className="mt-1 text-[#475569]">{c.regimen_notes}</p>
                  <p className="mt-2 text-[#1B3A6B]">
                    <strong>ASHA / Reported By:</strong> {c.reported_by}
                  </p>
                  <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-[#E2E8F0] pt-3">
                    <button
                      type="button"
                      disabled={doseBusy}
                      onClick={() => handleLogFollowup(false)}
                      className="inline-flex items-center gap-1.5 rounded bg-[#138808] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06] disabled:opacity-50"
                    >
                      <Check className="h-3.5 w-3.5" /> Took Dose
                    </button>
                    <button
                      type="button"
                      disabled={doseBusy}
                      onClick={() => handleLogFollowup(true)}
                      className="inline-flex items-center gap-1.5 rounded border border-[#C62828] px-3.5 py-1.5 text-xs font-bold text-[#C62828] hover:bg-[#FEF2F2] disabled:opacity-50"
                    >
                      <Thermometer className="h-3.5 w-3.5" /> Report Fever
                    </button>
                    {doseMsg && (
                      <span className="text-xs font-semibold text-[#138808]">{doseMsg}</span>
                    )}
                  </div>
                </div>
              </div>

              {/* Care Plan & Uploaded Reports */}
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                <section className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
                  <div className="mb-3 flex items-center justify-between border-b border-[#EEF1F5] pb-2">
                    <div className="flex items-center gap-2 font-bold text-[#1B3A6B]">
                      <Pill className="h-4 w-4" />
                      <h3>
                        My Treatment &amp; Care Plan ({completedSteps}/{dossier.care_plan.length})
                      </h3>
                    </div>
                  </div>
                  <div className="space-y-2 text-xs">
                    {dossier.care_plan.map((step) => (
                      <div
                        key={step.id}
                        className={`rounded border p-3 ${
                          step.completed
                            ? "border-[#BBF7D0] bg-[#F0FDF4]"
                            : "border-[#E2E8F0] bg-[#F8FAFC]"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-bold text-[#0F172A]">
                            {step.day_label}: {step.title}
                          </span>
                          {step.completed && <CheckCircle2 className="h-4 w-4 text-[#15803D]" />}
                        </div>
                        <p className="mt-1 text-[#475569]">{step.instructions}</p>
                      </div>
                    ))}
                  </div>
                </section>

                <div className="space-y-5">
                  <section className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
                    <h3 className="mb-3 border-b border-[#EEF1F5] pb-2 text-sm font-bold text-[#1B3A6B]">
                      Uploaded Lab &amp; RDT Reports ({dossier.reports.length})
                    </h3>
                    {dossier.reports.length === 0 ? (
                      <p className="text-xs text-[#64748B]">No reports uploaded yet.</p>
                    ) : (
                      <div className="space-y-2 text-xs">
                        {dossier.reports.map((r) => (
                          <div
                            key={r.id}
                            className="flex items-center justify-between gap-2 rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                          >
                            <div>
                              <div className="font-bold text-[#0F172A]">
                                {r.report_type} — {r.file_name}
                              </div>
                              <div className="text-[#475569]">{r.clinical_findings}</div>
                              {r.ai_summary && (
                                <div className="mt-1 text-[11px] text-[#1B3A6B]">
                                  {cleanUserText(r.ai_summary)}
                                </div>
                              )}
                            </div>
                            <a
                              href={`/api/cases/${c.id}/reports/${r.id}/file`}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex shrink-0 items-center gap-1 rounded border border-[#1B3A6B] px-2.5 py-1 font-bold text-[#1B3A6B] hover:bg-[#EFF6FF]"
                            >
                              <Download className="h-3.5 w-3.5" /> Download
                            </a>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
                    <div className="mb-3 flex items-center gap-2 border-b border-[#EEF1F5] pb-2 font-bold text-[#1B3A6B]">
                      <CalendarClock className="h-4 w-4" />
                      <h3>Weekly Follow-Up Progress ({dossier.weekly_reports.length})</h3>
                    </div>
                    {dossier.weekly_reports.length === 0 ? (
                      <p className="text-xs text-[#64748B]">Week 1 follow-up pending.</p>
                    ) : (
                      <div className="space-y-2 text-xs">
                        {dossier.weekly_reports.map((w) => (
                          <div
                            key={w.id}
                            className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                          >
                            <div className="flex items-center justify-between">
                              <strong>
                                Week {w.week_number} — {w.patient_state}
                              </strong>
                              <span className="text-[#475569]">
                                {w.fever_status} • {w.adherence_pct}% Adherence
                              </span>
                            </div>
                            {w.notes && <p className="mt-1 text-[#334155]">{w.notes}</p>}
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
                    <div className="mb-3 flex items-center gap-2 border-b border-[#EEF1F5] pb-2 font-bold text-[#1B3A6B]">
                      <CalendarClock className="h-4 w-4" />
                      <h3>My Upcoming Booked Visits ({dossier.schedules.length})</h3>
                    </div>
                    {dossier.schedules.length === 0 ? (
                      <p className="text-xs text-[#64748B]">No follow-up visits booked yet.</p>
                    ) : (
                      <div className="space-y-2 text-xs">
                        {dossier.schedules.map((v) => (
                          <div
                            key={v.id}
                            className="rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <strong className="text-[#1B3A6B]">{v.visit_type}</strong>
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                  v.status === "Completed"
                                    ? "bg-[#DCFCE7] text-[#15803D]"
                                    : "bg-[#FEF3C7] text-[#92400E]"
                                }`}
                              >
                                {v.status}
                              </span>
                            </div>
                            <div className="mt-1 text-[#334155]">
                              Date: <strong>{v.scheduled_date}</strong> ({v.time_slot}) • Location:{" "}
                              {v.facility_or_location}
                            </div>
                            <div className="mt-0.5 text-[11px] text-[#64748B]">
                              Assigned to: {v.assigned_to}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </section>
                </div>
              </div>

              {/* Persisted DPDP Act 2023 Consent */}
              <div className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-5 w-5 text-[#146C43]" />
                  <h3 className="text-sm font-bold text-[#0F172A]">
                    DPDP Act 2023 — Citizen Consent &amp; Data Principal Rights
                  </h3>
                </div>
                <p className="mt-2 text-xs text-[#475569]">
                  Your diagnostic and treatment records are shared with NCVBDC / IHIP for
                  public-health malaria elimination under Section 7 of the DPDP Act 2023.
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  <span
                    className={`rounded px-2.5 py-1 text-xs font-bold ${
                      c.dpdp_consent_given
                        ? "bg-[#DCFCE7] text-[#146C43]"
                        : "bg-[#FEE2E2] text-[#BA1A1A]"
                    }`}
                  >
                    ABDM HIE-CM Consent: {c.dpdp_consent_given ? "ACTIVE" : "WITHDRAWN"}
                  </span>
                  <button
                    type="button"
                    disabled={updatingConsent}
                    onClick={handleToggleConsent}
                    className="rounded border border-[#1B3A6B] px-3 py-1 text-xs font-bold text-[#1B3A6B] hover:bg-[#F0F9FF] disabled:opacity-50"
                  >
                    {updatingConsent
                      ? "Updating..."
                      : c.dpdp_consent_given
                        ? "Withdraw Optional Sharing Consent"
                        : "Re-Enable Sharing Consent"}
                  </button>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {/* TAB 2: Health Vault */}
      {tab === "vault" && (
        <div className="space-y-4">
          <form
            onSubmit={handleVaultUpload}
            className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EEF1F5] pb-3">
              <div className="flex items-start gap-2.5">
                <button
                  type="button"
                  onClick={() => setTab("overview")}
                  className="mt-0.5 inline-flex items-center gap-1 rounded border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-xs font-bold text-[#1B3A6B] hover:border-[#F7931E]"
                >
                  <ArrowLeft className="h-3.5 w-3.5" /> Back
                </button>
                <div>
                  <h2 className="text-base font-bold text-[#1B3A6B]">
                    Health Vault — Personal Scan &amp; Lab Folder
                  </h2>
                  <p className="text-xs text-[#5A6B85]">
                    Upload any report (JPEG, PNG, PDF, DOCX, or TXT). Your file appears immediately
                    and is analyzed by AI.
                  </p>
                </div>
              </div>
              <span className="rounded-full bg-[#DCFCE7] px-3 py-1 text-[11px] font-bold text-[#15803D]">
                AI Ready
              </span>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#334155]">Folder</label>
                <select
                  value={uploadFolder}
                  onChange={(e) => setUploadFolder(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-2 text-xs"
                >
                  {VAULT_FOLDERS.map((f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#334155]">
                  Document Title
                </label>
                <input
                  type="text"
                  value={uploadTitle}
                  onChange={(e) => setUploadTitle(e.target.value)}
                  placeholder="e.g. RDT Card / CBC Report"
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#334155]">
                  Select Any File (Photo / PDF / Doc)
                </label>
                <input
                  type="file"
                  accept="*/*"
                  onChange={(e) => {
                    const f = e.target.files?.[0] ?? null;
                    setVaultFile(f);
                    if (f && !uploadTitle) setUploadTitle(f.name.replace(/\.[^.]+$/, ""));
                  }}
                  className="w-full rounded border border-[#B8C3D4] px-2 py-1.5 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#334155]">
                  Notes / Symptoms (optional)
                </label>
                <input
                  type="text"
                  value={uploadNotes}
                  onChange={(e) => setUploadNotes(e.target.value)}
                  placeholder="Optional clinical notes"
                  className="w-full rounded border border-[#B8C3D4] px-2.5 py-2 text-xs"
                />
              </div>
            </div>

            <div className="mt-3 flex flex-wrap items-center gap-3">
              <button
                type="submit"
                disabled={vaultBusy || !vaultFile}
                className="inline-flex items-center gap-1.5 rounded bg-[#1B3A6B] px-4 py-2 text-xs font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
              >
                <Upload className="h-3.5 w-3.5" />
                {vaultBusy ? "Uploading & analyzing report..." : "Save & Analyze"}
              </button>
              {vaultStatus && (
                <span className="text-xs font-semibold text-[#138808]">{vaultStatus}</span>
              )}
            </div>

            {invalidWarningDoc && (
              <div className="mt-4 rounded border-l-4 border-[#C62828] bg-[#FEF2F2] p-3 text-xs text-[#7F1D1D]">
                <div className="font-bold">Not a Medical Report</div>
                <p className="mt-1">{cleanUserText(invalidWarningDoc.ai_summary)}</p>
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={() => handleDeleteVaultDoc(invalidWarningDoc.id)}
                    className="rounded bg-[#C62828] px-3 py-1 font-bold text-white hover:bg-[#991B1B]"
                  >
                    Delete File
                  </button>
                  <button
                    type="button"
                    onClick={() => setInvalidWarningDoc(null)}
                    className="rounded border border-[#B8C3D4] bg-white px-3 py-1 font-bold text-[#334155]"
                  >
                    Keep Anyway
                  </button>
                </div>
              </div>
            )}
          </form>

          {/* Folder filter chips */}
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setSelectedFolder("All")}
              className={`rounded-full border px-3 py-1 text-xs font-bold ${
                selectedFolder === "All"
                  ? "border-[#1B3A6B] bg-[#1B3A6B] text-white"
                  : "border-[#CBD5E1] bg-white text-[#334155]"
              }`}
            >
              All ({vaultDocs.length})
            </button>
            {vaultFolders.map((fc) => (
              <button
                key={fc.name}
                type="button"
                onClick={() => setSelectedFolder(selectedFolder === fc.name ? "All" : fc.name)}
                className={`rounded-full border px-3 py-1 text-xs font-bold ${
                  selectedFolder === fc.name
                    ? "border-[#1B3A6B] bg-[#1B3A6B] text-white"
                    : "border-[#CBD5E1] bg-white text-[#334155]"
                }`}
              >
                {fc.name} ({fc.count})
              </button>
            ))}
          </div>

          {/* Document cards */}
          {filteredDocs.length === 0 ? (
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-6 text-xs text-[#64748B]">
              Your Health Vault folder is empty. Upload a scan, RDT photo, or PDF report above.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {filteredDocs.map((doc) => {
                const isImage =
                  doc.content_type.startsWith("image/") ||
                  /\.(jpg|jpeg|png|webp|bmp)$/i.test(doc.file_name);
                const riskLower = doc.ai_risk_level.toLowerCase();
                const riskLabel =
                  riskLower === "invalid"
                    ? "Not a Medical Report"
                    : riskLower === "unknown"
                      ? "Needs Review"
                      : `${doc.ai_risk_level} Risk`;
                const riskTone =
                  riskLower === "critical" || riskLower === "high" || riskLower === "invalid"
                    ? "bg-[#FEE2E2] text-[#B91C1C]"
                    : riskLower === "moderate" || riskLower === "unknown"
                      ? "bg-[#FEF3C7] text-[#92400E]"
                      : "bg-[#DCFCE7] text-[#15803D]";

                return (
                  <div
                    key={`${doc.source}_${doc.id}`}
                    className="gov-card flex flex-col justify-between rounded border border-[#D0D7E2] bg-white p-4 shadow-sm"
                  >
                    <div>
                      <div className="flex items-start gap-3">
                        {isImage && doc.file_url ? (
                          <img
                            src={doc.file_url}
                            alt={doc.title}
                            className="h-16 w-16 shrink-0 rounded border border-[#CBD5E1] object-cover"
                          />
                        ) : (
                          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded bg-[#E8EEF7] text-[#1B3A6B]">
                            <FileText className="h-7 w-7" />
                          </div>
                        )}
                        <div className="min-w-0 flex-1">
                          <div className="truncate text-sm font-bold text-[#0F172A]">
                            {doc.title}
                          </div>
                          <div className="truncate text-[11px] text-[#64748B]">
                            {doc.file_name} • {doc.created_at.slice(0, 10)}
                          </div>
                          <div className="mt-1.5 flex flex-wrap gap-1.5">
                            <span className="rounded-full bg-[#E8EEF7] px-2 py-0.5 text-[10px] font-bold text-[#1B3A6B]">
                              {doc.folder}
                            </span>
                            {doc.ai_risk_level && (
                              <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${riskTone}`}>
                                {riskLabel}
                              </span>
                            )}
                            {doc.synced_to_rag && (
                              <span className="rounded-full bg-[#DCFCE7] px-2 py-0.5 text-[10px] font-bold text-[#15803D]">
                                AI Ready
                              </span>
                            )}
                          </div>
                        </div>
                      </div>

                      {doc.notes && (
                        <p className="mt-2 text-xs text-[#475569]">{doc.notes}</p>
                      )}
                      {doc.ai_summary && (
                        <div className="mt-2 flex items-start gap-2 rounded bg-[#F4F7FB] p-2.5 text-xs text-[#1E293B]">
                          <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#6C3483]" />
                          <span>{cleanUserText(doc.ai_summary)}</span>
                        </div>
                      )}
                    </div>

                    <div className="mt-3 flex items-center justify-between border-t border-[#EEF1F5] pt-2.5 text-xs">
                      <a
                        href={doc.file_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-bold text-[#1B3A6B] hover:underline"
                      >
                        <Download className="h-3.5 w-3.5" /> View / Download
                      </a>
                      {doc.source === "vault" && (
                        <button
                          type="button"
                          onClick={() => handleDeleteVaultDoc(doc.id)}
                          className="inline-flex items-center gap-1 font-bold text-[#C62828] hover:underline"
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Delete
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Report Danger & Cleanup */}
      {tab === "hazard" && (
        <div className="space-y-4">
          <div className="gov-card flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-white p-4 shadow-sm">
            <div className="flex items-start gap-2.5">
              <button
                type="button"
                onClick={() => setTab("overview")}
                className="mt-0.5 inline-flex items-center gap-1 rounded border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-xs font-bold text-[#1B3A6B] hover:border-[#F7931E]"
              >
                <ArrowLeft className="h-3.5 w-3.5" /> Back
              </button>
              <div>
                <h2 className="text-base font-bold text-[#1B3A6B]">Report Danger &amp; Cleanup</h2>
                <p className="text-xs text-[#5A6B85]">
                  Report stagnant water, mosquito breeding, or garbage near your home for municipal cleanup.
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setHazardMode("new")}
                className={`rounded px-3 py-1.5 text-xs font-bold ${
                  hazardMode === "new"
                    ? "bg-[#C62828] text-white"
                    : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#334155]"
                }`}
              >
                New Report
              </button>
              <button
                type="button"
                onClick={() => setHazardMode("list")}
                className={`rounded px-3 py-1.5 text-xs font-bold ${
                  hazardMode === "list"
                    ? "bg-[#1B3A6B] text-white"
                    : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#334155]"
                }`}
              >
                My Reports ({myHazards.length})
              </button>
            </div>
          </div>

          {hazardMode === "new" ? (
            <form
              onSubmit={handleSubmitHazard}
              className="gov-card space-y-4 rounded border border-[#D0D7E2] bg-white p-5 shadow-sm text-xs"
            >
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="space-y-2 rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div className="flex items-center gap-2 font-bold text-[#1B3A6B]">
                    <Camera className="h-4 w-4 text-[#C62828]" /> 1. Photo of Spot
                  </div>
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    onChange={(e) => {
                      const f = e.target.files?.[0] ?? null;
                      setHazardPhoto(f);
                      setHazardPhotoPreview(f ? URL.createObjectURL(f) : "");
                    }}
                    className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                  />
                  {hazardPhotoPreview && (
                    <img
                      src={hazardPhotoPreview}
                      alt="Hazard preview"
                      className="max-h-40 rounded border border-[#CBD5E1] object-cover"
                    />
                  )}
                </div>

                <div className="space-y-2 rounded border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div className="flex items-center gap-2 font-bold text-[#1B3A6B]">
                    <Navigation className="h-4 w-4 text-[#0E7C86]" /> 2. Live GPS Location
                  </div>
                  <p className="text-[11px] text-[#475569]">{gpsStatus}</p>
                  <button
                    type="button"
                    onClick={requestLiveGps}
                    className="inline-flex items-center gap-1.5 rounded border border-[#0E7C86] bg-white px-3 py-1.5 font-bold text-[#0E7C86] hover:bg-[#ECFEFF]"
                  >
                    <MapPin className="h-3.5 w-3.5" /> Use Live GPS
                  </button>
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    <input
                      type="text"
                      required
                      value={village}
                      onChange={(e) => setVillage(e.target.value)}
                      placeholder="Village / Colony"
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                    <input
                      type="text"
                      value={landmark}
                      onChange={(e) => setLandmark(e.target.value)}
                      placeholder="Nearby landmark"
                      className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
                    />
                  </div>
                </div>
              </div>

              <div className="space-y-2">
                <div className="font-bold text-[#1B3A6B]">3. Problem Type &amp; Urgency</div>
                <div className="flex flex-wrap gap-1.5">
                  {HAZARD_TYPES.map((t) => (
                    <button
                      key={t}
                      type="button"
                      onClick={() => setHazardType(t)}
                      className={`rounded-full border px-3 py-1 font-semibold ${
                        hazardType === t
                          ? "border-[#1B3A6B] bg-[#1B3A6B] text-white"
                          : "border-[#CBD5E1] bg-white text-[#334155]"
                      }`}
                    >
                      {t}
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {SEVERITIES.map((sv) => (
                    <button
                      key={sv}
                      type="button"
                      onClick={() => setSeverity(sv)}
                      className={`rounded-full border px-3 py-1 font-semibold ${
                        severity === sv
                          ? "border-[#C62828] bg-[#C62828] text-white"
                          : "border-[#CBD5E1] bg-white text-[#334155]"
                      }`}
                    >
                      {sv} Urgency
                    </button>
                  ))}
                </div>
                <textarea
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Describe the stagnant water or mosquito breeding spot for the cleanup team..."
                  className="mt-2 w-full rounded border border-[#B8C3D4] p-2.5"
                />
              </div>

              {hazardErr && (
                <div className="rounded border-l-4 border-[#C62828] bg-[#FEF2F2] p-3 font-semibold text-[#991B1B]">
                  {hazardErr}
                </div>
              )}
              {hazardMsg && (
                <div className="rounded border-l-4 border-[#138808] bg-[#F0FDF4] p-3 font-semibold text-[#14532D]">
                  {hazardMsg}
                </div>
              )}

              <button
                type="submit"
                disabled={hazardBusy || !village.trim()}
                className="inline-flex items-center gap-1.5 rounded bg-[#C62828] px-4 py-2.5 font-bold text-white hover:bg-[#991B1B] disabled:opacity-50"
              >
                <AlertTriangle className="h-4 w-4" />
                {hazardBusy ? "Submitting..." : "Submit Cleanup Report"}
              </button>
            </form>
          ) : (
            <div className="space-y-3">
              {myHazards.length === 0 ? (
                <div className="gov-card rounded border border-[#D0D7E2] bg-white p-6 text-xs text-[#64748B]">
                  You have not submitted any cleanup reports yet.
                </div>
              ) : (
                myHazards.map((h) => (
                  <div
                    key={h.id}
                    className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-sm text-xs"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <span className="font-bold text-[#1B3A6B]">
                          {h.report_uid} · {h.hazard_type}
                        </span>
                        <p className="text-[#475569]">
                          {h.village}, {h.block} • Team: <strong>{h.assigned_team}</strong>
                        </p>
                      </div>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                          h.status === "Cleaned"
                            ? "bg-[#DCFCE7] text-[#15803D]"
                            : "bg-[#FEF3C7] text-[#92400E]"
                        }`}
                      >
                        {h.status}
                      </span>
                    </div>
                    {h.photo_url && (
                      <img
                        src={h.photo_url}
                        alt={h.hazard_type}
                        className="mt-2 max-h-40 rounded border border-[#CBD5E1] object-cover"
                      />
                    )}
                    {h.resolution_notes && (
                      <p className="mt-2 font-semibold text-[#138808]">
                        Cleanup note: {h.resolution_notes}
                      </p>
                    )}
                    <a
                      href={`https://www.google.com/maps/dir/?api=1&destination=${h.latitude},${h.longitude}`}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-2 inline-flex items-center gap-1 font-bold text-[#1B3A6B] hover:underline"
                    >
                      <MapPin className="h-3.5 w-3.5" /> View on Map ({h.latitude.toFixed(4)},{" "}
                      {h.longitude.toFixed(4)}) <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
