package com.ncvbdc.malariamukt.util

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.AudioTrack
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.NoiseSuppressor
import android.os.Process
import android.util.Base64
import com.ncvbdc.malariamukt.data.ClientAction
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import okio.ByteString
import okio.ByteString.Companion.toByteString
import org.json.JSONObject
import java.net.URLEncoder
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.sqrt

/**
 * Bidirectional Gemini Live + Bhashini Voice WebSocket Client.
 *
 * Ultra-low-latency audio engineering (v2.15.0):
 * - Low-latency AudioTrack hardware buffer: maxOf(minBuf * 2, 9600) (~200ms @ 24kHz PCM16) with
 *   AudioAttributes.USAGE_MEDIA + CONTENT_TYPE_SPEECH + PERFORMANCE_MODE_NONE so first-syllable
 *   playback starts in ~40-60ms with crystal-clear normal human pitch (zero ColorOS telephony DSP).
 * - Dedicated THREAD_PRIORITY_URGENT_AUDIO threads for both AudioTrack playback (1920B / 40ms
 *   blocking slices from LinkedBlockingQueue) and AudioRecord capture (640B / 20ms WebRTC frames)
 *   eliminating Dispatchers.IO / GC preemption and mid-sentence audio breaking.
 * - Binary WebSocket fast path (?binary=1): raw 16kHz PCM16 mic frames via ByteString.of() and raw
 *   24kHz PCM16 playback frames via onMessage(WebSocket, ByteString) — zero Base64/JSON overhead
 *   at 50 packets/sec, while preserving legacy JSON audio_out/audio_chunk fallback.
 * - Echo-safe mic streaming: hardware AEC + NS, 1.0x gain while listening, 0.22x ducking while
 *   assistant speaks, echo-proof barge-in filtering, and fast ~240ms (12 quiet frames) "thinking"
 *   state transition that clears immediately on the first incoming audio byte.
 */
class GeminiLiveVoiceClient(private val context: Context) {
    private val http = OkHttpClient.Builder()
        .connectTimeout(8, TimeUnit.SECONDS)
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .pingInterval(20, TimeUnit.SECONDS)
        .build()

    @Volatile
    private var ws: WebSocket? = null

    @Volatile
    private var binaryAudioEnabled: Boolean = true

    private var audioRecord: AudioRecord? = null
    private val captureRunning = AtomicBoolean(false)
    @Volatile
    private var captureThread: Thread? = null
    private var echoCanceler: AcousticEchoCanceler? = null
    private var noiseSuppressor: NoiseSuppressor? = null

    private var audioTrack: AudioTrack? = null
    private val trackLock = Any()
    private val stateLock = Any()
    private val playbackQueue = LinkedBlockingQueue<ByteArray>()
    private val playbackRunning = AtomicBoolean(false)
    @Volatile
    private var playbackThread: Thread? = null
    @Volatile
    private var activeListener: Listener? = null

    @Volatile
    private var suppressAudioUntilMs: Long = 0L

    @Volatile
    private var playingAudio: Boolean = false

    @Volatile
    private var activeChunkWriting: Boolean = false

    private val playbackGen = AtomicLong(0L)

    @Volatile
    private var turnCompleted: Boolean = false

    @Volatile
    private var recentAssistantText: String = ""

    @Volatile
    private var recentUserText: String = ""

    interface Listener {
        fun onStatus(mode: String, connected: Boolean, message: String)
        fun onTranscript(role: String, text: String, isFinal: Boolean)
        fun onClientAction(action: ClientAction)
        fun onAudioPlaying(playing: Boolean) {}
        fun onStateChange(state: String) {}
        fun onMicLevel(level: Float) {}
        fun onLatencyMs(ms: Int) {}
        fun onInterrupted()
        fun onTurnComplete()
        fun onError(message: String)
    }

    /**
     * Optional pre-warming hook to initialize the low-latency AudioTrack ahead of the first
     * incoming audio byte so first-syllable playback starts immediately without track build lag.
     */
    fun preWarm() {
        synchronized(trackLock) {
            runCatching { ensureAudioTrack() }
        }
    }

