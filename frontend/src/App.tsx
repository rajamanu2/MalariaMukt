import { useEffect, useRef, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  Award,
  Bell,
  BookOpenCheck,
  Bug,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  ClipboardList,
  FileBarChart2,
  LogOut,
  MapPinned,
  Menu,
  Mic,
  MicOff,
  Moon,
  Package,
  Plus,
  ShieldCheck,
  Sparkles,
  Sun,
  Volume2,
  X,
} from "lucide-react";
import {
  api,
  AuthSession,
  ChatResponse,
  cleanUserText,
  ClientAction,
  IhipSummary,
  UrgentEscalation,
} from "./api";
import { sharedVoiceEngine, SovereignVoiceEngine, VoiceState } from "./util/VoiceEngine";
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
import { InspectionsView } from "./components/InspectionsView";
import { WorkCalendarView } from "./components/WorkCalendarView";
import { PhcRankingView } from "./components/PhcRankingView";
import { DistrictReviewView } from "./components/DistrictReviewView";
import { FieldOpsView } from "./components/FieldOpsView";
import { EntomologyTrainingView } from "./components/EntomologyTrainingView";
import { RoleDutiesDrawer } from "./components/RoleDutiesDrawer";
import { LiveNatureWebGL } from "./components/LiveNatureWebGL";
import { CaseEntryModal } from "./components/CaseEntryModal";
import { LoginView } from "./components/LoginView";
import { CitizenPortalView } from "./components/CitizenPortalView";
import { RagChatbot } from "./components/RagChatbot";

type NavTab =
  | "gis"
  | "ihip"
  | "inspections"
  | "calendar"
  | "ranking"
  | "review"
  | "fieldops"
  | "entomology"
  | "stock"
  | "hazards"
  | "compliance";

/** Malaria Mukt - ASR Official Logo */
function MedicalShieldLogo({ className = "h-12 w-12" }: { className?: string }) {
  return (
    <img
      src="/images/malaria-mukt-asr-logo.png"
      alt="NCVBDC Malaria Mukt - ASR Logo"
      className={`${className} rounded-md object-cover shadow-sm`}
    />
  );
}

