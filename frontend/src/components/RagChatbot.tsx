import { Fragment, ReactNode, useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Bot,
  ChevronDown,
  ChevronUp,
  MessageSquare,
  Mic,
  MicOff,
  Pill,
  Send,
  ShieldCheck,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import {
  api,
  AuthSession,
  ChatLiveStats,
  ChatResponse,
  ChatSource,
  cleanUserText,
  ClientAction,
  friendlySourceLabel,
  PrescriptionGuidance,
  RiskMetrics,
} from "../api";
import { sharedVoiceEngine, SovereignVoiceEngine, VoiceState } from "../util/VoiceEngine";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  spoken_text?: string;
  lang_code?: string;
  sources?: ChatSource[];
  live_stats?: ChatLiveStats;
  risk_metrics?: RiskMetrics;
  prescription?: PrescriptionGuidance;
}

export interface RagChatbotProps {
  session: AuthSession | null;
  langCode?: string;
  pendingDoc?: { id: number; title: string } | null;
  onClearPendingDoc?: () => void;
  onExecuteAction?: (action: ClientAction) => void;
  currentScreen?: string;
  externalOpen?: boolean;
  onExternalOpenChange?: (open: boolean) => void;
  externalTurn?: { id: string; userText: string; response: ChatResponse } | null;
  selectedDisease?: string;
  onSelectedDiseaseChange?: (disease: string) => void;
  onVoiceSyncTurn?: (userText: string, response: ChatResponse) => void;
}

const DISEASE_OPTIONS = [
  "All Diseases",
  "Malaria",
  "Dengue",
  "Chikungunya",
  "Yellow Fever",
  "Japanese Encephalitis (JE/AES)",
  "Lymphatic Filariasis",
  "Kala-Azar",
  "Zika",
  "Diarrhea (ADD)",
] as const;

const DISEASE_PROMPTS: Record<string, string[]> = {
  Malaria: [
    "What is the ICMR treatment for Plasmodium vivax?",
    "ACT regimen and G6PD/pregnancy safety checks for P. falciparum",
    "What are the LLIN and IRS malaria prevention guidelines?",
  ],
  Dengue: [
    "Dengue NS1 vs IgM ELISA testing window and platelet thresholds",
    "Why are NSAIDs and Aspirin contraindicated in Dengue?",
    "Dengue warning signs requiring immediate hospital referral",
  ],
  Chikungunya: [
    "How to differentiate Chikungunya from Dengue fever?",
    "ICMR supportive management for Chikungunya polyarthralgia",
    "Aedes mosquito Friday Dry Day prevention measures",
  ],
  "Yellow Fever": [
    "MoHFW India Yellow Fever vaccination certificate validity rules",
    "Yellow Fever danger signs and hemorrhagic surveillance",
    "Is Yellow Fever endemic in India and what are IHR travel norms?",
  ],
  "Japanese Encephalitis (JE/AES)": [
    "JE / AES danger signs requiring urgent ICU referral",
    "UIP Japanese Encephalitis vaccination schedule in endemic districts",
    "Culex mosquito control around paddy fields and piggeries",
  ],
  "Lymphatic Filariasis": [
    "NCVBDC MDA drug regimen (DEC + Albendazole / IDA) for Filariasis",
    "MMDP home-based limb washing and hydrocele care guidelines",
    "Night blood smear screening for Wuchereria bancrofti",
  ],
  "Kala-Azar": [
    "When to suspect Kala-Azar and test with rK39 RDT?",
    "Single-dose Liposomal Amphotericin B (L-AmB) protocol",
    "Sandfly vector control and PKDL follow-up guidelines",
  ],
  Zika: [
    "Zika virus symptoms and ICMR pregnancy microcephaly precautions",
    "RT-PCR testing and Aedes vector control for Zika",
    "How is Zika distinguished from Dengue and Chikungunya?",
  ],
  "Diarrhea (ADD)": [
    "Low-osmolarity ORS and 14-day Zinc dosage for Acute Diarrhoea",
    "WHO/ICMR Plan A, B, and C dehydration management",
    "Safe water chlorination and cholera outbreak steps in ASR villages",
  ],
};

const OFFICER_PROMPTS = [
  "What is the ICMR treatment for Plasmodium vivax?",
  "Dengue NS1 testing, warning signs & why NSAIDs are avoided",
  "ORS + Zinc 14-day protocol for Acute Diarrhoeal Disease (ADD)",
  "Explain IHIP Form S/P/L and 1-3-7 surveillance response",
];