    fun connect(
        baseUrl: String,
        abhaId: String?,
        patientName: String?,
        langCode: String,
        listener: Listener,
        role: String = "citizen",
        level: Int = 0,
        district: String? = null,
        block: String? = null,
        subCenter: String? = null,
        roleTitle: String? = null,
    ) {
        disconnect()
        activeListener = listener
        binaryAudioEnabled = true
        suppressAudioUntilMs = 0L
        synchronized(stateLock) {
            playingAudio = false
            activeChunkWriting = false
            turnCompleted = false
        }
        recentAssistantText = ""
        recentUserText = ""
        startPlaybackWorker()

        val wsUrl = buildLiveWebSocketUrl(
            baseUrl = baseUrl,
            abhaId = abhaId,
            patientName = patientName,
            langCode = langCode,
            binary = true,
            role = role,
            level = level,
            district = district,
            block = block,
            subCenter = subCenter,
            roleTitle = roleTitle,
        )
        val req = Request.Builder().url(wsUrl).build()
        ws = http.newWebSocket(req, object : WebSocketListener() {
            override fun onMessage(webSocket: WebSocket, bytes: ByteString) {
                if (webSocket !== ws || bytes.size <= 0) return
                enqueueIncomingPcm24k(bytes.toByteArray(), listener)
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                if (webSocket !== ws) return
                runCatching {
                    val obj = JSONObject(text)
                    when (obj.optString("type")) {
                        "status" -> {
                            if (obj.has("binary_audio")) {
                                binaryAudioEnabled = obj.optBoolean("binary_audio", true)
                            }
                            listener.onStatus(
                                obj.optString("mode", "WORKFLOW_ENGINE"),
                                obj.optBoolean("connected", false),
                                obj.optString("message", ""),
                            )
                        }
                        "state" -> {
                            val st = obj.optString("state", "")
                            if (st.isNotBlank()) listener.onStateChange(st)
                        }
                        "latency" -> {
                            val ttfa = obj.optInt("ttfa_ms", -1)
                            if (ttfa >= 0) listener.onLatencyMs(ttfa)
                        }
                        "audio_out" -> {
                            if (System.currentTimeMillis() >= suppressAudioUntilMs) {
                                val b64 = obj.optString("data", "")
                                if (b64.isNotEmpty()) {
                                    enqueueIncomingPcm24k(Base64.decode(b64, Base64.DEFAULT), listener)
                                }
                            }
                        }
                        "interrupted" -> {
                            suppressAudioUntilMs = 0L
                            synchronized(stateLock) {
                                turnCompleted = true
                                playingAudio = false
                            }
                            flushAudioImmediate()
                            listener.onStateChange("listening")
                            listener.onAudioPlaying(false)
                            listener.onInterrupted()
                        }
                        "transcript" -> {
                            val role = obj.optString("role", "assistant")
                            val tx = obj.optString("text", "")
                            if (role == "user" && tx.isNotBlank()) {
                                recentUserText = "$recentUserText $tx".trim().takeLast(180)
                                if (playingAudio && isIntentionalBargeIn(recentUserText, recentAssistantText)) {
                                    synchronized(stateLock) {
                                        playingAudio = false
                                    }
                                    flushAudioImmediate()
                                    listener.onStateChange("listening")
                                    listener.onAudioPlaying(false)
                                    listener.onInterrupted()
                                }
                            } else if (role == "assistant" && tx.isNotBlank()) {
                                recentUserText = ""
                                recentAssistantText = "$recentAssistantText $tx".trim().takeLast(260)
                            }
                            listener.onTranscript(role, tx, obj.optBoolean("final", false))
                        }
                        "client_action" -> parseAction(obj.optJSONObject("client_action"))?.let {
                            listener.onClientAction(it)
                        }
                        "workflow_reply" -> {
                            val replyTxt = obj.optString("spoken_text", obj.optString("text", ""))
                            if (replyTxt.isNotBlank()) listener.onTranscript("assistant", replyTxt, true)
                            parseAction(obj.optJSONObject("client_action"))?.let {
                                listener.onClientAction(it)
                            }
                        }
                        "turn_complete" -> {
                            suppressAudioUntilMs = 0L
                            recentUserText = ""
                            val shouldMarkIdle = synchronized(stateLock) {
                                turnCompleted = true
                                if (playbackQueue.isEmpty() && !activeChunkWriting && playingAudio) {
                                    playingAudio = false
                                    true
                                } else {
                                    false
                                }
                            }
                            if (shouldMarkIdle) {
                                listener.onAudioPlaying(false)
                                listener.onStateChange("listening")
                            }
                            listener.onTurnComplete()
                        }
                        "error" -> listener.onError(obj.optString("message", "Live voice error"))
                    }
                }
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                if (webSocket !== ws) return
                listener.onError(t.message ?: "WebSocket connection failed")
            }
        })
    }

