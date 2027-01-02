package com.ncvbdc.malariamukt.util

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaPlayer
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.NoiseSuppressor
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Base64
import androidx.core.content.ContextCompat
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.Locale
import java.util.UUID
import kotlin.math.sqrt

enum class VoiceState {
    IDLE,
    LISTENING,
    PROCESSING,
    SPEAKING,
}

/**
 * 100% Sovereign In-App Real-Time Voice Agent (zero external API keys).
 * - Uses on-device SpeechRecognizer when available, with automatic AudioRecord (16kHz PCM -> RIFF WAV)
 *   fallback for Whisper STT (/api/voice/audio-command) on devices/emulators without SpeechRecognizer.
 * - Plays server-generated Piper neural WAV bytes via MediaPlayer with <20ms instant barge-in,
 *   falling back cleanly to on-device TextToSpeech when offline or audio bytes are null.
 */
class VoiceAssistantManager(
    private val context: Context,
    private val onFinalTranscript: (transcript: String, langCode: String) -> Unit = { _, _ -> },
    private val onAudioRecorded: (wavBytes: ByteArray, langCode: String) -> Unit = { _, _ -> },
) {
    private val appContext = context.applicationContext
    private val mainHandler = Handler(Looper.getMainLooper())

    private val _state = MutableStateFlow(VoiceState.IDLE)
    val state: StateFlow<VoiceState> = _state.asStateFlow()

    private val _partialTranscript = MutableStateFlow("")
    val partialTranscript: StateFlow<String> = _partialTranscript.asStateFlow()

    private val _finalTranscript = MutableStateFlow("")
    val finalTranscript: StateFlow<String> = _finalTranscript.asStateFlow()

    private val _errorMessage = MutableStateFlow<String?>(null)
    val errorMessage: StateFlow<String?> = _errorMessage.asStateFlow()

    private val _rmsLevel = MutableStateFlow(0f)
    val rmsLevel: StateFlow<Float> = _rmsLevel.asStateFlow()

    private val _isAudioFallbackMode = MutableStateFlow(false)
    val isAudioFallbackMode: StateFlow<Boolean> = _isAudioFallbackMode.asStateFlow()

    @Volatile
    var autoListenAfterSpeech: Boolean = false

    private var activeLangCode: String = "te"
    private var speechRecognizer: SpeechRecognizer? = null
    private var isStoppingRecognizer: Boolean = false

    private var tts: TextToSpeech? = null
    private var ttsReady: Boolean = false
    private var pendingSpeak: Triple<String, String, (() -> Unit)?>? = null
    private var currentUtteranceId: String? = null

    @Volatile
    private var mediaPlayer: MediaPlayer? = null
    private var currentTempWav: File? = null

    @Volatile
    private var isRecordingAudio: Boolean = false

    @Volatile
    private var audioRecordCancel: Boolean = false
    private var audioRecordThread: Thread? = null

    @Volatile
    private var bargeInMonitorRunning: Boolean = false
    private var bargeInMonitorThread: Thread? = null

    init {
        initTts()
    }

    private fun runOnMain(block: () -> Unit) {
        if (Looper.myLooper() == Looper.getMainLooper()) block() else mainHandler.post(block)
    }

    fun setActiveLanguage(langCode: String) {
        if (langCode.isNotBlank()) {
            activeLangCode = langCode
        }
    }

    fun setFinalTranscriptFromServer(transcript: String) {
        if (transcript.isNotBlank()) {
            _finalTranscript.value = transcript
            _partialTranscript.value = transcript
        }
    }

    private fun initTts() {
        runOnMain {
            if (tts != null) return@runOnMain
            tts = TextToSpeech(appContext) { status ->
                ttsReady = status == TextToSpeech.SUCCESS
                if (ttsReady) {
                    tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) {
                            if (utteranceId == currentUtteranceId) {
                                _state.value = VoiceState.SPEAKING
                            }
                        }

                        override fun onDone(utteranceId: String?) {
                            if (utteranceId != currentUtteranceId) return
                            currentUtteranceId = null
                            val shouldAutoListen = autoListenAfterSpeech
                            val lang = activeLangCode
                            mainHandler.post {
                                if (_state.value == VoiceState.SPEAKING) {
                                    _state.value = VoiceState.IDLE
                                    if (shouldAutoListen) {
                                        mainHandler.postDelayed({
                                            if (_state.value == VoiceState.IDLE && autoListenAfterSpeech) {
                                                startListening(lang)
                                            }
                                        }, 350L)
                                    }
                                }
                            }
                        }

                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) {
                            if (utteranceId != currentUtteranceId) return
                            currentUtteranceId = null
                            mainHandler.post {
                                if (_state.value == VoiceState.SPEAKING) {
                                    _state.value = VoiceState.IDLE
                                }
                            }
                        }

                        override fun onError(utteranceId: String?, errorCode: Int) {
                            if (utteranceId != currentUtteranceId) return
                            currentUtteranceId = null
                            mainHandler.post {
                                if (_state.value == VoiceState.SPEAKING) {
                                    _state.value = VoiceState.IDLE
                                }
                            }
                        }
                    })
                    pendingSpeak?.let { (text, lang, onDone) ->
                        pendingSpeak = null
                        speak(text, lang, onDone)
                    }
                }
            }
        }
    }

    fun startListening(langCode: String) {
        activeLangCode = langCode
        _errorMessage.value = null
        _partialTranscript.value = ""
        stopPlaybackImmediate()

        runOnMain {
            cancelAudioRecordInternal()
            _isAudioFallbackMode.value = false

            if (!SpeechRecognizer.isRecognitionAvailable(appContext)) {
                startAudioRecordFallback(langCode)
                return@runOnMain
            }

            destroyRecognizerInternal()
            val recognizer = try {
                SpeechRecognizer.createSpeechRecognizer(appContext)
            } catch (_: Exception) {
                startAudioRecordFallback(langCode)
                return@runOnMain
            }
            speechRecognizer = recognizer
            isStoppingRecognizer = false

            recognizer.setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    _state.value = VoiceState.LISTENING
                    _errorMessage.value = null
                }

                override fun onBeginningOfSpeech() {}

                override fun onRmsChanged(rmsdB: Float) {
                    _rmsLevel.value = ((rmsdB + 2f) / 12f).coerceIn(0f, 1f)
                }

                override fun onBufferReceived(buffer: ByteArray?) {}

                override fun onEndOfSpeech() {
                    _rmsLevel.value = 0f
                }

                override fun onError(error: Int) {
                    _rmsLevel.value = 0f
                    if (isStoppingRecognizer) return
                    when (error) {
                        SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> {
                            _errorMessage.value = "Microphone permission is required."
                            if (_state.value == VoiceState.LISTENING) _state.value = VoiceState.IDLE
                        }
                        SpeechRecognizer.ERROR_CLIENT,
                        SpeechRecognizer.ERROR_AUDIO,
                        SpeechRecognizer.ERROR_NO_MATCH,
                        SpeechRecognizer.ERROR_RECOGNIZER_BUSY,
                        SpeechRecognizer.ERROR_SERVER,
                        SpeechRecognizer.ERROR_NETWORK,
                        SpeechRecognizer.ERROR_NETWORK_TIMEOUT,
                        SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> {
                            // Automatic seamless fallback to AudioRecord (16kHz PCM WAV -> Whisper STT)
                            destroyRecognizerInternal()
                            startAudioRecordFallback(activeLangCode)
                        }
                        else -> {
                            destroyRecognizerInternal()
                            startAudioRecordFallback(activeLangCode)
                        }
                    }
                }

                override fun onResults(results: Bundle?) {
                    _rmsLevel.value = 0f
                    val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    val best = matches?.firstOrNull()?.trim().orEmpty()
                    if (best.isNotEmpty()) {
                        _partialTranscript.value = best
                        _finalTranscript.value = best
                        _state.value = VoiceState.PROCESSING
                        onFinalTranscript(best, activeLangCode)
                    } else {
                        destroyRecognizerInternal()
                        startAudioRecordFallback(activeLangCode)
                    }
                }

                override fun onPartialResults(partialResults: Bundle?) {
                    val matches = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    val partial = matches?.firstOrNull()?.trim().orEmpty()
                    if (partial.isNotEmpty()) {
                        _partialTranscript.value = partial
                    }
                }

                override fun onEvent(eventType: Int, params: Bundle?) {}
            })

            val bcp47 = toBcp47(langCode)
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, bcp47)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, bcp47)
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 900L)
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 750L)
            }
            _state.value = VoiceState.LISTENING
            try {
                recognizer.startListening(intent)
            } catch (_: Exception) {
                destroyRecognizerInternal()
                startAudioRecordFallback(langCode)
            }
        }
    }

    private fun startAudioRecordFallback(langCode: String) {
        if (ContextCompat.checkSelfPermission(appContext, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            _errorMessage.value = "Microphone permission is required."
            _state.value = VoiceState.IDLE
            return
        }
        cancelAudioRecordInternal()
        activeLangCode = langCode
        _isAudioFallbackMode.value = true
        _errorMessage.value = null
        _state.value = VoiceState.LISTENING
        audioRecordCancel = false
        isRecordingAudio = true

        val thread = Thread({
            val sampleRate = 16000
            val channelConfig = AudioFormat.CHANNEL_IN_MONO
            val audioFormat = AudioFormat.ENCODING_PCM_16BIT
            val minBuf = AudioRecord.getMinBufferSize(sampleRate, channelConfig, audioFormat)
            val bufferSize = maxOf(minBuf, sampleRate * 2 / 5) // >= 200ms buffer

            val recorder = try {
                AudioRecord(
                    MediaRecorder.AudioSource.VOICE_RECOGNITION,
                    sampleRate,
                    channelConfig,
                    audioFormat,
                    bufferSize,
                )
            } catch (_: SecurityException) {
                runOnMain {
                    _isAudioFallbackMode.value = false
                    _errorMessage.value = "Microphone permission is required."
                    _state.value = VoiceState.IDLE
                }
                return@Thread
            } catch (_: Exception) {
                runOnMain {
                    _isAudioFallbackMode.value = false
                    _errorMessage.value = "Unable to access microphone."
                    _state.value = VoiceState.IDLE
                }
                return@Thread
            }

            if (recorder.state != AudioRecord.STATE_INITIALIZED) {
                runCatching { recorder.release() }
                runOnMain {
                    _isAudioFallbackMode.value = false
                    _errorMessage.value = "Microphone initialization failed."
                    _state.value = VoiceState.IDLE
                }
                return@Thread
            }

            val pcmOut = ByteArrayOutputStream()
            val shortBuf = ShortArray(bufferSize / 2)
            val byteBuf = ByteArray(bufferSize)
            val startedAt = System.currentTimeMillis()
            var lastVoiceAt = startedAt
            var heardSpeech = false

            try {
                recorder.startRecording()
                while (isRecordingAudio && !audioRecordCancel) {
                    val readShorts = recorder.read(shortBuf, 0, shortBuf.size)
                    if (readShorts > 0) {
                        var sumSq = 0.0
                        for (i in 0 until readShorts) {
                            val s = shortBuf[i].toInt()
                            sumSq += s * s
                            byteBuf[i * 2] = (s and 0xFF).toByte()
                            byteBuf[i * 2 + 1] = ((s shr 8) and 0xFF).toByte()
                        }
                        pcmOut.write(byteBuf, 0, readShorts * 2)

                        val rms = sqrt(sumSq / readShorts)
                        val normRms = (rms / 3500.0).toFloat().coerceIn(0f, 1f)
                        _rmsLevel.value = normRms

                        val now = System.currentTimeMillis()
                        if (rms > 650.0) {
                            heardSpeech = true
                            lastVoiceAt = now
                        }
                        val elapsed = now - startedAt
                        if (elapsed >= MAX_RECORD_MS) {
                            break
                        }
                        if (heardSpeech && elapsed > SILENCE_GRACE_MS && (now - lastVoiceAt) >= SILENCE_HOLD_MS) {
                            break
                        }
                    }
                }
            } catch (_: Exception) {
                // Fall through to cleanup
            } finally {
                isRecordingAudio = false
                _rmsLevel.value = 0f
                runCatching { recorder.stop() }
                runCatching { recorder.release() }
            }

            if (audioRecordCancel) {
                runOnMain { _isAudioFallbackMode.value = false }
                return@Thread
            }

            val pcmBytes = pcmOut.toByteArray()
            if (pcmBytes.size < 1600) {
                runOnMain {
                    _isAudioFallbackMode.value = false
                    _errorMessage.value = "Didn't catch that. Please tap mic and speak."
                    _state.value = VoiceState.IDLE
                }
                return@Thread
            }

            val wavBytes = encodePcmToWav(pcmBytes, sampleRate = sampleRate, channels = 1, bitsPerSample = 16)
            runOnMain {
                _isAudioFallbackMode.value = false
                _state.value = VoiceState.PROCESSING
                onAudioRecorded(wavBytes, activeLangCode)
            }
        }, "VoiceAudioRecord")

        audioRecordThread = thread
        thread.start()
    }

    /**
     * Manual tap-to-send in AudioRecord mode (or stop SpeechRecognizer).
     */
    fun stopRecordingAndTranscribe() {
        if (isRecordingAudio) {
            audioRecordCancel = false
            isRecordingAudio = false
        } else {
            runOnMain {
                _rmsLevel.value = 0f
                speechRecognizer?.stopListening()
            }
        }
    }

    fun stopListening() {
        audioRecordCancel = true
        isRecordingAudio = false
        runOnMain {
            _rmsLevel.value = 0f
            _isAudioFallbackMode.value = false
            isStoppingRecognizer = true
            speechRecognizer?.stopListening()
            destroyRecognizerInternal()
            if (_state.value == VoiceState.LISTENING) {
                _state.value = VoiceState.IDLE
            }
        }
    }

    fun markProcessing() {
        _state.value = VoiceState.PROCESSING
    }

    fun markIdle(error: String? = null) {
        if (error != null) _errorMessage.value = error
        _state.value = VoiceState.IDLE
    }

    /**
     * Real-Time Barge-In: immediately cancels active Piper MediaPlayer or TTS speech in <20ms
     * and starts listening in the user's selected Indian language.
     */
    fun bargeIn(langCode: String = activeLangCode) {
        activeLangCode = langCode
        stopPlaybackImmediate()
        _errorMessage.value = null
        _partialTranscript.value = ""
        startListening(langCode)
    }

    /**
     * Plays server-generated Piper neural WAV (base64) if present, otherwise falls back to on-device TTS.
     */
    fun playWavOrSpeak(
        ttsAudioB64: String?,
        fallbackText: String,
        langCode: String,
        ttsMime: String? = null,
        onDone: (() -> Unit)? = null,
    ) {
        if (!ttsAudioB64.isNullOrBlank()) {
            val bytes = runCatching { Base64.decode(ttsAudioB64, Base64.DEFAULT) }.getOrNull()
            if (bytes != null && bytes.isNotEmpty()) {
                playWavBytes(bytes, fallbackText, langCode, ttsMime, onDone)
                return
            }
        }
        speak(fallbackText, langCode, onDone)
    }

    /**
     * Plays raw WAV or MP3 bytes via MediaPlayer with instant <20ms stop/release on bargeIn(),
     * falling back to on-device TextToSpeech on playback error.
     */
    fun playWavBytes(
        wavBytes: ByteArray,
        fallbackText: String,
        langCode: String,
        ttsMime: String? = null,
        onDone: (() -> Unit)? = null,
    ) {
        activeLangCode = langCode
        if (wavBytes.isEmpty()) {
            speak(fallbackText, langCode, onDone)
            return
        }
        val ext = if ((ttsMime ?: "").contains("mpeg", ignoreCase = true) || (ttsMime ?: "").contains("mp3", ignoreCase = true)) {
            ".mp3"
        } else {
            ".wav"
        }
        runOnMain {
            stopPlaybackImmediate()
            destroyRecognizerInternal()
            val tempFile = try {
                File.createTempFile("voice_tts_", ext, appContext.cacheDir).apply {
                    writeBytes(wavBytes)
                }
            } catch (_: Exception) {
                speak(fallbackText, langCode, onDone)
                return@runOnMain
            }
            currentTempWav = tempFile
            _state.value = VoiceState.SPEAKING

            val mp = MediaPlayer()
            mediaPlayer = mp
            try {
                mp.setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ASSISTANT)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                mp.setDataSource(tempFile.absolutePath)
                mp.setOnPreparedListener { player ->
                    if (mediaPlayer === player) {
                        player.start()
                        if (autoListenAfterSpeech) {
                            startBargeInMonitor()
                        }
                    }
                }
                mp.setOnCompletionListener { player ->
                    if (mediaPlayer === player) {
                        stopBargeInMonitor()
                        releaseMediaPlayerInternal()
                        val shouldAutoListen = autoListenAfterSpeech
                        val lang = activeLangCode
                        if (_state.value == VoiceState.SPEAKING) {
                            _state.value = VoiceState.IDLE
                            if (shouldAutoListen) {
                                mainHandler.postDelayed({
                                    if (_state.value == VoiceState.IDLE && autoListenAfterSpeech) {
                                        startListening(lang)
                                    }
                                }, 220L)
                            }
                        }
                        onDone?.invoke()
                    }
                }
                mp.setOnErrorListener { player, _, _ ->
                    if (mediaPlayer === player) {
                        stopBargeInMonitor()
                        releaseMediaPlayerInternal()
                        speak(fallbackText, langCode, onDone)
                    }
                    true
                }
                mp.prepareAsync()
            } catch (_: Exception) {
                releaseMediaPlayerInternal()
                speak(fallbackText, langCode, onDone)
            }
        }
    }

    fun speak(text: String, langCode: String, onDone: (() -> Unit)? = null) {
        val clean = text.replace("**", "").replace("### ", "").replace("## ", "").trim()
        if (clean.isEmpty()) {
            _state.value = VoiceState.IDLE
            onDone?.invoke()
            return
        }
        activeLangCode = langCode
        if (!ttsReady || tts == null) {
            pendingSpeak = Triple(clean, langCode, onDone)
            initTts()
            return
        }
        runOnMain {
            releaseMediaPlayerInternal()
            destroyRecognizerInternal()
            val engine = tts ?: return@runOnMain
            val targetLocale = Locale.forLanguageTag(toBcp47(langCode))
            val res = engine.setLanguage(targetLocale)
            if (res == TextToSpeech.LANG_MISSING_DATA || res == TextToSpeech.LANG_NOT_SUPPORTED) {
                engine.setLanguage(Locale.forLanguageTag("en-IN"))
            }
            runCatching {
                val langPrefix = targetLocale.language
                val bestVoice = engine.voices
                    ?.filter { it.locale.language == langPrefix }
                    ?.sortedByDescending { v ->
                        val n = v.name.lowercase()
                        (if ("neural" in n) 3 else 0) + (if ("network" in n) 2 else 0) + (if ("local" in n) 1 else 0)
                    }
                    ?.firstOrNull()
                if (bestVoice != null) engine.voice = bestVoice
            }
            engine.setSpeechRate(0.96f)
            engine.setPitch(1.02f)
            val uid = UUID.randomUUID().toString()
            currentUtteranceId = uid
            _state.value = VoiceState.SPEAKING
            val params = Bundle().apply {
                putString(TextToSpeech.Engine.KEY_PARAM_UTTERANCE_ID, uid)
            }
            val speakRes = engine.speak(clean, TextToSpeech.QUEUE_FLUSH, params, uid)
            if (speakRes == TextToSpeech.ERROR) {
                currentUtteranceId = null
                _state.value = VoiceState.IDLE
            }
            onDone?.invoke()
        }
    }

    fun stopAll() {
        stopPlaybackImmediate()
        cancelAudioRecordInternal()
        runOnMain {
            _rmsLevel.value = 0f
            _isAudioFallbackMode.value = false
            isStoppingRecognizer = true
            destroyRecognizerInternal()
            _state.value = VoiceState.IDLE
        }
    }

    fun release() {
        stopAll()
        runOnMain {
            tts?.shutdown()
            tts = null
            ttsReady = false
        }
    }

    /**
     * Synchronous <20ms stop/release of MediaPlayer and TextToSpeech on caller thread.
     */
    private fun stopPlaybackImmediate() {
        stopBargeInMonitor()
        currentUtteranceId = null
        pendingSpeak = null
        runCatching { tts?.stop() }
        releaseMediaPlayerInternal()
    }

    private fun startBargeInMonitor() {
        if (bargeInMonitorRunning) return
        if (ContextCompat.checkSelfPermission(appContext, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            return
        }
        bargeInMonitorRunning = true
        val thread = Thread({
            val sampleRate = 16000
            val minBuf = AudioRecord.getMinBufferSize(
                sampleRate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT
            )
            if (minBuf <= 0) {
                bargeInMonitorRunning = false
                return@Thread
            }
            var rec: AudioRecord? = null
            var aec: AcousticEchoCanceler? = null
            var ns: NoiseSuppressor? = null
            try {
                rec = AudioRecord(
                    MediaRecorder.AudioSource.VOICE_COMMUNICATION,
                    sampleRate,
                    AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT,
                    maxOf(minBuf * 2, 4096),
                )
                if (rec.state != AudioRecord.STATE_INITIALIZED) {
                    return@Thread
                }
                runCatching {
                    if (AcousticEchoCanceler.isAvailable()) {
                        aec = AcousticEchoCanceler.create(rec.audioSessionId)?.apply { enabled = true }
                    }
                    if (NoiseSuppressor.isAvailable()) {
                        ns = NoiseSuppressor.create(rec.audioSessionId)?.apply { enabled = true }
                    }
                }
                rec.startRecording()
                Thread.sleep(450L) // Grace period to avoid speaker start transient
                val buf = ShortArray(1280)
                var loudStreak = 0
                while (bargeInMonitorRunning && _state.value == VoiceState.SPEAKING && !Thread.currentThread().isInterrupted) {
                    val read = rec.read(buf, 0, buf.size)
                    if (read > 0) {
                        var sumSq = 0.0
                        for (i in 0 until read) {
                            val s = buf[i].toDouble()
                            sumSq += s * s
                        }
                        val rms = sqrt(sumSq / read)
                        if (rms >= 2600.0) {
                            loudStreak++
                            if (loudStreak >= 3) {
                                bargeInMonitorRunning = false
                                val targetLang = activeLangCode
                                runOnMain {
                                    if (_state.value == VoiceState.SPEAKING) {
                                        bargeIn(targetLang)
                                    }
                                }
                                break
                            }
                        } else {
                            loudStreak = 0
                        }
                    }
                }
            } catch (_: Exception) {
            } finally {
                bargeInMonitorRunning = false
                runCatching { rec?.stop() }
                runCatching { rec?.release() }
                runCatching { aec?.release() }
                runCatching { ns?.release() }
            }
        }, "voice-bargein-monitor")
        bargeInMonitorThread = thread
        thread.start()
    }

    private fun stopBargeInMonitor() {
        bargeInMonitorRunning = false
        bargeInMonitorThread?.interrupt()
        bargeInMonitorThread = null
    }

    private fun releaseMediaPlayerInternal() {
        val mp = mediaPlayer
        mediaPlayer = null
        if (mp != null) {
            runCatching { if (mp.isPlaying) mp.stop() }
            runCatching { mp.reset() }
            runCatching { mp.release() }
        }
        currentTempWav?.let { runCatching { it.delete() } }
        currentTempWav = null
    }

    private fun cancelAudioRecordInternal() {
        audioRecordCancel = true
        isRecordingAudio = false
        audioRecordThread = null
    }

    private fun destroyRecognizerInternal() {
        isStoppingRecognizer = true
        try {
            speechRecognizer?.cancel()
            speechRecognizer?.destroy()
        } catch (_: Exception) {
        }
        speechRecognizer = null
    }

    companion object {
        private const val MAX_RECORD_MS = 8000L
        private const val SILENCE_GRACE_MS = 1400L
        private const val SILENCE_HOLD_MS = 1600L

        private val LOCALE_MAP: Map<String, String> = mapOf(
            "te" to "te-IN",
            "hi" to "hi-IN",
            "en" to "en-IN",
            "ta" to "ta-IN",
            "kn" to "kn-IN",
            "ml" to "ml-IN",
            "mr" to "mr-IN",
            "bn" to "bn-IN",
            "gu" to "gu-IN",
            "or" to "or-IN",
            "pa" to "pa-IN",
            "as" to "as-IN",
            "ur" to "ur-IN",
            "sa" to "sa-IN",
            "ks" to "ks-IN",
            "kok" to "kok-IN",
            "mni" to "mni-IN",
            "ne" to "ne-IN",
            "sd" to "sd-IN",
            "brx" to "brx-IN",
            "doi" to "doi-IN",
            "mai" to "mai-IN",
            "sat" to "sat-IN",
        )

        fun toBcp47(langCode: String): String {
            val normalized = langCode.trim().lowercase()
            return LOCALE_MAP[normalized] ?: "en-IN"
        }

        fun encodePcmToWav(
            pcmData: ByteArray,
            sampleRate: Int = 16000,
            channels: Int = 1,
            bitsPerSample: Int = 16,
        ): ByteArray {
            val byteRate = sampleRate * channels * bitsPerSample / 8
            val blockAlign = channels * bitsPerSample / 8
            val totalDataLen = pcmData.size + 36
            val header = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN).apply {
                put("RIFF".toByteArray(Charsets.US_ASCII))
                putInt(totalDataLen)
                put("WAVE".toByteArray(Charsets.US_ASCII))
                put("fmt ".toByteArray(Charsets.US_ASCII))
                putInt(16) // Subchunk1Size for PCM
                putShort(1.toShort()) // AudioFormat = 1 (PCM)
                putShort(channels.toShort())
                putInt(sampleRate)
                putInt(byteRate)
                putShort(blockAlign.toShort())
                putShort(bitsPerSample.toShort())
                put("data".toByteArray(Charsets.US_ASCII))
                putInt(pcmData.size)
            }.array()
            return header + pcmData
        }
    }
}