const CITIZEN_VOICE_PILLS = [
  "Health Vault",
  "Report danger",
  "I have fever",
  "Took dose",
];

const CITIZEN_PROMPTS = [
  "Summarize my reports",
  "My treatment plan",
  "Fever guidance",
  "Prevention tips",
];

const CORRUPTED_FALLBACK =
  "I have reviewed your health record. Please tap a quick question below or ask me about your symptoms or reports.";

function cleanMarkdownSource(raw: string): string {
  const cleaned = cleanUserText(raw)
    .replace(/\bIMG_[A-Za-z0-9_-]+(?:\.[A-Za-z0-9]+)?\b/gi, "")
    .replace(/\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b/g, "")
    .trim();
  if (/\?{4,}/.test(cleaned)) {
    return CORRUPTED_FALLBACK;
  }
  return cleaned;
}

function renderInlineMarkdown(text: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  const tokenRe = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*)/g;
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = tokenRe.exec(text)) !== null) {
    if (match.index > lastIdx) {
      nodes.push(<Fragment key={key++}>{text.slice(lastIdx, match.index)}</Fragment>);
    }
    const tok = match[0];
    if (tok.startsWith("**") && tok.endsWith("**")) {
      nodes.push(
        <strong key={key++} className="font-bold text-[#0F172A]">
          {tok.slice(2, -2)}
        </strong>
      );
    } else if (tok.startsWith("`") && tok.endsWith("`")) {
      nodes.push(
        <code
          key={key++}
          className="rounded bg-[#EEF2F6] px-1 py-0.5 font-mono text-[11.5px] text-[#1B3A6B]"
        >
          {tok.slice(1, -1)}
        </code>
      );
    } else if (tok.startsWith("*") && tok.endsWith("*")) {
      nodes.push(
        <em key={key++} className="italic">
          {tok.slice(1, -1)}
        </em>
      );
    }
    lastIdx = tokenRe.lastIndex;
  }
  if (lastIdx < text.length) {
    nodes.push(<Fragment key={key++}>{text.slice(lastIdx).replace(/\*{2,}/g, "")}</Fragment>);
  }
  return nodes;
}

function MarkdownMessage({ text }: { text: string }) {
  const cleaned = cleanMarkdownSource(text);
  const lines = cleaned.split(/\r?\n/);
  const blocks: ReactNode[] = [];
  let i = 0;
  let key = 0;

  while (i < lines.length) {
    const rawLine = lines[i];
    const line = rawLine.trim();
    if (!line) {
      i++;
      continue;
    }

    const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      blocks.push(
        <div key={key++} className="mt-1.5 font-extrabold text-[#1B3A6B] first:mt-0">
          {renderInlineMarkdown(headingMatch[2])}
        </div>
      );
      i++;
      continue;
    }

    if (/^[-*•]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*•]\s+/, ""));
        i++;
      }
      blocks.push(
        <ul key={key++} className="my-1 list-disc space-y-0.5 pl-4">
          {items.map((item, idx) => (
            <li key={idx}>{renderInlineMarkdown(item)}</li>
          ))}
        </ul>
      );
      continue;
    }

    if (/^\d+[.)]\s+/.test(line)) {
      const items: string[] = [];
      while (i < lines.length && /^\d+[.)]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+[.)]\s+/, ""));
        i++;
      }
      blocks.push(
        <ol key={key++} className="my-1 list-decimal space-y-0.5 pl-4">
          {items.map((item, idx) => (
            <li key={idx}>{renderInlineMarkdown(item)}</li>
          ))}
        </ol>
      );
      continue;
    }

    blocks.push(
      <p key={key++} className="my-1 first:mt-0 last:mb-0">
        {renderInlineMarkdown(line)}
      </p>
    );
    i++;
  }

  return <div className="space-y-1">{blocks}</div>;
}

