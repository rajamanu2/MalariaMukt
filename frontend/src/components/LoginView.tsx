import { useEffect, useState } from "react";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  Droplets,
  ExternalLink,
  Lock,
  Moon,
  PhoneCall,
  Pill,
  RefreshCw,
  ShieldCheck,
  TestTube2,
} from "lucide-react";
import { api, AuthSession, IhipSummary, RoleInfo } from "../api";
import { Lang } from "../i18n";

interface Props {
  lang: Lang;
  onLogin: (session: AuthSession) => void;
  onGovIdChange?: (govId: string) => void;
}

const ASR_BLOCKS = ["Paderu", "Chintapalli", "Araku Valley", "Rampachodavaram", "Maredumilli", "G. Madugula"];

const SUB_CENTERS: Record<string, string[]> = {
  Paderu: ["Chintalaveedhi SC", "Paderu PHC", "Gondeli SC"],
  Chintapalli: ["Lothugedda SC", "Chintapalli CHC", "Tajangi SC"],
  "Araku Valley": ["Padmapuram SC", "Araku PHC", "Dumbriguda SC"],
  Rampachodavaram: ["Maredumilli SC", "Rampachodavaram Area Hospital"],
  Maredumilli: ["Maredumilli PHC", "Valamuru SC"],
  "G. Madugula": ["G. Madugula PHC", "Solvam SC"],
};

type Tri = Record<Lang, string>;

const SLIDES: { bg: string; image: string; overlay: string; icon: typeof Moon; kicker: Tri; title: Tri; text: Tri }[] = [
  {
    bg: "bg-[#1B3A6B]",
    image: "/images/hero-asr-hills.jpg",
    overlay: "from-[#0B1F3A]/92 via-[#1B3A6B]/75 to-[#1B3A6B]/25",
    icon: ShieldCheck,
    kicker: { en: "National Malaria Elimination Programme", hi: "राष्ट्रीय मलेरिया उन्मूलन कार्यक्रम", te: "జాతీయ మలేరియా నిర్మూలన కార్యక్రమం" },
    title: { en: "Malaria-Mukt ASR District by 2027", hi: "2027 तक मलेरिया-मुक्त ASR जिला", te: "2027 నాటికి మలేరియా రహిత ASR జిల్లా" },
    text: {
      en: "Zero indigenous malaria cases — every fever tested, every case treated, every focus responded to.",
      hi: "शून्य स्थानीय मलेरिया मामले — हर बुखार की जांच, हर मामले का उपचार।",
      te: "స్థానిక మलेరియా కేసులు సున్నా — ప్రతి జ్వరానికి పరీక్ష, ప్రతి కేసుకు చికిత్స.",
    },
  },
  {
    bg: "bg-[#138808]",
    image: "/images/hero-llin-net.jpg",
    overlay: "from-[#0B3B05]/92 via-[#138808]/75 to-[#138808]/25",
    icon: Moon,
    kicker: { en: "Prevention", hi: "रोकथाम", te: "నివారణ" },
    title: { en: "Sleep Under a Mosquito Net (LLIN) Every Night", hi: "हर रात मच्छरदानी (LLIN) में सोएं", te: "ప్రతి రాత్రి దోమతెర (LLIN) కింద నిద్రించండి" },
    text: {
      en: "Long-Lasting Insecticidal Nets protect pregnant women and children from Anopheles bites.",
      hi: "कीटनाशक युक्त मच्छरदानी गर्भवती महिलाओं और बच्चों को मच्छर के काटने से बचाती है।",
      te: "కీటకనాశక దోమతెరలు గర్భిణీలు మరియు పిల్లలను దోమకాటు నుండి కాపాడతాయి.",
    },
  },
  {
    bg: "bg-[#0E7C86]",
    image: "/images/hero-sunday-dryday.jpg",
    overlay: "from-[#073E44]/92 via-[#0E7C86]/75 to-[#0E7C86]/25",
    icon: Droplets,
    kicker: { en: "Source Reduction", hi: "स्रोत नियंत्रण", te: "మూల నివారణ" },
    title: { en: "Every Sunday is Dry Day", hi: "हर रविवार — ड्राई डे", te: "ప్రతి ఆదివారం — డ్రై డే" },
    text: {
      en: "Empty, scrub and dry water pots, coolers, tyres and drums to stop mosquito breeding.",
      hi: "पानी के बर्तन, कूलर, टायर खाली कर सुखाएं ताकि मच्छर न पनपें।",
      te: "నీటి తొట్టెలు, కూలర్లు, టైర్లు ఖాళీ చేసి ఎండబెట్టండి.",
    },
  },
  {
    bg: "bg-[#D35400]",
    image: "/images/hero-rdt-asha.jpg",
    overlay: "from-[#6E2A00]/92 via-[#D35400]/75 to-[#D35400]/25",
    icon: TestTube2,
    kicker: { en: "Early Diagnosis", hi: "शीघ्र निदान", te: "త్వరిత నిర్ధారణ" },
    title: { en: "Fever? Get a Free Blood Test Within 24 Hours", hi: "बुखार? 24 घंटे में निःशुल्क जांच कराएं", te: "జ్వరమా? 24 గంటల్లో ఉచిత రక్త పరీక్ష" },
    text: {
      en: "Free RDT / microscopy at your village ASHA, ANM Sub-Centre or PHC. Do not self-medicate.",
      hi: "गांव की आशा, ANM या PHC पर निःशुल्क RDT जांच। स्वयं दवा न लें।",
      te: "గ్రామ ఆశా, ANM లేదా PHC వద్ద ఉచిత RDT పరీక్ష. సొంత వైద్యం వద్దు.",
    },
  },
  {
    bg: "bg-[#8E1B1B]",
    image: "/images/hero-complete-treatment.jpg",
    overlay: "from-[#4A0B0B]/92 via-[#8E1B1B]/75 to-[#8E1B1B]/25",
    icon: Pill,
    kicker: { en: "Complete Treatment", hi: "पूर्ण उपचार", te: "పూర్తి చికిత్స" },
    title: { en: "Complete the Full Course of Medicine", hi: "दवा का पूरा कोर्स पूरा करें", te: "మందుల పూర్తి కోర్సు వాడండి" },
    text: {
      en: "3-day ACT for P. falciparum, 14-day Primaquine for P. vivax — never stop early.",
      hi: "P. falciparum के लिए 3-दिन ACT, P. vivax के लिए 14-दिन प्राइमाक्वीन — बीच में न छोड़ें।",
      te: "P. falciparum కు 3-రోజుల ACT, P. vivax కు 14-రోజుల ప్రైమాక్విన్ — మధ్యలో ఆపవద్దు.",
    },
  },
];

