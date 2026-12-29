import { useEffect, useRef, useState } from "react";
import { BookOpen, Bot, MessageSquare, Send, X } from "lucide-react";
import {
  api,
  AuthSession,
  ChatLiveStats,
  ChatSource,
  cleanUserText,
  friendlySourceLabel,
} from "../api";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  sources?: ChatSource[];
  live_stats?: ChatLiveStats;
}

const OFFICER_PROMPTS = [
  "What is the ICMR treatment for Plasmodium vivax?",
  "How are ASR District blocks monitored and what are current live stats?",
  "Explain IHIP Form S/P/L and ABDM FHIR integration",
  "What are the LLIN and IRS malaria prevention guidelines?",
];

const CITIZEN_PROMPTS = [
  "Summarize my uploaded reports",
  "What is my current treatment?",
  "Status of my cleanup reports",
  "How to prevent mosquito breeding?",
];

export function RagChatbot({ session }: { session: AuthSession | null }) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Namaste! I am the Malaria Mukt Health Assistant. Ask me about malaria symptoms, testing, ICMR treatment plans, prevention, or your health records.",
    },
  ]);
  const endRef = useRef<HTMLDivElement | null>(null);
  const isCitizen = session?.role === "citizen";
  const prompts = isCitizen ? CITIZEN_PROMPTS : OFFICER_PROMPTS;

  useEffect(() => {
    if (open) {
      endRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, open]);

  const send = async (textToSend?: string) => {
    const query = (textToSend ?? input).trim();
    if (!query || busy) return;
    if (!textToSend) setInput("");

    const userMsg: ChatMessage = { id: `u-${Date.now()}`, role: "user", text: query };
    setMessages((prev) => [...prev, userMsg]);
    setBusy(true);

    try {
      const res = await api.sendChat(query, {
        top_k: 4,
        abha_id: isCitizen ? session?.identifier : undefined,
        patient_name: isCitizen ? session?.user_name : undefined,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          text: cleanUserText(res.answer),
          sources: res.sources,
          live_stats: res.live_stats,
        },
      ]);
    } catch {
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

  return (
    <div className="fixed bottom-3 right-3 z-[1200] sm:bottom-4 sm:right-4">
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
          className="flex h-[min(480px,calc(100dvh-5.5rem))] w-[min(360px,calc(100vw-1.5rem))] flex-col overflow-hidden rounded-lg border border-[#1B3A6B] bg-white shadow-2xl"
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b-2 border-[#F7931E] bg-[#1B3A6B] px-3.5 py-2.5 text-white">
            <div className="flex items-center gap-2">
              <Bot className="h-5 w-5 text-[#F7931E]" />
              <div>
                <div className="text-[13px] font-bold leading-tight">Malaria Health Assistant</div>
                <div className="text-[10px] text-[#C9D3E3]">
                  {isCitizen ? `Linked to ${session?.user_name}` : "Official ICMR & NCVBDC Health Guide"}
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close AI Assistant"
              className="rounded p-1 hover:bg-white/15"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-3 overflow-y-auto bg-[#F4F7FB] p-3 text-[12px]">
            {messages.map((m) => (
              <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
                <div
                  className={`max-w-[90%] whitespace-pre-wrap rounded-lg px-3 py-2 leading-relaxed shadow-sm ${
                    m.role === "user"
                      ? "bg-[#1B3A6B] text-white"
                      : "border border-[#D0D7E2] bg-white text-[#1E293B]"
                  }`}
                >
                  {m.text}
                </div>
                {m.sources && m.sources.length > 0 && (
                  <div className="mt-1.5 flex max-w-[90%] flex-wrap gap-1">
                    {m.sources.map((src, i) => (
                      <span
                        key={`${src.folder}-${src.file}-${i}`}
                        title={src.snippet}
                        className="inline-flex items-center gap-1 rounded border border-[#B8C3D4] bg-[#E8EEF7] px-1.5 py-0.5 text-[10px] font-semibold text-[#1B3A6B]"
                      >
                        <BookOpen className="h-2.5 w-2.5" />
                        {friendlySourceLabel(src.folder, src.file, src.section)}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {busy && (
              <div className="inline-block rounded-lg border border-[#D0D7E2] bg-white px-3 py-2 text-[12px] text-[#5A6B85]">
                Finding the best answer...
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Quick prompts */}
          <div className="flex gap-1.5 overflow-x-auto border-t border-[#E3E8EF] bg-white px-2.5 py-1.5">
            {prompts.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => send(q)}
                className="shrink-0 rounded-full border border-[#B8C3D4] bg-[#F4F7FB] px-2.5 py-1 text-[10px] font-semibold text-[#1B3A6B] hover:border-[#F7931E] hover:bg-[#FFF8E7]"
              >
                {q.length > 36 ? q.slice(0, 34) + "..." : q}
              </button>
            ))}
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
            className="flex items-center gap-2 border-t border-[#D0D7E2] bg-white p-2.5"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about symptoms, treatment, or reports..."
              className="flex-1 rounded border border-[#B8C3D4] px-2.5 py-1.5 text-[12px] focus:border-[#1B3A6B] focus:outline-none"
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              aria-label="Send message"
              className="inline-flex items-center justify-center rounded bg-[#138808] p-2 text-white hover:bg-[#0F6B06] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </section>
      )}
    </div>
  );
}
