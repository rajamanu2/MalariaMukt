import { useEffect, useState } from "react";
import {
  Award,
  BookOpen,
  Bug,
  CheckCircle2,
  ExternalLink,
  GraduationCap,
  MapPin,
  PackagePlus,
  Plus,
  RefreshCw,
  Save,
} from "lucide-react";
import {
  api,
  AuthSession,
  EntomologySite,
  LogisticsIndent,
  TrainingHubResponse,
} from "../api";

interface Props {
  district?: string;
  session: AuthSession;
}

const ASR_BLOCKS = [
  "Paderu",
  "Chintapalli",
  "Araku Valley",
  "Rampachodavaram",
  "G. Madugula",
  "Maredumilli",
];

const HABITAT_TYPES = [
  "Perennial Stream",
  "Stagnant Pool",
  "Check Dam",
  "Paddy Field",
  "Domestic Container",
] as const;

const VECTOR_SPECIES = ["An. fluviatilis", "An. culicifacies", "Mixed"] as const;
const INTERVENTIONS = [
  "Pending",
  "Temephos Larvicide",
  "Gambusia Fish",
  "Source Reduction",
] as const;

const INDENT_CATEGORIES = [
  "IRS Insecticide",
  "Spray Pumps & PPE",
  "IEC/BCC Materials",
  "Lab & Transport",
  "Manpower Vacancy",
] as const;

const DENSITY_BADGE: Record<string, string> = {
  High: "bg-[#FEE2E2] text-[#B91C1C]",
  Moderate: "bg-[#FEF3C7] text-[#92400E]",
  Low: "bg-[#DCFCE7] text-[#15803D]",
};

const URGENCY_BADGE: Record<string, string> = {
  Critical: "bg-[#C62828] text-white",
  Urgent: "bg-[#D97706] text-white",
  Normal: "bg-[#E0F2FE] text-[#0369A1]",
};

const INDENT_STATUS_BADGE: Record<string, string> = {
  Pending: "bg-[#FEF3C7] text-[#92400E]",
  Approved: "bg-[#E0F2FE] text-[#0369A1]",
  Dispatched: "bg-[#DCFCE7] text-[#15803D]",
};