const IEC_TILES: { bg: string; icon: typeof Moon; title: Tri; text: Tri }[] = [
  {
    bg: "bg-[#E67E22]",
    icon: Moon,
    title: { en: "Use Mosquito Nets", hi: "मच्छरदानी का प्रयोग", te: "దోమతెరలు వాడండి" },
    text: { en: "Sleep under LLIN every night.", hi: "हर रात LLIN में सोएं।", te: "ప్రతి రాత్రి LLIN వాడండి." },
  },
  {
    bg: "bg-[#27AE60]",
    icon: Droplets,
    title: { en: "No Stagnant Water", hi: "पानी जमा न होने दें", te: "నీరు నిల్వ ఉండనీయవద్దు" },
    text: { en: "Dry Day every Sunday.", hi: "हर रविवार ड्राई डे।", te: "ప్రతి ఆదివారం డ్రై డే." },
  },
  {
    bg: "bg-[#2471A3]",
    icon: TestTube2,
    title: { en: "Test Every Fever", hi: "हर बुखार की जांच", te: "ప్రతి జ్వరానికి పరీక్ష" },
    text: { en: "Free RDT within 24 hours.", hi: "24 घंटे में निःशुल्क RDT।", te: "24 గంటల్లో ఉచిత RDT." },
  },
  {
    bg: "bg-[#A93226]",
    icon: Pill,
    title: { en: "Full Treatment", hi: "पूरा इलाज", te: "పూర్తి చికిత్స" },
    text: { en: "Never stop medicine midway.", hi: "दवा बीच में न छोड़ें।", te: "మందు మధ్యలో ఆపవద్దు." },
  },
];

