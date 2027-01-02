/**
 * 100% Sovereign Browser Voice Engine (ZERO external API keys).
 * Uses Piper neural WAV playback (HTMLAudioElement) + Web SpeechRecognition /
 * MediaRecorder Whisper fallback + window.speechSynthesis fallback,
 * with <20ms real-time Barge-In and optional AudioContext VAD interruption.
 */

export type VoiceState = "IDLE" | "LISTENING" | "PROCESSING" | "SPEAKING";

export const INDIAN_BCP47_MAP: Record<string, string> = {
  te: "te-IN",
  hi: "hi-IN",
  en: "en-IN",
  ta: "ta-IN",
  kn: "kn-IN",
  ml: "ml-IN",
  mr: "mr-IN",
  bn: "bn-IN",
  gu: "gu-IN",
  or: "or-IN",
  pa: "pa-IN",
  as: "as-IN",
  ur: "ur-IN",
  sa: "sa-IN",
  ks: "ks-IN",
  kok: "kok-IN",
  mni: "mni-IN",
  ne: "ne-IN",
  sd: "sd-IN",
  brx: "brx-IN",
  doi: "doi-IN",
  mai: "mai-IN",
  sat: "sat-IN",
};

export function toBcp47Locale(langCode = "en"): string {
  const clean = langCode.trim().toLowerCase().split("-")[0];
  return INDIAN_BCP47_MAP[clean] || "en-IN";
}

interface SpeechRecognitionAlternativeLike {
  transcript: string;
  confidence: number;
}

interface SpeechRecognitionResultLike {
  isFinal: boolean;
  length: number;
  [index: number]: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: {
    length: number;
    [index: number]: SpeechRecognitionResultLike;
  };
}

interface SpeechRecognitionErrorEventLike {
  error: string;
}

interface SpeechRecognitionInstance {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  maxAlternatives: number;
  onstart: (() => void) | null;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: ((ev: SpeechRecognitionErrorEventLike) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}

export interface VoiceCallbacks {
  onStateChange?: (state: VoiceState) => void;
  onPartialTranscript?: (text: string) => void;
  onFinalTranscript?: (text: string) => void;
  onAudioRecorded?: (blob: Blob) => void;
  onError?: (message: string) => void;
  onBargeIn?: () => void;
}

export class SovereignVoiceEngine {
  private state: VoiceState = "IDLE";
  private recognition: SpeechRecognitionInstance | null = null;
  private mediaRecorder: MediaRecorder | null = null;
  private mediaChunks: BlobPart[] = [];
  private recordStream: MediaStream | null = null;
  private recordAutoStopTimer: number | null = null;
  private cancelRecordOnStop = false;
  private audioEl: HTMLAudioElement | null = null;
  private persistentAudioEl: HTMLAudioElement | null = null;
  private audioUnlocked = false;
  private playbackCtx: AudioContext | null = null;
  private activeSourceNode: AudioBufferSourceNode | null = null;
  private audioObjectUrl: string | null = null;
  private audioCtx: AudioContext | null = null;
  private micStream: MediaStream | null = null;
  private vadRafId: number | null = null;
  private bargeInTriggered = false;
  private speakSessionId = 0;
  private ttsAbortController: AbortController | null = null;