function sanitizeDisplayText(raw: string): string {
  const cleaned = cleanUserText(raw)
    .replace(/^\s*#{1,6}\s*/gm, "")
    .replace(/#{2,6}\s*/g, "")
    .replace(/\*{2,}/g, "")
    .replace(/`+/g, "")
    .replace(/\bIMG_[A-Za-z0-9_-]+(?:\.[A-Za-z0-9]+)?\b/gi, "")
    .replace(/\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b/g, "")
    .replace(/[ \t]{2,}/g, " ")
    .trim();
  if (/\?{4,}/.test(cleaned)) {
    return CORRUPTED_FALLBACK;
  }
  return cleaned;
}

function RiskMetricsBar({ metrics }: { metrics: RiskMetrics }) {
  const risk = (metrics.risk_level || "Low").toLowerCase();
  const riskTone =
    risk === "critical" || risk === "high" || risk === "invalid"
      ? "bg-[#FEE2E2] text-[#B91C1C] border-[#FCA5A5]"
      : risk === "moderate" || risk === "unknown"
        ? "bg-[#FEF3C7] text-[#92400E] border-[#FCD34D]"
        : "bg-[#DCFCE7] text-[#15803D] border-[#86EFAC]";

  const urgencyTone =
    metrics.urgency === "Emergency"
      ? "bg-[#C62828] text-white"
      : metrics.urgency === "Urgent"
        ? "bg-[#F7931E] text-white"
        : "bg-[#E2E8F0] text-[#334155]";

  const showSpecies =
    metrics.species_status &&
    metrics.species_status !== "Not Applicable" &&
    metrics.species_status !== "Unknown";

  const biomarkers = Array.isArray(metrics.biomarkers) ? metrics.biomarkers : [];
  const redFlags = Array.isArray(metrics.red_flags) ? metrics.red_flags : [];

  if (!showSpecies && biomarkers.length === 0 && redFlags.length === 0 && risk === "low") {
    return null;
  }

  return (
    <div className="mt-1.5 w-full max-w-[92%] space-y-1.5 rounded-lg border border-[#CBD5E1] bg-white p-2 text-[11px] shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-1.5">
        <div className="flex flex-wrap items-center gap-1">
          <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${riskTone}`}>
            Risk: {metrics.risk_level}
          </span>
          {showSpecies && (
            <span className="rounded-full bg-[#E8EEF7] px-2 py-0.5 text-[10px] font-bold text-[#1B3A6B]">
              {metrics.species_status}
            </span>
          )}
        </div>
        {metrics.urgency && (
          <span className={`rounded px-1.5 py-0.5 text-[9px] font-extrabold uppercase ${urgencyTone}`}>
            {metrics.urgency}
          </span>
        )}
      </div>

      {biomarkers.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {biomarkers.map((b, i) => (
            <span
              key={i}
              className="rounded border border-[#E2E8F0] bg-[#F8FAFC] px-1.5 py-0.5 text-[10px] font-semibold text-[#1E293B]"
            >
              {b}
            </span>
          ))}
        </div>
      )}

      {redFlags.length > 0 && (
        <div className="flex items-start gap-1 rounded border-l-2 border-[#C62828] bg-[#FEF2F2] px-2 py-1 text-[10px] text-[#7F1D1D]">
          <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0 text-[#C62828]" />
          <span>{redFlags.join(" • ")}</span>
        </div>
      )}
    </div>
  );
}

function PrescriptionCard({ rx }: { rx: PrescriptionGuidance }) {
  if (!rx.applicable) return null;
  const safetyChecks = Array.isArray(rx.safety_checks) ? rx.safety_checks : [];
  return (
    <div className="mt-1.5 w-full max-w-[92%] rounded-lg border-2 border-[#138808] bg-[#F0FDF4] p-2.5 text-[11px] text-[#14532D] shadow-sm">
      <div className="flex items-center gap-1.5 font-extrabold text-[#138808]">
        <Pill className="h-3.5 w-3.5" />
        <span>ICMR Prescription Guidance</span>
      </div>
      <div className="mt-1 font-bold text-[#0F172A]">{rx.regimen}</div>
      {rx.dosage_summary && <p className="mt-0.5 text-[10px] text-[#1E293B]">{rx.dosage_summary}</p>}
      {safetyChecks.length > 0 && (
        <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[10px]">
          {safetyChecks.map((sc, i) => (
            <li key={i}>{sc}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function RagChatbot({
  session,
  langCode = "en",
  pendingDoc,
  onClearPendingDoc,
  onExecuteAction,
  currentScreen = "home",
  externalOpen,
  onExternalOpenChange,
  externalTurn,
  selectedDisease: externalSelectedDisease,
  onSelectedDiseaseChange,
  onVoiceSyncTurn,
}: RagChatbotProps) {
  const [internalOpen, setInternalOpen] = useState(false);
  const open = externalOpen !== undefined ? externalOpen : internalOpen;
  const setOpen = (next: boolean) => {
    setInternalOpen(next);
    onExternalOpenChange?.(next);
  };
  const [input, setInput] = useState("");
  const [internalDisease, setInternalDisease] = useState<string>("All Diseases");
  const selectedDisease = externalSelectedDisease !== undefined ? externalSelectedDisease : internalDisease;
  const setSelectedDisease = (next: string) => {
    setInternalDisease(next);
    onSelectedDiseaseChange?.(next);
  };
  const [busy, setBusy] = useState(false);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});
  const [voiceReplyEnabled, setVoiceReplyEnabled] = useState(true);
  const [voiceState, setVoiceState] = useState<VoiceState>("IDLE");
  const [partialTranscript, setPartialTranscript] = useState("");
  const [voiceError, setVoiceError] = useState("");
  const [dictating, setDictating] = useState(false);
  const speechRecRef = useRef<{ stop: () => void } | null>(null);
  const speechSupported =
    typeof window !== "undefined" &&
    Boolean(
      (window as unknown as Record<string, unknown>).SpeechRecognition ||
        (window as unknown as Record<string, unknown>).webkitSpeechRecognition
    );
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Namaste! I am the NCVBDC & IDSP Multi-Disease Health Assistant. Select a disease above or ask me about Malaria, Dengue, Chikungunya, Yellow Fever, JE/AES, Filariasis, Kala-Azar, Zika, or Diarrhea (ADD).",
    },
  ]);

  const endRef = useRef<HTMLDivElement | null>(null);
  const lastExternalTurnIdRef = useRef<string | null>(null);
  const voiceRef = useRef<SovereignVoiceEngine>(sharedVoiceEngine);

  useEffect(() => {
    if (!externalTurn || lastExternalTurnIdRef.current === externalTurn.id) return;
    lastExternalTurnIdRef.current = externalTurn.id;
    const cleanReply = cleanMarkdownSource(
      externalTurn.response.answer || externalTurn.response.spoken_text || ""
    );
    const uTxt = externalTurn.userText.trim();
    setMessages((prev) => [
      ...prev,
      ...(uTxt ? [{ id: `vu-${externalTurn.id}`, role: "user" as const, text: uTxt }] : []),
      {
        id: `va-${externalTurn.id}`,
        role: "assistant" as const,
        text: cleanReply,
        spoken_text: sanitizeDisplayText(externalTurn.response.spoken_text || cleanReply),
        lang_code: externalTurn.response.lang_code || langCode,
        sources: externalTurn.response.sources,
        live_stats: externalTurn.response.live_stats,
        risk_metrics: externalTurn.response.risk_metrics,
        prescription: externalTurn.response.prescription,
      },
    ]);
  }, [externalTurn]);

  const isCitizen = session?.role === "citizen";
  const prompts =
    selectedDisease !== "All Diseases" && DISEASE_PROMPTS[selectedDisease]
      ? DISEASE_PROMPTS[selectedDisease]
      : isCitizen
        ? CITIZEN_PROMPTS
        : OFFICER_PROMPTS;

  useEffect(() => {
    if (open) {
      endRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, open, partialTranscript]);

  useEffect(() => {
    return () => {
      voiceRef.current?.stopAll();
    };
  }, []);

  const buildVoiceCallbacks = () => ({
    onStateChange: setVoiceState,
    onPartialTranscript: setPartialTranscript,
    onFinalTranscript: (finalText: string) => {
      setPartialTranscript("");
      void send(finalText, { viaVoice: true });
    },
    onAudioRecorded: (blob: Blob) => {
      setPartialTranscript("");
      void sendAudioBlob(blob);
    },
    onError: setVoiceError,
    onBargeIn: () => {
      setVoiceError("");
      setPartialTranscript("");
    },
  });

  const handleResponse = (res: ChatResponse, shouldSpeak: boolean) => {
    const cleanText = cleanMarkdownSource(res.answer);
    const spokenClean = sanitizeDisplayText(res.spoken_text || res.answer);
    setMessages((prev) => [
      ...prev,
      {
        id: `a-${Date.now()}`,
        role: "assistant",
        text: cleanText,
        spoken_text: cleanUserText(spokenClean),
        lang_code: res.lang_code || langCode,
        sources: res.sources,
        live_stats: res.live_stats,
        risk_metrics: res.risk_metrics,
        prescription: res.prescription,
      },
    ]);

    if (res.client_action && onExecuteAction) {
      onExecuteAction(res.client_action);
    }

    if (shouldSpeak && voiceReplyEnabled) {
      const toSpeak = cleanUserText(spokenClean);
      if (toSpeak || res.tts_audio_b64) {
        void voiceRef.current?.speakFromAudio({
          ttsAudioB64: res.tts_audio_b64,
          ttsMime: res.tts_mime,
          text: toSpeak,
          langCode: res.lang_code || langCode,
          cb: buildVoiceCallbacks(),
          fetchTtsBlob: (t, l, s) => api.voiceTts(t, l, s),
          enableVadBargeIn: false,
        });
      }
    } else {
      setVoiceState("IDLE");
    }
  };

  const sendAudioBlob = async (blob: Blob) => {
    if (busy) return;
    setVoiceError("");
    setBusy(true);
    try {
      const res = await api.voiceAudioCommand(blob, langCode, {
        abha_id: isCitizen ? session?.identifier : undefined,
        patient_name: session?.user_name,
        role: session?.role ?? "citizen",
        level: session?.level,
        district: session?.district,
        block: session?.block,
        sub_center: session?.sub_center,
        role_title: session?.role_title,
        current_screen: currentScreen,
      });
      if (res.transcript?.trim()) {
        setMessages((prev) => [
          ...prev,
          { id: `u-${Date.now()}`, role: "user", text: res.transcript!.trim() },
        ]);
      }
      handleResponse(res, true);
    } catch {
      setVoiceState("IDLE");
      setVoiceError("Could not transcribe voice right now. Please try again or type your message.");
    } finally {
      setBusy(false);
    }
  };

  const send = async (
    textToSend?: string,
    opts?: { docId?: number; viaVoice?: boolean }
  ) => {
    const query = (textToSend ?? input).trim();
    if (!query || busy) return;
    if (!textToSend) setInput("");
    setVoiceError("");
    sharedVoiceEngine.unlockAudio();
    if (voiceState === "SPEAKING") {
      sharedVoiceEngine.stopAll({ onStateChange: setVoiceState });
    }

    const userMsg: ChatMessage = { id: `u-${Date.now()}`, role: "user", text: query };
    setMessages((prev) => [...prev, userMsg]);
    setBusy(true);

    try {
      const historyTail = messages.slice(-6).map((m) => ({
        role: m.role,
        text: m.text.slice(0, 240),
      }));
      const res = await api.sendVoiceCommand({
        transcript: query,
        lang_code: langCode,
        abha_id: isCitizen ? session?.identifier : undefined,
        patient_name: session?.user_name,
        role: session?.role ?? "citizen",
        level: session?.level,
        district: session?.district,
        block: session?.block,
        sub_center: session?.sub_center,
        role_title: session?.role_title,
        doc_id: opts?.docId,
        current_screen: currentScreen,
        disease: selectedDisease !== "All Diseases" ? selectedDisease : undefined,
        top_k: 4,
        include_audio: false,
        history: historyTail,
      });
      handleResponse(res, true);
      onVoiceSyncTurn?.(query, res);
    } catch {
      setVoiceState("IDLE");
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          text: "Unable to connect right now. Please check your internet connection and try again.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!pendingDoc) return;
    setOpen(true);
    const title = pendingDoc.title || `Report #${pendingDoc.id}`;
    const docId = pendingDoc.id;
    onClearPendingDoc?.();
    void send(`Analyze my report: ${title}`, { docId });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingDoc]);

  const startVoiceCapture = () => {
    sharedVoiceEngine.unlockAudio();
    setVoiceError("");
    setPartialTranscript("");
    voiceRef.current.startListening(langCode, buildVoiceCallbacks());
  };

  const handleMicToggle = () => {
    sharedVoiceEngine.unlockAudio();
    if (voiceState === "LISTENING") {
      voiceRef.current.stopListening({ onStateChange: setVoiceState });
      setPartialTranscript("");
      return;
    }
    if (voiceState === "SPEAKING" || voiceState === "PROCESSING") {
      handleBargeIn();
      return;
    }
    startVoiceCapture();
  };

  const handleBargeIn = () => {
    sharedVoiceEngine.unlockAudio();
    setVoiceError("");
    setPartialTranscript("");
    voiceRef.current.bargeIn(langCode, buildVoiceCallbacks());
  };

  const handleDictateInput = () => {
    if (dictating) {
      speechRecRef.current?.stop();
      setDictating(false);
      return;
    }
    const win = window as unknown as Record<string, unknown>;
    const SpeechRecCtor = (win.SpeechRecognition || win.webkitSpeechRecognition) as
      | (new () => {
          lang: string;
          interimResults: boolean;
          maxAlternatives: number;
          onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
          onerror: (() => void) | null;
          onend: (() => void) | null;
          start: () => void;
          stop: () => void;
        })
      | undefined;
    if (!SpeechRecCtor) return;
    try {
      const rec = new SpeechRecCtor();
      rec.lang = langCode === "te" ? "te-IN" : langCode === "hi" ? "hi-IN" : "en-IN";
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      rec.onresult = (ev) => {
        const spoken = ev.results?.[0]?.[0]?.transcript?.trim();
        if (spoken) {
          setInput((prev) => (prev ? `${prev} ${spoken}` : spoken));
        }
      };
      rec.onerror = () => setDictating(false);
      rec.onend = () => setDictating(false);
      speechRecRef.current = rec;
      setDictating(true);
      rec.start();
    } catch {
      setDictating(false);
    }
  };

  return (
    <div className={`fixed right-3 z-[1200] sm:right-4 ${session ? "bottom-24 md:bottom-4" : "bottom-3 sm:bottom-4"}`}>
      {!open ? (
        <button
          type="button"
          onClick={() => setOpen(true)}
          aria-label="Open Malaria AI Assistant"
          className="flex items-center gap-1.5 rounded-full border-2 border-[#F7931E] bg-[#1B3A6B] px-3 py-2 text-[12px] font-bold text-white shadow-lg transition hover:bg-[#12284C] sm:gap-2 sm:px-4 sm:py-2.5 sm:text-[13px]"
        >
          <MessageSquare className="h-4 w-4 text-[#F7931E]" />
          <span>Malaria AI Assistant</span>
        </button>
      ) : (
        <section
          aria-label="Malaria Health Assistant"
          className={`flex w-[min(380px,calc(100vw-1.5rem))] flex-col overflow-hidden rounded-lg border border-[#1B3A6B] bg-white shadow-2xl ${
            session
              ? "h-[min(500px,calc(100dvh-11.5rem))] md:h-[min(520px,calc(100dvh-6.5rem))]"
              : "h-[min(520px,calc(100dvh-6.5rem))]"
          }`}
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b-2 border-[#F7931E] bg-[#1B3A6B] px-3.5 py-2.5 text-white">
            <div className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-[#F7931E]" />
              <div>
                <div className="text-[13px] font-bold leading-tight">NCVBDC Health AI Assistant</div>
                <div className="text-[10px] text-[#C9D3E3]">
                  {isCitizen ? `Linked to ${session?.user_name}` : "ICMR • NCVBDC • IDSP Multi-Disease Guide"}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => {
                  if (voiceState === "SPEAKING") {
                    voiceRef.current?.stopAll({ onStateChange: setVoiceState });
                  }
                  setVoiceReplyEnabled((v) => !v);
                }}
                aria-label={voiceReplyEnabled ? "Mute voice replies" : "Enable voice replies"}
                title={voiceReplyEnabled ? "Voice replies ON" : "Voice replies OFF"}
                className="rounded p-1 hover:bg-white/15"
              >
                {voiceReplyEnabled ? <Volume2 className="h-4 w-4 text-[#F7931E]" /> : <VolumeX className="h-4 w-4 text-[#94A3B8]" />}
              </button>
              <button
                type="button"
                onClick={() => {
                  voiceRef.current?.stopAll({ onStateChange: setVoiceState });
                  setOpen(false);
                }}
                aria-label="Close AI Assistant"
                className="rounded p-1 hover:bg-white/15"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Disease / Syndrome Selector Pill Bar */}
          <div className="border-b border-[#D0D7E2] bg-[#EEF3FA] px-2.5 py-1.5">
            <div className="no-scrollbar flex items-center gap-1 overflow-x-auto">
              {DISEASE_OPTIONS.map((d) => {
                const active = selectedDisease === d;
                return (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setSelectedDisease(d)}
                    className={`shrink-0 rounded-full px-2.5 py-0.5 text-[10px] font-bold transition-colors ${
                      active
                        ? "bg-[#1B3A6B] text-white shadow-xs"
                        : "border border-[#CBD5E1] bg-white text-[#1B3A6B] hover:border-[#F7931E]"
                    }`}
                  >
                    {d === "Japanese Encephalitis (JE/AES)" ? "JE / AES" : d}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-3 overflow-y-auto bg-[#F4F7FB] p-3 text-[13px]">
            {messages.map((m) => {
              const sourceTitles =
                m.sources && m.sources.length > 0
                  ? Array.from(
                      new Set(
                        m.sources
                          .map((src) => friendlySourceLabel(src.folder, src.file, src.section))
                          .filter(Boolean)
                      )
                    )
                  : [];
              const sourcesOpen = Boolean(expandedSources[m.id]);

              return (
                <div
                  key={m.id}
                  className={`flex items-start gap-2 ${m.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  {m.role === "assistant" && (
                    <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#1B3A6B]/10 text-[#1B3A6B]">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}
                  <div className={`flex max-w-[85%] flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
                    <div
                      className={`rounded-2xl px-3.5 py-2.5 text-[13px] leading-relaxed shadow-sm ${
                        m.role === "user"
                          ? "whitespace-pre-wrap rounded-br-sm bg-[#1B3A6B] text-white"
                          : "rounded-bl-sm border border-[#E2E8F0] bg-white text-[#1E293B]"
                      }`}
                    >
                      {m.role === "assistant" ? <MarkdownMessage text={m.text} /> : m.text}
                    </div>
                    {m.role === "assistant" && (
                      <div className="mt-1 flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            sharedVoiceEngine.unlockAudio();
                            if (voiceState === "SPEAKING") {
                              sharedVoiceEngine.stopAll({ onStateChange: setVoiceState });
                              return;
                            }
                            const spoken = (m.spoken_text || sanitizeDisplayText(m.text)).slice(0, 420);
                            const hasIndic = /[\u0900-\u0D7F]/.test(spoken);
                            const ttsLang = hasIndic ? (m.lang_code || langCode) : "en";
                            if (spoken) {
                              void sharedVoiceEngine.speakFromAudio({
                                text: spoken,
                                langCode: ttsLang,
                                cb: buildVoiceCallbacks(),
                                fetchTtsBlob: (t, l, s) => api.voiceTts(t, l, s),
                                enableVadBargeIn: false,
                              });
                            }
                          }}
                          className="inline-flex items-center gap-1 rounded-full border border-[#CBD5E1] bg-white px-2 py-0.5 text-[10px] font-semibold text-[#1B3A6B] hover:border-[#F7931E] hover:bg-[#FFF8E7]"
                        >
                          {voiceState === "SPEAKING" ? (
                            <>
                              <VolumeX className="h-3 w-3 text-[#C62828]" />
                              <span>Stop</span>
                            </>
                          ) : (
                            <>
                              <Volume2 className="h-3 w-3 text-[#138808]" />
                              <span>Listen</span>
                            </>
                          )}
                        </button>
                      </div>
                    )}
                    {m.role === "assistant" && m.risk_metrics && <RiskMetricsBar metrics={m.risk_metrics} />}
                    {m.role === "assistant" && m.prescription && <PrescriptionCard rx={m.prescription} />}
                    {m.role === "assistant" && sourceTitles.length > 0 && (
                      <div className="mt-1.5 flex flex-col items-start gap-1">
                        <button
                          type="button"
                          onClick={() =>
                            setExpandedSources((prev) => ({ ...prev, [m.id]: !prev[m.id] }))
                          }
                          className="inline-flex items-center gap-1.5 rounded-full border border-[#138808]/25 bg-[#F0FDF4] px-2.5 py-0.5 text-[10px] font-semibold text-[#138808] transition hover:bg-[#DCFCE7]"
                        >
                          <ShieldCheck className="h-3 w-3" />
                          <span>Verified by ICMR-NIMR &amp; NCVBDC Guidelines</span>
                          {sourcesOpen ? (
                            <ChevronUp className="h-3 w-3" />
                          ) : (
                            <ChevronDown className="h-3 w-3" />
                          )}
                        </button>
                        {sourcesOpen && (
                          <ul className="w-full rounded-lg border border-[#E2E8F0] bg-white/90 px-3 py-1.5 text-[11px] text-[#475569] shadow-sm">
                            {sourceTitles.map((title) => (
                              <li key={title} className="py-0.5">
                                • {title}
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
            {busy && (
              <div className="inline-block rounded-lg border border-[#D0D7E2] bg-white px-3 py-2 text-[12px] text-[#5A6B85]">
                Finding the best answer...
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Sovereign Voice & Barge-In Status Strip */}
          {(voiceState === "LISTENING" || voiceState === "SPEAKING" || voiceState === "PROCESSING" || voiceError) && (
            <div className="border-t border-[#CBD5E1] bg-[#EEF4FF] px-3 py-1.5 text-[11px]">
              {voiceState === "LISTENING" && (
                <div className="flex items-center justify-between gap-2 text-[#1B3A6B]">
                  <span className="font-bold">
                    Listening ({langCode.toUpperCase()}):{" "}
                    <span className="font-normal text-[#334155]">
                      {partialTranscript || "Speak now..."}
                    </span>
                  </span>
                  <button
                    type="button"
                    onClick={() => voiceRef.current.stopListening({ onStateChange: setVoiceState })}
                    className="shrink-0 rounded bg-[#C62828] px-2 py-0.5 text-[10px] font-bold text-white"
                  >
                    Stop
                  </button>
                </div>
              )}
              {(voiceState === "SPEAKING" || voiceState === "PROCESSING") && (
                <div className="flex items-center justify-between gap-2 text-[#138808]">
                  <span className="inline-flex items-center gap-1.5 font-bold">
                    <Volume2 className="h-3.5 w-3.5 animate-pulse" />
                    {voiceState === "PROCESSING" ? "Thinking..." : "Speaking answer..."}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => voiceRef.current.stopAll({ onStateChange: setVoiceState })}
                      className="shrink-0 rounded bg-[#C62828] px-2 py-1 text-[10px] font-extrabold text-white shadow hover:bg-[#991B1B]"
                    >
                      Stop
                    </button>
                    <button
                      type="button"
                      onClick={handleBargeIn}
                      className="shrink-0 rounded bg-[#F7931E] px-2.5 py-1 text-[10px] font-extrabold text-white shadow hover:bg-[#D97706]"
                    >
                      Barge-In &amp; Speak
                    </button>
                  </div>
                </div>
              )}
              {voiceError && <div className="font-semibold text-[#B91C1C]">{voiceError}</div>}
            </div>
          )}

          {/* Quick natural voice command pills + prompts */}
          <div className="flex flex-col gap-1 border-t border-[#E3E8EF] bg-white px-2.5 py-1.5">
            {isCitizen && (
              <div className="flex gap-1.5 overflow-x-auto">
                {CITIZEN_VOICE_PILLS.map((cmd) => (
                  <button
                    key={cmd}
                    type="button"
                    onClick={() => void send(cmd, { viaVoice: true })}
                    className="shrink-0 rounded-full border border-[#F7931E]/60 bg-[#FFF8E7] px-2.5 py-0.5 text-[10px] font-bold text-[#9A3412] hover:bg-[#FFEDD5]"
                  >
                    {cmd}
                  </button>
                ))}
              </div>
            )}
            <div className="flex gap-1.5 overflow-x-auto">
              {prompts.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => void send(q)}
                  className="shrink-0 rounded-full border border-[#B8C3D4] bg-[#F4F7FB] px-2.5 py-1 text-[10px] font-semibold text-[#1B3A6B] hover:border-[#F7931E] hover:bg-[#FFF8E7]"
                >
                  {q.length > 36 ? q.slice(0, 34) + "..." : q}
                </button>
              ))}
            </div>
          </div>

          {/* Input + Sovereign Mic */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void send();
            }}
            className="flex items-center gap-1.5 border-t border-[#D0D7E2] bg-white p-2.5"
          >
            <button
              type="button"
              onClick={handleMicToggle}
              aria-label={voiceState === "LISTENING" ? "Stop voice input" : "Speak in your language"}
              title={voiceState === "SPEAKING" ? "Stop & Speak (Barge-In)" : "Speak in your language"}
              className={`inline-flex shrink-0 items-center justify-center rounded p-2 text-white transition ${
                voiceState === "LISTENING"
                  ? "animate-pulse bg-[#C62828]"
                  : voiceState === "SPEAKING"
                    ? "bg-[#F7931E]"
                    : "bg-[#1B3A6B] hover:bg-[#12284C]"
              }`}
            >
              {voiceState === "LISTENING" ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={dictating ? "Listening to dictation..." : "Ask or tap mic to speak..."}
              className="min-w-0 flex-1 rounded border border-[#B8C3D4] px-2.5 py-1.5 text-[12px] focus:border-[#1B3A6B] focus:outline-none"
            />
            {speechSupported && (
              <button
                type="button"
                onClick={handleDictateInput}
                aria-label={dictating ? "Stop speech dictation" : "Dictate query into input"}
                title={dictating ? "Stop dictation" : `Dictate (${langCode.toUpperCase()})`}
                className={`inline-flex shrink-0 items-center justify-center rounded border px-2 py-2 text-[11px] font-bold transition ${
                  dictating
                    ? "animate-pulse border-[#C62828] bg-[#FEE2E2] text-[#B91C1C]"
                    : "border-[#B8C3D4] bg-[#F8FAFC] text-[#1B3A6B] hover:border-[#F7931E]"
                }`}
              >
                <Mic className="h-3.5 w-3.5" />
              </button>
            )}
            <button
              type="submit"
              disabled={busy || !input.trim()}
              aria-label="Send message"
              className="inline-flex shrink-0 items-center justify-center rounded bg-[#138808] p-2 text-white hover:bg-[#0F6B06] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </section>
      )}
    </div>
  );
}