const NOTICES = [
  { date: "28-12-2026", text: "Launch of Malaria Elimination Digital Platform in ASR District (Phase-1)", isNew: true },
  { date: "20-12-2026", text: "ICMR-NIMR: Revised dosage chart for ACT & Primaquine by weight band", isNew: true },
  { date: "15-12-2026", text: "NCVBDC: IHIP M1–M4 reporting timelines for Sub-Centres & PHCs", isNew: false },
  { date: "02-12-2026", text: "DMHO ASR: Mass LLIN distribution schedule — Paderu & Chintapalli Mandals", isNew: false },
  { date: "25-11-2026", text: "National Strategic Plan for Malaria Elimination (2023–2027) — District targets", isNew: false },
];

const LINKS = [
  ["GoI", "National Portal of India", "bg-[#1B3A6B]", "https://www.india.gov.in"],
  ["MoHFW", "Ministry of Health & FW", "bg-[#8E1B1B]", "https://mohfw.gov.in"],
  ["NCVBDC", "Vector Borne Diseases", "bg-[#D35400]", "https://ncvbdc.mohfw.gov.in"],
  ["ICMR", "ICMR-NIMR", "bg-[#0E7C86]", "https://nimr.org.in"],
  ["ABDM", "ABHA / Digital Health", "bg-[#F7931E]", "https://abdm.gov.in"],
  ["MyGov", "MyGov India", "bg-[#138808]", "https://www.mygov.in"],
  ["AP", "HM&FW, Andhra Pradesh", "bg-[#6C3483]", "https://hmfw.ap.gov.in"],
];

const HIERARCHY = [
  ["L1", "Citizen / Patient", "ABHA ID + OTP", "bg-[#7F8C8D]"],
  ["L2", "ANM / ASHA / MPW", "Sub-Centre", "bg-[#27AE60]"],
  ["L3", "PHC Medical Officer", "PHC / Lab", "bg-[#2471A3]"],
  ["L4", "DMHO / DMO", "ASR District", "bg-[#D35400]"],
  ["L5", "State / NCVBDC", "AP & National", "bg-[#8E1B1B]"],
];