    private fun enqueueIncomingPcm24k(pcm: ByteArray, listener: Listener) {
        if (pcm.isEmpty()) return
        if (System.currentTimeMillis() < suppressAudioUntilMs) return
        val startedSpeaking = synchronized(stateLock) {
            turnCompleted = false
            playbackQueue.offer(pcm)
            if (!playingAudio) {
                playingAudio = true
                true
            } else {
                false
            }
        }
        if (startedSpeaking) {
            listener.onStateChange("speaking")
            listener.onAudioPlaying(true)
        }
    }

    private fun parseAction(ca: JSONObject?): ClientAction? {
        if (ca == null) return null
        val type = ca.optString("type", "")
        if (type.isBlank()) return null
        return ClientAction(
            type = type,
            target = ca.optString("target", "").ifBlank { null },
            docId = if (ca.has("doc_id") && !ca.isNull("doc_id")) ca.optInt("doc_id") else null,
            langCode = ca.optString("lang_code", "").ifBlank { null },
            number = ca.optString("number", "").ifBlank { null },
        )
    }

    fun sendTextTurn(text: String, langCode: String) {
        suppressAudioUntilMs = 0L
        recentUserText = ""
        activeListener?.onStateChange("thinking")
        val payload = JSONObject().apply {
            put("type", "text_turn")
            put("text", text)
            put("lang_code", langCode)
        }
        ws?.send(payload.toString())
    }

    fun sendContinue() {
        suppressAudioUntilMs = 0L
        activeListener?.onStateChange("thinking")
        ws?.send("""{"type":"continue_turn"}""")
    }

    fun sendBargeIn() {
        suppressAudioUntilMs = System.currentTimeMillis() + 550L
        synchronized(stateLock) {
            playingAudio = false
        }
        flushAudioImmediate()
        activeListener?.onAudioPlaying(false)
        activeListener?.onStateChange("listening")
        ws?.send("""{"type":"barge_in"}""")
    }

    fun sendLanguageSwitch(langCode: String) {
        val payload = JSONObject().apply {
            put("type", "set_language")
            put("lang_code", langCode)
        }
        ws?.send(payload.toString())
    }