export function EntomologyTrainingView({ district, session }: Props) {
  const activeDistrict = district || "Alluri Sitharama Raju";
  const [subTab, setSubTab] = useState<"entomology" | "indents" | "training">("entomology");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Entomology state
  const [sites, setSites] = useState<EntomologySite[]>([]);
  const [entBlock, setEntBlock] = useState("");
  const [entSpeciesFilter, setEntSpeciesFilter] = useState("");
  const [entStatusFilter, setEntStatusFilter] = useState("");
  const [showEntForm, setShowEntForm] = useState(false);
  const [eVillage, setEVillage] = useState("");
  const [eBlock, setEBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [eHabitat, setEHabitat] = useState<(typeof HABITAT_TYPES)[number]>("Perennial Stream");
  const [eLat, setELat] = useState("18.0812");
  const [eLon, setELon] = useState("82.6615");
  const [eSpecies, setESpecies] = useState<(typeof VECTOR_SPECIES)[number]>("An. fluviatilis");
  const [eDensity, setEDensity] = useState<"Low" | "Moderate" | "High">("High");
  const [eIntervention, setEIntervention] =
    useState<(typeof INTERVENTIONS)[number]>("Temephos Larvicide");
  const [eSusceptibility, setESusceptibility] = useState("Susceptible to Synthetic Pyrethroid");
  const [eBusy, setEBusy] = useState(false);

  // Indents state
  const [indents, setIndents] = useState<LogisticsIndent[]>([]);
  const [indCategoryFilter, setIndCategoryFilter] = useState("");
  const [indUrgencyFilter, setIndUrgencyFilter] = useState("");
  const [showIndForm, setShowIndForm] = useState(false);
  const [iCategory, setICategory] =
    useState<(typeof INDENT_CATEGORIES)[number]>("Spray Pumps & PPE");
  const [iItemName, setIItemName] = useState("");
  const [iPhc, setIPhc] = useState("Paderu PHC");
  const [iBlock, setIBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [iCurrQty, setICurrQty] = useState(2);
  const [iReqQty, setIReqQty] = useState(12);
  const [iUrgency, setIUrgency] = useState<"Normal" | "Urgent" | "Critical">("Urgent");
  const [iEscalatedTo, setIEscalatedTo] = useState<"DM&HO" | "ITDA PO" | "DMO">("DM&HO");
  const [iRemarks, setIRemarks] = useState("");
  const [iBusy, setIBusy] = useState(false);

  // Training Hub state
  const [training, setTraining] = useState<TrainingHubResponse | null>(null);
  const [langDisplay, setLangDisplay] = useState<"both" | "en" | "te">("both");
  const [activeQuizModule, setActiveQuizModule] = useState<string | null>(null);
  const [quizStaffName, setQuizStaffName] = useState(session.user_name);
  const [quizRole, setQuizRole] = useState(session.role || "asha");
  const [quizBlock, setQuizBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [quizScore, setQuizScore] = useState(88);
  const [quizBusy, setQuizBusy] = useState(false);
  const [quizSuccess, setQuizSuccess] = useState("");

  const loadAll = async () => {
    setLoading(true);
    setError("");
    try {
      const [entRows, indRows, trainData] = await Promise.all([
        api.listEntomologySites({
          district: activeDistrict,
          block: entBlock || undefined,
          vector_species: entSpeciesFilter || undefined,
          status: entStatusFilter || undefined,
        }),
        api.listIndents({
          district: activeDistrict,
          category: indCategoryFilter || undefined,
          urgency: indUrgencyFilter || undefined,
        }),
        api.getTrainingHub(),
      ]);
      setSites(entRows);
      setIndents(indRows);
      setTraining(trainData);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load Entomology & Training data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadAll();
  }, [activeDistrict, entBlock, entSpeciesFilter, entStatusFilter, indCategoryFilter, indUrgencyFilter]);

  const handleCreateSite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!eVillage.trim()) return;
    setEBusy(true);
    setError("");
    try {
      await api.createEntomologySite({
        district: activeDistrict,
        village: eVillage.trim(),
        block: eBlock,
        habitat_type: eHabitat,
        latitude: Number(eLat) || 18.0812,
        longitude: Number(eLon) || 82.6615,
        vector_species: eSpecies,
        larval_density: eDensity,
        intervention: eIntervention,
        insecticide_susceptibility: eSusceptibility.trim(),
        surveyed_by: session.user_name,
        status: eIntervention === "Pending" ? "Active" : "Treated",
      });
      setEVillage("");
      setShowEntForm(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to log breeding site");
    } finally {
      setEBusy(false);
    }
  };

  const handleUpdateSite = async (
    site: EntomologySite,
    patch: {
      intervention?: "Temephos Larvicide" | "Gambusia Fish" | "Source Reduction" | "Pending";
      status?: "Active" | "Treated" | "Cleared";
    }
  ) => {
    setError("");
    try {
      await api.updateEntomologySite(site.id, patch);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update breeding site");
    }
  };

  const handleCreateIndent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!iItemName.trim()) return;
    setIBusy(true);
    setError("");
    try {
      await api.createIndent({
        district: activeDistrict,
        category: iCategory,
        item_name: iItemName.trim(),
        phc: iPhc.trim(),
        block: iBlock,
        current_qty: iCurrQty,
        required_qty: iReqQty,
        urgency: iUrgency,
        escalated_to: iEscalatedTo,
        status: "Pending",
        remarks: iRemarks.trim(),
      });
      setIItemName("");
      setIRemarks("");
      setShowIndForm(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit indent");
    } finally {
      setIBusy(false);
    }
  };

  const handleUpdateIndent = async (
    ind: LogisticsIndent,
    patch: {
      escalated_to?: "DM&HO" | "ITDA PO" | "DMO";
      status?: "Pending" | "Approved" | "Dispatched";
    }
  ) => {
    setError("");
    try {
      await api.updateIndent(ind.id, patch);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update indent");
    }
  };

  const handleSubmitQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeQuizModule || !quizStaffName.trim()) return;
    setQuizBusy(true);
    setError("");
    setQuizSuccess("");
    try {
      const res = await api.completeTraining({
        staff_name: quizStaffName.trim(),
        role: quizRole,
        block: quizBlock,
        district: activeDistrict,
        module_code: activeQuizModule,
        quiz_score_pct: quizScore,
      });
      setQuizSuccess(
        `${res.staff_name} recorded ${res.quiz_score_pct}% on ${res.module_code} (${
          res.certified ? "Certified" : "Needs Retake"
        }).`
      );
      setActiveQuizModule(null);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record training completion");
    } finally {
      setQuizBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Header & Sub-tabs */}
      <div className="gov-card rounded border-l-4 border-[#1B3A6B] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#1B3A6B]">
              Entomology, Extended Logistics Indents &amp; Bilingual Training Hub
            </h2>
            <p className="mt-0.5 text-xs text-[#475569]">
              {activeDistrict} District • Larval Breeding Sites, DM&amp;HO/ITDA PO Indents &amp; EN/TE 2025 ASHA/MPHW Refresher
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadAll()}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded border border-[#B8C3D4] bg-[#F8FAFC] px-3 py-1.5 text-xs font-bold text-[#1B3A6B] hover:bg-[#EEF1F5]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>

        <div className="mt-3 flex flex-wrap gap-2 border-t border-[#E2E8F0] pt-3">
          <button
            type="button"
            onClick={() => setSubTab("entomology")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold ${
              subTab === "entomology"
                ? "bg-[#1B3A6B] text-white"
                : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
            }`}
          >
            <Bug className="h-3.5 w-3.5" />
            Entomology &amp; Breeding Sites ({sites.length})
          </button>
          <button
            type="button"
            onClick={() => setSubTab("indents")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold ${
              subTab === "indents"
                ? "bg-[#1B3A6B] text-white"
                : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
            }`}
          >
            <PackagePlus className="h-3.5 w-3.5" />
            Logistics &amp; Manpower Indents ({indents.length})
          </button>
          <button
            type="button"
            onClick={() => setSubTab("training")}
            className={`inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-bold ${
              subTab === "training"
                ? "bg-[#138808] text-white"
                : "bg-[#DCFCE7] text-[#15803D] hover:bg-[#BBF7D0]"
            }`}
          >
            <GraduationCap className="h-3.5 w-3.5" />
            Bilingual EN/TE Training Hub ({training?.modules.length ?? 0})
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded border-l-4 border-[#C62828] bg-[#FEE2E2] p-3 text-xs font-semibold text-[#991B1B]">
          {error}
        </div>
      )}

      {/* SUB-TAB 1: ENTOMOLOGY */}
      {subTab === "entomology" && (
        <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-[#1B3A6B]">
                Entomological Surveillance &amp; Larval Breeding Sites ({sites.length})
              </h3>
              <p className="text-[11px] text-[#64748B]">
                Track An. fluviatilis &amp; An. culicifacies habitats with GPS pins, Temephos larviciding &amp; Gambusia release
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Filter sites by block"
                value={entBlock}
                onChange={(e) => setEntBlock(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Blocks</option>
                {ASR_BLOCKS.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter sites by vector species"
                value={entSpeciesFilter}
                onChange={(e) => setEntSpeciesFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Vectors</option>
                {VECTOR_SPECIES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter sites by status"
                value={entStatusFilter}
                onChange={(e) => setEntStatusFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Statuses</option>
                <option value="Active">Active</option>
                <option value="Treated">Treated</option>
                <option value="Cleared">Cleared</option>
              </select>
              <button
                type="button"
                onClick={() => setShowEntForm((s) => !s)}
                className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
              >
                <Plus className="h-3.5 w-3.5" />
                Log Breeding Site
              </button>
            </div>
          </div>

          {showEntForm && (
            <form
              onSubmit={handleCreateSite}
              className="mb-4 grid grid-cols-1 gap-3 rounded border border-[#B8C3D4] bg-[#F8FAFC] p-3 text-xs sm:grid-cols-2 lg:grid-cols-4"
            >
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Block</label>
                <select
                  value={eBlock}
                  onChange={(e) => setEBlock(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  {ASR_BLOCKS.map((b) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Village</label>
                <input
                  value={eVillage}
                  onChange={(e) => setEVillage(e.target.value)}
                  required
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Habitat Type</label>
                <select
                  value={eHabitat}
                  onChange={(e) =>
                    setEHabitat(e.target.value as (typeof HABITAT_TYPES)[number])
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  {HABITAT_TYPES.map((h) => (
                    <option key={h} value={h}>
                      {h}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Vector Species</label>
                <select
                  value={eSpecies}
                  onChange={(e) =>
                    setESpecies(e.target.value as (typeof VECTOR_SPECIES)[number])
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  {VECTOR_SPECIES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Latitude</label>
                <input
                  value={eLat}
                  onChange={(e) => setELat(e.target.value)}
                  required
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Longitude</label>
                <input
                  value={eLon}
                  onChange={(e) => setELon(e.target.value)}
                  required
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Larval Density</label>
                <select
                  value={eDensity}
                  onChange={(e) => setEDensity(e.target.value as "Low" | "Moderate" | "High")}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  <option value="Low">Low</option>
                  <option value="Moderate">Moderate</option>
                  <option value="High">High</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Intervention</label>
                <select
                  value={eIntervention}
                  onChange={(e) =>
                    setEIntervention(e.target.value as (typeof INTERVENTIONS)[number])
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  {INTERVENTIONS.map((iv) => (
                    <option key={iv} value={iv}>
                      {iv}
                    </option>
                  ))}
                </select>
              </div>
              <div className="sm:col-span-2 lg:col-span-3">
                <label className="mb-1 block font-bold text-[#1B3A6B]">
                  Insecticide Susceptibility Note
                </label>
                <input
                  value={eSusceptibility}
                  onChange={(e) => setESusceptibility(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div className="flex items-end gap-2">
                <button
                  type="submit"
                  disabled={eBusy}
                  className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C]"
                >
                  <Save className="h-3.5 w-3.5" />
                  {eBusy ? "Saving..." : "Save Site"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowEntForm(false)}
                  className="rounded border border-[#B8C3D4] bg-white px-3 py-1.5 font-semibold text-[#475569]"
                >
                  Cancel
                </button>
              </div>
            </form>
          )}

          <div className="overflow-x-auto">
            <table className="w-full min-w-[840px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                  <th className="px-3 py-2">Site UID / Village</th>
                  <th className="px-3 py-2">Habitat &amp; GPS Pin</th>
                  <th className="px-3 py-2">Vector &amp; Density</th>
                  <th className="px-3 py-2">Intervention</th>
                  <th className="px-3 py-2">Status &amp; Quick Update</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF1F5]">
                {sites.map((s) => (
                  <tr key={s.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-3 py-2.5">
                      <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                        {s.site_uid}
                      </div>
                      <div className="font-bold text-[#0F172A]">{s.village}</div>
                      <div className="text-[10.5px] text-[#64748B]">{s.block}</div>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-semibold text-[#0F172A]">{s.habitat_type}</div>
                      <a
                        href={`https://www.google.com/maps?q=${s.latitude},${s.longitude}`}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-0.5 inline-flex items-center gap-1 text-[10.5px] font-bold text-[#0369A1] hover:underline"
                      >
                        <MapPin className="h-3 w-3" />
                        {s.latitude.toFixed(4)}, {s.longitude.toFixed(4)}
                        <ExternalLink className="h-2.5 w-2.5" />
                      </a>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="italic font-semibold text-[#0F172A]">{s.vector_species}</div>
                      <span
                        className={`inline-block rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          DENSITY_BADGE[s.larval_density] || "bg-[#F1F5F9] text-[#334155]"
                        }`}
                      >
                        {s.larval_density} Density
                      </span>
                      {s.insecticide_susceptibility && (
                        <div className="mt-0.5 text-[10px] text-[#64748B]">
                          {s.insecticide_susceptibility}
                        </div>
                      )}
                    </td>
                    <td className="px-3 py-2.5">
                      <select
                        aria-label={`Intervention for ${s.site_uid}`}
                        value={s.intervention}
                        onChange={(e) =>
                          void handleUpdateSite(s, {
                            intervention: e.target.value as (typeof INTERVENTIONS)[number],
                          })
                        }
                        className="rounded border border-[#CBD5E1] bg-white px-2 py-1 text-[11px] font-semibold text-[#1B3A6B]"
                      >
                        {INTERVENTIONS.map((iv) => (
                          <option key={iv} value={iv}>
                            {iv}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`mb-1 inline-block rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                          s.status === "Cleared"
                            ? "bg-[#DCFCE7] text-[#15803D]"
                            : s.status === "Treated"
                              ? "bg-[#E0F2FE] text-[#0369A1]"
                              : "bg-[#FEE2E2] text-[#B91C1C]"
                        }`}
                      >
                        {s.status}
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {s.status !== "Treated" && s.status !== "Cleared" && (
                          <button
                            type="button"
                            onClick={() => void handleUpdateSite(s, { status: "Treated" })}
                            className="rounded bg-[#E0F2FE] px-2 py-0.5 text-[10.5px] font-bold text-[#0369A1] hover:bg-[#BAE6FD]"
                          >
                            Mark Treated
                          </button>
                        )}
                        {s.status !== "Cleared" && (
                          <button
                            type="button"
                            onClick={() => void handleUpdateSite(s, { status: "Cleared" })}
                            className="rounded bg-[#138808] px-2 py-0.5 text-[10.5px] font-bold text-white hover:bg-[#0F6B06]"
                          >
                            Mark Cleared
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {sites.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-3 py-6 text-center text-[#64748B]">
                      No entomological breeding sites match the selected filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* SUB-TAB 2: EXTENDED LOGISTICS & MANPOWER INDENTS */}
      {subTab === "indents" && (
        <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-[#1B3A6B]">
                Extended Logistics, Spray Equipment &amp; Manpower Indents ({indents.length})
              </h3>
              <p className="text-[11px] text-[#64748B]">
                IRS Insecticide, Spray Pumps/PPE, IEC/BCC, Lab/Transport &amp; Vacancies with DM&amp;HO / ITDA PO escalation
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Filter indents by category"
                value={indCategoryFilter}
                onChange={(e) => setIndCategoryFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Categories</option>
                {INDENT_CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <select
                aria-label="Filter indents by urgency"
                value={indUrgencyFilter}
                onChange={(e) => setIndUrgencyFilter(e.target.value)}
                className="rounded border border-[#B8C3D4] bg-white px-2 py-1 text-xs font-semibold text-[#1B3A6B]"
              >
                <option value="">All Urgencies</option>
                <option value="Normal">Normal</option>
                <option value="Urgent">Urgent</option>
                <option value="Critical">Critical</option>
              </select>
              <button
                type="button"
                onClick={() => setShowIndForm((s) => !s)}
                className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
              >
                <Plus className="h-3.5 w-3.5" />
                Raise Indent
              </button>
            </div>
          </div>

          {showIndForm && (
            <form
              onSubmit={handleCreateIndent}
              className="mb-4 grid grid-cols-1 gap-3 rounded border border-[#B8C3D4] bg-[#F8FAFC] p-3 text-xs sm:grid-cols-2 lg:grid-cols-4"
            >
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Category</label>
                <select
                  value={iCategory}
                  onChange={(e) =>
                    setICategory(e.target.value as (typeof INDENT_CATEGORIES)[number])
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  {INDENT_CATEGORIES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Item / Vacancy Name</label>
                <input
                  value={iItemName}
                  onChange={(e) => setIItemName(e.target.value)}
                  required
                  placeholder="e.g., Hand Compression Spray Pump"
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Block</label>
                <select
                  value={iBlock}
                  onChange={(e) => setIBlock(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  {ASR_BLOCKS.map((b) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">PHC</label>
                <input
                  value={iPhc}
                  onChange={(e) => setIPhc(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Current Qty</label>
                <input
                  type="number"
                  min={0}
                  value={iCurrQty}
                  onChange={(e) => setICurrQty(Number(e.target.value))}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Required Qty</label>
                <input
                  type="number"
                  min={1}
                  value={iReqQty}
                  onChange={(e) => setIReqQty(Number(e.target.value))}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Urgency</label>
                <select
                  value={iUrgency}
                  onChange={(e) =>
                    setIUrgency(e.target.value as "Normal" | "Urgent" | "Critical")
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  <option value="Normal">Normal</option>
                  <option value="Urgent">Urgent</option>
                  <option value="Critical">Critical</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block font-bold text-[#1B3A6B]">Escalate To</label>
                <select
                  value={iEscalatedTo}
                  onChange={(e) =>
                    setIEscalatedTo(e.target.value as "DM&HO" | "ITDA PO" | "DMO")
                  }
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                >
                  <option value="DM&HO">DM&amp;HO</option>
                  <option value="ITDA PO">ITDA PO</option>
                  <option value="DMO">DMO</option>
                </select>
              </div>
              <div className="sm:col-span-2 lg:col-span-3">
                <label className="mb-1 block font-bold text-[#1B3A6B]">Justification / Remarks</label>
                <input
                  value={iRemarks}
                  onChange={(e) => setIRemarks(e.target.value)}
                  className="w-full rounded border border-[#B8C3D4] bg-white px-2 py-1.5"
                />
              </div>
              <div className="flex items-end gap-2">
                <button
                  type="submit"
                  disabled={iBusy}
                  className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C]"
                >
                  <Save className="h-3.5 w-3.5" />
                  {iBusy ? "Saving..." : "Submit Indent"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowIndForm(false)}
                  className="rounded border border-[#B8C3D4] bg-white px-3 py-1.5 font-semibold text-[#475569]"
                >
                  Cancel
                </button>
              </div>
            </form>
          )}

          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                  <th className="px-3 py-2">Indent UID / Category</th>
                  <th className="px-3 py-2">Item &amp; PHC</th>
                  <th className="px-3 py-2">Qty (Curr / Req)</th>
                  <th className="px-3 py-2">Urgency &amp; Escalation</th>
                  <th className="px-3 py-2">Status &amp; Workflow</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF1F5]">
                {indents.map((ind) => (
                  <tr key={ind.id} className="hover:bg-[#F8FAFC]">
                    <td className="px-3 py-2.5">
                      <div className="font-mono text-[11px] font-bold text-[#1B3A6B]">
                        {ind.indent_uid}
                      </div>
                      <div className="text-[10.5px] font-semibold text-[#475569]">
                        {ind.category}
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-bold text-[#0F172A]">{ind.item_name}</div>
                      <div className="text-[10.5px] text-[#64748B]">
                        {ind.phc} • {ind.block}
                      </div>
                      {ind.remarks && (
                        <div className="mt-0.5 text-[10.5px] text-[#475569]">{ind.remarks}</div>
                      )}
                    </td>
                    <td className="px-3 py-2.5 font-semibold">
                      <span className="text-[#B91C1C]">{ind.current_qty}</span> /{" "}
                      <span className="text-[#1B3A6B]">{ind.required_qty}</span>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`mb-1 inline-block rounded px-2 py-0.5 text-[10px] font-extrabold ${
                          URGENCY_BADGE[ind.urgency] || "bg-[#F1F5F9] text-[#334155]"
                        }`}
                      >
                        {ind.urgency}
                      </span>
                      <div>
                        <select
                          aria-label={`Escalation authority for ${ind.indent_uid}`}
                          value={ind.escalated_to}
                          onChange={(e) =>
                            void handleUpdateIndent(ind, {
                              escalated_to: e.target.value as "DM&HO" | "ITDA PO" | "DMO",
                            })
                          }
                          className="rounded border border-[#CBD5E1] bg-white px-1.5 py-0.5 text-[10.5px] font-bold text-[#1B3A6B]"
                        >
                          <option value="DM&HO">DM&amp;HO</option>
                          <option value="ITDA PO">ITDA PO</option>
                          <option value="DMO">DMO</option>
                        </select>
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`mb-1 inline-block rounded-full px-2.5 py-0.5 text-[10.5px] font-bold ${
                          INDENT_STATUS_BADGE[ind.status] || "bg-[#F1F5F9] text-[#334155]"
                        }`}
                      >
                        {ind.status}
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {ind.status === "Pending" && (
                          <button
                            type="button"
                            onClick={() => void handleUpdateIndent(ind, { status: "Approved" })}
                            className="rounded bg-[#E0F2FE] px-2 py-0.5 text-[10.5px] font-bold text-[#0369A1] hover:bg-[#BAE6FD]"
                          >
                            Approve
                          </button>
                        )}
                        {ind.status !== "Dispatched" && (
                          <button
                            type="button"
                            onClick={() => void handleUpdateIndent(ind, { status: "Dispatched" })}
                            className="rounded bg-[#138808] px-2 py-0.5 text-[10.5px] font-bold text-white hover:bg-[#0F6B06]"
                          >
                            Mark Dispatched
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {indents.length === 0 && (
                  <tr>
                    <td colSpan={5} className="px-3 py-6 text-center text-[#64748B]">
                      No logistics or manpower indents found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* SUB-TAB 3: BILINGUAL EN/TE TRAINING HUB */}
      {subTab === "training" && training && (
        <div className="space-y-4">
          {/* Summary Strip */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
              <div className="text-[11px] font-semibold text-[#64748B]">Refresher Modules</div>
              <div className="mt-1 text-xl font-extrabold text-[#1B3A6B]">
                {training.summary.total_modules}
              </div>
              <div className="text-[10.5px] text-[#475569]">2025 NCVBDC Curriculum</div>
            </div>
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
              <div className="text-[11px] font-semibold text-[#64748B]">Total Completions</div>
              <div className="mt-1 text-xl font-extrabold text-[#0369A1]">
                {training.summary.total_completions}
              </div>
              <div className="text-[10.5px] text-[#475569]">District staff logged</div>
            </div>
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
              <div className="text-[11px] font-semibold text-[#64748B]">Certified Staff</div>
              <div className="mt-1 text-xl font-extrabold text-[#138808]">
                {training.summary.certified_count}
              </div>
              <div className="text-[10.5px] text-[#475569]">
                Pass threshold: {training.summary.passing_threshold_pct}%
              </div>
            </div>
            <div className="gov-card rounded border border-[#D0D7E2] bg-white p-3">
              <div className="text-[11px] font-semibold text-[#64748B]">Avg Quiz Score</div>
              <div className="mt-1 text-xl font-extrabold text-[#F7931E]">
                {training.summary.average_quiz_score_pct}%
              </div>
              <div className="text-[10.5px] text-[#475569]">Across completed modules</div>
            </div>
          </div>

          {quizSuccess && (
            <div className="rounded border-l-4 border-[#138808] bg-[#DCFCE7] p-3 text-xs font-bold text-[#15803D]">
              {quizSuccess}
            </div>
          )}

          {/* Language Toggle */}
          <div className="gov-card flex flex-wrap items-center justify-between gap-2 rounded border border-[#D0D7E2] bg-white p-3">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#1B3A6B]" />
              <span className="text-xs font-bold text-[#1B3A6B]">
                Bilingual ASHA &amp; MPHW 2025 Refresher Modules (English / తెలుగు)
              </span>
            </div>
            <div className="flex gap-1 text-[11px] font-bold">
              {(
                [
                  ["both", "EN + తెలుగు"],
                  ["en", "English Only"],
                  ["te", "తెలుగు Only"],
                ] as const
              ).map(([code, label]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setLangDisplay(code)}
                  className={`rounded px-2.5 py-1 ${
                    langDisplay === code
                      ? "bg-[#1B3A6B] text-white"
                      : "bg-[#F1F5F9] text-[#1B3A6B] hover:bg-[#E2E8F0]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* Module Cards */}
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {training.modules.map((mod) => (
              <div
                key={mod.module_code}
                className="gov-card flex flex-col justify-between rounded border border-[#D0D7E2] bg-white p-4 shadow-xs"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded bg-[#E8EEF7] px-2 py-0.5 font-mono text-[11px] font-extrabold text-[#1B3A6B]">
                      {mod.module_code}
                    </span>
                    <span className="text-[11px] font-semibold text-[#64748B]">
                      {mod.duration_mins} mins • {mod.target_roles}
                    </span>
                  </div>

                  {(langDisplay === "both" || langDisplay === "en") && (
                    <div className="mt-2">
                      <h4 className="text-sm font-bold text-[#0F172A]">{mod.title_en}</h4>
                      <p className="mt-1 text-xs leading-relaxed text-[#475569]">
                        {mod.summary_en}
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-[11.5px] text-[#1E293B]">
                        {mod.key_points_en.map((pt, idx) => (
                          <li key={idx}>{pt}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {(langDisplay === "both" || langDisplay === "te") && (
                    <div
                      className={`${
                        langDisplay === "both" ? "mt-3 border-t border-dashed border-[#CBD5E1] pt-2.5" : "mt-2"
                      }`}
                    >
                      <h4 className="text-sm font-bold text-[#1B3A6B]">{mod.title_te}</h4>
                      <p className="mt-1 text-xs leading-relaxed text-[#334155]">
                        {mod.summary_te}
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-[11.5px] text-[#1E293B]">
                        {mod.key_points_te.map((pt, idx) => (
                          <li key={idx}>{pt}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                <div className="mt-3 border-t border-[#E2E8F0] pt-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[10.5px] text-[#64748B]">Ref: {mod.guideline_ref}</span>
                    <button
                      type="button"
                      onClick={() =>
                        setActiveQuizModule(
                          activeQuizModule === mod.module_code ? null : mod.module_code
                        )
                      }
                      className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1 text-xs font-bold text-white hover:bg-[#0F6B06]"
                    >
                      <Award className="h-3.5 w-3.5" />
                      {activeQuizModule === mod.module_code
                        ? "Close Quiz Form"
                        : "Complete & Submit Quiz"}
                    </button>
                  </div>

                  {activeQuizModule === mod.module_code && (
                    <form
                      onSubmit={handleSubmitQuiz}
                      className="mt-3 grid grid-cols-1 gap-2 rounded border border-[#BBF7D0] bg-[#F0FDF4] p-3 text-xs sm:grid-cols-2"
                    >
                      <div>
                        <label className="mb-0.5 block font-bold text-[#15803D]">Staff Name</label>
                        <input
                          value={quizStaffName}
                          onChange={(e) => setQuizStaffName(e.target.value)}
                          required
                          className="w-full rounded border border-[#86EFAC] bg-white px-2 py-1"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block font-bold text-[#15803D]">Role</label>
                        <select
                          value={quizRole}
                          onChange={(e) => setQuizRole(e.target.value)}
                          className="w-full rounded border border-[#86EFAC] bg-white px-2 py-1"
                        >
                          <option value="asha">ASHA</option>
                          <option value="anm">ANM</option>
                          <option value="mphw">MPHW</option>
                          <option value="health_supervisor">Health Supervisor</option>
                          <option value="mts">MTS</option>
                          <option value="phc_mo">PHC Medical Officer</option>
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block font-bold text-[#15803D]">Block</label>
                        <select
                          value={quizBlock}
                          onChange={(e) => setQuizBlock(e.target.value)}
                          className="w-full rounded border border-[#86EFAC] bg-white px-2 py-1"
                        >
                          {ASR_BLOCKS.map((b) => (
                            <option key={b} value={b}>
                              {b}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="mb-0.5 block font-bold text-[#15803D]">
                          Quiz Score: {quizScore}%
                        </label>
                        <input
                          type="range"
                          min={0}
                          max={100}
                          value={quizScore}
                          onChange={(e) => setQuizScore(Number(e.target.value))}
                          className="w-full accent-[#138808]"
                        />
                      </div>
                      <div className="sm:col-span-2">
                        <button
                          type="submit"
                          disabled={quizBusy}
                          className="inline-flex items-center gap-1 rounded bg-[#1B3A6B] px-3 py-1.5 font-bold text-white hover:bg-[#12284C]"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          {quizBusy ? "Submitting..." : "Submit Certification Score"}
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Recent Completions Table */}
          <section className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-xs">
            <h3 className="mb-2.5 text-sm font-bold text-[#1B3A6B]">
              Recent Staff Certifications ({training.completions.length})
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[680px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b-2 border-[#D0D7E2] bg-[#F8FAFC] text-[11px] font-bold text-[#1B3A6B]">
                    <th className="px-3 py-2">Completion UID</th>
                    <th className="px-3 py-2">Staff Name &amp; Role</th>
                    <th className="px-3 py-2">Block</th>
                    <th className="px-3 py-2">Module</th>
                    <th className="px-3 py-2">Score &amp; Certification</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF1F5]">
                  {training.completions.map((c) => (
                    <tr key={c.id} className="hover:bg-[#F8FAFC]">
                      <td className="px-3 py-2 font-mono text-[11px] font-bold text-[#1B3A6B]">
                        {c.completion_uid}
                      </td>
                      <td className="px-3 py-2">
                        <div className="font-bold text-[#0F172A]">{c.staff_name}</div>
                        <div className="text-[10.5px] uppercase text-[#64748B]">{c.role}</div>
                      </td>
                      <td className="px-3 py-2">{c.block}</td>
                      <td className="px-3 py-2 font-mono font-bold text-[#1B3A6B]">
                        {c.module_code}
                      </td>
                      <td className="px-3 py-2">
                        <span className="mr-2 font-extrabold text-[#0F172A]">
                          {c.quiz_score_pct}%
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            c.certified
                              ? "bg-[#DCFCE7] text-[#15803D]"
                              : "bg-[#FEE2E2] text-[#B91C1C]"
                          }`}
                        >
                          {c.certified ? "Certified" : "Retake Needed"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
