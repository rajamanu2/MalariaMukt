package com.ncvbdc.malariamukt

import com.ncvbdc.malariamukt.util.GeminiLiveVoiceClient
import okio.ByteString.Companion.toByteString
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.concurrent.atomic.AtomicLong

class GeminiLiveVoiceClientTest {

    @Test
    fun buildLiveWebSocketUrlAppendsBinaryFastPath() {
        val url = GeminiLiveVoiceClient.buildLiveWebSocketUrl(
            baseUrl = "https://malaria.example.org/",
            abhaId = "91-2814-6620-1104",
            patientName = "Likki Rao",
            langCode = "te",
            binary = true,
        )
        assertTrue(url.startsWith("wss://malaria.example.org/api/voice/live?"))
        assertTrue(url.contains("abha_id=91-2814-6620-1104"))
        assertTrue(url.contains("patient_name=Likki+Rao"))
        assertTrue(url.contains("lang=te"))
        assertTrue(url.endsWith("&binary=1"))

        val httpLegacy = GeminiLiveVoiceClient.buildLiveWebSocketUrl(
            baseUrl = "http://189.31.80.224:8090",
            abhaId = null,
            patientName = "",
            langCode = "",
            binary = false,
        )
        assertEquals("ws://189.31.80.224:8090/api/voice/live?lang=te", httpLegacy)

        val dmhoUrl = GeminiLiveVoiceClient.buildLiveWebSocketUrl(
            baseUrl = "http://189.31.80.224:8090",
            abhaId = null,
            patientName = "Dr. R. Subba Rao",
            langCode = "en",
            binary = true,
            role = "dmho",
            level = 8,
            district = "Alluri Sitharama Raju",
            block = "All Blocks (ASR)",
            roleTitle = "DM&HO",
        )
        assertTrue(dmhoUrl.contains("role=dmho"))
        assertTrue(dmhoUrl.contains("level=8"))
        assertTrue(dmhoUrl.contains("district=Alluri+Sitharama+Raju"))
        assertTrue(dmhoUrl.contains("binary=1"))
    }

    @Test
    fun computePlaybackBufferBytesUsesLowLatency200msFloor() {
        // Typical 24kHz minBuf sizes on Android devices (2048..4096B) -> 9600B (~200ms), NOT 48000B (1.0s)!
        assertEquals(9600, GeminiLiveVoiceClient.computePlaybackBufferBytes(2048))
        assertEquals(9600, GeminiLiveVoiceClient.computePlaybackBufferBytes(3840))
        assertEquals(9600, GeminiLiveVoiceClient.computePlaybackBufferBytes(4096))
        // Larger OEM minBuf scales cleanly with minBuf * 2
        assertEquals(12000, GeminiLiveVoiceClient.computePlaybackBufferBytes(6000))
        // Error return values (-1, -2) safely fall back to 9600B even-aligned
        assertEquals(9600, GeminiLiveVoiceClient.computePlaybackBufferBytes(-2))
        assertEquals(0, GeminiLiveVoiceClient.computePlaybackBufferBytes(5001) % 2)
    }