  /**
   * Synchronously unlock Web Audio API AudioContext, HTMLAudioElement, and speechSynthesis
   * inside a user gesture so async /api/voice/tts playback is never blocked by Chrome/Android.
   */
  unlockAudio(): void {
    if (typeof window === "undefined") return;
    try {
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (AudioCtx) {
        if (!this.playbackCtx || this.playbackCtx.state === "closed") {
          this.playbackCtx = new AudioCtx();
        }
        if (this.playbackCtx.state === "suspended") {
          void this.playbackCtx.resume();
        }
        // Play a 1-sample silent buffer to permanently unlock AudioContext output
        const silentBuf = this.playbackCtx.createBuffer(1, 1, 22050);
        const src = this.playbackCtx.createBufferSource();
        src.buffer = silentBuf;
        src.connect(this.playbackCtx.destination);
        src.start(0);
      }
      if (!this.persistentAudioEl && typeof Audio !== "undefined") {
        this.persistentAudioEl = new Audio();
        this.persistentAudioEl.preload = "auto";
      }
      if (this.persistentAudioEl && !this.audioUnlocked) {
        this.persistentAudioEl.src =
          "data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA";
        const p = this.persistentAudioEl.play();
        if (p && typeof p.then === "function") {
          p.then(() => {
            this.persistentAudioEl?.pause();
            if (this.persistentAudioEl) this.persistentAudioEl.currentTime = 0;
            this.audioUnlocked = true;
          }).catch(() => {
            // ignore
          });
        }
      }
      if (this.isSynthesisSupported) {
        window.speechSynthesis.resume();
      }
    } catch {
      // ignore
    }
  }

  get isRecognitionSupported(): boolean {
    if (typeof window === "undefined") return false;
    const w = window as unknown as Record<string, unknown>;
    return Boolean(w.SpeechRecognition || w.webkitSpeechRecognition);
  }

  get isMediaRecorderSupported(): boolean {
    return (
      typeof window !== "undefined" &&
      "MediaRecorder" in window &&
      typeof navigator !== "undefined" &&
      Boolean(navigator.mediaDevices?.getUserMedia)
    );
  }

  get isSynthesisSupported(): boolean {
    return typeof window !== "undefined" && "speechSynthesis" in window;
  }

  getState(): VoiceState {
    return this.state;
  }

  private setState(next: VoiceState, cb?: VoiceCallbacks) {
    this.state = next;
    cb?.onStateChange?.(next);
  }

  /**
   * Cancel active speech in <20ms and immediately start listening.
   */
  bargeIn(langCode: string, cb?: VoiceCallbacks): void {
    this.unlockAudio();
    this.stopSpeakingInternal();
    cb?.onBargeIn?.();
    this.startListening(langCode, cb);
  }

  startListening(langCode: string, cb?: VoiceCallbacks): void {
    this.stopSpeakingInternal();
    this.stopRecognitionInternal();
    this.stopMediaRecorderInternal(true);

    if (!this.isRecognitionSupported) {
      if (cb?.onAudioRecorded && this.isMediaRecorderSupported) {
        void this.startMediaRecorder(cb);
      } else {
        cb?.onError?.("Voice input is not supported in this browser. Please type your question.");
        this.setState("IDLE", cb);
      }
      return;
    }

    const w = window as unknown as Record<string, new () => SpeechRecognitionInstance>;
    const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
    const rec = new Ctor();
    rec.lang = toBcp47Locale(langCode);
    rec.interimResults = true;
    rec.continuous = false;
    rec.maxAlternatives = 1;

    let finalSent = false;

    rec.onstart = () => {
      this.setState("LISTENING", cb);
    };

    rec.onresult = (ev: SpeechRecognitionEventLike) => {
      let interim = "";
      let finalChunk = "";
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const res = ev.results[i];
        const txt = res[0]?.transcript ?? "";
        if (res.isFinal) {
          finalChunk += txt;
        } else {
          interim += txt;
        }
      }
      if (interim.trim()) {
        cb?.onPartialTranscript?.(interim.trim());
      }
      if (finalChunk.trim() && !finalSent) {
        finalSent = true;
        cb?.onPartialTranscript?.(finalChunk.trim());
        this.setState("PROCESSING", cb);
        cb?.onFinalTranscript?.(finalChunk.trim());
      }
    };

    rec.onerror = (ev: SpeechRecognitionErrorEventLike) => {
      if (ev.error === "aborted") return;
      if (ev.error === "not-allowed") {
        cb?.onError?.("Microphone permission was denied. Please allow mic access.");
        this.setState("IDLE", cb);
        return;
      }
      // Fall back to MediaRecorder -> Whisper STT when SpeechRecognition fails
      if (cb?.onAudioRecorded && this.isMediaRecorderSupported) {
        this.stopRecognitionInternal();
        void this.startMediaRecorder(cb);
        return;
      }
      const msg =
        ev.error === "no-speech"
          ? "No speech detected. Tap mic and try again."
          : `Voice recognition error (${ev.error}).`;
      cb?.onError?.(msg);
      this.setState("IDLE", cb);
    };