    @SuppressLint("MissingPermission")
    fun startMicStream() {
        stopMicStream()
        val rate = INPUT_SAMPLE_RATE
        val minBuf = AudioRecord.getMinBufferSize(
            rate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT
        ).coerceAtLeast(CAPTURE_FRAME_BYTES * 2)
        val rec = AudioRecord(
            MediaRecorder.AudioSource.VOICE_COMMUNICATION,
            rate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            maxOf(minBuf * 2, CAPTURE_FRAME_BYTES * 4),
        )
        if (rec.state != AudioRecord.STATE_INITIALIZED) {
            rec.release()
            return
        }
        runCatching {
            if (AcousticEchoCanceler.isAvailable()) {
                echoCanceler = AcousticEchoCanceler.create(rec.audioSessionId)?.apply { enabled = true }
            }
            if (NoiseSuppressor.isAvailable()) {
                noiseSuppressor = NoiseSuppressor.create(rec.audioSessionId)?.apply { enabled = true }
            }
        }
        audioRecord = rec
        rec.startRecording()
        captureRunning.set(true)

        val thread = Thread({
            runCatching { Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO) }
            val buf = ByteArray(CAPTURE_FRAME_BYTES) // 640B = 20ms WebRTC-standard frame @ 16kHz PCM16
            val processed = ByteArray(CAPTURE_FRAME_BYTES)
            val thinkingDetector = ThinkingTransitionDetector(quietFramesThreshold = QUIET_FRAMES_TO_THINKING)
            var frameIdx = 0

            while (captureRunning.get()) {
                val n = runCatching { rec.read(buf, 0, buf.size) }.getOrElse { -1 }
                if (n <= 0) {
                    if (!captureRunning.get()) break
                    continue
                }
                val isAssistantTalking = playingAudio
                // Clean 1.0x gain while listening; gentle 0.22x ducking while assistant speaks
                // so loudspeaker playback never chops speech mid-sentence, yet close human speech barges in.
                val gain = if (isAssistantTalking) DUCKING_GAIN else 1.0
                val rms = applyGainAndComputeRms(buf, processed, n, gain)

                frameIdx++
                // ~16.7Hz (every 60ms) mic level updates for smooth UI without recomposition jitter
                if (frameIdx % 3 == 0) {
                    activeListener?.onMicLevel((rms / 4500.0).toFloat().coerceIn(0f, 1f))
                }

                val isSpeaking = rms > SPEECH_RMS_THRESHOLD
                if (thinkingDetector.onFrame(isSpeaking = isSpeaking, isAssistantTalking = isAssistantTalking)) {
                    activeListener?.onStateChange("thinking")
                }

                val socket = ws ?: continue
                if (binaryAudioEnabled) {
                    // Raw 16kHz PCM16 binary frame: zero Base64, zero JSONObject allocation!
                    socket.send(processed.toByteString(0, n))
                } else {
                    val b64 = Base64.encodeToString(processed.copyOf(n), Base64.NO_WRAP)
                    val msg = JSONObject().apply {
                        put("type", "audio_chunk")
                        put("data", b64)
                        put("speaking", isSpeaking)
                    }
                    socket.send(msg.toString())
                }
            }
        }, "GeminiLive-AudioCapture").apply {
            isDaemon = true
            start()
        }
        captureThread = thread
    }

    fun stopMicStream() {
        captureRunning.set(false)
        runCatching { audioRecord?.stop() }
        val t = captureThread
        captureThread = null
        t?.interrupt()
        if (t != null && t !== Thread.currentThread()) {
            runCatching { t.join(250) }
        }
        runCatching { audioRecord?.release() }
        audioRecord = null
        runCatching { echoCanceler?.release() }
        echoCanceler = null
        runCatching { noiseSuppressor?.release() }
        noiseSuppressor = null
    }

    private fun startPlaybackWorker() {
        stopPlaybackWorker()
        playbackRunning.set(true)
        val thread = Thread({
            runCatching { Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO) }
            // Pre-warm AudioTrack off the UI thread so the very first audio frame plays in ~40-60ms
            synchronized(trackLock) { runCatching { ensureAudioTrack() } }

            while (playbackRunning.get()) {
                val chunk = try {
                    playbackQueue.take()
                } catch (_: InterruptedException) {
                    if (!playbackRunning.get()) break else continue
                }
                if (chunk.isEmpty()) continue

                val myGen = playbackGen.get()
                val alignedLen = chunk.size and 1.inv()
                if (alignedLen <= 0) continue

                synchronized(stateLock) { activeChunkWriting = true }
                try {
                    val track = synchronized(trackLock) {
                        runCatching {
                            val t = ensureAudioTrack()
                            if (t.playState != AudioTrack.PLAYSTATE_PLAYING) t.play()
                            t
                        }.getOrNull()
                    } ?: continue

                    writeChunkInSlices(
                        chunk = chunk,
                        alignedLen = alignedLen,
                        sliceBytes = PLAYBACK_SLICE_BYTES,
                        shouldContinue = { playbackRunning.get() && playbackGen.get() == myGen },
                        writer = { data, offset, len ->
                            runCatching {
                                track.write(data, offset, len, AudioTrack.WRITE_BLOCKING)
                            }.getOrElse { -1 }
                        },
                    )
                } finally {
                    val shouldNotifyIdle = synchronized(stateLock) {
                        activeChunkWriting = false
                        if (turnCompleted && playbackQueue.isEmpty() && playingAudio && playbackGen.get() == myGen) {
                            playingAudio = false
                            true
                        } else {
                            false
                        }
                    }
                    if (shouldNotifyIdle) {
                        activeListener?.onAudioPlaying(false)
                        activeListener?.onStateChange("listening")
                    }
                }
            }
        }, "GeminiLive-AudioPlayback").apply {
            isDaemon = true
            start()
        }
        playbackThread = thread
    }

    private fun stopPlaybackWorker() {
        playbackRunning.set(false)
        flushAudioImmediate()
        playbackQueue.offer(ByteArray(0)) // wake thread if blocked on take()
        val t = playbackThread
        playbackThread = null
        t?.interrupt()
        if (t != null && t !== Thread.currentThread()) {
            runCatching { t.join(300) }
        }
    }

    private fun ensureAudioTrack(): AudioTrack {
        audioTrack?.let { if (it.state == AudioTrack.STATE_INITIALIZED) return it }
        val minBuf = AudioTrack.getMinBufferSize(
            OUTPUT_SAMPLE_RATE, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT
        )
        // Low-latency ~200ms hardware buffer (9600B @ 24kHz PCM16) + USAGE_MEDIA + PERFORMANCE_MODE_NONE
        // Eliminates the 1.0s OEM start-threshold lag while preserving normal human pitch & studio clarity!
        val bufferBytes = computePlaybackBufferBytes(minBuf)
        val t = AudioTrack.Builder()
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build()
            )
            .setAudioFormat(
                AudioFormat.Builder()
                    .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setSampleRate(OUTPUT_SAMPLE_RATE)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build()
            )
            .setBufferSizeInBytes(bufferBytes)
            .setTransferMode(AudioTrack.MODE_STREAM)
            .setPerformanceMode(AudioTrack.PERFORMANCE_MODE_NONE)
            .build()
        audioTrack = t
        return t
    }

    fun flushAudioImmediate() {
        playbackGen.incrementAndGet()
        playbackQueue.clear()
        synchronized(trackLock) {
            runCatching {
                audioTrack?.pause()
                audioTrack?.flush()
            }
        }
    }

    fun disconnect() {
        suppressAudioUntilMs = 0L
        synchronized(stateLock) {
            turnCompleted = true
            playingAudio = false
            activeChunkWriting = false
        }
        recentAssistantText = ""
        recentUserText = ""
        stopMicStream()
        stopPlaybackWorker()
        synchronized(trackLock) {
            runCatching { audioTrack?.stop() }
            runCatching { audioTrack?.release() }
            audioTrack = null
        }
        ws?.close(1000, "Closed")
        ws = null
        activeListener = null
    }

    internal class ThinkingTransitionDetector(
        private val quietFramesThreshold: Int = QUIET_FRAMES_TO_THINKING,
    ) {
        private var userWasSpeaking: Boolean = false
        private var quietFramesAfterSpeech: Int = 0

        fun onFrame(isSpeaking: Boolean, isAssistantTalking: Boolean): Boolean {
            if (isAssistantTalking) {
                userWasSpeaking = false
                quietFramesAfterSpeech = 0
                return false
            }
            if (isSpeaking) {
                userWasSpeaking = true
                quietFramesAfterSpeech = 0
                return false
            }
            if (userWasSpeaking) {
                quietFramesAfterSpeech++
                if (quietFramesAfterSpeech >= quietFramesThreshold) {
                    userWasSpeaking = false
                    quietFramesAfterSpeech = 0
                    return true
                }
            }
            return false
        }
    }

    internal companion object {
        const val OUTPUT_SAMPLE_RATE = 24000
        const val INPUT_SAMPLE_RATE = 16000
        const val PLAYBACK_SLICE_BYTES = 1920       // 40ms @ 24kHz mono PCM16
        const val CAPTURE_FRAME_BYTES = 640         // 20ms @ 16kHz mono PCM16 (WebRTC standard)
        const val MIN_PLAYBACK_BUFFER_BYTES = 9600  // 200ms @ 24kHz mono PCM16
        const val QUIET_FRAMES_TO_THINKING = 12     // 12 * 20ms = 240ms post-speech silence
        const val DUCKING_GAIN = 0.22
        const val SPEECH_RMS_THRESHOLD = 600.0

        private val BARGE_IN_KEYWORDS = listOf(
            "stop", "wait", "pause", "hold on", "excuse me", "listen", "continue", "go on",
            "ruko", "band karo", "suno", "aagu", "apandi", "aapandi", "cheppu",
            "ఆగు", "ఆపండి", "రుకో", "रुको", "बंद करो",
        )

        fun buildLiveWebSocketUrl(
            baseUrl: String,
            abhaId: String?,
            patientName: String?,
            langCode: String,
            binary: Boolean = true,
            role: String = "citizen",
            level: Int? = null,
            district: String? = null,
            block: String? = null,
            subCenter: String? = null,
            roleTitle: String? = null,
        ): String {
            val wsBase = baseUrl.trimEnd('/')
                .replaceFirst("https://", "wss://")
                .replaceFirst("http://", "ws://")
            val qs = buildList {
                if (!abhaId.isNullOrBlank()) add("abha_id=${URLEncoder.encode(abhaId, "UTF-8")}")
                if (!patientName.isNullOrBlank()) add("patient_name=${URLEncoder.encode(patientName, "UTF-8")}")
                add("lang=${URLEncoder.encode(langCode.ifBlank { "te" }, "UTF-8")}")
                if (binary) add("binary=1")
                if (role.isNotBlank() && role != "citizen") add("role=${URLEncoder.encode(role, "UTF-8")}")
                if (level != null && level > 0) add("level=$level")
                if (!district.isNullOrBlank()) add("district=${URLEncoder.encode(district, "UTF-8")}")
                if (!block.isNullOrBlank()) add("block=${URLEncoder.encode(block, "UTF-8")}")
                if (!subCenter.isNullOrBlank()) add("sub_center=${URLEncoder.encode(subCenter, "UTF-8")}")
                if (!roleTitle.isNullOrBlank()) add("role_title=${URLEncoder.encode(roleTitle, "UTF-8")}")
            }.joinToString("&")
            return "$wsBase/api/voice/live?$qs"
        }

        fun computePlaybackBufferBytes(minBufBytes: Int): Int {
            val safeMin = minBufBytes.coerceAtLeast(PLAYBACK_SLICE_BYTES)
            return maxOf(safeMin * 2, MIN_PLAYBACK_BUFFER_BYTES) and 1.inv()
        }

        fun applyGainAndComputeRms(
            input: ByteArray,
            output: ByteArray,
            length: Int,
            gain: Double,
        ): Double {
            val samples = length / 2
            if (samples <= 0) return 0.0
            var sumSq = 0.0
            for (i in 0 until samples) {
                val lo = input[i * 2].toInt() and 0xFF
                val hi = input[i * 2 + 1].toInt()
                val rawSample = (hi shl 8) or lo
                val scaled = (rawSample * gain).toInt().coerceIn(-32768, 32767)
                output[i * 2] = (scaled and 0xFF).toByte()
                output[i * 2 + 1] = ((scaled shr 8) and 0xFF).toByte()
                sumSq += scaled.toDouble() * scaled.toDouble()
            }
            return sqrt(sumSq / samples)
        }

        fun writeChunkInSlices(
            chunk: ByteArray,
            alignedLen: Int,
            sliceBytes: Int = PLAYBACK_SLICE_BYTES,
            shouldContinue: () -> Boolean,
            writer: (ByteArray, Int, Int) -> Int,
        ): Int {
            var offset = 0
            while (offset < alignedLen && shouldContinue()) {
                val sliceLen = minOf(sliceBytes, alignedLen - offset)
                val written = writer(chunk, offset, sliceLen)
                if (written <= 0) break
                offset += written
            }
            return offset
        }

        fun isIntentionalBargeIn(userText: String, assistantText: String): Boolean {
            val u = userText.lowercase().replace(Regex("[^\\p{L}\\p{M}\\p{N}\\s]"), "").trim()
            if (u.isEmpty()) return false
            if (BARGE_IN_KEYWORDS.any { u.contains(it) }) return true
            val compact = u.replace(Regex("\\s+"), "")
            if (compact.length < 6) return false
            val a = assistantText.lowercase().replace(Regex("[^\\p{L}\\p{M}\\p{N}\\s]"), "").trim()
            if (a.isNotEmpty() && a.contains(u)) return false
            val words = u.split(Regex("\\s+")).filter { it.length >= 2 }
            if (a.isNotEmpty() && words.isNotEmpty()) {
                val aWords = a.split(Regex("\\s+")).toSet()
                val overlap = words.count { it in aWords }.toDouble() / words.size
                if (overlap >= 0.75) return false
            }
            return words.size >= 2 || compact.length >= 10
        }
    }
}