    @Test
    fun isIntentionalBargeInAllowsKeywordsAndRealInterruptsWhileBlockingEcho() {
        val assistantLine = "Please complete your full three day ACT malaria medicine course after food."

        // Explicit English / Hindi / Telugu barge-in keywords fire immediately
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("stop", assistantLine))
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("Wait!", assistantLine))
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("ఆపండి", assistantLine))
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("रुको", assistantLine))
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("ruko", assistantLine))

        // Short stray noise / breathing must NOT chop speech mid-sentence
        assertFalse(GeminiLiveVoiceClient.isIntentionalBargeIn("", assistantLine))
        assertFalse(GeminiLiveVoiceClient.isIntentionalBargeIn("uh", assistantLine))
        assertFalse(GeminiLiveVoiceClient.isIntentionalBargeIn("ok", assistantLine))

        // Direct substring or high-overlap loudspeaker echo must be rejected
        assertFalse(GeminiLiveVoiceClient.isIntentionalBargeIn("three day ACT malaria", assistantLine))
        assertFalse(GeminiLiveVoiceClient.isIntentionalBargeIn("malaria medicine course after food", assistantLine))

        // Genuine new user question/command must trigger barge-in
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("open my health vault", assistantLine))
        assertTrue(GeminiLiveVoiceClient.isIntentionalBargeIn("what about my fever medicine", assistantLine))
    }

    @Test
    fun applyGainAndComputeRmsHandlesCleanAndDucked640ByteFrames() {
        val frameBytes = GeminiLiveVoiceClient.CAPTURE_FRAME_BYTES // 640 bytes = 320 samples (20ms @ 16kHz)
        assertEquals(640, frameBytes)

        val input = ByteArray(frameBytes)
        val output = ByteArray(frameBytes)
        val sampleVal = 2000
        for (i in 0 until frameBytes / 2) {
            input[i * 2] = (sampleVal and 0xFF).toByte()
            input[i * 2 + 1] = ((sampleVal shr 8) and 0xFF).toByte()
        }

        val rmsClean = GeminiLiveVoiceClient.applyGainAndComputeRms(input, output, frameBytes, 1.0)
        assertEquals(2000.0, rmsClean, 0.5)
        assertArrayEquals(input, output)

        val rmsDucked = GeminiLiveVoiceClient.applyGainAndComputeRms(
            input, output, frameBytes, GeminiLiveVoiceClient.DUCKING_GAIN
        )
        assertEquals(2000.0 * 0.22, rmsDucked, 1.0)
    }

    @Test
    fun thinkingTransitionDetectorFiresAfter240msOfSilence() {
        val detector = GeminiLiveVoiceClient.ThinkingTransitionDetector(
            quietFramesThreshold = GeminiLiveVoiceClient.QUIET_FRAMES_TO_THINKING
        )
        assertEquals(12, GeminiLiveVoiceClient.QUIET_FRAMES_TO_THINKING)

        // Silence before speech never triggers
        repeat(20) {
            assertFalse(detector.onFrame(isSpeaking = false, isAssistantTalking = false))
        }

        // User speaks for 5 frames
        repeat(5) {
            assertFalse(detector.onFrame(isSpeaking = true, isAssistantTalking = false))
        }

        // 11 quiet frames (220ms) -> not yet
        repeat(11) {
            assertFalse(detector.onFrame(isSpeaking = false, isAssistantTalking = false))
        }

        // 12th quiet frame (240ms) -> triggers "thinking" once!
        assertTrue(detector.onFrame(isSpeaking = false, isAssistantTalking = false))

        // 13th quiet frame -> does NOT re-trigger
        assertFalse(detector.onFrame(isSpeaking = false, isAssistantTalking = false))

        // Assistant talking resets any pending post-speech silence
        assertFalse(detector.onFrame(isSpeaking = true, isAssistantTalking = false))
        repeat(6) { assertFalse(detector.onFrame(isSpeaking = false, isAssistantTalking = false)) }
        assertFalse(detector.onFrame(isSpeaking = false, isAssistantTalking = true))
        repeat(15) { assertFalse(detector.onFrame(isSpeaking = false, isAssistantTalking = false)) }
    }

    @Test
    fun writeChunkInSlicesWrites1920ByteSlicesAndAbortsOnGenerationChange() {
        // 4800 bytes = 100ms @ 24kHz PCM16 -> 1920 + 1920 + 960
        val chunk = ByteArray(4800) { (it and 0xFF).toByte() }
        val sizes = mutableListOf<Int>()
        val written = GeminiLiveVoiceClient.writeChunkInSlices(
            chunk = chunk,
            alignedLen = chunk.size,
            sliceBytes = GeminiLiveVoiceClient.PLAYBACK_SLICE_BYTES,
            shouldContinue = { true },
            writer = { _, _, len ->
                sizes.add(len)
                len
            },
        )
        assertEquals(4800, written)
        assertEquals(listOf(1920, 1920, 960), sizes)

        // Simulate flushAudioImmediate() bumping playbackGen after first 1920B slice
        val gen = AtomicLong(1L)
        val myGen = gen.get()
        val interruptedSizes = mutableListOf<Int>()
        val writtenBeforeFlush = GeminiLiveVoiceClient.writeChunkInSlices(
            chunk = chunk,
            alignedLen = chunk.size,
            sliceBytes = GeminiLiveVoiceClient.PLAYBACK_SLICE_BYTES,
            shouldContinue = { gen.get() == myGen },
            writer = { _, _, len ->
                interruptedSizes.add(len)
                gen.incrementAndGet() // flush happens during slice 1
                len
            },
        )
        assertEquals(1920, writtenBeforeFlush)
        assertEquals(listOf(1920), interruptedSizes)
    }

    @Test
    fun binaryFrameByteStringSnapshotIsolatesReusableCaptureBuffer() {
        val reusable = ByteArray(GeminiLiveVoiceClient.CAPTURE_FRAME_BYTES) { 0x11 }
        val frame1 = reusable.toByteString(0, reusable.size)
        reusable.fill(0x22)
        val frame2 = reusable.toByteString(0, reusable.size)

        assertEquals(640, frame1.size)
        assertEquals(640, frame2.size)
        assertEquals(0x11.toByte(), frame1[0])
        assertEquals(0x22.toByte(), frame2[0])
    }
}