    rec.onend = () => {
      if (this.recognition === rec) {
        this.recognition = null;
      }
      if (!finalSent && this.state === "LISTENING") {
        this.setState("IDLE", cb);
      }
    };

    this.recognition = rec;
    try {
      rec.start();
    } catch {
      this.recognition = null;
      if (cb?.onAudioRecorded && this.isMediaRecorderSupported) {
        void this.startMediaRecorder(cb);
      } else {
        this.setState("IDLE", cb);
        cb?.onError?.("Could not start microphone. Please try again.");
      }
    }
  }

  private async startMediaRecorder(cb?: VoiceCallbacks): Promise<void> {
    if (!this.isMediaRecorderSupported) {
      this.setState("IDLE", cb);
      cb?.onError?.("Microphone recording is not supported in this browser.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.recordStream = stream;
      const candidates = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/ogg",
        "audio/wav",
      ];
      const mimeType = candidates.find((m) => MediaRecorder.isTypeSupported(m)) || "";
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      this.mediaRecorder = recorder;
      this.mediaChunks = [];
      this.cancelRecordOnStop = false;

      recorder.ondataavailable = (ev: BlobEvent) => {
        if (ev.data && ev.data.size > 0) {
          this.mediaChunks.push(ev.data);
        }
      };

      recorder.onstop = () => {
        if (this.recordAutoStopTimer !== null) {
          window.clearTimeout(this.recordAutoStopTimer);
          this.recordAutoStopTimer = null;
        }
        const chunks = this.mediaChunks;
        const type = recorder.mimeType || mimeType || "audio/webm";
        const cancelled = this.cancelRecordOnStop;
        this.mediaChunks = [];
        this.mediaRecorder = null;
        if (this.recordStream) {
          this.recordStream.getTracks().forEach((t) => t.stop());
          this.recordStream = null;
        }
        if (cancelled) {
          return;
        }
        const blob = new Blob(chunks, { type });
        if (blob.size > 0 && cb?.onAudioRecorded) {
          this.setState("PROCESSING", cb);
          cb.onAudioRecorded(blob);
        } else {
          this.setState("IDLE", cb);
        }
      };

      recorder.onerror = () => {
        this.stopMediaRecorderInternal(true);
        this.setState("IDLE", cb);
        cb?.onError?.("Microphone recording failed. Please try again.");
      };

      recorder.start();
      this.setState("LISTENING", cb);
      cb?.onPartialTranscript?.("Recording voice...");

      // Auto-stop after 8 seconds to keep interaction snappy
      this.recordAutoStopTimer = window.setTimeout(() => {
        if (this.mediaRecorder && this.mediaRecorder.state === "recording") {
          this.mediaRecorder.stop();
        }
      }, 8000);
    } catch {
      this.stopMediaRecorderInternal(true);
      this.setState("IDLE", cb);
      cb?.onError?.("Microphone permission was denied. Please allow mic access.");
    }
  }

  stopListening(cb?: VoiceCallbacks): void {
    this.stopRecognitionInternal();
    if (this.mediaRecorder && this.mediaRecorder.state === "recording") {
      this.cancelRecordOnStop = false;
      this.mediaRecorder.stop();
      return;
    }
    if (this.state === "LISTENING") {
      this.setState("IDLE", cb);
    }
  }