export function LoginView({ lang, onLogin, onGovIdChange }: Props) {
  const [roles, setRoles] = useState<RoleInfo[]>([]);
  const [stats, setStats] = useState<IhipSummary | null>(null);
  const [slide, setSlide] = useState(0);
  const [mode, setMode] = useState<"official" | "citizen">("official");
  const [selectedRole, setSelectedRole] = useState("dmho");
  const [identifier, setIdentifier] = useState("NIC-AP-DMHO-ASR-01");
  const [otp, setOtp] = useState("");
  const [block, setBlock] = useState("Paderu");
  const [subCenter, setSubCenter] = useState("Chintalaveedhi SC");
  const [captcha, setCaptcha] = useState({ a: 5, b: 3 });
  const [captchaInput, setCaptchaInput] = useState("");
  const [otpMsg, setOtpMsg] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.listRoles().then((r) => setRoles(r.roles)).catch(() => {});
    api.getIhipSummary("Alluri Sitharama Raju").then(setStats).catch(() => {});
  }, []);

  useEffect(() => {
    const id = window.setInterval(() => setSlide((s) => (s + 1) % SLIDES.length), 5500);
    return () => window.clearInterval(id);
  }, []);

  const officialRoles = roles.filter((r) => r.role !== "citizen");
  const currentRole = roles.find((r) => r.role === selectedRole);
  const roleLabel = (r: RoleInfo) => (lang === "hi" ? r.title_hi : lang === "te" ? r.title_te : r.title);

  const resetForm = () => {
    setOtp("");
    setCaptchaInput("");
    setOtpMsg("");
    setError("");
  };

  const switchMode = (m: "official" | "citizen") => {
    setMode(m);
    resetForm();
    if (m === "citizen") {
      setSelectedRole("citizen");
      const id = roles.find((r) => r.role === "citizen")?.demo_id ?? "91-2814-6620-1104";
      setIdentifier(id);
      onGovIdChange?.(id);
    } else {
      setSelectedRole("dmho");
      const id = roles.find((r) => r.role === "dmho")?.demo_id ?? "NIC-AP-DMHO-ASR-01";
      setIdentifier(id);
      onGovIdChange?.(id);
    }
  };

  const changeRole = (key: string) => {
    setSelectedRole(key);
    resetForm();
    const r = roles.find((x) => x.role === key);
    if (r) {
      setIdentifier(r.demo_id);
      onGovIdChange?.(r.demo_id);
      if (ASR_BLOCKS.includes(r.default_block)) {
        setBlock(r.default_block);
        setSubCenter(SUB_CENTERS[r.default_block][0]);
      }
    }
  };

  const newCaptcha = () => {
    setCaptcha({ a: 1 + Math.floor(Math.random() * 9), b: 1 + Math.floor(Math.random() * 9) });
    setCaptchaInput("");
  };

  const sendOtp = async () => {
    setError("");
    try {
      const res = await api.sendOtp(selectedRole, identifier);
      setOtpMsg(`OTP sent to registered mobile. (Sandbox OTP: ${res.sandbox_otp})`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to send OTP");
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (Number(captchaInput) !== captcha.a + captcha.b) {
      setError("Incorrect captcha. Please try again.");
      newCaptcha();
      return;
    }
    setBusy(true);
    try {
      const session = await api.login({
        role: selectedRole,
        identifier,
        otp,
        district: "Alluri Sitharama Raju",
        block: selectedRole === "dmho" || selectedRole === "state_ncvbdc" ? "All Blocks" : block,
        sub_center:
          selectedRole === "anm" || selectedRole === "phc_mo"
            ? subCenter
            : currentRole?.jurisdiction ?? "ASR District",
      });
      onLogin(session);
    } catch (err) {
      setError(err instanceof Error && err.message.includes("OTP") ? "Invalid OTP. Use sandbox OTP 123456." : "Login failed. Please check your details.");
    } finally {
      setBusy(false);
    }
  };

  const s = SLIDES[slide];
  const SlideIcon = s.icon;
  const m4 = stats?.m4_consolidated;
  const showCascade = mode === "citizen" || selectedRole === "anm" || selectedRole === "phc_mo";

  return (
    <div className="login-medical-bg space-y-6 rounded-lg border border-[#D0D7E2] p-3 sm:p-4">
      {/* Banner carousel + login box */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          <section
            aria-roledescription="carousel"
            aria-label="Public health messages"
            className={`relative h-[320px] overflow-hidden rounded border border-[#D0D7E2] text-white shadow-sm sm:h-[340px] ${s.bg}`}
          >
            <img
              src={s.image}
              alt={s.title[lang]}
              className="absolute inset-0 h-full w-full object-cover object-center transition-opacity duration-500"
            />
            <div className={`pointer-events-none absolute inset-0 bg-gradient-to-r ${s.overlay}`} />
            <div key={slide} className="slide-fade relative flex h-full items-center gap-6 px-8 sm:px-12">
              <div className="flex-1">
                <div className="inline-block rounded-sm bg-white/20 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider backdrop-blur-xs">
                  {s.kicker[lang]}
                </div>
                <h2 className="mt-3 text-2xl font-extrabold leading-tight drop-shadow sm:text-[31px]">{s.title[lang]}</h2>
                <p className="mt-3 max-w-xl text-[14px] leading-relaxed text-white/95 drop-shadow-sm">{s.text[lang]}</p>
                <div className="mt-5 inline-flex items-center gap-2 rounded-sm bg-white px-3 py-1.5 text-[12px] font-bold text-[#1B3A6B] shadow">
                  <PhoneCall className="h-3.5 w-3.5" /> Helpline 104 • Emergency 108
                </div>
              </div>
              <div className="hidden h-36 w-36 shrink-0 items-center justify-center rounded-full border-4 border-white/40 bg-black/25 backdrop-blur-xs md:flex">
                <SlideIcon className="h-16 w-16" strokeWidth={1.5} />
              </div>
            </div>
            <button
              type="button"
              aria-label="Previous slide"
              onClick={() => setSlide((p) => (p - 1 + SLIDES.length) % SLIDES.length)}
              className="absolute left-2 top-1/2 -translate-y-1/2 rounded-full bg-black/25 p-1.5 hover:bg-black/40"
            >
              <ChevronLeft className="h-5 w-5" />
            </button>
            <button
              type="button"
              aria-label="Next slide"
              onClick={() => setSlide((p) => (p + 1) % SLIDES.length)}
              className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full bg-black/25 p-1.5 hover:bg-black/40"
            >
              <ChevronRight className="h-5 w-5" />
            </button>
            <div className="absolute bottom-3 left-1/2 flex -translate-x-1/2 gap-1.5">
              {SLIDES.map((_, i) => (
                <button
                  key={i}
                  type="button"
                  aria-label={`Go to slide ${i + 1}`}
                  onClick={() => setSlide(i)}
                  className={`h-2.5 rounded-full transition-all ${i === slide ? "w-6 bg-white" : "w-2.5 bg-white/50"}`}
                />
              ))}
            </div>
          </section>

          {/* Live district glance tiles */}
          <section id="about" aria-label="ASR District at a glance">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              {[
                ["Fever Cases Tested", m4?.total_suspects_tested, "bg-[#2471A3]"],
                ["Malaria Positive", m4?.total_positive, "bg-[#C0392B]"],
                ["14-Day PQ Adherence", m4 ? `${m4.avg_14d_pq_adherence_pct}%` : undefined, "bg-[#27AE60]"],
                ["Test Positivity Rate", m4 ? `${m4.test_positivity_rate_pct}%` : undefined, "bg-[#D35400]"],
              ].map(([label, value, bg]) => (
                <div key={label as string} className={`rounded p-3.5 text-white shadow-sm ${bg}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-semibold uppercase opacity-90">{label}</span>
                    <Activity className="h-4 w-4 opacity-80" />
                  </div>
                  <div className="mt-1 text-[28px] font-extrabold leading-none">{value ?? "—"}</div>
                  <div className="mt-1 text-[10px] opacity-85">ASR District • Live from IHIP</div>
                </div>
              ))}
            </div>
          </section>

          {/* Citizen e-services */}
          <section aria-label="Citizen services" className="gov-card rounded border border-[#D0D7E2] bg-white p-4 shadow-sm">
            <h3 className="gov-heading mb-3 text-[16px] font-bold text-[#1B3A6B]">Citizen e-Services / नागरिक सेवाएं</h3>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              {[
                ["View My Test Result", "ABHA Health Card", TestTube2, "text-[#2471A3] bg-[#EAF2FB]", () => switchMode("citizen")],
                ["Treatment & Follow-up", "14-day PQ status", Pill, "text-[#27AE60] bg-[#EAF7EF]", () => switchMode("citizen")],
                ["Report Fever / RDT", "Call ASHA or 104", PhoneCall, "text-[#C0392B] bg-[#FBEDEB]", () => document.getElementById("helpline")?.scrollIntoView({ behavior: "smooth" })],
                ["Prevention Guide", "Nets • Dry Day", ShieldCheck, "text-[#D35400] bg-[#FDF0E6]", () => document.getElementById("iec")?.scrollIntoView({ behavior: "smooth" })],
              ].map(([title, sub, Icon, tone, onClick]) => {
                const I = Icon as typeof Moon;
                return (
                  <button
                    key={title as string}
                    type="button"
                    onClick={onClick as () => void}
                    className="flex flex-col items-center rounded border border-[#E3E8EF] p-3 text-center hover:border-[#F7931E] hover:shadow"
                  >
                    <span className={`flex h-12 w-12 items-center justify-center rounded-full ${tone}`}>
                      <I className="h-6 w-6" />
                    </span>
                    <span className="mt-2 text-[13px] font-bold text-[#2C3E50]">{title as string}</span>
                    <span className="text-[11px] text-[#5A6B85]">{sub as string}</span>
                  </button>
                );
              })}
            </div>
          </section>
        </div>

        {/* Login box */}
        <aside className="lg:col-span-4">
          <div className="gov-card overflow-hidden rounded border border-[#B8C3D4] bg-white shadow-sm">
            <div className="flex items-center justify-between bg-[#1B3A6B] px-4 py-2.5 text-white">
              <div className="flex items-center gap-2">
                <svg viewBox="0 0 32 32" className="h-6 w-6 shrink-0" aria-hidden="true">
                  <path
                    d="M16 2 L28 6 V15 C28 22.5 22.5 27.5 16 30 C9.5 27.5 4 22.5 4 15 V6 Z"
                    fill="#12284C"
                    stroke="#F7931E"
                    strokeWidth="2"
                  />
                  <rect x="13.5" y="8" width="5" height="15" rx="1" fill="#FFFFFF" />
                  <rect x="8.5" y="13" width="15" height="5" rx="1" fill="#FFFFFF" />
                </svg>
                <h2 className="text-[15px] font-bold">Portal Login / पोर्टल लॉगिन</h2>
              </div>
              <Lock className="h-4 w-4 text-[#F7931E]" />
            </div>
            <div className="grid grid-cols-2 text-[13px] font-bold">
              {(["official", "citizen"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => switchMode(m)}
                  className={`border-b-2 py-2.5 ${
                    mode === m
                      ? "border-[#F7931E] bg-white text-[#1B3A6B]"
                      : "border-[#D0D7E2] bg-[#EEF1F5] text-[#5A6B85] hover:bg-[#E3E8EF]"
                  }`}
                >
                  {m === "official" ? "Department Login" : "Citizen Login"}
                </button>
              ))}
            </div>

            <form onSubmit={submit} className="space-y-3 p-4 text-[13px]">
              {mode === "official" && (
                <div>
                  <label htmlFor="role" className="mb-1 block font-semibold text-[#2C3E50]">
                    Designation <span className="text-[#C0392B]">*</span>
                  </label>
                  <select
                    id="role"
                    value={selectedRole}
                    onChange={(e) => changeRole(e.target.value)}
                    className="w-full rounded-sm border border-[#B8C3D4] bg-white px-2.5 py-2"
                  >
                    {officialRoles.map((r) => (
                      <option key={r.role} value={r.role}>
                        {roleLabel(r)}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {showCascade && (
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label htmlFor="blk" className="mb-1 block font-semibold text-[#2C3E50]">Mandal</label>
                    <select
                      id="blk"
                      value={block}
                      onChange={(e) => {
                        setBlock(e.target.value);
                        setSubCenter(SUB_CENTERS[e.target.value][0]);
                      }}
                      className="w-full rounded-sm border border-[#B8C3D4] bg-white px-2 py-2"
                    >
                      {ASR_BLOCKS.map((b) => <option key={b}>{b}</option>)}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="sc" className="mb-1 block font-semibold text-[#2C3E50]">PHC / SC</label>
                    <select
                      id="sc"
                      value={subCenter}
                      onChange={(e) => setSubCenter(e.target.value)}
                      className="w-full rounded-sm border border-[#B8C3D4] bg-white px-2 py-2"
                    >
                      {SUB_CENTERS[block].map((x) => <option key={x}>{x}</option>)}
                    </select>
                  </div>
                </div>
              )}

              <div>
                <label htmlFor="uid" className="mb-1 block font-semibold text-[#2C3E50]">
                  {mode === "citizen"
                    ? "ABHA Number (14-digit)"
                    : selectedRole === "anm" || selectedRole === "phc_mo"
                      ? "HPR ID / Employee ID"
                      : "e-Pramaan User ID"}{" "}
                  <span className="text-[#C0392B]">*</span>
                </label>
                <input
                  id="uid"
                  required
                  value={identifier}
                  onChange={(e) => {
                    setIdentifier(e.target.value);
                    onGovIdChange?.(e.target.value);
                  }}
                  className="w-full rounded-sm border border-[#B8C3D4] px-2.5 py-2"
                />
              </div>

              <div>
                <label htmlFor="otp" className="mb-1 block font-semibold text-[#2C3E50]">
                  OTP <span className="text-[#C0392B]">*</span>
                </label>
                <div className="flex gap-2">
                  <input
                    id="otp"
                    required
                    inputMode="numeric"
                    maxLength={6}
                    placeholder="Enter 6-digit OTP"
                    value={otp}
                    onChange={(e) => setOtp(e.target.value)}
                    className="w-full rounded-sm border border-[#B8C3D4] px-2.5 py-2 tracking-widest"
                  />
                  <button
                    type="button"
                    onClick={sendOtp}
                    className="shrink-0 rounded-sm bg-[#F7931E] px-3 font-bold text-white hover:bg-[#E0800F]"
                  >
                    Get OTP
                  </button>
                </div>
                {otpMsg && <p className="mt-1 text-[12px] text-[#138808]">{otpMsg}</p>}
              </div>

              <div>
                <label htmlFor="cap" className="mb-1 block font-semibold text-[#2C3E50]">
                  Captcha <span className="text-[#C0392B]">*</span>
                </label>
                <div className="flex items-center gap-2">
                  <div className="captcha-box shrink-0 select-none whitespace-nowrap rounded-sm border border-[#B8C3D4] px-3 py-1.5 text-[17px] font-bold italic text-[#1B3A6B]">
                    {captcha.a} + {captcha.b} =
                  </div>
                  <button type="button" onClick={newCaptcha} aria-label="Refresh captcha" className="text-[#1B3A6B] hover:text-[#F7931E]">
                    <RefreshCw className="h-4 w-4" />
                  </button>
                  <input
                    id="cap"
                    required
                    inputMode="numeric"
                    placeholder="Answer"
                    value={captchaInput}
                    onChange={(e) => setCaptchaInput(e.target.value)}
                    className="w-full rounded-sm border border-[#B8C3D4] px-2.5 py-2"
                  />
                </div>
              </div>

              {error && (
                <div className="rounded-sm border-l-4 border-[#C0392B] bg-[#FDEDEC] px-3 py-2 text-[12px] font-semibold text-[#922B21]">
                  {error}
                </div>
              )}

              <div className="grid grid-cols-2 gap-2 pt-1">
                <button
                  type="submit"
                  disabled={busy}
                  className="rounded-sm bg-[#138808] py-2.5 font-bold text-white hover:bg-[#0F6B06] disabled:opacity-60"
                >
                  {busy ? "Please wait…" : "Login"}
                </button>
                <button
                  type="button"
                  onClick={resetForm}
                  className="rounded-sm bg-[#7F8C8D] py-2.5 font-bold text-white hover:bg-[#6C7A7B]"
                >
                  Reset
                </button>
              </div>

              <div className="flex justify-between border-t border-dashed border-[#D0D7E2] pt-2 text-[12px]">
                <a href="https://abha.abdm.gov.in" target="_blank" rel="noreferrer" className="font-semibold text-[#2471A3] hover:underline">
                  Create ABHA Number
                </a>
                <span className="text-[#7F8C8D]">Sandbox OTP: 123456</span>
              </div>
            </form>
          </div>

          <div id="helpline" className="mt-4 overflow-hidden rounded border border-[#B8C3D4] bg-white shadow-sm">
            <div className="bg-[#C0392B] px-4 py-2 text-[14px] font-bold text-white">24×7 Toll-Free Helplines</div>
            {[
              ["104", "AP Health Helpline (Fever / RDT)", "text-[#2471A3]"],
              ["108", "Emergency Ambulance (Severe Malaria)", "text-[#C0392B]"],
              ["14555", "ABDM / ABHA Support", "text-[#138808]"],
            ].map(([num, label, color]) => (
              <div key={num} className="flex items-center gap-3 border-b border-[#EEF1F5] px-4 py-2 last:border-0">
                <PhoneCall className={`h-4 w-4 ${color}`} />
                <span className={`w-14 text-[18px] font-extrabold ${color}`}>{num}</span>
                <span className="text-[12px] text-[#2C3E50]">{label}</span>
              </div>
            ))}
          </div>
        </aside>
      </div>

      {/* Coloured IEC tiles */}
      <section id="iec" className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
        <h3 className="gov-heading mb-4 text-[17px] font-bold text-[#1B3A6B]">
          Malaria Prevention — मलेरिया से बचाव — మలేరియా నివారణ
        </h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {IEC_TILES.map((tile) => {
            const Icon = tile.icon;
            return (
              <div key={tile.title.en} className={`flex items-center gap-3 rounded p-4 text-white shadow-sm ${tile.bg}`}>
                <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-white">
                  <Icon className="h-7 w-7 text-[#2C3E50]" />
                </div>
                <div>
                  <div className="text-[15px] font-extrabold leading-tight">{tile.title[lang]}</div>
                  <div className="mt-0.5 text-[12px] opacity-95">{tile.text[lang]}</div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Scenic ASR District Field Gallery */}
      <section aria-label="ASR District Field Surveillance Gallery" className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h3 className="gov-heading text-[17px] font-bold text-[#1B3A6B]">
            Alluri Sitharama Raju (ASR) District — Field Surveillance &amp; Prevention Gallery
          </h3>
          <span className="rounded-sm bg-[#E8EEF7] px-2.5 py-0.5 text-[11px] font-bold text-[#1B3A6B]">
            Araku • Paderu • Chintapalli • Rampachodavaram
          </span>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {[
            {
              img: "/images/hero-asr-hills.jpg",
              title: "Araku & Paderu Agency Belt",
              desc: "24×7 digital malaria surveillance linking remote Eastern Ghats Primary Health Centres.",
            },
            {
              img: "/images/hero-rdt-asha.jpg",
              title: "Doorstep ASHA RDT Testing",
              desc: "Free bivalent Rapid Diagnostic Tests within 24 hours of fever onset at village level.",
            },
            {
              img: "/images/hero-complete-treatment.jpg",
              title: "LLIN Protection & Complete Cure",
              desc: "Supervised 3-day ACT and 14-day Primaquine radical cure with PHC Medical Officers.",
            },
          ].map((item) => (
            <figure key={item.title} className="overflow-hidden rounded border border-[#D0D7E2] bg-[#F8FAFC] shadow-xs">
              <div className="aspect-video w-full overflow-hidden">
                <img src={item.img} alt={item.title} className="h-full w-full object-cover transition-transform duration-300 hover:scale-105" />
              </div>
              <figcaption className="p-3">
                <div className="text-[13px] font-bold text-[#1B3A6B]">{item.title}</div>
                <p className="mt-0.5 text-[11.5px] leading-snug text-[#5A6B85]">{item.desc}</p>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      {/* Notices + hierarchy */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <section id="guidelines" className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm lg:col-span-7">
          <h3 className="gov-heading mb-3 text-[17px] font-bold text-[#1B3A6B]">Latest Notifications &amp; Circulars</h3>
          <ul className="divide-y divide-[#EEF1F5]">
            {NOTICES.map((n) => (
              <li key={n.text} className="flex items-start gap-3 py-2.5 text-[13px]">
                <span className="mt-0.5 shrink-0 rounded-sm bg-[#E8EEF7] px-2 py-0.5 text-[11px] font-bold text-[#1B3A6B]">{n.date}</span>
                <span className="flex-1 text-[#2C3E50]">{n.text}</span>
                {n.isNew && (
                  <span className="blink shrink-0 rounded-sm bg-[#C0392B] px-1.5 py-0.5 text-[10px] font-extrabold text-white">NEW</span>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm lg:col-span-5">
          <h3 className="gov-heading mb-3 text-[17px] font-bold text-[#1B3A6B]">Programme Access Hierarchy</h3>
          <div className="space-y-2">
            {HIERARCHY.map(([lvl, name, scope, bg]) => (
              <div key={lvl} className="flex items-center gap-3 rounded border border-[#EEF1F5] bg-[#F8FAFC] p-2">
                <span className={`flex h-9 w-9 items-center justify-center rounded-full text-[12px] font-extrabold text-white ${bg}`}>{lvl}</span>
                <div className="flex-1">
                  <div className="text-[13px] font-bold text-[#2C3E50]">{name}</div>
                  <div className="text-[11px] text-[#5A6B85]">{scope}</div>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Important links strip */}
      <section id="links" className="gov-card rounded border border-[#D0D7E2] bg-white p-5 shadow-sm">
        <h3 className="gov-heading mb-4 text-[17px] font-bold text-[#1B3A6B]">Important Links</h3>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
          {LINKS.map(([abbr, name, bg, href]) => (
            <a
              key={abbr}
              href={href}
              target="_blank"
              rel="noreferrer"
              className="group flex flex-col items-center rounded border border-[#D0D7E2] p-3 text-center hover:border-[#F7931E] hover:shadow"
            >
              <span className={`flex h-12 w-12 items-center justify-center rounded-full text-[10px] font-extrabold text-white ${bg}`}>{abbr}</span>
              <span className="mt-2 flex items-center gap-1 text-[11px] font-semibold text-[#2C3E50] group-hover:text-[#1B3A6B]">
                {name} <ExternalLink className="h-3 w-3" />
              </span>
            </a>
          ))}
        </div>
      </section>
    </div>
  );
}