const TICKER = [
  "ASR District declared launch district for the Malaria Elimination Digital Platform (8 Levels / 10 Staff Roles + Citizen ABHA).",
  "Friday Dry Day drive in Paderu, Chintapalli & Araku Valley Mandals — every Friday, 8 AM, plus fortnightly house-to-house active surveillance (26 September 2025 NCVBDC advisory).",
  "Mandatory 1–3–7 Case Response SLA: Day 1 Notification (<=24h), Day 3 Investigation (<=72h), Day 7 Focus Response (<=7d).",
  "Free Bivalent RDT available at all Sub-Centres, PHCs and with Village ASHAs; VC1–VC6 & 9-Point Inspections live.",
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
  const [live3dBg, setLive3dBg] = useState<boolean>(
    () => localStorage.getItem("mm_live_3d_bg") !== "0"
  );
  const logoTiltRef = useRef<HTMLDivElement | null>(null);
  const [scope, setScope] = useState<"asr" | "india">("asr");
  const [activeTab, setActiveTab] = useState<NavTab>("gis");
  const [citizenTab, setCitizenTab] = useState<"overview" | "vault" | "hazard">("overview");
  const [pendingAiDoc, setPendingAiDoc] = useState<{ id: number; title: string } | null>(null);
  const [summary, setSummary] = useState<IhipSummary | null>(null);
  const [pendingAlertsCount, setPendingAlertsCount] = useState<number>(0);
  const [openEscalations, setOpenEscalations] = useState<UrgentEscalation[]>([]);
  const [fieldOpsSubTab, setFieldOpsSubTab] = useState<"households" | "escalations" | "cross">("households");
  const [modalOpen, setModalOpen] = useState(false);
  const [dutiesOpen, setDutiesOpen] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const [selectedDisease, setSelectedDisease] = useState<string>("All Diseases");
  const [orbOpen, setOrbOpen] = useState(false);
  const [orbVoiceState, setOrbVoiceState] = useState<VoiceState>("IDLE");
  const [orbTranscript, setOrbTranscript] = useState("");
  const [orbReply, setOrbReply] = useState("");
  const [orbSources, setOrbSources] = useState<ChatResponse["sources"]>([]);
  const [orbError, setOrbError] = useState("");
  const [voiceSyncTurn, setVoiceSyncTurn] = useState<{
    id: string;
    userText: string;
    response: ChatResponse;
  } | null>(null);
  const orbHistoryRef = useRef<Array<{ role: "user" | "assistant"; text: string }>>([]);
  const orbEngineRef = useRef<SovereignVoiceEngine>(sharedVoiceEngine);
  const navScrollRef = useRef<HTMLDivElement | null>(null);
  const [navCanScrollLeft, setNavCanScrollLeft] = useState(false);
  const [navCanScrollRight, setNavCanScrollRight] = useState(false);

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

  const refreshPendingAlerts = async (activeSession: AuthSession | null = session, dist = selectedDistrict) => {
    if (!activeSession || activeSession.role === "citizen") {
      setPendingAlertsCount(0);
      setOpenEscalations([]);
      return;
    }
    try {
      const [cal, escList] = await Promise.all([
        api.getWorkCalendar({
          role: activeSession.role === "state_ncvbdc" ? "all" : activeSession.role,
          district: dist,
        }),
        api.listEscalations({
          district: dist,
          status: "Open",
        }),
      ]);
      setPendingAlertsCount(cal.pending_alerts_count);
      setOpenEscalations(escList);
    } catch {
      // ignore transient error
    }
  };

  const handleLogin = (newSession: AuthSession) => {
    setSession(newSession);
    updateGovIdHint(newSession.identifier, newSession.district);
    setScope(newSession.default_scope);
    const isLocalRole = newSession.role !== "citizen" && newSession.level <= 6;
    setActiveTab(isLocalRole ? "ihip" : "gis");
    setMobileNavOpen(false);
    refreshPendingAlerts(
      newSession,
      newSession.default_scope === "asr" ? "Alluri Sitharama Raju" : undefined
    );
    window.scrollTo({ top: 0 });
  };

  const handleLogout = () => {
    setSession(null);
    setCitizenTab("overview");
    setMobileNavOpen(false);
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
    if (session && session.role !== "citizen") {
      refreshPendingAlerts(session, selectedDistrict);
    }
  }, [scope]);

  useEffect(() => {
    document.documentElement.lang = langCode;
  }, [langCode]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark-theme", theme === "dark");
    localStorage.setItem("mm_theme", theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem("mm_live_3d_bg", live3dBg ? "1" : "0");
  }, [live3dBg]);

  useEffect(() => {
    if (!live3dBg) {
      if (logoTiltRef.current) {
        logoTiltRef.current.style.transform = "perspective(1000px) rotateX(0deg) rotateY(0deg)";
      }
      return;
    }
    const reduced =
      window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;
    const onMove = (e: PointerEvent) => {
      const el = logoTiltRef.current;
      if (!el) return;
      const nx = e.clientX / Math.max(window.innerWidth, 1) - 0.5;
      const ny = e.clientY / Math.max(window.innerHeight, 1) - 0.5;
      const rotY = (nx * 10).toFixed(2);
      const rotX = (-ny * 8).toFixed(2);
      const tx = (nx * -18).toFixed(1);
      const ty = (ny * -14).toFixed(1);
      el.style.transform = `perspective(1000px) translate3d(${tx}px, ${ty}px, 0) rotateX(${rotX}deg) rotateY(${rotY}deg)`;
    };
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => window.removeEventListener("pointermove", onMove);
  }, [live3dBg]);

  const scrollTo = (id: string) =>
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

  const updateNavScrollButtons = () => {
    const el = navScrollRef.current;
    if (!el) return;
    setNavCanScrollLeft(el.scrollLeft > 4);
    setNavCanScrollRight(el.scrollLeft + el.clientWidth < el.scrollWidth - 4);
  };

  const scrollDesktopNav = (dir: -1 | 1) => {
    const el = navScrollRef.current;
    if (!el) return;
    el.scrollBy({ left: dir * 220, behavior: "smooth" });
  };

  useEffect(() => {
    updateNavScrollButtons();
    const onResize = () => updateNavScrollButtons();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [session, langCode, openEscalations.length, pendingAlertsCount]);

  useEffect(() => {
    return () => {
      orbEngineRef.current?.stopAll();
    };
  }, []);

  const executeVoiceAction = (action: ClientAction) => {
    switch (action.type) {
      case "TOGGLE_THEME":
        setTheme((prev) => (prev === "dark" ? "light" : "dark"));
        break;
      case "SWITCH_LANGUAGE":
        if (action.lang_code) {
          setLangCode(action.lang_code);
          setLangManual(true);
          localStorage.setItem("mm_lang", action.lang_code);
          localStorage.setItem("mm_lang_manual", "1");
        }
        break;
      case "OPEN_VAULT_ANALYSIS":
      case "EXPLAIN_MY_RESULT":
      case "TRIGGER_VAULT_UPLOAD":
        if (session?.role === "citizen") {
          setCitizenTab("vault");
        }
        break;
      case "START_DANGER_CAMERA":
        if (session?.role === "citizen") {
          setCitizenTab("hazard");
        }
        break;
      case "GO_BACK":
        if (chatOpen) {
          setChatOpen(false);
        } else if (session?.role === "citizen") {
          setCitizenTab("overview");
        } else if (isOfficer) {
          setActiveTab("gis");
        }
        break;
      case "LOG_DOSE":
      case "REPORT_FEVER":
        if (session?.role === "citizen") {
          setCitizenTab("overview");
        }
        window.scrollTo({ top: 0, behavior: "smooth" });
        break;
      case "NAVIGATE": {
        const target = (action.target || "").toLowerCase();
        if (target === "chat") {
          setChatOpen(true);
          break;
        }
        if (session?.role === "citizen") {
          if (target === "vault") setCitizenTab("vault");
          else if (target === "hazards" || target === "hazard") setCitizenTab("hazard");
          else if (target === "home" || target === "overview" || target === "cases") setCitizenTab("overview");
        } else if (isOfficer) {
          if (target === "cases" || target === "ihip") setActiveTab("ihip");
          else if (target === "inspections" || target === "inspection") setActiveTab("inspections");
          else if (target === "calendar" || target === "tasks") setActiveTab("calendar");
          else if (target === "ranking" || target === "kpi" || target === "phc") setActiveTab("ranking");
          else if (target === "review" || target === "governance" || target === "microplans") setActiveTab("review");
          else if (target === "fieldops" || target === "escalations" || target === "households") setActiveTab("fieldops");
          else if (target === "entomology" || target === "training" || target === "indents") setActiveTab("entomology");
          else if (target === "hazards") setActiveTab("hazards");
          else if (target === "stock") setActiveTab("stock");
          else if (target === "compliance") setActiveTab("compliance");
          else if (target === "home" || target === "gis") setActiveTab("gis");
        }
        window.scrollTo({ top: 0, behavior: "smooth" });
        break;
      }
      case "CALL_HELPLINE":
        window.location.href = `tel:${action.number || "104"}`;
        break;
      default:
        break;
    }
  };

  const handleHearBriefing = () => {
    sharedVoiceEngine.unlockAudio();
    setOrbError("");
    void api
      .fetchVoiceGreeting({
        abha_id: session?.role === "citizen" ? session.identifier : undefined,
        patient_name: session?.user_name || "Friend",
        lang_code: langCode,
        include_audio: false,
        role: session?.role ?? "citizen",
        level: session?.level,
        district: session?.district,
        block: session?.block,
        sub_center: session?.sub_center,
        role_title: session?.role_title,
      })
      .then((g) => {
        if (!g.greeting) return;
        setOrbReply(g.greeting);
        void orbEngineRef.current.speakFromAudio({
          ttsAudioB64: g.tts_audio_b64 ?? null,
          ttsMime: g.tts_mime ?? "audio/wav",
          text: g.spoken_text || g.greeting,
          langCode: g.lang_code || langCode,
          cb: orbCallbacks(),
          fetchTtsBlob: (t, l, s) => api.voiceTts(t, l, s),
          enableVadBargeIn: false,
        });
      })
      .catch(() => setOrbError("Could not load briefing."));
  };

  const orbCallbacks = () => ({
    onStateChange: setOrbVoiceState,
    onPartialTranscript: setOrbTranscript,
    onFinalTranscript: (text: string) => {
      setOrbTranscript(text);
      void handleOrbTranscript(text);
    },
    onAudioRecorded: (blob: Blob) => {
      setOrbTranscript("");
      void handleOrbAudioBlob(blob);
    },
    onError: setOrbError,
    onBargeIn: () => {
      setOrbError("");
      setOrbTranscript("");
    },
  });

  const handleOrbResponse = (res: ChatResponse, userTurn?: string) => {
    const replyText = cleanUserText(res.spoken_text || res.answer || "");
    if (replyText) setOrbReply(replyText);
    setOrbSources(res.sources || []);
    const uTxt = (userTurn || res.transcript || "").trim();
    if (uTxt || replyText) {
      const next = [...orbHistoryRef.current];
      if (uTxt) next.push({ role: "user", text: uTxt });
      if (replyText) next.push({ role: "assistant", text: replyText });
      orbHistoryRef.current = next.slice(-6);
      setVoiceSyncTurn({ id: `${Date.now()}-${Math.random()}`, userText: uTxt, response: res });
    }
    const effectiveLang =
      (res.client_action?.type === "SWITCH_LANGUAGE" && (res.client_action.lang_code || res.lang_code)) ||
      res.lang_code ||
      langCode;
    if (res.client_action) {
      executeVoiceAction(res.client_action);
      if (
        ["NAVIGATE", "GO_BACK", "TRIGGER_VAULT_UPLOAD", "START_DANGER_CAMERA", "CALL_HELPLINE"].includes(
          res.client_action.type
        )
      ) {
        setOrbOpen(false);
      }
    }
    if (replyText || res.tts_audio_b64) {
      void orbEngineRef.current?.speakFromAudio({
        ttsAudioB64: res.tts_audio_b64,
        ttsMime: res.tts_mime,
        text: replyText,
        langCode: effectiveLang,
        cb: orbCallbacks(),
        fetchTtsBlob: (t, l, s) => api.voiceTts(t, l, s),
        enableVadBargeIn: false,
      });
    } else {
      setOrbVoiceState("IDLE");
    }
  };

  const handleOrbTranscript = async (transcript: string) => {
    const q = transcript.trim();
    if (!q) return;
    setOrbError("");
    setOrbVoiceState("PROCESSING");
    try {
      const res = await api.sendVoiceCommand({
        transcript: q,
        lang_code: langCode,
        abha_id: session?.role === "citizen" ? session.identifier : undefined,
        patient_name: session?.user_name,
        role: session?.role ?? "citizen",
        level: session?.level,
        district: session?.district,
        block: session?.block,
        sub_center: session?.sub_center,
        role_title: session?.role_title,
        current_screen: session?.role === "citizen" ? citizenTab : activeTab,
        disease: selectedDisease !== "All Diseases" ? selectedDisease : undefined,
        top_k: 4,
        include_audio: false,
        history: orbHistoryRef.current.slice(-6),
      });
      handleOrbResponse(res, q);
    } catch {
      setOrbVoiceState("IDLE");
      setOrbError("Voice service unavailable right now.");
    }
  };

  const handleOrbAudioBlob = async (blob: Blob) => {
    setOrbError("");
    setOrbVoiceState("PROCESSING");
    try {
      const res = await api.voiceAudioCommand(blob, langCode, {
        abha_id: session?.role === "citizen" ? session.identifier : undefined,
        patient_name: session?.user_name,
        role: session?.role ?? "citizen",
        level: session?.level,
        district: session?.district,
        block: session?.block,
        sub_center: session?.sub_center,
        role_title: session?.role_title,
        current_screen: session?.role === "citizen" ? citizenTab : activeTab,
      });
      if (res.transcript?.trim()) {
        setOrbTranscript(res.transcript.trim());
      }
      handleOrbResponse(res);
    } catch {
      setOrbVoiceState("IDLE");
      setOrbError("Could not transcribe voice right now.");
    }
  };

  useEffect(() => {
    if (orbVoiceState !== "SPEAKING") return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        sharedVoiceEngine.stopAll({ onStateChange: setOrbVoiceState });
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [orbVoiceState]);

  const handleOrbTap = () => {
    sharedVoiceEngine.unlockAudio();
    setOrbError("");
    if (orbVoiceState === "SPEAKING" || orbVoiceState === "PROCESSING") {
      orbEngineRef.current.bargeIn(langCode, orbCallbacks());
      return;
    }
    if (orbVoiceState === "LISTENING") {
      orbEngineRef.current.stopListening({ onStateChange: setOrbVoiceState });
      return;
    }
    setChatOpen(false);
    setOrbOpen(true);
    orbEngineRef.current.startListening(langCode, orbCallbacks());
  };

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
    ["inspections", t.navInspections],
    ["calendar", t.navCalendar],
    ["ranking", t.navPhcRanking],
    ["review", t.navDistrictReview],
    ["fieldops", t.navFieldOps],
    ["entomology", t.navEntomology],
    ["stock", t.navStock],
    ["hazards", t.navHazards],
    ["compliance", t.navCompliance],
  ];

  return (
    <div
      id="top"
      className="relative flex min-h-screen flex-col overflow-x-clip bg-transparent"
    >
      {/* Full-Screen Fixed 3D WebGL Living Nature Wallpaper + Hollow Main Logo Backdrop */}
      <div
        aria-hidden="true"
        className="fixed-logo-backdrop no-print pointer-events-none fixed inset-0 z-0 flex select-none items-center justify-center overflow-hidden"
      >
        <LiveNatureWebGL enabled={live3dBg} dark={theme === "dark"} />
        <div
          ref={logoTiltRef}
          className="relative z-[1] flex items-center justify-center transition-transform duration-200 ease-out will-change-transform"
          style={{ transform: "perspective(1000px) rotateX(0deg) rotateY(0deg)" }}
        >
          <div className="absolute h-[min(82vw,720px)] w-[min(82vw,720px)] rounded-full bg-[radial-gradient(circle_at_center,rgba(255,255,255,0.22)_0%,rgba(255,255,255,0.06)_48%,transparent_72%)]" />
          <img
            src="/images/malaria-mukt-asr-logo.png"
            alt=""
            className="hollow-main-logo h-[min(74vw,640px)] w-[min(74vw,640px)] object-contain opacity-[0.24] [mask-image:radial-gradient(circle,black_55%,transparent_100%)] [-webkit-mask-image:radial-gradient(circle,black_55%,transparent_100%)]"
          />
        </div>
      </div>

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
                aria-pressed={live3dBg}
                aria-label={live3dBg ? "Disable 3D Live Nature Background" : "Enable 3D Live Nature Background"}
                title={live3dBg ? "3D Live Nature Wallpaper ON" : "3D Live Nature Wallpaper OFF"}
                onClick={() => setLive3dBg((v) => !v)}
                className={`inline-flex items-center gap-1 rounded-sm px-1.5 py-0.5 text-[10.5px] font-bold transition-colors ${
                  live3dBg
                    ? "bg-[#138808] text-white hover:bg-[#0F6B06]"
                    : "bg-white/15 text-[#C9D3E3] hover:bg-white/25"
                }`}
              >
                <Sparkles className="h-3 w-3 text-[#FDE047]" />
                <span className="hidden sm:inline">3D Live BG</span>
                <span className="sm:hidden">3D</span>
              </button>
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
              <MedicalShieldLogo className="h-7 w-7 shrink-0" />
              <span className="whitespace-nowrap text-[12px] font-bold tracking-wide text-[#F7931E]">
                NCVBDC • ASR
              </span>
            </div>

            <div className="flex min-w-0 flex-1 items-center gap-0.5">
              {navCanScrollLeft && (
                <button
                  type="button"
                  aria-label="Scroll navigation left"
                  onClick={() => scrollDesktopNav(-1)}
                  className="inline-flex h-7 w-6 shrink-0 items-center justify-center rounded-sm bg-[#12284C]/80 text-white hover:bg-[#F7931E]"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </button>
              )}

              <div
                ref={navScrollRef}
                onScroll={updateNavScrollButtons}
                className="no-scrollbar flex min-w-0 flex-1 items-stretch overflow-x-auto scroll-smooth"
              >
                {isOfficer
                  ? officerMenu.map(([key, label]) => (
                      <button
                        key={key}
                        type="button"
                        onClick={() => setActiveTab(key)}
                        className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap px-2.5 py-2 text-[11.5px] font-semibold text-white transition-colors ${
                          activeTab === key ? "bg-[#F7931E]" : "hover:bg-[#12284C]"
                        }`}
                      >
                        <span>{label}</span>
                        {key === "calendar" && pendingAlertsCount > 0 && (
                          <span className="rounded-full bg-[#C62828] px-1.5 py-0.5 text-[9.5px] font-extrabold text-white">
                            {pendingAlertsCount}
                          </span>
                        )}
                        {key === "fieldops" && openEscalations.length > 0 && (
                          <span className="rounded-full bg-[#C62828] px-1.5 py-0.5 text-[9.5px] font-extrabold text-white">
                            {openEscalations.length}
                          </span>
                        )}
                      </button>
                    ))
                  : session
                    ? [
                        <span
                          key="hc"
                          className="shrink-0 whitespace-nowrap bg-[#F7931E] px-3 py-2 text-[12px] font-semibold text-white"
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
                          className={`shrink-0 whitespace-nowrap px-3 py-2 text-[12px] font-semibold text-white transition-colors ${
                            i === 0 ? "bg-[#F7931E]" : "hover:bg-[#12284C]"
                          }`}
                        >
                          {label}
                        </button>
                      ))}
              </div>

              {navCanScrollRight && (
                <button
                  type="button"
                  aria-label="Scroll navigation right"
                  onClick={() => scrollDesktopNav(1)}
                  className="inline-flex h-7 w-6 shrink-0 items-center justify-center rounded-sm bg-[#12284C]/80 text-white hover:bg-[#F7931E]"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              )}
            </div>

            {session && (
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex shrink-0 items-center gap-1 rounded-sm bg-[#C62828] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#A61F1F]"
              >
                <LogOut className="h-3 w-3" /> Logout
              </button>
            )}
          </div>

          {/* Android / Mobile < md */}
          <div className="flex h-11 items-center justify-between px-3 md:hidden">
            <div className="flex min-w-0 items-center gap-2 text-white">
              <MedicalShieldLogo className="h-7 w-7 shrink-0" />
              <span className="truncate text-[13px] font-bold">NCVBDC • ASR Portal</span>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              {session && (
                <button
                  type="button"
                  onClick={handleLogout}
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
            <div className="max-h-[calc(100dvh-5rem)] space-y-1 overflow-y-auto border-t border-white/15 bg-[#12284C] px-3 py-2 md:hidden">
              {isOfficer ? (
                officerMenu.map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => {
                      setActiveTab(key);
                      setMobileNavOpen(false);
                    }}
                    className={`flex w-full items-center justify-between rounded px-3 py-2 text-left text-[13px] font-semibold text-white ${
                      activeTab === key ? "bg-[#F7931E]" : "hover:bg-[#1B3A6B]"
                    }`}
                  >
                    <span>{label}</span>
                    {key === "calendar" && pendingAlertsCount > 0 && (
                      <span className="rounded-full bg-[#C62828] px-2 py-0.5 text-[10px] font-extrabold text-white">
                        {pendingAlertsCount} Pending
                      </span>
                    )}
                    {key === "fieldops" && openEscalations.length > 0 && (
                      <span className="rounded-full bg-[#C62828] px-2 py-0.5 text-[10px] font-extrabold text-white">
                        {openEscalations.length} Open Alerts
                      </span>
                    )}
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
      <header className="relative z-10 border-b border-[#D0D7E2] bg-white/92 px-3 py-2 backdrop-blur-[2px] sm:px-4">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2.5 sm:gap-3">
            <MedicalShieldLogo className="h-12 w-12 shrink-0 sm:h-16 sm:w-16" />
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
            <div className="ml-2 hidden border-l-4 border-[#F7931E] pl-2 lg:block">
              <div className="text-[12px] font-extrabold text-[#138808]">मलेरिया मुक्त भारत</div>
              <div className="text-[11px] font-bold text-[#1B3A6B]">Malaria-Mukt Bharat 2030</div>
            </div>
          </div>
        </div>
      </header>

      {/* What's New ticker */}
      <div className="relative z-10 flex items-stretch overflow-hidden border-b border-[#D0D7E2] bg-[#FFF8E7]/95">
        <div className="relative z-10 flex shrink-0 items-center whitespace-nowrap bg-[#C62828] px-3 text-[12px] font-bold uppercase text-white">
          What's New
        </div>
        <div className="marquee relative min-w-0 flex-1 overflow-hidden py-1.5 pl-4 text-[13px] text-[#5A3A00]">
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
        <div className="relative z-10 border-b border-[#D0D7E2] bg-white/92 px-4 py-2 backdrop-blur-[2px]">
          <div className="mx-auto flex max-w-[1320px] flex-wrap items-center justify-between gap-3 text-[13px]">
            <div>
              <span className="text-[#5A6B85]">Welcome, </span>
              <strong className="text-[#1B3A6B]">{session.user_name}</strong>
              <span className="ml-2 rounded-sm bg-[#E8EEF7] px-2 py-0.5 text-[11px] font-bold text-[#1B3A6B]">
                Level {session.level} • {session.role_title}
              </span>
              <span className="ml-2 text-[12px] text-[#5A6B85]">Jurisdiction: {session.sub_center}</span>
              {isOfficer && pendingAlertsCount > 0 && (
                <button
                  type="button"
                  onClick={() => setActiveTab("calendar")}
                  className="ml-2 inline-flex items-center gap-1 rounded-full bg-[#FEF3C7] px-2.5 py-0.5 text-[11px] font-bold text-[#92400E] hover:bg-[#FDE68A]"
                >
                  <Bell className="h-3 w-3" /> {pendingAlertsCount} Pending Tasks
                </button>
              )}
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
                    onClick={() => setDutiesOpen(true)}
                    className="inline-flex items-center gap-1 rounded-sm border border-[#1B3A6B] bg-[#EEF3FA] px-2.5 py-1.5 text-[12px] font-bold text-[#1B3A6B] hover:bg-[#DCE7F7]"
                  >
                    <BookOpenCheck className="h-3.5 w-3.5" /> {t.myDuties}
                  </button>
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
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-sm bg-[#C62828] px-3 py-1.5 text-[12px] font-bold text-white hover:bg-[#A61F1F]"
              >
                <LogOut className="h-3.5 w-3.5" /> Logout
              </button>
            </div>
          </div>
        </div>
      )}

      <main id="main-content" className="relative z-10 mx-auto w-full max-w-[1320px] flex-1 px-4 pt-5 pb-28 md:pb-6">
        {!session ? (
          <LoginView lang={uiLang} onLogin={handleLogin} onGovIdChange={(id) => updateGovIdHint(id)} />
        ) : session.role === "citizen" ? (
          <CitizenPortalView
            session={session}
            activeTab={citizenTab}
            onTabChange={setCitizenTab}
            onAnalyzeInAi={(id, title) => setPendingAiDoc({ id, title })}
            langCode={langCode}
          />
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
              className="hidden shrink-0 rounded border border-[#B8C3D4] bg-white shadow-sm lg:sticky lg:top-[88px] lg:z-20 lg:block lg:w-64 lg:max-h-[calc(100vh-100px)] lg:overflow-y-auto"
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
                    <span className="flex items-center gap-1.5">
                      {key === "calendar" && pendingAlertsCount > 0 && (
                        <span className="rounded-full bg-[#C62828] px-1.5 py-0.5 text-[10px] font-extrabold text-white">
                          {pendingAlertsCount}
                        </span>
                      )}
                      {key === "fieldops" && openEscalations.length > 0 && (
                        <span className="rounded-full bg-[#C62828] px-1.5 py-0.5 text-[10px] font-extrabold text-white">
                          {openEscalations.length}
                        </span>
                      )}
                      {activeTab === key && <span className="h-2 w-2 rounded-full bg-[#F7931E]" />}
                    </span>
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
                  onClick={() => setDutiesOpen(true)}
                  className="flex w-full items-center justify-center gap-1.5 rounded-sm border border-[#1B3A6B] bg-[#EEF3FA] px-3 py-2 text-[12px] font-bold text-[#1B3A6B] hover:bg-[#DCE7F7]"
                >
                  <BookOpenCheck className="h-3.5 w-3.5" /> {t.myDuties}
                </button>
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
              {/* Live Urgent Red-Alert Banner for Open Severe / Death / Cluster Escalations */}
              {openEscalations.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setFieldOpsSubTab("escalations");
                    setActiveTab("fieldops");
                  }}
                  className="no-print mb-4 flex w-full items-center justify-between gap-3 rounded border-2 border-[#991B1B] bg-[#C62828] px-4 py-2.5 text-left text-white shadow-sm transition hover:bg-[#A61F1F]"
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <AlertOctagon className="h-5 w-5 shrink-0 animate-pulse text-[#FDE047]" />
                    <div className="min-w-0">
                      <div className="text-xs font-extrabold uppercase tracking-wide text-[#FEF08A]">
                        Urgent Red Alert • {openEscalations.length} Open Escalation
                        {openEscalations.length > 1 ? "s" : ""} Requiring Action
                      </div>
                      <div className="truncate text-xs font-semibold text-white">
                        {openEscalations
                          .slice(0, 2)
                          .map(
                            (e) =>
                              `${e.severity}: ${e.patient_name || e.village} (${e.block})`
                          )
                          .join("  •  ")}
                        {openEscalations.length > 2
                          ? `  +${openEscalations.length - 2} more`
                          : ""}
                      </div>
                    </div>
                  </div>
                  <span className="shrink-0 rounded bg-white px-2.5 py-1 text-[11px] font-extrabold text-[#B91C1C]">
                    Open Alerts →
                  </span>
                </button>
              )}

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
              {activeTab === "inspections" && (
                <InspectionsView district={selectedDistrict} session={session} />
              )}
              {activeTab === "calendar" && (
                <WorkCalendarView
                  district={selectedDistrict}
                  session={session}
                  onTasksChanged={() => refreshPendingAlerts(session, selectedDistrict)}
                />
              )}
              {activeTab === "ranking" && (
                <PhcRankingView district={selectedDistrict} session={session} />
              )}
              {activeTab === "review" && (
                <DistrictReviewView district={selectedDistrict} session={session} />
              )}
              {activeTab === "fieldops" && (
                <FieldOpsView
                  district={selectedDistrict}
                  session={session}
                  initialSubTab={fieldOpsSubTab}
                  onEscalationsChanged={() => refreshPendingAlerts(session, selectedDistrict)}
                />
              )}
              {activeTab === "entomology" && (
                <EntomologyTrainingView district={selectedDistrict} session={session} />
              )}
              {activeTab === "stock" && (
                <StockVectorView district={selectedDistrict} session={session} />
              )}
              {activeTab === "hazards" && <HazardsView district={selectedDistrict} />}
              {activeTab === "compliance" && <ComplianceView />}
            </div>
          </div>
        )}
      </main>

      {/* Government footer */}
      <footer className="relative z-10 mt-6 bg-[#12284C] text-[13px] text-[#C9D3E3]">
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

      {isOfficer && session && (
        <RoleDutiesDrawer
          open={dutiesOpen}
          session={session}
          onClose={() => setDutiesOpen(false)}
        />
      )}

      {isOfficer && (
        <nav
          aria-label="Officer Mobile Glass Dock"
          className="apple-glass-dock no-scrollbar fixed bottom-3 left-1/2 z-[1200] flex w-[min(96vw,540px)] -translate-x-1/2 items-end justify-between gap-1 overflow-x-auto rounded-[28px] px-2 pt-2.5 pb-2 md:hidden"
        >
          {[
            { key: "gis" as const, label: "GIS", icon: MapPinned, grad: "from-[#22C55E] to-[#15803D]" },
            { key: "ihip" as const, label: "IHIP", icon: ClipboardList, grad: "from-[#3B82F6] to-[#1B3A6B]" },
            { key: "inspections" as const, label: "9-Pt", icon: ClipboardCheck, grad: "from-[#06B6D4] to-[#0E7490]" },
            { key: "calendar" as const, label: "Tasks", icon: CalendarDays, grad: "from-[#EC4899] to-[#BE185D]" },
            { key: "ranking" as const, label: "PHCs", icon: Award, grad: "from-[#EAB308] to-[#CA8A04]" },
            { key: "review" as const, label: "Review", icon: FileBarChart2, grad: "from-[#0284C7] to-[#1B3A6B]" },
            { key: "fieldops" as const, label: "Alerts", icon: AlertOctagon, grad: "from-[#EF4444] to-[#991B1B]" },
            { key: "entomology" as const, label: "Ento", icon: Bug, grad: "from-[#10B981] to-[#047857]" },
            { key: "stock" as const, label: "VC1-6", icon: Package, grad: "from-[#F59E0B] to-[#B45309]" },
            { key: "hazards" as const, label: "Hazards", icon: AlertTriangle, grad: "from-[#FB923C] to-[#DC2626]" },
            { key: "compliance" as const, label: "Policy", icon: ShieldCheck, grad: "from-[#6366F1] to-[#4338CA]" },
          ].map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => {
                  setActiveTab(item.key);
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
                className={`flex min-w-[44px] shrink-0 flex-1 flex-col items-center gap-1 transition-transform duration-200 ${
                  active ? "-translate-y-1 scale-105" : "opacity-80 hover:opacity-100"
                }`}
              >
                <span
                  className={`apple-squircle flex h-9 w-9 items-center justify-center shadow-sm transition-all ${
                    active
                      ? `apple-squircle-active bg-gradient-to-br ${item.grad} text-white ring-1 ring-white/60 shadow-md`
                      : "border border-[#CBD5E1]/70 bg-white/60 text-[#1B3A6B]"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                </span>
                <span className={`text-[10px] leading-none ${active ? "font-bold text-[#1B3A6B]" : "font-medium text-[#475569]"}`}>
                  {item.label}
                </span>
                <span
                  className={`h-[3px] w-3 rounded-full bg-gradient-to-r ${item.grad} transition-opacity ${
                    active ? "opacity-100" : "opacity-0"
                  }`}
                />
              </button>
            );
          })}
        </nav>
      )}

      {/* Floating Sovereign Voice Orb + Compact Speaking/Barge-In Pill */}
      <div className={`fixed left-3 z-[1200] flex flex-col items-start gap-2 sm:left-4 ${session ? "bottom-24 md:bottom-4" : "bottom-3 sm:bottom-4"}`}>
        {(orbVoiceState === "SPEAKING" || orbVoiceState === "PROCESSING") && (
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => {
                sharedVoiceEngine.unlockAudio();
                orbEngineRef.current.stopAll({ onStateChange: setOrbVoiceState });
              }}
              className="flex items-center gap-1.5 rounded-full border border-white/40 bg-[#C62828] px-3 py-1.5 text-[11px] font-extrabold text-white shadow-lg transition hover:bg-[#991B1B]"
            >
              <X className="h-3.5 w-3.5" />
              <span>Stop</span>
            </button>
            <button
              type="button"
              onClick={() => {
                sharedVoiceEngine.unlockAudio();
                orbEngineRef.current.bargeIn(langCode, orbCallbacks());
              }}
              className="flex items-center gap-2 rounded-full border border-[#F7931E] bg-[#138808] px-3 py-1.5 text-[11px] font-extrabold text-white shadow-lg transition hover:bg-[#0F6B06]"
            >
              <Volume2 className="h-3.5 w-3.5 animate-pulse" />
              <span>{orbVoiceState === "PROCESSING" ? "Cancel & Speak" : "Barge-In & Speak"}</span>
            </button>
          </div>
        )}

        {(orbOpen || orbVoiceState === "LISTENING" || orbVoiceState === "PROCESSING" || orbReply || orbError) && (
          <div className="w-[min(320px,calc(100vw-1.5rem))] rounded-xl border border-[#1B3A6B]/30 bg-white/95 p-2.5 text-[11px] shadow-xl backdrop-blur">
            <div className="flex items-center justify-between gap-2">
              <span className="font-extrabold text-[#1B3A6B]">
                {orbVoiceState === "LISTENING"
                  ? `Listening (${langCode.toUpperCase()})...`
                  : orbVoiceState === "PROCESSING"
                    ? "Thinking..."
                    : orbVoiceState === "SPEAKING"
                      ? "Speaking answer"
                      : "Voice Navigation & Care"}
              </span>
              <button
                type="button"
                aria-label="Close Voice Orb panel"
                onClick={() => {
                  orbEngineRef.current?.stopAll({ onStateChange: setOrbVoiceState });
                  setOrbOpen(false);
                  setOrbReply("");
                  setOrbSources([]);
                  setOrbError("");
                  setOrbTranscript("");
                }}
                className="rounded p-0.5 text-[#64748B] hover:bg-[#F1F5F9]"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>

            {orbTranscript && (
              <div className="mt-1 rounded bg-[#F1F5F9] px-2 py-1 text-[11px] text-[#0F172A]">
                "{orbTranscript}"
              </div>
            )}
            {orbReply && (
              <div className="mt-1 rounded border border-[#E2E8F0] bg-[#F8FAFC] px-2 py-1.5 text-[11px] leading-snug text-[#1E293B]">
                {orbReply}
              </div>
            )}
            {(orbSources?.length || orbReply) && (
              <div className="mt-1.5 flex items-center justify-between gap-2 text-[10px]">
                <span className="font-semibold text-[#138808]">
                  {orbSources && orbSources.length > 0
                    ? `RAG: ${orbSources.length} KB source${orbSources.length > 1 ? "s" : ""} linked`
                    : "Synced with Live Chat"}
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setOrbOpen(false);
                    setChatOpen(true);
                  }}
                  className="font-bold text-[#1B3A6B] underline hover:text-[#F7931E]"
                >
                  Open in Live Chat →
                </button>
              </div>
            )}
            {orbError && <div className="mt-1 font-semibold text-[#B91C1C]">{orbError}</div>}

            <div className="mt-2 flex flex-wrap gap-1">
              <button
                type="button"
                onClick={handleHearBriefing}
                className="rounded-full border border-[#138808]/40 bg-[#F0FDF4] px-2 py-0.5 text-[10px] font-bold text-[#138808] hover:bg-[#DCFCE7]"
              >
                Hear Briefing
              </button>
              {[
                "Health Vault",
                "Report danger",
                "I have fever",
                "Took dose",
                "Home",
                "Records",
                "AI Chat",
              ].map((cmd) => (
                <button
                  key={cmd}
                  type="button"
                  onClick={() => {
                    sharedVoiceEngine.unlockAudio();
                    void handleOrbTranscript(cmd);
                  }}
                  className="rounded-full border border-[#CBD5E1] bg-[#F8FAFC] px-2 py-0.5 text-[10px] font-bold text-[#1B3A6B] hover:border-[#F7931E] hover:bg-[#FFF8E7]"
                >
                  {cmd}
                </button>
              ))}
            </div>
          </div>
        )}

        <button
          type="button"
          onClick={handleOrbTap}
          aria-label={orbVoiceState === "LISTENING" ? "Stop voice orb" : "Tap to speak"}
          title={
            orbVoiceState === "SPEAKING"
              ? "Tap to Barge-In (<20ms)"
              : orbVoiceState === "LISTENING"
                ? "Stop listening"
                : "Sovereign Voice Orb"
          }
          className={`flex items-center gap-2 rounded-full border-2 px-3 py-2 text-[12px] font-bold text-white shadow-lg transition sm:px-3.5 sm:py-2.5 ${
            orbVoiceState === "LISTENING"
              ? "animate-pulse border-[#FCA5A5] bg-[#C62828]"
              : orbVoiceState === "SPEAKING"
                ? "border-[#86EFAC] bg-[#138808]"
                : "border-[#F7931E] bg-[#1B3A6B] hover:bg-[#12284C]"
          }`}
        >
          {orbVoiceState === "LISTENING" ? (
            <MicOff className="h-4 w-4" />
          ) : (
            <Mic className="h-4 w-4 text-[#F7931E]" />
          )}
          <span className="hidden sm:inline">
            {orbVoiceState === "LISTENING"
              ? "Listening..."
              : orbVoiceState === "SPEAKING"
                ? "Barge-In"
                : "Voice Orb"}
          </span>
        </button>
      </div>

      <RagChatbot
        session={session}
        langCode={langCode}
        pendingDoc={pendingAiDoc}
        onClearPendingDoc={() => setPendingAiDoc(null)}
        onExecuteAction={executeVoiceAction}
        currentScreen={session?.role === "citizen" ? citizenTab : activeTab}
        externalOpen={chatOpen}
        onExternalOpenChange={(next) => {
          setChatOpen(next);
          if (next) setOrbOpen(false);
        }}
        externalTurn={voiceSyncTurn}
        selectedDisease={selectedDisease}
        onSelectedDiseaseChange={setSelectedDisease}
        onVoiceSyncTurn={(uTxt, res) => {
          const replyText = cleanUserText(res.spoken_text || res.answer || "");
          if (replyText) setOrbReply(replyText);
          setOrbSources(res.sources || []);
          if (uTxt) setOrbTranscript(uTxt);
        }}
      />
    </div>
  );
}
export default App;