  /**
   * Play Piper neural WAV audio (from base64 or /api/voice/tts Blob),
   * falling back cleanly to browser SpeechSynthesis if unavailable.
   */
  async speakFromAudio(opts: {
    ttsAudioB64?: string | null;
    ttsMime?: string | null;
    text?: string;
    langCode: string;
    cb?: VoiceCallbacks;
    fetchTtsBlob?: (text: string, lang: string, signal?: AbortSignal) => Promise<Blob | null>;
    enableVadBargeIn?: boolean;
  }): Promise<void> {
    const clean = (opts.text || "").trim();
    this.stopSpeakingInternal();
    const mySession = this.speakSessionId;
    let blob: Blob | null = null;

    if (opts.ttsAudioB64) {
      try {
        const bin = atob(opts.ttsAudioB64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) {
          bytes[i] = bin.charCodeAt(i);
        }
        blob = new Blob([bytes], { type: opts.ttsMime || "audio/wav" });
      } catch {
        blob = null;
      }
    }

    if (!blob && clean && opts.fetchTtsBlob) {
      const controller = new AbortController();
      this.ttsAbortController = controller;
      try {
        blob = await Promise.race<Blob | null>([
          opts.fetchTtsBlob(clean, opts.langCode, controller.signal),
          new Promise<null>((resolve) =>
            window.setTimeout(() => {
              controller.abort();
              resolve(null);
            }, 10000)
          ),
        ]);
      } catch {
        blob = null;
      } finally {
        if (this.ttsAbortController === controller) {
          this.ttsAbortController = null;
        }
      }
    }

    if (mySession !== this.speakSessionId) {
      return;
    }

    if (blob && blob.size > 0) {
      const played = await this.playAudioBlob(
        blob,
        opts.langCode,
        opts.cb,
        opts.enableVadBargeIn,
        mySession
      );
      if (played || mySession !== this.speakSessionId) return;
    }

    if (mySession !== this.speakSessionId) {
      return;
    }

    if (clean) {
      this.speak(clean, opts.langCode, opts.cb, {
        enableVadBargeIn: opts.enableVadBargeIn,
      });
    } else {
      this.setState("IDLE", opts.cb);
    }
  }

  private async playAudioBlob(
    blob: Blob,
    langCode: string,
    cb?: VoiceCallbacks,
    enableVadBargeIn?: boolean,
    sessionId?: number
  ): Promise<boolean> {
    if (typeof window === "undefined") {
      return false;
    }
    if (sessionId !== undefined && sessionId !== this.speakSessionId) {
      return false;
    }

    this.stopRecognitionInternal();
    this.stopMediaRecorderInternal(true);
    this.stopVadMonitor();
    this.revokeAudioInternal();
    this.bargeInTriggered = false;

    // 1. Primary path: Fresh HTMLAudioElement (routes cleanly to OS/mobile media speaker)
    if (typeof Audio !== "undefined") {
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.volume = 1.0;
      audio.preload = "auto";
      this.audioObjectUrl = url;
      this.audioEl = audio;

      audio.onplay = () => {
        if (sessionId !== undefined && sessionId !== this.speakSessionId) {
          audio.pause();
          return;
        }
        this.setState("SPEAKING", cb);
        if (enableVadBargeIn) {
          void this.startVadMonitor(langCode, cb);
        }
      };

      audio.onended = () => {
        this.stopVadMonitor();
        this.revokeAudioInternal();
        if (!this.bargeInTriggered && this.state === "SPEAKING") {
          this.setState("IDLE", cb);
        }
      };

      audio.onerror = () => {
        this.stopVadMonitor();
        this.revokeAudioInternal();
        if (!this.bargeInTriggered) {
          this.setState("IDLE", cb);
        }
      };

      try {
        this.setState("SPEAKING", cb);
        await audio.play();
        return true;
      } catch {
        this.stopVadMonitor();
        this.revokeAudioInternal();
      }
    }

    // 2. Fallback path: Unlocked Web Audio API AudioContext (if <audio>.play() hit NotAllowedError)
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (AudioCtx) {
      try {
        if (!this.playbackCtx || this.playbackCtx.state === "closed") {
          this.playbackCtx = new AudioCtx();
        }
        const ctx = this.playbackCtx;
        if (ctx.state === "suspended") {
          await ctx.resume();
        }
        const arrayBuf = await blob.arrayBuffer();
        if (sessionId !== undefined && sessionId !== this.speakSessionId) {
          return false;
        }
        const audioBuf = await ctx.decodeAudioData(arrayBuf.slice(0));
        if (sessionId !== undefined && sessionId !== this.speakSessionId) {
          return false;
        }
        const src = ctx.createBufferSource();
        src.buffer = audioBuf;
        src.connect(ctx.destination);
        this.activeSourceNode = src;
        src.onended = () => {
          if (this.activeSourceNode === src) {
            this.activeSourceNode = null;
          }
          this.stopVadMonitor();
          if (!this.bargeInTriggered && this.state === "SPEAKING") {
            this.setState("IDLE", cb);
          }
        };
        this.setState("SPEAKING", cb);
        src.start(0);
        if (enableVadBargeIn) {
          void this.startVadMonitor(langCode, cb);
        }
        return true;
      } catch {
        this.activeSourceNode = null;
      }
    }

    return false;
  }

