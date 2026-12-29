import { useEffect, useState } from "react";
import { LogOut, Menu, Moon, Plus, Sun, X } from "lucide-react";
import { api, AuthSession, IhipSummary } from "./api";
import {
  detectPriorityLanguage,
  dict,
  orderedLanguages,
  toUiLang,
} from "./i18n";
import { GisFociView } from "./components/GisFociView";
import { IhipQueueView } from "./components/IhipQueueView";
import { StockVectorView } from "./components/StockVectorView";
import { HazardsView } from "./components/HazardsView";
import { ComplianceView } from "./components/ComplianceView";
import { CaseEntryModal } from "./components/CaseEntryModal";
import { LoginView } from "./components/LoginView";
import { CitizenPortalView } from "./components/CitizenPortalView";
import { RagChatbot } from "./components/RagChatbot";

type NavTab = "gis" | "ihip" | "stock" | "hazards" | "compliance";

/** Prefix Medical Cross Shield Logo for NCVBDC / MoHFW */
function MedicalShieldLogo({ className = "h-12 w-12" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <path
        d="M32 4 L56 12 V30 C56 45 45 55 32 60 C19 55 8 45 8 30 V12 Z"
        fill="#1B3A6B"
        stroke="#F7931E"
        strokeWidth="3"
      />
      <rect x="27" y="16" width="10" height="30" rx="2" fill="#FFFFFF" />
      <rect x="17" y="26" width="30" height="10" rx="2" fill="#FFFFFF" />
      <circle cx="32" cy="31" r="3" fill="#138808" />
    </svg>
  );
}

/** Ashoka Chakra (24 spokes) — civic identity mark */
function Chakra({ className = "h-14 w-14" }: { className?: string }) {
  return (
    <svg viewBox="0 0 100 100" className={className} aria-hidden="true">
      <circle cx="50" cy="50" r="46" fill="none" stroke="#1B3A6B" strokeWidth="5" />
      <circle cx="50" cy="50" r="7" fill="#1B3A6B" />
      {Array.from({ length: 24 }).map((_, i) => {
        const a = (i * 15 * Math.PI) / 180;
        return (
          <line
            key={i}
            x1={50 + 7 * Math.cos(a)}
            y1={50 + 7 * Math.sin(a)}
            x2={50 + 43 * Math.cos(a)}
            y2={50 + 43 * Math.sin(a)}
            stroke="#1B3A6B"
            strokeWidth="2"
          />
        );
      })}
    </svg>
  );
}

const TICKER = [
  "ASR District declared launch district for the Malaria Elimination Digital Platform (Phase-1).",
  "Sunday Dry Day drive in Paderu, Chintapalli & Araku Valley Mandals — every Sunday, 8 AM.",
  "Free Bivalent RDT available at all Sub-Centres, PHCs and with Village ASHAs.",
  "LLIN distribution camp: Rampachodavaram & Maredumilli — contact your ANM.",
  "Fever? Call 104 (AP Health Helpline) or 108 (Emergency) — 24×7, toll-free.",
];

