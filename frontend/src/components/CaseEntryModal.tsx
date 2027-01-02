import { useEffect, useState } from "react";
import { AlertOctagon, ShieldCheck, X } from "lucide-react";
import { api, AuthSession, CDSSRecommendation } from "../api";

interface Props {
  open: boolean;
  session?: AuthSession | null;
  onClose: () => void;
  onCreated: () => void;
}

const STATES = [
  "Andhra Pradesh",
  "Odisha",
  "Jharkhand",
  "Chhattisgarh",
  "Assam",
  "Meghalaya",
  "Tripura",
  "Mizoram",
  "Maharashtra",
  "Madhya Pradesh",
];

const DISEASE_PRESETS: Record<
  string,
  {
    defaultTest: string;
    tests: { value: string; label: string }[];
    defaultSpecies: string;
    speciesOptions: { value: string; label: string }[];
    protocolNote: string;
  }
> = {
  Malaria: {
    defaultTest: "RDT",
    tests: [
      { value: "RDT", label: "Bivalent RDT (M1)" },
      { value: "Microscopy", label: "Light Microscopy Smear (M2)" },
    ],
    defaultSpecies: "P. falciparum",
    speciesOptions: [
      { value: "P. falciparum", label: "P. falciparum (Pf)" },
      { value: "P. vivax", label: "P. vivax (Pv)" },
      { value: "Mixed", label: "Mixed (Pf + Pv)" },
      { value: "Negative", label: "Negative (Suspect Only)" },
    ],
    protocolNote: "ICMR-NCVBDC Malaria CDSS active below.",
  },
  Dengue: {
    defaultTest: "NS1 ELISA",
    tests: [
      { value: "NS1 ELISA", label: "NS1 Antigen ELISA (Day 1–5)" },
      { value: "IgM ELISA", label: "Dengue IgM MAC-ELISA (>Day 5)" },
      { value: "RT-PCR", label: "DENV RT-PCR" },
      { value: "Clinical", label: "Clinical Suspect" },
    ],
    defaultSpecies: "DENV",
    speciesOptions: [
      { value: "DENV", label: "DENV (Dengue Virus)" },
      { value: "Negative", label: "Negative (Suspect Only)" },
    ],
    protocolNote:
      "NCVBDC Dengue Protocol: Paracetamol only for fever — STRICTLY AVOID NSAIDs/Aspirin/Ibuprofen. Monitor platelets, hematocrit & warning signs.",
  },
  Chikungunya: {
    defaultTest: "IgM ELISA",
    tests: [
      { value: "IgM ELISA", label: "Chikungunya IgM ELISA" },
      { value: "RT-PCR", label: "CHIKV RT-PCR" },
      { value: "Clinical", label: "Clinical Suspect" },
    ],
    defaultSpecies: "CHIKV",
    speciesOptions: [
      { value: "CHIKV", label: "CHIKV (Chikungunya Virus)" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "NCVBDC Chikungunya Protocol: Supportive care, hydration & Paracetamol until Dengue is ruled out; Friday Dry Day Aedes source reduction.",
  },
  "Yellow Fever": {
    defaultTest: "RT-PCR",
    tests: [
      { value: "RT-PCR", label: "Yellow Fever RT-PCR (NIV Pune)" },
      { value: "IgM ELISA", label: "IgM ELISA" },
      { value: "Clinical", label: "Clinical / Travel Suspect" },
    ],
    defaultSpecies: "Clinical",
    speciesOptions: [
      { value: "Clinical", label: "Clinical / Suspected YF" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "MoHFW / IHR Protocol: Immediate isolation under mosquito-proof net, verify international travel & 10-day YF vaccination certificate, notify IDSP/DMO.",
  },
  "Japanese Encephalitis (JE/AES)": {
    defaultTest: "IgM ELISA",
    tests: [
      { value: "IgM ELISA", label: "CSF / Serum JE IgM ELISA" },
      { value: "RT-PCR", label: "JEV RT-PCR" },
      { value: "Clinical", label: "Acute Encephalitis Syndrome (AES)" },
    ],
    defaultSpecies: "JEV",
    speciesOptions: [
      { value: "JEV", label: "JEV (Japanese Encephalitis Virus)" },
      { value: "Clinical", label: "Clinical AES" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "NCVBDC JE/AES Protocol: Urgent referral to ICU/District Hospital for airway, seizure & ICP management; notify DMO for Culex fogging & UIP vaccination review.",
  },
  "Lymphatic Filariasis": {
    defaultTest: "Night Blood Smear",
    tests: [
      { value: "Night Blood Smear", label: "Night Blood Smear (8 PM – 12 AM)" },
      { value: "RDT", label: "FTS / Antigen RDT" },
      { value: "Clinical", label: "Clinical (Lymphedema / Hydrocele)" },
    ],
    defaultSpecies: "W. bancrofti",
    speciesOptions: [
      { value: "W. bancrofti", label: "Wuchereria bancrofti" },
      { value: "Clinical", label: "Clinical MMDP Case" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "NCVBDC Filariasis Protocol: Enrol for DEC + Albendazole (or IDA) MDA and MMDP home-based limb hygiene / hydrocele surgery referral.",
  },
  "Kala-Azar": {
    defaultTest: "rK39 RDT",
    tests: [
      { value: "rK39 RDT", label: "rK39 Rapid Diagnostic Test" },
      { value: "Microscopy", label: "Splenic / Bone Marrow Aspirate" },
      { value: "Clinical", label: "Clinical (>2w Fever + Splenomegaly)" },
    ],
    defaultSpecies: "L. donovani",
    speciesOptions: [
      { value: "L. donovani", label: "Leishmania donovani" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "NCVBDC Kala-Azar Protocol: Single-dose IV Liposomal Amphotericin B (L-AmB 10 mg/kg) at designated CHC/DH + sandfly IRS & PKDL follow-up.",
  },
  Zika: {
    defaultTest: "RT-PCR",
    tests: [
      { value: "RT-PCR", label: "ZIKV RT-PCR (ICMR-VRDL)" },
      { value: "IgM ELISA", label: "Zika IgM ELISA" },
      { value: "Clinical", label: "Clinical Suspect" },
    ],
    defaultSpecies: "ZIKV",
    speciesOptions: [
      { value: "ZIKV", label: "ZIKV (Zika Virus)" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "ICMR Zika Protocol: Supportive care, strict Aedes bite prevention, and mandatory ANC ultrasound monitoring if pregnant (microcephaly surveillance).",
  },
  "Diarrhea (ADD)": {
    defaultTest: "Stool/Clinical",
    tests: [
      { value: "Stool/Clinical", label: "Stool Hanging Drop / Culture & Clinical" },
      { value: "RDT", label: "Cholera RDT" },
      { value: "Clinical", label: "Clinical Dehydration (Plan A/B/C)" },
    ],
    defaultSpecies: "ADD/Vibrio",
    speciesOptions: [
      { value: "ADD/Vibrio", label: "ADD / Suspected Vibrio cholerae" },
      { value: "Clinical", label: "Acute Diarrhoeal Disease (Clinical)" },
      { value: "Negative", label: "Negative" },
    ],
    protocolNote:
      "ICMR-NICED / IDSP Stop Diarrhoea Protocol: Low-osmolarity ORS + Zinc (20 mg/day x 14d; 10 mg if <6m), IV Ringer's Lactate for Plan C severe dehydration, and village water chlorination.",
  },
};

const DISEASE_NAMES = Object.keys(DISEASE_PRESETS);

export function CaseEntryModal({ open, session, onClose, onCreated }: Props) {
  const [form, setForm] = useState({
    abha_id: "91-2814-6620-9910",
    patient_name: "",
    age_years: 26,
    weight_kg: 55,
    sex: "Male",
    pregnant: false,
    pregnancy_trimester: 0,
    g6pd_deficient: false,
    severe_danger_signs: false,
    state: "Andhra Pradesh",
    district: "Alluri Sitharama Raju",
    block: session?.block && !session.block.startsWith("All Blocks") ? session.block : "Paderu",
    village: "Chintalaveedhi",
    latitude: 18.084,
    longitude: 82.663,
    dpdp_consent_given: true,
    disease_type: "Malaria",
    test_type: "RDT",
    species: "P. falciparum",
    case_classification: "Indigenous",
    reported_by: session?.user_name ?? "ASR District Launch Portal",
  });

  useEffect(() => {
    if (session) {
      setForm((f) => ({
        ...f,
        block:
          session.block && !session.block.startsWith("All Blocks")
            ? session.block
            : f.block.startsWith("All Blocks")
              ? "Paderu"
              : f.block,
        reported_by: session.user_name,
      }));
    }
  }, [session]);

  const [cdss, setCdss] = useState<CDSSRecommendation | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const activePreset = DISEASE_PRESETS[form.disease_type] ?? DISEASE_PRESETS.Malaria;
  const isMalaria = form.disease_type === "Malaria";

  const handleDiseaseChange = (nextDisease: string) => {
    const preset = DISEASE_PRESETS[nextDisease] ?? DISEASE_PRESETS.Malaria;
    setForm((f) => ({
      ...f,
      disease_type: nextDisease,
      test_type: preset.defaultTest,
      species: preset.defaultSpecies,
    }));
  };

  useEffect(() => {
    if (!open || !isMalaria) {
      setCdss(null);
      return;
    }
    let active = true;
    api
      .previewCdss({
        age_years: Number(form.age_years),
        weight_kg: Number(form.weight_kg),
        pregnant: form.pregnant,
        pregnancy_trimester: Number(form.pregnancy_trimester),
        g6pd_deficient: form.g6pd_deficient,
        severe_danger_signs: form.severe_danger_signs,
        state: form.state,
        species: form.species,
      })
      .then((res) => {
        if (active) setCdss(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [
    open,
    isMalaria,
    form.age_years,
    form.weight_kg,
    form.pregnant,
    form.pregnancy_trimester,
    form.g6pd_deficient,
    form.severe_danger_signs,
    form.state,
    form.species,
  ]);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!form.dpdp_consent_given) {
      setError("DPDP Act 2023 patient consent is mandatory before logging clinical data.");
      return;
    }
    setSubmitting(true);
    try {
      await api.createCase(form);
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save case");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="case-modal-title"
      className="fixed inset-0 z-[1300] flex items-center justify-center bg-black/60 p-3 sm:p-4"
    >
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded border border-[#94A3B8] bg-white shadow-xl">
        <div className="flex shrink-0 items-center justify-between gap-2 border-b border-[#CBD5E1] bg-[#1B3A6B] px-5 py-3 text-white">
          <h2 id="case-modal-title" className="min-w-0 text-base font-bold">
            Log Vector-Borne / Febrile Case (IHIP M1/M2 &amp; NCVBDC/IDSP CDSS)
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="shrink-0 rounded p-1 hover:bg-white/15"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="min-h-0 flex-1 space-y-4 overflow-y-auto p-5 text-sm">
          {/* Disease / Syndrome Selector */}
          <div className="rounded border border-[#CBD5E1] bg-[#EEF3FA] p-3">
            <label htmlFor="disease-type" className="block text-xs font-bold text-[#1B3A6B]">
              Disease / Syndrome (NCVBDC &amp; IDSP Surveillance)
            </label>
            <select
              id="disease-type"
              value={form.disease_type}
              onChange={(e) => handleDiseaseChange(e.target.value)}
              className="mt-1 w-full rounded border border-[#94A3B8] bg-white px-2.5 py-1.5 text-sm font-bold text-[#1B3A6B]"
            >
              {DISEASE_NAMES.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="abha" className="block text-xs font-semibold text-[#334155]">
                ABHA Health ID (14-digit)
              </label>
              <input
                id="abha"
                required
                value={form.abha_id}
                onChange={(e) => setForm({ ...form, abha_id: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2.5 py-1.5"
              />
            </div>
            <div>
              <label htmlFor="pname" className="block text-xs font-semibold text-[#334155]">
                Patient Full Name
              </label>
              <input
                id="pname"
                required
                placeholder="e.g. Suresh Majhi"
                value={form.patient_name}
                onChange={(e) => setForm({ ...form, patient_name: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2.5 py-1.5"
              />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label htmlFor="age" className="block text-xs font-semibold text-[#334155]">
                  Age (y)
                </label>
                <input
                  id="age"
                  type="number"
                  step="0.5"
                  min={0}
                  value={form.age_years}
                  onChange={(e) => setForm({ ...form, age_years: Number(e.target.value) })}
                  className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
                />
              </div>
              <div>
                <label htmlFor="wt" className="block text-xs font-semibold text-[#334155]">
                  Wt (kg)
                </label>
                <input
                  id="wt"
                  type="number"
                  min={2}
                  value={form.weight_kg}
                  onChange={(e) => setForm({ ...form, weight_kg: Number(e.target.value) })}
                  className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
                />
              </div>
              <div>
                <label htmlFor="sex" className="block text-xs font-semibold text-[#334155]">
                  Sex
                </label>
                <select
                  id="sex"
                  value={form.sex}
                  onChange={(e) => setForm({ ...form, sex: e.target.value })}
                  className="mt-1 w-full rounded border border-[#94A3B8] px-1.5 py-1.5"
                >
                  <option>Male</option>
                  <option>Female</option>
                  <option>Other</option>
                </select>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <div>
              <label htmlFor="state" className="block text-xs font-semibold text-[#334155]">
                State (ACT Geo-Fence)
              </label>
              <select
                id="state"
                value={form.state}
                onChange={(e) => setForm({ ...form, state: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              >
                {STATES.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="dist" className="block text-xs font-semibold text-[#334155]">
                District
              </label>
              <input
                id="dist"
                required
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              />
            </div>
            <div>
              <label htmlFor="blk" className="block text-xs font-semibold text-[#334155]">
                Block
              </label>
              <input
                id="blk"
                required
                value={form.block}
                onChange={(e) => setForm({ ...form, block: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              />
            </div>
            <div>
              <label htmlFor="vil" className="block text-xs font-semibold text-[#334155]">
                Village
              </label>
              <input
                id="vil"
                required
                value={form.village}
                onChange={(e) => setForm({ ...form, village: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="testtype" className="block text-xs font-semibold text-[#334155]">
                Diagnostic Modality (EDCT)
              </label>
              <select
                id="testtype"
                value={form.test_type}
                onChange={(e) => setForm({ ...form, test_type: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              >
                {activePreset.tests.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="species" className="block text-xs font-semibold text-[#334155]">
                {isMalaria ? "Parasite Species Result" : "Pathogen / Confirmation Result"}
              </label>
              <select
                id="species"
                value={form.species}
                onChange={(e) => setForm({ ...form, species: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              >
                {activePreset.speciesOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="cls" className="block text-xs font-semibold text-[#334155]">
                1-3-7 Case Classification
              </label>
              <select
                id="cls"
                value={form.case_classification}
                onChange={(e) => setForm({ ...form, case_classification: e.target.value })}
                className="mt-1 w-full rounded border border-[#94A3B8] px-2 py-1.5"
              >
                <option value="Indigenous">Indigenous</option>
                <option value="Imported">Imported (Interstate / Cross-Border)</option>
                <option value="Relapse">Relapse</option>
              </select>
            </div>
          </div>

          {/* Contraindications & Severe Flags */}
          <div className="flex flex-wrap items-center gap-4 rounded border border-[#CBD5E1] bg-[#F8FAFC] p-3 text-xs font-medium">
            <label className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={form.pregnant}
                onChange={(e) =>
                  setForm({
                    ...form,
                    pregnant: e.target.checked,
                    pregnancy_trimester: e.target.checked ? 1 : 0,
                  })
                }
              />
              Pregnant Woman
            </label>
            {form.pregnant && (
              <select
                aria-label="Pregnancy Trimester"
                value={form.pregnancy_trimester}
                onChange={(e) => setForm({ ...form, pregnancy_trimester: Number(e.target.value) })}
                className="rounded border border-[#94A3B8] bg-white px-2 py-1"
              >
                <option value={1}>1st Trimester (Quinine)</option>
                <option value={2}>2nd Trimester (ACT)</option>
                <option value={3}>3rd Trimester (ACT)</option>
              </select>
            )}
            <label className="flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={form.g6pd_deficient}
                onChange={(e) => setForm({ ...form, g6pd_deficient: e.target.checked })}
              />
              G6PD Deficient
            </label>
            <label className="flex items-center gap-1.5 text-[#BA1A1A]">
              <input
                type="checkbox"
                checked={form.severe_danger_signs}
                onChange={(e) => setForm({ ...form, severe_danger_signs: e.target.checked })}
              />
              Severe Malaria Danger Signs (Convulsions / Altered Sensorium / Severe Anemia)
            </label>
          </div>

          {/* Live ICMR CDSS Preview (Malaria) or NCVBDC/IDSP Protocol Banner (Other Diseases) */}
          {isMalaria && cdss ? (
            <div
              className={`rounded border p-3 ${
                cdss.is_emergency_referral || cdss.primaquine_blocked
                  ? "border-[#FCA5A5] bg-[#FEF2F2]"
                  : "border-[#86EFAC] bg-[#F0FDF4]"
              }`}
            >
              <div className="flex items-center gap-2 font-bold text-[#0F172A]">
                {cdss.is_emergency_referral || cdss.primaquine_blocked ? (
                  <AlertOctagon className="h-4 w-4 text-[#BA1A1A]" />
                ) : (
                  <ShieldCheck className="h-4 w-4 text-[#146C43]" />
                )}
                <span>ICMR-NCVBDC CDSS Recommendation: {cdss.regimen_name}</span>
              </div>
              <p className="mt-1 text-xs text-[#334155]">{cdss.regimen_notes}</p>
              {cdss.primaquine_blocked && (
                <p className="mt-1 text-xs font-bold text-[#BA1A1A]">
                  Guardrail Active: {cdss.primaquine_block_reason}
                </p>
              )}
            </div>
          ) : !isMalaria ? (
            <div className="rounded border border-[#93C5FD] bg-[#EFF6FF] p-3">
              <div className="flex items-center gap-2 font-bold text-[#1B3A6B]">
                <ShieldCheck className="h-4 w-4 text-[#1B3A6B]" />
                <span>NCVBDC / IDSP Protocol — {form.disease_type}</span>
              </div>
              <p className="mt-1 text-xs text-[#1E293B]">{activePreset.protocolNote}</p>
            </div>
          ) : null}

          <label className="flex items-start gap-2 text-xs text-[#334155]">
            <input
              type="checkbox"
              checked={form.dpdp_consent_given}
              onChange={(e) => setForm({ ...form, dpdp_consent_given: e.target.checked })}
              className="mt-0.5"
            />
            <span>
              <strong>DPDP Act 2023 Consent:</strong> Patient/guardian informed in regional language
              regarding ABHA linking, IHIP-NCVBDC public health reporting, and household GIS
              surveillance.
            </span>
          </label>

          {error && <div className="rounded bg-[#FEF2F2] p-2 text-xs text-[#BA1A1A]">{error}</div>}

          <div className="flex justify-end gap-2 border-t border-[#E2E8F0] pt-3">
            <button
              type="button"
              onClick={onClose}
              className="rounded border border-[#94A3B8] px-4 py-1.5 text-xs font-semibold text-[#334155]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded bg-[#1B3A6B] px-4 py-1.5 text-xs font-semibold text-white hover:bg-[#12284C] disabled:opacity-50"
            >
              {submitting ? "Saving & Syncing to IHIP..." : "Save Case & Trigger IHIP Sync"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