  speak(
    text: string,
    langCode: string,
    cb?: VoiceCallbacks,
    opts?: { enableVadBargeIn?: boolean }
  ): void {
    const clean = text.trim();
    if (!clean || !this.isSynthesisSupported) {
      this.setState("IDLE", cb);
      return;
    }

    this.stopRecognitionInternal();
    this.stopSpeakingInternal();
    const mySession = this.speakSessionId;
    this.bargeInTriggered = false;

    const synth = window.speechSynthesis;
    synth.cancel();
    synth.resume();

    const bcp47 = toBcp47Locale(langCode);
    const voices = synth.getVoices();
    const shortLang = bcp47.split("-")[0];
    const matched =
      voices.find((v) => v.lang.toLowerCase() === bcp47.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(shortLang)) ||
      voices.find((v) => v.lang.toLowerCase() === "en-in") ||
      voices.find((v) => v.lang.toLowerCase().startsWith("en")) ||
      voices[0];

    // Split >240-char responses at sentence boundaries to avoid Chrome 15s speechSynthesis stall
    const chunks: string[] = [];
    if (clean.length <= 240) {
      chunks.push(clean);
    } else {
      const sentences = clean.match(/[^.!?।]+[.!?।]*/g) || [clean];
      let buf = "";
      for (const s of sentences) {
        const part = s.trim();
        if (!part) continue;
        if (buf && (buf.length + part.length + 1) > 240) {
          chunks.push(buf);
          buf = part;
        } else {
          buf = buf ? `${buf} ${part}` : part;
        }
      }
      if (buf) chunks.push(buf);
    }

    if (chunks.length === 0) {
      this.setState("IDLE", cb);
      return;
    }

    this.setState("SPEAKING", cb);
    chunks.forEach((chunk, idx) => {
      const utterance = new SpeechSynthesisUtterance(chunk);
      utterance.lang = bcp47;
      utterance.rate = 1.02;
      if (matched) utterance.voice = matched;

      if (idx === 0) {
        utterance.onstart = () => {
          if (mySession !== this.speakSessionId) {
            synth.cancel();
            return;
          }
          this.setState("SPEAKING", cb);
          if (opts?.enableVadBargeIn) {
            void this.startVadMonitor(langCode, cb);
          }
        };
      }
      if (idx === chunks.length - 1) {
        utterance.onend = () => {
          if (mySession !== this.speakSessionId) return;
          this.stopVadMonitor();
          if (!this.bargeInTriggered && this.state === "SPEAKING") {
            this.setState("IDLE", cb);
          }
        };
      }
      utterance.onerror = () => {
        if (mySession !== this.speakSessionId) return;
        this.stopVadMonitor();
        if (!this.bargeInTriggered) {
          this.setState("IDLE", cb);
        }
      };
      synth.speak(utterance);
    });
  }