export function App() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [langCode, setLangCode] = useState<string>(() => localStorage.getItem("mm_lang") || "te");
  const [langManual, setLangManual] = useState<boolean>(() => localStorage.getItem("mm_lang_manual") === "1");
  const [priorityLang, setPriorityLang] = useState<{ code: string; reason: string }>({
    code: "te",
    reason: "Default · Telugu (AP/ASR)",
  });
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    localStorage.getItem("mm_theme") === "dark" ? "dark" : "light"
  );
  const [scope, setScope] = useState<"asr" | "india">("asr");
  const [activeTab, setActiveTab] = useState<NavTab>("gis");
  const [summary, setSummary] = useState<IhipSummary | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const selectedDistrict = scope === "asr" ? "Alluri Sitharama Raju" : undefined;
  const uiLang = toUiLang(langCode);
  const t = dict[uiLang];
  const isOfficer = !!session && session.role !== "citizen";
  const orderedLangs = orderedLanguages(priorityLang.code);

  const updateGovIdHint = (govId?: string, district?: string) => {
    const detected = detectPriorityLanguage(govId, district);
    setPriorityLang(detected);
    if (!langManual) {
      setLangCode(detected.code);
      localStorage.setItem("mm_lang", detected.code);
    }
  };

  const handleLogin = (newSession: AuthSession) => {
    setSession(newSession);
    updateGovIdHint(newSession.identifier, newSession.district);
    setScope(newSession.default_scope);
    setActiveTab(newSession.role === "anm" || newSession.role === "phc_mo" ? "ihip" : "gis");
    setMobileNavOpen(false);
    window.scrollTo({ top: 0 });
  };

  const refreshSummary = async () => {
    try {
      setSummary(await api.getIhipSummary(selectedDistrict));
    } catch {
      // backend may still be starting
    }
  };

  useEffect(() => {
    refreshSummary();
  }, [scope]);

  useEffect(() => {
    document.documentElement.lang = langCode;
  }, [langCode]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark-theme", theme === "dark");
    localStorage.setItem("mm_theme", theme);
  }, [theme]);

  const scrollTo = (id: string) =>
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  const publicMenu: [string, string][] = [
    ["Home", "top"],
    ["About Programme", "about"],
    ["Prevention (IEC)", "iec"],
    ["Guidelines & Circulars", "guidelines"],
    ["Helpline", "helpline"],
    ["Important Links", "links"],
  ];

  const officerMenu: [NavTab, string][] = [
    ["gis", t.navGis],
    ["ihip", t.navIhip],
    ["stock", t.navStock],
    ["hazards", t.navHazards],
    ["compliance", t.navCompliance],
  ];

  return (
    <div id="top" className="flex min-h-screen flex-col overflow-x-clip bg-[#EEF1F5]">
      {/* Compact Sticky Top Utility & Navigation Bar (~72px total height) */}
      <div className="sticky top-0 z-[1100] shadow-md">
        <div className="tricolor-bar w-full" aria-hidden="true" />

        {/* GoI utility bar — Language selector only */}
        <div className="bg-[#12284C] px-3 py-0.5 text-[11px] text-white">
          <div className="mx-auto flex max-w-[1320px] items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2 truncate">
              <span className="truncate font-semibold">भारत सरकार | Govt. of India</span>
              <span className="hidden text-[#7F93B5] sm:inline">|</span>
              <span className="hidden truncate sm:inline">आंध्र प्रदेश सरकार | Govt. of Andhra Pradesh</span>
            </div>
            <div className="flex shrink-0 items-center gap-1.5">
              <label htmlFor="lang-select" className="hidden text-[10px] text-[#C9D3E3] sm:inline">
                Language:
              </label>
              <select
                id="lang-select"
                aria-label="Select language"
                title={priorityLang.reason}
                value={langCode}
                onChange={(e) => {
                  setLangCode(e.target.value);
                  setLangManual(true);
                  localStorage.setItem("mm_lang", e.target.value);
                  localStorage.setItem("mm_lang_manual", "1");
                }}
                className="max-w-[175px] rounded-sm bg-white px-1.5 py-0.5 text-[11px] font-semibold text-[#12284C]"
              >
                {orderedLangs.map((l, idx) => (
                  <option key={l.code} value={l.code}>
                    {idx === 0 ? `★ ${l.nativeName} (${l.englishName}) · 1st` : `${l.nativeName} (${l.englishName})`}
                  </option>
                ))}
              </select>
              <button
                type="button"
                aria-label={theme === "dark" ? "Switch to Light Theme" : "Switch to Dark Theme"}
                title={theme === "dark" ? "Light theme" : "Dark theme"}
                onClick={() => setTheme((prev) => (prev === "dark" ? "light" : "dark"))}
                className="inline-flex items-center justify-center rounded-sm bg-white/15 p-1 text-white hover:bg-white/25"
              >
                {theme === "dark" ? <Sun className="h-3.5 w-3.5 text-[#F7931E]" /> : <Moon className="h-3.5 w-3.5" />}
              </button>
            </div>
          </div>
        </div>

        {/* Compact Primary menu bar (Desktop single-row + Android mobile hamburger) */}
        <nav aria-label="Primary Navigation" className="border-b-[3px] border-[#F7931E] bg-[#1B3A6B]">
          {/* Desktop / Tablet >= md */}
          <div className="mx-auto hidden max-w-[1320px] items-center justify-between gap-2 px-3 md:flex">
            <div className="flex shrink-0 items-center gap-2 py-1.5 text-white">
              <MedicalShieldLogo className="h-6 w-6 shrink-0" />
              <span className="whitespace-nowrap text-[12px] font-bold tracking-wide text-[#F7931E]">
                NCVBDC • ASR
              </span>
            </div>

            <div className="flex items-stretch overflow-x-auto">
              {isOfficer
                ? officerMenu.map(([key, label]) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setActiveTab(key)}
                      className={`whitespace-nowrap px-3 py-2 text-[12px] font-semibold text-white transition-colors ${
                        activeTab === key ? "bg-[#F7931E]" : "hover:bg-[#12284C]"
                      }`}
                    >
                      {label}
                    </button>
                  ))
                : session
                  ? [
                      <span
                        key="hc"
                        className="whitespace-nowrap bg-[#F7931E] px-3 py-2 text-[12px] font-semibold text-white"
                      >
                        My ABHA Malaria Health Card
                      </span>,
                    ]
                  : publicMenu.map(([label, id], i) => (
                      <button
                        key={id}
                        type="button"
                        onClick={() =>
                          id === "top" ? window.scrollTo({ top: 0, behavior: "smooth" }) : scrollTo(id)
                        }
                        className={`whitespace-nowrap px-3 py-2 text-[12px] font-semibold text-white transition-colors ${
                          i === 0 ? "bg-[#F7931E]" : "hover:bg-[#12284C]"
                        }`}
                      >
                        {label}
                      </button>
                    ))}
            </div>

            {session && (
              <button
                type="button"
                onClick={() => {
                  setSession(null);
                  setMobileNavOpen(false);
                }}
                className="inline-flex shrink-0 items-center gap-1 rounded-sm bg-[#C62828] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#A61F1F]"
              >
                <LogOut className="h-3 w-3" /> Logout
              </button>
            )}
          </div>

          {/* Android / Mobile < md */}
          <div className="flex h-11 items-center justify-between px-3 md:hidden">
            <div className="flex min-w-0 items-center gap-2 text-white">
              <MedicalShieldLogo className="h-6 w-6 shrink-0" />
              <span className="truncate text-[13px] font-bold">NCVBDC • ASR Portal</span>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              {session && (
                <button
                  type="button"
                  onClick={() => {
                    setSession(null);
                    setMobileNavOpen(false);
                  }}
                  className="inline-flex items-center gap-1 rounded-sm bg-[#C62828] px-2 py-1 text-[11px] font-bold text-white"
                >
                  <LogOut className="h-3 w-3" /> Logout
                </button>
              )}
              <button
                type="button"
                aria-label="Toggle navigation menu"
                aria-expanded={mobileNavOpen}
                onClick={() => setMobileNavOpen((o) => !o)}
                className="rounded p-1.5 text-white hover:bg-[#12284C]"
              >
                {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </button>
            </div>
          </div>

          {mobileNavOpen && (
            <div className="space-y-1 border-t border-white/15 bg-[#12284C] px-3 py-2 md:hidden">
              {isOfficer ? (
                officerMenu.map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => {
                      setActiveTab(key);
                      setMobileNavOpen(false);
                    }}
                    className={`block w-full rounded px-3 py-2 text-left text-[13px] font-semibold text-white ${
                      activeTab === key ? "bg-[#F7931E]" : "hover:bg-[#1B3A6B]"
                    }`}
                  >
                    {label}
                  </button>
                ))
              ) : session ? (
                <div className="rounded bg-[#F7931E] px-3 py-2 text-[13px] font-semibold text-white">
                  My ABHA Malaria Health Card
                </div>
              ) : (
                publicMenu.map(([label, id], i) => (
                  <button
                    key={id}
                    type="button"
                    onClick={() => {
                      setMobileNavOpen(false);
                      if (id === "top") window.scrollTo({ top: 0, behavior: "smooth" });
                      else scrollTo(id);
                    }}
                    className={`block w-full rounded px-3 py-2 text-left text-[13px] font-semibold text-white ${
                      i === 0 ? "bg-[#F7931E]" : "hover:bg-[#1B3A6B]"
                    }`}
                  >
                    {label}
                  </button>
                ))
              )}
            </div>
          )}
        </nav>
      </div>

      {/* Ministry identity header (scrolls naturally, compact on mobile) */}
      <header className="border-b border-[#D0D7E2] bg-white px-3 py-2 sm:px-4">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2.5 sm:gap-3">
            <MedicalShieldLogo className="h-9 w-9 shrink-0 sm:h-11 sm:w-11" />
            <div className="flex shrink-0 flex-col items-center">
              <Chakra className="h-9 w-9 sm:h-11 sm:w-11" />
              <span className="mt-0.5 text-[8px] font-semibold text-[#1B3A6B] sm:text-[9px]">सत्यमेव जयते</span>
            </div>
            <div className="h-10 w-px shrink-0 bg-[#D0D7E2]" />
            <div className="min-w-0">
              <div className="truncate text-[10px] font-semibold text-[#5A6B85] sm:text-[11px]">
                स्वास्थ्य एवं परिवार कल्याण मंत्रालय | Ministry of Health &amp; Family Welfare
              </div>
              <div className="hidden text-[13px] font-bold leading-tight text-[#8E1B1B] sm:block">
                राष्ट्रीय वेक्टर जनित रोग नियंत्रण केंद्र
              </div>
              <h1 className="truncate text-[14px] font-bold leading-tight text-[#1B3A6B] sm:text-[19px]">
                {t.ncvbdc}
              </h1>
              <div className="truncate text-[10px] font-medium text-[#B35900] sm:text-[11px]">
                Malaria Elimination Portal — Alluri Sitharama Raju (ASR) District, AP
              </div>
            </div>
          </div>

          <div className="hidden items-center gap-2 md:flex">
            {[
              ["MoHFW", "bg-[#1B3A6B]"],
              ["NCVBDC", "bg-[#8E1B1B]"],
              ["ICMR", "bg-[#0E7C86]"],
              ["ABDM", "bg-[#F7931E]"],
              ["AP Govt", "bg-[#138808]"],
            ].map(([label, bg]) => (
              <div key={label} className="flex flex-col items-center">
                <div
                  className={`flex h-9 w-9 items-center justify-center rounded-full border-2 border-white text-[8px] font-extrabold text-white shadow ${bg}`}
                >
                  {label}
                </div>
              </div>
            ))}
            <div className="ml-2 hidden border-l-4 border-[#F7931E] pl-2 lg:block">
              <div className="text-[12px] font-extrabold text-[#138808]">मलेरिया मुक्त भारत</div>
              <div className="text-[11px] font-bold text-[#1B3A6B]">Malaria-Mukt Bharat 2030</div>
            </div>
          </div>
        </div>
      </header>

      {/* What's New ticker */}
      <div className="flex items-stretch border-b border-[#D0D7E2] bg-[#FFF8E7]">
        <div className="flex shrink-0 items-center bg-[#C62828] px-3 text-[12px] font-bold uppercase text-white">
          What's New
        </div>
        <div className="marquee flex-1 py-1.5 text-[13px] text-[#5A3A00]">
          <div className="marquee-inner">
            {[...TICKER, ...TICKER].map((msg, i) => (
              <span key={i} className="mr-10">
                <span className="mr-2 text-[#C62828]">●</span>
                {msg}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Signed-in welcome strip */}
      {session && (
        <div className="border-b border-[#D0D7E2] bg-white px-4 py-2">
          <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-3 text-[13px]">
            <div>
              <span className="text-[#5A6B85]">Welcome, </span>
              <strong className="text-[#1B3A6B]">{session.user_name}</strong>
              <span className="ml-2 rounded-sm bg-[#E8EEF7] px-2 py-0.5 text-[11px] font-bold text-[#1B3A6B]">
                Level {session.level} • {session.role_title}
              </span>
              <span className="ml-2 text-[12px] text-[#5A6B85]">Jurisdiction: {session.sub_center}</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {isOfficer && (
                <>
                  <label className="text-[12px] font-semibold text-[#5A6B85]" htmlFor="scope-select">
                    View:
                  </label>
                  <select
                    id="scope-select"
                    value={scope}
                    onChange={(e) => setScope(e.target.value as "asr" | "india")}
                    className="rounded-sm border border-[#B8C3D4] bg-white px-2 py-1 text-[12px] font-semibold text-[#1B3A6B]"
                  >
                    <option value="asr">ASR District (Launch)</option>
                    <option value="india">All-India NCVBDC</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => setModalOpen(true)}
                    className="inline-flex items-center gap-1 rounded-sm bg-[#138808] px-3 py-1.5 text-[12px] font-bold text-white hover:bg-[#0F6B06]"
                  >
                    <Plus className="h-3.5 w-3.5" /> New Fever Case (EDCT)
                  </button>
                </>
              )}
              <button
                type="button"
                onClick={() => setSession(null)}
                className="inline-flex items-center gap-1 rounded-sm bg-[#C62828] px-3 py-1.5 text-[12px] font-bold text-white hover:bg-[#A61F1F]"
              >
                <LogOut className="h-3.5 w-3.5" /> Logout
              </button>
            </div>
          </div>
        </div>
      )}

      <main id="main-content" className="mx-auto w-full max-w-[1320px] flex-1 px-4 pt-5 pb-24 sm:pb-5">
        {!session ? (
          <LoginView lang={uiLang} onLogin={handleLogin} onGovIdChange={(id) => updateGovIdHint(id)} />
        ) : session.role === "citizen" ? (
          <CitizenPortalView session={session} />
        ) : (
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:gap-5">
            {/* Compact Mobile / Tablet Officer Controls */}
            <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#B8C3D4] bg-white p-2.5 text-[12px] shadow-sm lg:hidden">
              <div className="flex items-center gap-2">
                <label className="font-bold text-[#5A6B85]" htmlFor="mobile-scope">
                  Scope:
                </label>
                <select
                  id="mobile-scope"
                  value={scope}
                  onChange={(e) => setScope(e.target.value as "asr" | "india")}
                  className="rounded-sm border border-[#B8C3D4] bg-white px-2 py-1 font-semibold text-[#1B3A6B]"
                >
                  <option value="asr">ASR District</option>
                  <option value="india">All-India</option>
                </select>
              </div>
              <button
                type="button"
                onClick={() => setModalOpen(true)}
                className="inline-flex items-center gap-1 rounded-sm bg-[#138808] px-2.5 py-1.5 font-bold text-white hover:bg-[#0F6B06]"
              >
                <Plus className="h-3.5 w-3.5" /> New Case (EDCT)
              </button>
            </div>

            {/* Stable / Sticky Left Officer Sidebar (Desktop >= lg) */}
            <aside
              aria-label="Officer Navigation Sidebar"
              className="hidden shrink-0 rounded border border-[#B8C3D4] bg-white shadow-sm lg:sticky lg:top-[84px] lg:block lg:w-64 lg:max-h-[calc(100vh-96px)] lg:overflow-y-auto"
            >
              <div className="border-b-2 border-[#F7931E] bg-[#1B3A6B] px-3.5 py-2.5 text-white">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-[#F7931E]">
                  Level {session.level} Officer
                </div>
                <div className="truncate text-[13px] font-bold">{session.user_name}</div>
                <div className="truncate text-[11px] text-[#C9D3E3]">{session.role_title}</div>
                <div className="mt-1 truncate text-[10px] text-[#8FA0BC]">{session.sub_center}</div>
              </div>

              <div className="space-y-1 p-2">
                {officerMenu.map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setActiveTab(key)}
                    className={`flex w-full items-center justify-between rounded px-3 py-2 text-left text-[12px] font-semibold transition-colors ${
                      activeTab === key
                        ? "bg-[#1B3A6B] text-white"
                        : "text-[#1B3A6B] hover:bg-[#EEF1F5]"
                    }`}
                  >
                    <span>{label}</span>
                    {activeTab === key && <span className="h-2 w-2 rounded-full bg-[#F7931E]" />}
                  </button>
                ))}
              </div>

              <div className="space-y-2 border-t border-[#E3E8EF] p-3">
                <label className="block text-[11px] font-bold text-[#5A6B85]" htmlFor="sidebar-scope">
                  Surveillance Scope
                </label>
                <select
                  id="sidebar-scope"
                  value={scope}
                  onChange={(e) => setScope(e.target.value as "asr" | "india")}
                  className="w-full rounded-sm border border-[#B8C3D4] bg-white px-2 py-1.5 text-[12px] font-semibold text-[#1B3A6B]"
                >
                  <option value="asr">ASR District (Launch)</option>
                  <option value="india">All-India NCVBDC</option>
                </select>
                <button
                  type="button"
                  onClick={() => setModalOpen(true)}
                  className="flex w-full items-center justify-center gap-1.5 rounded-sm bg-[#138808] px-3 py-2 text-[12px] font-bold text-white hover:bg-[#0F6B06]"
                >
                  <Plus className="h-3.5 w-3.5" /> New Fever Case (EDCT)
                </button>
              </div>
            </aside>

            {/* Right-side scrollable workspace */}
            <div className="min-w-0 flex-1">
              {activeTab === "gis" && (
                <GisFociView lang={uiLang} district={selectedDistrict} summary={summary} onRefresh={refreshSummary} />
              )}
              {activeTab === "ihip" && (
                <IhipQueueView
                  district={selectedDistrict}
                  session={session}
                  summary={summary}
                  onRefresh={refreshSummary}
                />
              )}
              {activeTab === "stock" && <StockVectorView district={selectedDistrict} />}
              {activeTab === "hazards" && <HazardsView district={selectedDistrict} />}
              {activeTab === "compliance" && <ComplianceView />}
            </div>
          </div>
        )}
      </main>

      {/* Government footer */}
      <footer className="mt-6 bg-[#12284C] text-[13px] text-[#C9D3E3]">
        <div className="mx-auto grid max-w-[1320px] grid-cols-1 gap-6 px-4 py-8 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <h4 className="mb-2 border-b border-[#F7931E] pb-1 font-bold text-white">About the Portal</h4>
            <p className="text-[12px] leading-relaxed">
              Digital platform of the National Malaria Elimination Programme for real-time case
              surveillance (IHIP M1–M4), ICMR-NIMR treatment guidance and ABDM-linked records.
            </p>
          </div>
          <div>
            <h4 className="mb-2 border-b border-[#F7931E] pb-1 font-bold text-white">Quick Links</h4>
            <ul className="space-y-1 text-[12px]">
              <li><a className="hover:text-white hover:underline" href="https://ncvbdc.mohfw.gov.in" target="_blank" rel="noreferrer">NCVBDC, MoHFW</a></li>
              <li><a className="hover:text-white hover:underline" href="https://nimr.org.in" target="_blank" rel="noreferrer">ICMR-NIMR</a></li>
              <li><a className="hover:text-white hover:underline" href="https://abdm.gov.in" target="_blank" rel="noreferrer">Ayushman Bharat Digital Mission</a></li>
              <li><a className="hover:text-white hover:underline" href="https://hmfw.ap.gov.in" target="_blank" rel="noreferrer">HM&amp;FW Dept., Andhra Pradesh</a></li>
            </ul>
          </div>
          <div>
            <h4 className="mb-2 border-b border-[#F7931E] pb-1 font-bold text-white">Website Policies</h4>
            <ul className="space-y-1 text-[12px]">
              {["Privacy Policy (DPDP Act 2023)", "Terms & Conditions", "Copyright Policy", "Hyperlinking Policy", "Accessibility Statement", "Help & Sitemap"].map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
          </div>
          <div>
            <h4 className="mb-2 border-b border-[#F7931E] pb-1 font-bold text-white">Contact</h4>
            <p className="text-[12px] leading-relaxed">
              District Medical &amp; Health Officer (DMHO)
              <br />
              Alluri Sitharama Raju District, Paderu, Andhra Pradesh
              <br />
              Helpline: <strong className="text-white">104</strong> • Emergency:{" "}
              <strong className="text-white">108</strong> • ABHA: <strong className="text-white">14555</strong>
            </p>
          </div>
        </div>
        <div className="bg-[#0B1A33] px-4 py-3 text-center text-[12px]">
          <p className="text-white">{t.footerOwner}</p>
          <p className="text-[#8FA0BC]">{t.footerWim}</p>
        </div>
      </footer>

      <CaseEntryModal
        open={modalOpen}
        session={session}
        onClose={() => setModalOpen(false)}
        onCreated={refreshSummary}
      />

      <RagChatbot session={session} />
    </div>
  );
}
export default App;