  stopAll(cb?: VoiceCallbacks): void {
    this.stopRecognitionInternal();
    this.stopMediaRecorderInternal(true);
    this.stopSpeakingInternal();
    this.setState("IDLE", cb);
  }

  private stopMediaRecorderInternal(cancel: boolean): void {
    if (this.recordAutoStopTimer !== null) {
      window.clearTimeout(this.recordAutoStopTimer);
      this.recordAutoStopTimer = null;
    }
    this.cancelRecordOnStop = cancel;
    if (this.mediaRecorder && this.mediaRecorder.state === "recording") {
      try {
        this.mediaRecorder.stop();
      } catch {
        // ignore
      }
    }
    if (cancel) {
      this.mediaRecorder = null;
      this.mediaChunks = [];
      if (this.recordStream) {
        this.recordStream.getTracks().forEach((t) => t.stop());
        this.recordStream = null;
      }
    }
  }

  private revokeAudioInternal(): void {
    if (this.activeSourceNode) {
      try {
        this.activeSourceNode.onended = null;
        this.activeSourceNode.stop();
        this.activeSourceNode.disconnect();
      } catch {
        // ignore
      }
      this.activeSourceNode = null;
    }
    if (this.audioEl) {
      try {
        this.audioEl.onplay = null;
        this.audioEl.onended = null;
        this.audioEl.onerror = null;
        this.audioEl.pause();
        this.audioEl.currentTime = 0;
        this.audioEl.removeAttribute("src");
        this.audioEl.load();
      } catch {
        // ignore
      }
      this.audioEl = null;
    }
    if (this.audioObjectUrl) {
      URL.revokeObjectURL(this.audioObjectUrl);
      this.audioObjectUrl = null;
    }
  }

  private stopRecognitionInternal(): void {
    if (this.recognition) {
      try {
        this.recognition.abort();
      } catch {
        // ignore
      }
      this.recognition = null;
    }
  }

  private stopSpeakingInternal(): void {
    this.speakSessionId += 1;
    if (this.ttsAbortController) {
      try {
        this.ttsAbortController.abort();
      } catch {
        // ignore
      }
      this.ttsAbortController = null;
    }
    this.stopVadMonitor();
    this.revokeAudioInternal();
    if (this.isSynthesisSupported) {
      window.speechSynthesis.cancel();
    }
  }

  private async startVadMonitor(langCode: string, cb?: VoiceCallbacks): Promise<void> {
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      if (this.state !== "SPEAKING") {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      this.micStream = stream;
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      this.audioCtx = ctx;
      const src = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      src.connect(analyser);

      const timeData = new Uint8Array(analyser.fftSize);
      let hotFrames = 0;

      const check = () => {
        if (this.state !== "SPEAKING") return;
        analyser.getByteTimeDomainData(timeData);
        let sumSq = 0;
        for (let i = 0; i < timeData.length; i++) {
          const v = (timeData[i] - 128) / 128;
          sumSq += v * v;
        }
        const rms = Math.sqrt(sumSq / timeData.length);
        if (rms > 0.045) {
          hotFrames += 1;
          if (hotFrames >= 4) {
            this.bargeInTriggered = true;
            this.bargeIn(langCode, cb);
            return;
          }
        } else {
          hotFrames = 0;
        }
        this.vadRafId = requestAnimationFrame(check);
      };

      // Small grace delay so initial speaker output doesn't immediately self-trigger
      setTimeout(() => {
        if (this.state === "SPEAKING") {
          this.vadRafId = requestAnimationFrame(check);
        }
      }, 350);
    } catch {
      // Mic permission unavailable for hands-free VAD; manual Stop & Speak button still works
    }
  }

  private stopVadMonitor(): void {
    if (this.vadRafId !== null) {
      cancelAnimationFrame(this.vadRafId);
      this.vadRafId = null;
    }
    if (this.micStream) {
      this.micStream.getTracks().forEach((t) => t.stop());
      this.micStream = null;
    }
    if (this.audioCtx) {
      this.audioCtx.close().catch(() => {});
      this.audioCtx = null;
    }
  }
}

/**
 * Bidirectional WebSocket client for /api/voice/live (16kHz AudioWorklet + 24kHz PCM playback).
 */
export class LiveGeminiVoiceSession {
  private ws: WebSocket | null = null;
  private micCtx: AudioContext | null = null;
  private micStream: MediaStream | null = null;
  private playCtx: AudioContext | null = null;
  private nextPlayTime = 0;

  connect(
    wsUrl: string,
    handlers: {
      onStatus?: (mode: string, message: string) => void;
      onTranscript?: (role: string, text: string) => void;
      onAction?: (action: unknown) => void;
      onInterrupted?: () => void;
      onTurnComplete?: () => void;
    }
  ): void {
    this.disconnect();
    const sock = new WebSocket(wsUrl);
    this.ws = sock;
    sock.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === "status") handlers.onStatus?.(msg.mode, msg.message);
        else if (msg.type === "transcript") handlers.onTranscript?.(msg.role, msg.text);
        else if (msg.type === "client_action" && msg.client_action) handlers.onAction?.(msg.client_action);
        else if (msg.type === "workflow_reply") {
          if (msg.spoken_text || msg.text) handlers.onTranscript?.("assistant", msg.spoken_text || msg.text);
          if (msg.client_action) handlers.onAction?.(msg.client_action);
        } else if (msg.type === "audio_out" && msg.data) {
          this.playPcm24k(msg.data);
        } else if (msg.type === "interrupted") {
          this.flushPlayback();
          handlers.onInterrupted?.();
        } else if (msg.type === "turn_complete") {
          handlers.onTurnComplete?.();
        }
      } catch {
        // ignore malformed frame
      }
    };
  }

  async startMic(): Promise<void> {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this.micStream = stream;
    const ctx = new AudioContext({ sampleRate: 16000 });
    this.micCtx = ctx;
    await ctx.audioWorklet.addModule("/pcm-processor.js");
    const src = ctx.createMediaStreamSource(stream);
    const node = new AudioWorkletNode(ctx, "pcm-processor");
    node.port.onmessage = (e) => {
      if (e.data?.type === "audio" && this.ws?.readyState === WebSocket.OPEN) {
        const bytes = new Uint8Array(e.data.buffer);
        let bin = "";
        for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
        this.ws.send(JSON.stringify({ type: "audio_chunk", data: btoa(bin), speaking: true }));
      }
    };
    src.connect(node);
  }

  private playPcm24k(b64: string): void {
    if (!this.playCtx) this.playCtx = new AudioContext({ sampleRate: 24000 });
    const ctx = this.playCtx;
    const bin = atob(b64);
    const pcm = new Int16Array(bin.length / 2);
    for (let i = 0; i < pcm.length; i++) {
      pcm[i] = (bin.charCodeAt(i * 2) & 0xff) | (bin.charCodeAt(i * 2 + 1) << 8);
    }
    const buf = ctx.createBuffer(1, pcm.length, 24000);
    const ch = buf.getChannelData(0);
    for (let i = 0; i < pcm.length; i++) ch[i] = pcm[i] / 32768;
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.connect(ctx.destination);
    const now = ctx.currentTime;
    if (this.nextPlayTime < now) this.nextPlayTime = now;
    src.start(this.nextPlayTime);
    this.nextPlayTime += buf.duration;
  }

  flushPlayback(): void {
    if (this.playCtx) {
      this.playCtx.close().catch(() => {});
      this.playCtx = null;
      this.nextPlayTime = 0;
    }
  }

  disconnect(): void {
    this.flushPlayback();
    if (this.micStream) {
      this.micStream.getTracks().forEach((t) => t.stop());
      this.micStream = null;
    }
    if (this.micCtx) {
      this.micCtx.close().catch(() => {});
      this.micCtx = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
}

/** Shared singleton so Voice Orb & Live Chat share one audio/VAD/barge-in pipeline. */
export const sharedVoiceEngine = new SovereignVoiceEngine();
