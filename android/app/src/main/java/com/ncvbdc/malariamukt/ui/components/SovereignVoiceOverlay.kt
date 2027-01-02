package com.ncvbdc.malariamukt.ui.components

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.os.SystemClock
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.automirrored.filled.VolumeUp
import androidx.compose.material.icons.filled.Analytics
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Dashboard
import androidx.compose.material.icons.filled.FactCheck
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.GraphicEq
import androidx.compose.material.icons.filled.Inventory2
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.NoteAdd
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.RecordVoiceOver
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material.icons.filled.TaskAlt
import androidx.compose.material.icons.filled.UploadFile
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.State
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.onClick
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.ChatResponse
import com.ncvbdc.malariamukt.data.ClientAction
import com.ncvbdc.malariamukt.data.VoiceCommandRequest
import com.ncvbdc.malariamukt.data.VoiceCommandResponse
import com.ncvbdc.malariamukt.data.VoiceHistoryTurn
import com.ncvbdc.malariamukt.i18n.LanguageCatalog
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.GeminiLiveVoiceClient
import com.ncvbdc.malariamukt.util.TextSanitizer
import com.ncvbdc.malariamukt.util.VoiceAssistantManager
import com.ncvbdc.malariamukt.util.VoiceState
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.roundToInt

private val MINIMIZE_SHEET_ACTIONS = setOf(
    "NAVIGATE",
    "OPEN_HOME",
    "OPEN_RECORDS",
    "OPEN_CASES",
    "OPEN_VAULT",
    "TRIGGER_VAULT_UPLOAD",
    "OPEN_DANGER_REPORT",
    "OPEN_HAZARDS",
    "START_DANGER_CAMERA",
    "OPEN_AI_CHAT",
    "OPEN_CHAT",
    "BACK",
    "GO_BACK",
    "OPEN_VAULT_ANALYSIS",
    "EXPLAIN_MY_RESULT",
    "TOGGLE_THEME",
    "OPEN_LANGUAGE_PICKER",
    "SWITCH_LANGUAGE",
    "CALL_HELPLINE",
    "LOG_DOSE",
    "LOG_DOSE_TAKEN",
    "REPORT_FEVER",
)

private class RmsThrottleState {
    @Volatile var sheetVisible: Boolean = false
    @Volatile var lastUpdateMs: Long = 0L
    @Volatile var lastEmitted: Float = 0f
    @Volatile var smoothed: Float = 0f

    fun reset() {
        lastUpdateMs = 0L
        lastEmitted = 0f
        smoothed = 0f
    }
}

private data class VoiceQuickItem(
    val label: String,
    val command: String,
    val icon: ImageVector,
    val tint: Color,
)

private data class VoiceUiStrings(
    val title: String,
    val handsFree: String,
    val connecting: String,
    val listening: String,
    val processing: String,
    val speaking: String,
    val idle: String,
    val tapOrbHint: String,
    val send: String,
    val cancel: String,
    val interrupt: String,
    val continueLabel: String,
    val stop: String,
    val speakingPill: String,
    val thinkingPill: String,
    val listeningPill: String,
    val bargeInPill: String,
    val quickItems: List<VoiceQuickItem>,
)

private fun voiceUiStrings(langCode: String): VoiceUiStrings = when (langCode.lowercase().take(2)) {
    "te" -> VoiceUiStrings(
        title = "వాయిస్ ఆరోగ్య సహాయకుడు",
        handsFree = "హ్యాండ్స్-ఫ్రీ",
        connecting = "కనెక్ట్ అవుతోంది…",
        listening = "నేను వింటున్నాను… మాట్లాడండి",
        processing = "సమాధానం సిద్ధం చేస్తున్నాను…",
        speaking = "సమాధానం చెబుతున్నాను",
        idle = "మీ ఆరోగ్యం గురించి అడగండి",
        tapOrbHint = "మాట్లాడటానికి మైక్ నొక్కండి — మైక్ బటన్‌ను స్క్రీన్‌పై ఎక్కడికైనా జరపవచ్చు",
        send = "పంపండి",
        cancel = "రద్దు",
        interrupt = "ఆపి మాట్లాడండి",
        continueLabel = "కొనసాగించు",
        stop = "ఆపు",
        speakingPill = "మాట్లాడుతున్నాను…",
        thinkingPill = "సమాధానం…",
        listeningPill = "వింటున్నాను…",
        bargeInPill = "ఆపు",
        quickItems = listOf(
            VoiceQuickItem("నా రిజల్ట్ చెప్పు", "Explain my result", Icons.Filled.AutoAwesome, Brand.Royal),
            VoiceQuickItem("రిపోర్ట్ అప్‌లోడ్", "Upload report", Icons.Filled.UploadFile, Brand.Teal),
            VoiceQuickItem("హెల్త్ వాల్ట్", "Health Vault", Icons.Filled.Folder, Brand.Mixed),
            VoiceQuickItem("నాకు జ్వరం ఉంది", "I have fever", Icons.Filled.Favorite, Brand.Danger),
        ),
    )
    "hi" -> VoiceUiStrings(
        title = "वॉइस स्वास्थ्य सहायक",
        handsFree = "हैंड्स-फ़्री",
        connecting = "कनेक्ट हो रहा है…",
        listening = "मैं सुन रहा हूँ… आराम से बोलें",
        processing = "जवाब तैयार कर रहा हूँ…",
        speaking = "जवाब दे रहा हूँ",
        idle = "अपनी सेहत के बारे में पूछें",
        tapOrbHint = "बोलने के लिए माइक दबाएं — माइक आइकन को स्क्रीन पर कहीं भी ले जा सकते हैं",
        send = "भेजें",
        cancel = "रद्द करें",
        interrupt = "रोकें और बोलें",
        continueLabel = "जारी रखें",
        stop = "रोकें",
        speakingPill = "बोल रहा हूँ…",
        thinkingPill = "जवाब…",
        listeningPill = "सुन रहा हूँ…",
        bargeInPill = "रोकें",
        quickItems = listOf(
            VoiceQuickItem("मेरी रिपोर्ट बताओ", "Explain my result", Icons.Filled.AutoAwesome, Brand.Royal),
            VoiceQuickItem("रिपोर्ट अपलोड", "Upload report", Icons.Filled.UploadFile, Brand.Teal),
            VoiceQuickItem("हेल्थ वॉल्ट", "Health Vault", Icons.Filled.Folder, Brand.Mixed),
            VoiceQuickItem("मुझे बुखार है", "I have fever", Icons.Filled.Favorite, Brand.Danger),
        ),
    )
    else -> VoiceUiStrings(
        title = "Health Voice Companion",
        handsFree = "Hands-free",
        connecting = "Connecting…",
        listening = "I'm listening… speak naturally",
        processing = "Answering…",
        speaking = "Speaking clearly",
        idle = "How can I help with your health?",
        tapOrbHint = "Tap the orb to speak — drag the mic button anywhere on screen",
        send = "Send",
        cancel = "Cancel",
        interrupt = "Pause & Speak",
        continueLabel = "Continue",
        stop = "Stop",
        speakingPill = "Speaking…",
        thinkingPill = "Answering…",
        listeningPill = "Listening…",
        bargeInPill = "Pause",
        quickItems = listOf(
            VoiceQuickItem("Explain my result", "Explain my result", Icons.Filled.AutoAwesome, Brand.Royal),
            VoiceQuickItem("Upload report", "Upload report", Icons.Filled.UploadFile, Brand.Teal),
            VoiceQuickItem("Health Vault", "Health Vault", Icons.Filled.Folder, Brand.Mixed),
            VoiceQuickItem("I have fever", "I have fever", Icons.Filled.Favorite, Brand.Danger),
        ),
    )
}

private fun roleAwareQuickItems(session: AuthSession, langCode: String, defaultItems: List<VoiceQuickItem>): List<VoiceQuickItem> {
    if (session.isCitizen) return defaultItems
    val lc = langCode.lowercase().take(2)
    val role = session.role.lowercase()
    return when {
        session.level >= 7 || role in setOf("dmho", "dmo", "dvbd_consultant", "state_ncvbdc") -> when (lc) {
            "te" -> listOf(
                VoiceQuickItem("జిల్లా బ్రీఫింగ్", "Give me today's district malaria briefing", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("ఎస్కలేషన్లు", "Show open escalations and RRT alerts", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("పిహెచ్‌సి ర్యాంకింగ్", "Open PHC analytics", Icons.Filled.Analytics, Brand.Teal),
                VoiceQuickItem("జిల్లా రివ్యూ", "Open district review", Icons.Filled.FactCheck, Brand.Mixed),
            )
            "hi" -> listOf(
                VoiceQuickItem("जिला ब्रीफिंग", "Give me today's district malaria briefing", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("एस्केलेशन", "Show open escalations and RRT alerts", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("पीएचसी एनालिटिक्स", "Open PHC analytics", Icons.Filled.Analytics, Brand.Teal),
                VoiceQuickItem("जिला समीक्षा", "Open district review", Icons.Filled.FactCheck, Brand.Mixed),
            )
            else -> listOf(
                VoiceQuickItem("District briefing", "Give me today's district malaria briefing", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("Open escalations", "Show open escalations and RRT alerts", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("PHC analytics", "Open PHC analytics", Icons.Filled.Analytics, Brand.Teal),
                VoiceQuickItem("District review", "Open district review", Icons.Filled.FactCheck, Brand.Mixed),
            )
        }
        role == "phc_mo" || session.level == 6 -> when (lc) {
            "te" -> listOf(
                VoiceQuickItem("పిహెచ్‌సి సారాంశం", "Give me my PHC active cases summary", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("తీవ్ర / 72గం అలర్ట్స్", "Check severe cases and 72 hour failures", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("స్టాక్ & IHIP", "Check PHC stock and pending IHIP sync", Icons.Filled.Inventory2, Brand.Teal),
                VoiceQuickItem("కొత్త కేసు", "Open new case form", Icons.Filled.NoteAdd, Brand.Mixed),
            )
            "hi" -> listOf(
                VoiceQuickItem("पीएचसी सारांश", "Give me my PHC active cases summary", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("गंभीर / 72घं अलर्ट", "Check severe cases and 72 hour failures", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("स्टॉक व IHIP", "Check PHC stock and pending IHIP sync", Icons.Filled.Inventory2, Brand.Teal),
                VoiceQuickItem("नया केस", "Open new case form", Icons.Filled.NoteAdd, Brand.Mixed),
            )
            else -> listOf(
                VoiceQuickItem("PHC summary", "Give me my PHC active cases summary", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("Severe / 72h alerts", "Check severe cases and 72 hour failures", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("Stock & IHIP", "Check PHC stock and pending IHIP sync", Icons.Filled.Inventory2, Brand.Teal),
                VoiceQuickItem("Log new case", "Open new case form", Icons.Filled.NoteAdd, Brand.Mixed),
            )
        }
        session.level >= 3 -> when (lc) {
            "te" -> listOf(
                VoiceQuickItem("బ్లాక్ స్థితి", "Give me my block and sector status", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("ఫీల్డ్ తనిఖీలు", "Open 9-point field inspections", Icons.Filled.FactCheck, Brand.Teal),
                VoiceQuickItem("ఆర్ఆర్‌టి అలర్ట్స్", "Show open RRT alerts and escalations", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("లైవ్ మ్యాప్", "Open live GIS map", Icons.Filled.Map, Brand.Mixed),
            )
            "hi" -> listOf(
                VoiceQuickItem("ब्लॉक स्थिति", "Give me my block and sector status", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("फील्ड निरीक्षण", "Open 9-point field inspections", Icons.Filled.FactCheck, Brand.Teal),
                VoiceQuickItem("आरआरटी अलर्ट", "Show open RRT alerts and escalations", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("लाइव मैप", "Open live GIS map", Icons.Filled.Map, Brand.Mixed),
            )
            else -> listOf(
                VoiceQuickItem("Block status", "Give me my block and sector status", Icons.Filled.Dashboard, Brand.Royal),
                VoiceQuickItem("Field inspections", "Open 9-point field inspections", Icons.Filled.FactCheck, Brand.Teal),
                VoiceQuickItem("RRT & escalations", "Show open RRT alerts and escalations", Icons.Filled.Warning, Brand.Danger),
                VoiceQuickItem("Live GIS map", "Open live GIS map", Icons.Filled.Map, Brand.Mixed),
            )
        }
        else -> when (lc) {
            "te" -> listOf(
                VoiceQuickItem("నేటి పనులు", "What are my pending field tasks today?", Icons.Filled.TaskAlt, Brand.Royal),
                VoiceQuickItem("కొత్త కేసు నమోదు", "Open new case form", Icons.Filled.NoteAdd, Brand.Teal),
                VoiceQuickItem("ప్రమాద నివేదికలు", "Show open stagnant water hazard reports", Icons.Filled.ReportProblem, Brand.Danger),
                VoiceQuickItem("లైవ్ మ్యాప్", "Open live GIS map", Icons.Filled.Map, Brand.Mixed),
            )
            "hi" -> listOf(
                VoiceQuickItem("आज के कार्य", "What are my pending field tasks today?", Icons.Filled.TaskAlt, Brand.Royal),
                VoiceQuickItem("नया केस दर्ज करें", "Open new case form", Icons.Filled.NoteAdd, Brand.Teal),
                VoiceQuickItem("खतरा रिपोर्ट", "Show open stagnant water hazard reports", Icons.Filled.ReportProblem, Brand.Danger),
                VoiceQuickItem("लाइव मैप", "Open live GIS map", Icons.Filled.Map, Brand.Mixed),
            )
            else -> listOf(
                VoiceQuickItem("Today's tasks", "What are my pending field tasks today?", Icons.Filled.TaskAlt, Brand.Royal),
                VoiceQuickItem("Log new case", "Open new case form", Icons.Filled.NoteAdd, Brand.Teal),
                VoiceQuickItem("Field hazards", "Show open stagnant water hazard reports", Icons.Filled.ReportProblem, Brand.Danger),
                VoiceQuickItem("Live GIS map", "Open live GIS map", Icons.Filled.Map, Brand.Mixed),
            )
        }
    }
}

/**
 * Movable AssistiveTouch-style Health Voice Companion:
 * - Freely draggable floating mic orb across the entire screen (position remembered across tabs & restarts).
 * - Keeps Gemini Live session connected in compact floating pill mode while executing UI navigation commands.
 * - Real-time zero-lag Connecting / Listening / Answering / Speaking state + Pause & Continue barge-in.
 */
@Composable
fun SovereignVoiceOverlay(
    session: AuthSession,
    langCode: String,
    currentScreen: String,
    hasBottomBar: Boolean,
    onExecuteAction: (ClientAction) -> Unit,
    modifier: Modifier = Modifier,
) {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("malaria_mukt_voice_ui", Context.MODE_PRIVATE) }
    val scope = rememberCoroutineScope()
    val currentLang by rememberUpdatedState(langCode)
    val currentRoute by rememberUpdatedState(currentScreen)
    val actionHandler by rememberUpdatedState(onExecuteAction)
    val ui = remember(langCode, session.role, session.level) {
        val base = voiceUiStrings(langCode)
        base.copy(quickItems = roleAwareQuickItems(session, langCode, base.quickItems))
    }

    // Separate voiceSessionActive from sheetOpen so UI navigation minimizes the sheet WITHOUT cutting off the call!
    var voiceSessionActive by remember { mutableStateOf(false) }
    var sheetOpen by remember { mutableStateOf(false) }
    var lastResponse by remember { mutableStateOf<ChatResponse?>(null) }
    var handsFree by remember { mutableStateOf(true) }
    var greetedThisOpen by remember { mutableStateOf(false) }
    var localError by remember { mutableStateOf<String?>(null) }
    var voiceHistory by remember { mutableStateOf<List<VoiceHistoryTurn>>(emptyList()) }
    var isGeminiLiveActive by remember { mutableStateOf(false) }
    var isConnectingLive by remember { mutableStateOf(false) }
    var liveThinking by remember { mutableStateOf(false) }
    var liveSpeaking by remember { mutableStateOf(false) }
    var wasPaused by remember { mutableStateOf(false) }
    var liveAssistantBuffer by remember { mutableStateOf("") }
    var liveUserBuffer by remember { mutableStateOf("") }
    val liveRmsState = remember { mutableFloatStateOf(0f) }
    val rmsThrottle = remember { RmsThrottleState() }
    var sessionGeneration by remember { mutableIntStateOf(0) }
    var lastSentLiveLang by remember { mutableStateOf<String?>(null) }

    val liveClient = remember { GeminiLiveVoiceClient(context) }
    lateinit var voiceManager: VoiceAssistantManager

    fun endVoiceSession() {
        sessionGeneration++
        voiceSessionActive = false
        sheetOpen = false
        greetedThisOpen = false
        isGeminiLiveActive = false
        isConnectingLive = false
        liveThinking = false
        liveSpeaking = false
        wasPaused = false
        lastSentLiveLang = null
        liveAssistantBuffer = ""
        liveUserBuffer = ""
        rmsThrottle.sheetVisible = false
        rmsThrottle.reset()
        liveRmsState.floatValue = 0f
        liveClient.disconnect()
        voiceManager.stopAll()
    }

    fun handleVoiceResponse(resp: VoiceCommandResponse, fallbackLang: String, userTurn: String? = null) {
        lastResponse = resp
        val uTxt = (userTurn ?: resp.transcript).orEmpty().trim()
        val aTxt = TextSanitizer.cleanUserText(resp.spokenText.ifBlank { resp.answer })
        if (uTxt.isNotBlank() || aTxt.isNotBlank()) {
            val updated = voiceHistory.toMutableList()
            if (uTxt.isNotBlank()) updated.add(VoiceHistoryTurn("user", uTxt))
            if (aTxt.isNotBlank()) updated.add(VoiceHistoryTurn("assistant", aTxt))
            voiceHistory = updated.takeLast(6)
        }
        val effectiveLang = resp.clientAction
            ?.takeIf { it.type == "SWITCH_LANGUAGE" }
            ?.langCode
            ?.takeIf { it.isNotBlank() }
            ?: resp.langCode.ifBlank { fallbackLang }
        voiceManager.setActiveLanguage(effectiveLang)
        resp.transcript?.takeIf { it.isNotBlank() }?.let {
            voiceManager.setFinalTranscriptFromServer(it)
        }
        resp.clientAction?.let { action ->
            actionHandler(action)
            if (action.type.uppercase() in MINIMIZE_SHEET_ACTIONS) {
                sheetOpen = false
            }
        }
        voiceManager.playWavOrSpeak(
            ttsAudioB64 = resp.ttsAudioB64,
            fallbackText = aTxt,
            langCode = effectiveLang,
            ttsMime = resp.ttsMime,
        )
    }

    fun sendTextCommand(transcript: String, spokenLang: String = currentLang) {
        scope.launch {
            localError = null
            voiceManager.markProcessing()
            try {
                val resp = Api.voiceCommand(
                    VoiceCommandRequest(
                        transcript = transcript,
                        langCode = spokenLang,
                        abhaId = if (session.isCitizen) session.identifier else null,
                        patientName = session.userName,
                        role = session.role,
                        level = session.level,
                        district = session.district.ifBlank { null },
                        block = session.block.ifBlank { null },
                        subCenter = session.subCenter.ifBlank { null },
                        roleTitle = session.roleTitle.ifBlank { null },
                        currentScreen = currentRoute,
                        includeAudio = true,
                        history = voiceHistory.takeLast(6),
                    )
                )
                handleVoiceResponse(resp, spokenLang, transcript)
            } catch (e: Exception) {
                val msg = e.message ?: "Unable to process voice command."
                localError = msg
                voiceManager.markIdle(msg)
            }
        }
    }

    voiceManager = remember {
        VoiceAssistantManager(
            context = context,
            onFinalTranscript = { transcript, spokenLang ->
                sendTextCommand(transcript, spokenLang)
            },
            onAudioRecorded = { wavBytes, spokenLang ->
                scope.launch {
                    localError = null
                    try {
                        val resp = Api.voiceAudioCommand(
                            audioBytes = wavBytes,
                            lang = spokenLang,
                            patientId = if (session.isCitizen) session.identifier else null,
                            patientName = session.userName,
                            role = session.role,
                            level = session.level,
                            district = session.district.ifBlank { null },
                            block = session.block.ifBlank { null },
                            subCenter = session.subCenter.ifBlank { null },
                            roleTitle = session.roleTitle.ifBlank { null },
                            currentScreen = currentRoute,
                        )
                        handleVoiceResponse(resp, spokenLang)
                    } catch (e: Exception) {
                        val msg = e.message ?: "Unable to process voice audio."
                        localError = msg
                        voiceManager.markIdle(msg)
                    }
                }
            },
        )
    }

    DisposableEffect(Unit) {
        onDispose {
            liveClient.disconnect()
            voiceManager.release()
        }
    }

    LaunchedEffect(handsFree, voiceSessionActive) {
        voiceManager.autoListenAfterSpeech = handsFree && voiceSessionActive
    }

    // Track sheet visibility on background thread to skip RMS UI updates while collapsed / dragging orb.
    LaunchedEffect(sheetOpen) {
        rmsThrottle.sheetVisible = sheetOpen
        if (!sheetOpen) {
            rmsThrottle.reset()
            liveRmsState.floatValue = 0f
        }
    }

    // Propagate app language changes (vm.langCode) immediately to an active live voice session.
    LaunchedEffect(langCode, isGeminiLiveActive) {
        voiceManager.setActiveLanguage(langCode)
        if (isGeminiLiveActive && langCode.isNotBlank() && langCode != lastSentLiveLang) {
            lastSentLiveLang = langCode
            liveClient.sendLanguageSwitch(langCode)
        }
    }

    // Safety timeout: never leave a stale "Answering..." spinner stuck if no audio arrives within 5s.
    LaunchedEffect(isGeminiLiveActive, liveThinking, liveSpeaking) {
        if (isGeminiLiveActive && liveThinking && !liveSpeaking) {
            delay(5000L)
            if (liveThinking && !liveSpeaking) {
                liveThinking = false
            }
        }
    }

    val voiceState by voiceManager.state.collectAsState()
    val uiVoiceState = when {
        isConnectingLive -> VoiceState.PROCESSING
        isGeminiLiveActive && liveSpeaking -> VoiceState.SPEAKING
        isGeminiLiveActive && liveThinking -> VoiceState.PROCESSING
        isGeminiLiveActive -> VoiceState.LISTENING
        else -> voiceState
    }
    val partialText by voiceManager.partialTranscript.collectAsState()
    val finalText by voiceManager.finalTranscript.collectAsState()
    val managerError by voiceManager.errorMessage.collectAsState()
    val isAudioFallback by voiceManager.isAudioFallbackMode.collectAsState()

    fun fallbackToRestGreeting() {
        if (greetedThisOpen || lastResponse != null) return
        greetedThisOpen = true
        scope.launch {
            runCatching {
                val g = Api.voiceGreeting(
                    abhaId = if (session.isCitizen) session.identifier else null,
                    patientName = session.userName,
                    langCode = currentLang,
                    includeAudio = true,
                    role = session.role,
                    level = session.level,
                    district = session.district.ifBlank { null },
                    block = session.block.ifBlank { null },
                    subCenter = session.subCenter.ifBlank { null },
                    roleTitle = session.roleTitle.ifBlank { null },
                )
                if (!isGeminiLiveActive && g.greeting.isNotBlank()) {
                    lastResponse = ChatResponse(
                        answer = g.greeting,
                        spokenText = g.spokenText.ifBlank { g.greeting },
                        langCode = g.langCode,
                        ttsAudioB64 = g.ttsAudioB64,
                        ttsMime = g.ttsMime,
                    )
                    if (voiceState == VoiceState.IDLE) {
                        voiceManager.playWavOrSpeak(
                            ttsAudioB64 = g.ttsAudioB64,
                            fallbackText = g.spokenText.ifBlank { g.greeting },
                            langCode = g.langCode,
                            ttsMime = g.ttsMime,
                        )
                    }
                }
            }
        }
    }

    // Safety timeout: recover cleanly if WebSocket handshake stalls without callback.
    LaunchedEffect(isConnectingLive) {
        if (isConnectingLive) {
            delay(12000L)
            if (isConnectingLive && voiceSessionActive && !isGeminiLiveActive) {
                isConnectingLive = false
                liveClient.disconnect()
                fallbackToRestGreeting()
            }
        }
    }

    LaunchedEffect(voiceSessionActive, session.role, session.identifier) {
        if (voiceSessionActive) {
            val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
            if (granted) {
                val myGen = ++sessionGeneration
                val connectLang = currentLang
                lastSentLiveLang = connectLang
                isConnectingLive = true
                liveThinking = false
                liveSpeaking = false
                wasPaused = false
                localError = null
                liveClient.connect(
                    baseUrl = Api.baseUrl,
                    abhaId = if (session.isCitizen) session.identifier else null,
                    patientName = session.userName,
                    langCode = connectLang,
                    role = session.role,
                    level = session.level,
                    district = session.district.ifBlank { null },
                    block = session.block.ifBlank { null },
                    subCenter = session.subCenter.ifBlank { null },
                    roleTitle = session.roleTitle.ifBlank { null },
                    listener = object : GeminiLiveVoiceClient.Listener {
                        override fun onStatus(mode: String, connected: Boolean, message: String) {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                if (mode == "GEMINI_LIVE" && connected) {
                                    val alreadyActive = isGeminiLiveActive
                                    isGeminiLiveActive = true
                                    greetedThisOpen = true
                                    wasPaused = false
                                    localError = null
                                    if (!alreadyActive) {
                                        // Greeting streams right after connect; 5s timeout clears if silent.
                                        liveThinking = !liveSpeaking
                                        voiceManager.stopAll()
                                        liveClient.startMicStream()
                                    } else if (liveSpeaking) {
                                        liveThinking = false
                                    }
                                    if (currentLang.isNotBlank() && currentLang != lastSentLiveLang) {
                                        lastSentLiveLang = currentLang
                                        liveClient.sendLanguageSwitch(currentLang)
                                    }
                                } else {
                                    isGeminiLiveActive = false
                                    liveThinking = false
                                    liveSpeaking = false
                                    liveClient.disconnect()
                                    fallbackToRestGreeting()
                                }
                            }
                        }

                        override fun onStateChange(state: String) {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                when (state) {
                                    "thinking" -> {
                                        if (!liveSpeaking) {
                                            liveThinking = true
                                            wasPaused = false
                                        }
                                    }
                                    "speaking" -> {
                                        liveThinking = false
                                        liveSpeaking = true
                                        wasPaused = false
                                    }
                                    "listening" -> {
                                        liveThinking = false
                                        liveSpeaking = false
                                    }
                                }
                            }
                        }

                        override fun onTranscript(role: String, text: String, isFinal: Boolean) {
                            val clean = TextSanitizer.cleanUserText(text)
                            if (clean.isBlank()) return
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                if (role == "user") {
                                    liveThinking = false
                                    liveAssistantBuffer = ""
                                    wasPaused = false
                                    val combinedUser = if (liveUserBuffer.isBlank() || isFinal) {
                                        clean
                                    } else if (clean.startsWith(liveUserBuffer)) {
                                        clean
                                    } else {
                                        "$liveUserBuffer $clean".replace("  ", " ").trim()
                                    }
                                    liveUserBuffer = combinedUser
                                    voiceManager.setFinalTranscriptFromServer(combinedUser)
                                } else {
                                    liveUserBuffer = ""
                                    liveThinking = false
                                    val combined = if (liveAssistantBuffer.isBlank()) {
                                        clean
                                    } else if (clean.startsWith(liveAssistantBuffer)) {
                                        clean
                                    } else {
                                        "$liveAssistantBuffer $clean".replace("  ", " ").trim()
                                    }
                                    liveAssistantBuffer = combined
                                    lastResponse = ChatResponse(
                                        answer = combined,
                                        spokenText = combined,
                                        langCode = currentLang,
                                    )
                                }
                            }
                        }

                        override fun onClientAction(action: ClientAction) {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                actionHandler(action)
                                // Minimize sheet into compact floating pill while keeping live voice session alive!
                                if (action.type.uppercase() in MINIMIZE_SHEET_ACTIONS) {
                                    sheetOpen = false
                                }
                            }
                        }

                        override fun onAudioPlaying(playing: Boolean) {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                liveSpeaking = playing
                                if (playing) {
                                    liveThinking = false
                                    wasPaused = false
                                }
                            }
                        }

                        override fun onMicLevel(level: Float) {
                            // Throttle & smooth off the main thread so 25-50Hz audio callbacks never jank Compose!
                            if (!rmsThrottle.sheetVisible) return
                            val clamped = level.coerceIn(0f, 1f)
                            val next = rmsThrottle.smoothed * 0.45f + clamped * 0.55f
                            rmsThrottle.smoothed = next
                            val now = SystemClock.uptimeMillis()
                            if (now - rmsThrottle.lastUpdateMs < 60L) return
                            val delta = abs(next - rmsThrottle.lastEmitted)
                            val settlingToZero = next < 0.02f && rmsThrottle.lastEmitted >= 0.02f
                            if (delta < 0.04f && !settlingToZero) return
                            val emit = if (next < 0.02f) 0f else next
                            rmsThrottle.lastUpdateMs = now
                            rmsThrottle.lastEmitted = emit
                            scope.launch {
                                if (myGen == sessionGeneration && voiceSessionActive && sheetOpen) {
                                    liveRmsState.floatValue = emit
                                }
                            }
                        }

                        override fun onInterrupted() {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                liveSpeaking = false
                                liveThinking = false
                                wasPaused = true
                                liveAssistantBuffer = ""
                            }
                        }

                        override fun onTurnComplete() {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                liveThinking = false
                                liveAssistantBuffer = ""
                            }
                        }

                        override fun onError(message: String) {
                            scope.launch {
                                if (myGen != sessionGeneration || !voiceSessionActive) return@launch
                                isConnectingLive = false
                                isGeminiLiveActive = false
                                liveThinking = false
                                liveSpeaking = false
                                liveAssistantBuffer = ""
                                liveClient.disconnect()
                                fallbackToRestGreeting()
                            }
                        }
                    },
                )
                // Pre-warm low-latency AudioTrack off the main thread in parallel with WS handshake
                // so the very first incoming audio syllable plays with zero track-init delay.
                scope.launch(Dispatchers.IO) {
                    if (myGen == sessionGeneration && voiceSessionActive) {
                        liveClient.preWarm()
                    }
                }
            } else {
                fallbackToRestGreeting()
            }
        } else {
            sessionGeneration++
            greetedThisOpen = false
            isConnectingLive = false
            isGeminiLiveActive = false
            liveThinking = false
            liveSpeaking = false
            wasPaused = false
            lastSentLiveLang = null
            liveAssistantBuffer = ""
            liveUserBuffer = ""
            rmsThrottle.reset()
            liveRmsState.floatValue = 0f
            liveClient.disconnect()
        }
    }

    val permissionLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            voiceSessionActive = true
            sheetOpen = true
        } else {
            localError = "Microphone permission is needed for voice assistance."
            voiceSessionActive = true
            sheetOpen = true
        }
    }

    fun startOrBargeIn() {
        val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        if (!granted) {
            permissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
            return
        }
        if (!voiceSessionActive) {
            voiceSessionActive = true
            sheetOpen = true
            return
        }
        if (!sheetOpen) {
            sheetOpen = true
            return
        }
        if (isGeminiLiveActive) {
            if (liveSpeaking) {
                liveClient.sendBargeIn()
                liveSpeaking = false
                wasPaused = true
            } else if (wasPaused) {
                wasPaused = false
                liveThinking = true
                liveClient.sendContinue()
            }
        } else if (voiceState == VoiceState.SPEAKING) {
            voiceManager.bargeIn(currentLang)
        } else if (voiceState == VoiceState.LISTENING) {
            if (isAudioFallback) {
                voiceManager.stopRecordingAndTranscribe()
            } else {
                voiceManager.stopListening()
            }
        } else {
            voiceManager.startListening(currentLang)
        }
    }

    val isDark = MaterialTheme.colorScheme.background.luminance() < 0.5f
    val pulseTransition = rememberInfiniteTransition(label = "voicePulse")
    val pulseState = pulseTransition.animateFloat(
        initialValue = 1f,
        targetValue = 1.10f,
        animationSpec = infiniteRepeatable(tween(700), RepeatMode.Reverse),
        label = "pulseScale",
    )

    val showCompactPill = !sheetOpen && (voiceSessionActive || voiceState == VoiceState.SPEAKING || voiceState == VoiceState.PROCESSING)

    BoxWithConstraints(modifier = modifier.fillMaxSize()) {
        val density = LocalDensity.current
        val orbSizeDp = 58.dp
        val orbSizePx = with(density) { orbSizeDp.toPx() }
        val maxWidthPx = with(density) { maxWidth.toPx() }
        val maxHeightPx = with(density) { maxHeight.toPx() }
        val edgePadPx = with(density) { 12.dp.toPx() }
        val topSafePx = with(density) { 52.dp.toPx() }
        val bottomSafePx = with(density) { (if (hasBottomBar) 96.dp else 24.dp).toPx() }
        val minX = edgePadPx
        val maxX = (maxWidthPx - orbSizePx - edgePadPx).coerceAtLeast(minX)
        val minY = topSafePx
        val maxY = (maxHeightPx - orbSizePx - bottomSafePx).coerceAtLeast(minY)
        val minTapSlopPx = with(density) { 10.dp.toPx() }

        var orbX by remember {
            val savedFrac = prefs.getFloat("orb_x_frac", -1f)
            val initX = if (savedFrac in 0f..1f) minX + savedFrac * (maxX - minX) else maxX
            mutableFloatStateOf(initX.coerceIn(minX, maxX))
        }
        var orbY by remember {
            val savedFrac = prefs.getFloat("orb_y_frac", -1f)
            val initY = if (savedFrac in 0f..1f) minY + savedFrac * (maxY - minY) else maxY
            mutableFloatStateOf(initY.coerceIn(minY, maxY))
        }
        var isDraggingOrb by remember { mutableStateOf(false) }

        val currentMinX by rememberUpdatedState(minX)
        val currentMaxX by rememberUpdatedState(maxX)
        val currentMinY by rememberUpdatedState(minY)
        val currentMaxY by rememberUpdatedState(maxY)
        val currentStartOrBargeIn by rememberUpdatedState(::startOrBargeIn)

        LaunchedEffect(minX, maxX, minY, maxY) {
            orbX = orbX.coerceIn(minX, maxX)
            orbY = orbY.coerceIn(minY, maxY)
        }

        val dragScaleState = animateFloatAsState(
            targetValue = if (isDraggingOrb) 1.14f else 1f,
            animationSpec = tween(140),
            label = "dragOrbScale",
        )

        // Freely Draggable Floating Glass Voice Orb (movable anywhere across ALL screens including chat!)
        AnimatedVisibility(
            visible = !sheetOpen && !showCompactPill,
            enter = fadeIn(),
            exit = fadeOut(),
            modifier = Modifier.offset { IntOffset(orbX.roundToInt(), orbY.roundToInt()) },
        ) {
            val orbBrush = when (uiVoiceState) {
                VoiceState.LISTENING -> Brush.linearGradient(listOf(Brand.Danger, Color(0xFFEC4899)))
                VoiceState.SPEAKING -> Brush.linearGradient(listOf(Brand.Teal, Brand.IndiaGreen))
                VoiceState.PROCESSING -> Brush.linearGradient(listOf(Brand.Warning, Brand.Saffron))
                VoiceState.IDLE -> Brush.linearGradient(listOf(Brand.Royal, Brand.Mixed))
            }
            Box(
                modifier = Modifier
                    .size(orbSizeDp)
                    .semantics {
                        role = Role.Button
                        contentDescription = ui.title
                        onClick {
                            currentStartOrBargeIn()
                            true
                        }
                    }
                    // Unified tap + drag gesture placed BEFORE graphicsLayer so scaling never warps pointer deltas
                    // and key=Unit ensures keyboard/route transitions never cancel an active drag.
                    .pointerInput(Unit) {
                        val tapSlop = maxOf(viewConfiguration.touchSlop, minTapSlopPx)
                        awaitEachGesture {
                            val down = awaitFirstDown(requireUnconsumed = false)
                            down.consume()
                            var accumX = 0f
                            var accumY = 0f
                            var dragging = false
                            var pointerId = down.id
                            try {
                                while (true) {
                                    val event = awaitPointerEvent()
                                    val change = event.changes.firstOrNull { it.id == pointerId }
                                        ?: event.changes.firstOrNull()
                                        ?: break
                                    pointerId = change.id

                                    if (!change.pressed) {
                                        change.consume()
                                        if (dragging) {
                                            isDraggingOrb = false
                                            val xRange = currentMaxX - currentMinX
                                            val yRange = currentMaxY - currentMinY
                                            val xFrac = if (xRange > 0f) ((orbX - currentMinX) / xRange).coerceIn(0f, 1f) else 1f
                                            val yFrac = if (yRange > 0f) ((orbY - currentMinY) / yRange).coerceIn(0f, 1f) else 1f
                                            prefs.edit().putFloat("orb_x_frac", xFrac).putFloat("orb_y_frac", yFrac).apply()
                                        } else {
                                            currentStartOrBargeIn()
                                        }
                                        break
                                    }

                                    val delta = change.positionChange()
                                    if (delta != Offset.Zero) {
                                        if (!dragging) {
                                            accumX += delta.x
                                            accumY += delta.y
                                            if (hypot(accumX, accumY) > tapSlop) {
                                                dragging = true
                                                isDraggingOrb = true
                                                orbX = (orbX + accumX).coerceIn(currentMinX, currentMaxX)
                                                orbY = (orbY + accumY).coerceIn(currentMinY, currentMaxY)
                                                change.consume()
                                            }
                                        } else {
                                            orbX = (orbX + delta.x).coerceIn(currentMinX, currentMaxX)
                                            orbY = (orbY + delta.y).coerceIn(currentMinY, currentMaxY)
                                            change.consume()
                                        }
                                    }
                                }
                            } finally {
                                if (dragging) {
                                    isDraggingOrb = false
                                }
                            }
                        }
                    }
                    .graphicsLayer {
                        val pulseFactor = if (uiVoiceState == VoiceState.LISTENING || uiVoiceState == VoiceState.SPEAKING) {
                            pulseState.value
                        } else {
                            1f
                        }
                        val s = dragScaleState.value * pulseFactor
                        scaleX = s
                        scaleY = s
                    }
                    .shadow(
                        elevation = if (isDraggingOrb) 22.dp else 14.dp,
                        shape = CircleShape,
                        ambientColor = Brand.Navy.copy(alpha = 0.35f),
                        spotColor = Brand.Mixed.copy(alpha = 0.35f),
                    )
                    .clip(CircleShape)
                    .background(orbBrush)
                    .border(1.6.dp, Color.White.copy(alpha = if (isDraggingOrb) 0.9f else 0.65f), CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    imageVector = when (uiVoiceState) {
                        VoiceState.SPEAKING -> Icons.AutoMirrored.Filled.VolumeUp
                        VoiceState.LISTENING -> Icons.Filled.GraphicEq
                        else -> Icons.Filled.Mic
                    },
                    contentDescription = ui.title,
                    tint = Color.White,
                    modifier = Modifier.size(26.dp),
                )
            }
        }

        // Compact Floating Live Voice Pill (stays alive across UI navigation commands!)
        AnimatedVisibility(
            visible = showCompactPill,
            enter = slideInVertically { it } + fadeIn(),
            exit = slideOutVertically { it } + fadeOut(),
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .navigationBarsPadding()
                .padding(horizontal = 16.dp)
                .padding(bottom = if (hasBottomBar) 92.dp else 18.dp),
        ) {
            val pillFill = if (isDark) Color(0xF5151D2B) else Color(0xFAFFFFFF)
            val pillRim = when (uiVoiceState) {
                VoiceState.SPEAKING -> Brand.Teal.copy(alpha = 0.50f)
                VoiceState.LISTENING -> Brand.Danger.copy(alpha = 0.45f)
                else -> Brand.Royal.copy(alpha = 0.40f)
            }
            Surface(
                shape = RoundedCornerShape(999.dp),
                color = pillFill,
                tonalElevation = 8.dp,
                shadowElevation = 14.dp,
                border = BorderStroke(1.2.dp, pillRim),
                modifier = Modifier.clickable { sheetOpen = true },
            ) {
                Row(
                    modifier = Modifier.padding(start = 14.dp, end = 8.dp, top = 8.dp, bottom = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    when (uiVoiceState) {
                        VoiceState.PROCESSING -> CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp, color = Brand.Royal)
                        VoiceState.SPEAKING -> Icon(
                            Icons.AutoMirrored.Filled.VolumeUp,
                            contentDescription = null,
                            tint = Brand.Teal,
                            modifier = Modifier.size(20.dp).graphicsLayer {
                                val s = pulseState.value
                                scaleX = s
                                scaleY = s
                            },
                        )
                        else -> Icon(
                            Icons.Filled.GraphicEq,
                            contentDescription = null,
                            tint = Brand.Danger,
                            modifier = Modifier.size(20.dp).graphicsLayer {
                                val s = pulseState.value
                                scaleX = s
                                scaleY = s
                            },
                        )
                    }
                    Text(
                        text = when (uiVoiceState) {
                            VoiceState.SPEAKING -> ui.speakingPill
                            VoiceState.PROCESSING -> if (isConnectingLive) ui.connecting else ui.thinkingPill
                            else -> ui.listeningPill
                        },
                        style = MaterialTheme.typography.labelLarge,
                        fontWeight = FontWeight.SemiBold,
                    )
                    if (uiVoiceState == VoiceState.SPEAKING) {
                        Button(
                            onClick = {
                                if (isGeminiLiveActive) {
                                    liveClient.sendBargeIn()
                                    liveSpeaking = false
                                    wasPaused = true
                                } else {
                                    voiceManager.bargeIn(currentLang)
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = Brand.Danger),
                            shape = RoundedCornerShape(999.dp),
                            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
                        ) {
                            Icon(Icons.Filled.Mic, null, Modifier.size(15.dp))
                            Spacer(Modifier.width(4.dp))
                            Text(ui.bargeInPill, style = MaterialTheme.typography.labelMedium)
                        }
                    } else if (wasPaused && isGeminiLiveActive) {
                        Button(
                            onClick = {
                                wasPaused = false
                                liveThinking = true
                                liveClient.sendContinue()
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = Brand.Teal),
                            shape = RoundedCornerShape(999.dp),
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 6.dp),
                        ) {
                            Icon(Icons.Filled.PlayArrow, null, Modifier.size(15.dp))
                            Spacer(Modifier.width(2.dp))
                            Text(ui.continueLabel, style = MaterialTheme.typography.labelMedium)
                        }
                    }
                    IconButton(
                        onClick = { endVoiceSession() },
                        modifier = Modifier.size(32.dp),
                    ) {
                        Icon(Icons.Filled.Close, ui.stop, tint = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.size(18.dp))
                    }
                }
            }
        }

        // User-Friendly Health Voice Companion Sheet
        AnimatedVisibility(
            visible = sheetOpen,
            enter = slideInVertically { it } + fadeIn(),
            exit = slideOutVertically { it } + fadeOut(),
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .navigationBarsPadding()
                .padding(horizontal = 12.dp, vertical = 12.dp),
        ) {
            val sheetShape = RoundedCornerShape(28.dp)
            val glassFill = if (isDark) Color(0xF5131B29) else Color(0xFCFFFFFF)
            val rimColor = if (isDark) Color.White.copy(alpha = 0.16f) else Brand.Royal.copy(alpha = 0.18f)
            val langInfo = LanguageCatalog.find(langCode)

            Surface(
                shape = sheetShape,
                color = glassFill,
                tonalElevation = 10.dp,
                shadowElevation = 22.dp,
                border = BorderStroke(1.2.dp, rimColor),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    // Tap handle to minimize without disconnecting
                    Box(
                        modifier = Modifier
                            .width(42.dp)
                            .height(5.dp)
                            .clip(RoundedCornerShape(999.dp))
                            .background(MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.28f))
                            .clickable { sheetOpen = false },
                    )

                    // Compact Header
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(34.dp)
                                .clip(CircleShape)
                                .background(Brush.linearGradient(listOf(Brand.Royal, Brand.Teal))),
                            contentAlignment = Alignment.Center,
                        ) {
                            Icon(Icons.Filled.RecordVoiceOver, null, tint = Color.White, modifier = Modifier.size(18.dp))
                        }
                        Spacer(Modifier.width(10.dp))
                        Column(Modifier.weight(1f)) {
                            Text(
                                ui.title,
                                style = MaterialTheme.typography.titleSmall,
                                fontWeight = FontWeight.Bold,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                            val roleSubtitle = if (session.isCitizen) {
                                langInfo.nativeName
                            } else {
                                val shortRole = session.roleTitle.substringBefore("(").trim().ifBlank { session.role.uppercase() }
                                val scopeTag = when {
                                    session.level >= 7 -> session.district.ifBlank { "District" }
                                    session.block.isNotBlank() -> session.block
                                    else -> session.district
                                }
                                listOf(shortRole, scopeTag, langInfo.nativeName).filter { it.isNotBlank() }.joinToString(" · ")
                            }
                            Text(
                                roleSubtitle,
                                style = MaterialTheme.typography.labelSmall,
                                color = Brand.Teal,
                                fontWeight = FontWeight.SemiBold,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                        }
                        FilterChip(
                            selected = handsFree,
                            onClick = {
                                handsFree = !handsFree
                                voiceManager.autoListenAfterSpeech = handsFree
                            },
                            label = { Text(ui.handsFree, style = MaterialTheme.typography.labelSmall) },
                        )
                        IconButton(
                            onClick = { endVoiceSession() },
                            modifier = Modifier.size(34.dp),
                        ) {
                            Icon(Icons.Filled.Close, "Close", modifier = Modifier.size(20.dp))
                        }
                    }

                    // Central Breathing Hero Orb + 5 Live Waveform Bars
                    val heroBrush = when (uiVoiceState) {
                        VoiceState.LISTENING -> Brush.linearGradient(listOf(Brand.Danger, Color(0xFFEC4899)))
                        VoiceState.SPEAKING -> Brush.linearGradient(listOf(Brand.Teal, Brand.IndiaGreen))
                        VoiceState.PROCESSING -> Brush.linearGradient(listOf(Brand.Warning, Brand.Saffron))
                        VoiceState.IDLE -> Brush.linearGradient(listOf(Brand.Royal, Brand.Mixed))
                    }
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp),
                    ) {
                        VoiceHeroVisualizer(
                            uiVoiceState = uiVoiceState,
                            isGeminiLiveActive = isGeminiLiveActive,
                            liveRmsState = liveRmsState,
                            fallbackRmsFlow = voiceManager.rmsLevel,
                            pulseState = pulseState,
                            heroBrush = heroBrush,
                            ui = ui,
                            onOrbClick = ::startOrBargeIn,
                        )

                        Text(
                            text = when (uiVoiceState) {
                                VoiceState.LISTENING -> ui.listening
                                VoiceState.PROCESSING -> if (isConnectingLive) ui.connecting else ui.processing
                                VoiceState.SPEAKING -> ui.speaking
                                VoiceState.IDLE -> ui.idle
                            },
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = FontWeight.SemiBold,
                            color = MaterialTheme.colorScheme.onSurface,
                            textAlign = TextAlign.Center,
                        )
                        if (uiVoiceState == VoiceState.IDLE && lastResponse == null) {
                            Text(
                                text = ui.tapOrbHint,
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = TextAlign.Center,
                            )
                        }
                    }

                    // Live User Transcript
                    val liveUserText = if (liveUserBuffer.isNotBlank()) liveUserBuffer else if (partialText.isNotBlank()) partialText else finalText
                    if (liveUserText.isNotBlank()) {
                        Surface(
                            shape = RoundedCornerShape(16.dp),
                            color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f),
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text(
                                text = "“$liveUserText”",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurface,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 9.dp),
                            )
                        }
                    }

                    // Assistant Reply Card
                    lastResponse?.let { resp ->
                        val cleanReply = TextSanitizer.cleanUserText(resp.answer)
                        if (cleanReply.isNotBlank()) {
                            Surface(
                                shape = RoundedCornerShape(18.dp),
                                color = Brand.Royal.copy(alpha = if (isDark) 0.16f else 0.07f),
                                border = BorderStroke(1.dp, Brand.Royal.copy(alpha = 0.18f)),
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    val showRisk = resp.riskMetrics?.let {
                                        it.riskLevel.isNotBlank() && it.speciesStatus != "Not Applicable"
                                    } == true
                                    val showRx = resp.prescription?.applicable == true
                                    if (showRisk || showRx) {
                                        Row(
                                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            if (showRisk) {
                                                resp.riskMetrics?.let { rm ->
                                                    Pill("${rm.riskLevel} Risk", riskColor(rm.riskLevel))
                                                }
                                            }
                                            if (showRx) {
                                                Pill("Rx Guidance", Brand.Teal)
                                            }
                                        }
                                    }
                                    Text(
                                        cleanReply,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurface,
                                        maxLines = 4,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                            }
                        }
                    }

                    val err = localError ?: managerError
                    if (!err.isNullOrBlank()) {
                        Text(
                            err,
                            style = MaterialTheme.typography.labelSmall,
                            color = Brand.Danger,
                            textAlign = TextAlign.Center,
                        )
                    }

                    // Clean 2x2 Localized Quick Action Grid
                    Column(
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        ui.quickItems.chunked(2).forEach { rowItems ->
                            Row(
                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                rowItems.forEach { item ->
                                    Surface(
                                        shape = RoundedCornerShape(14.dp),
                                        color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = if (isDark) 0.45f else 0.55f),
                                        border = BorderStroke(1.dp, item.tint.copy(alpha = 0.22f)),
                                        modifier = Modifier
                                            .weight(1f)
                                            .clip(RoundedCornerShape(14.dp))
                                            .clickable(enabled = uiVoiceState != VoiceState.PROCESSING) {
                                                if (isGeminiLiveActive) {
                                                    liveThinking = true
                                                    wasPaused = false
                                                    liveClient.sendTextTurn(item.command, currentLang)
                                                } else {
                                                    sendTextCommand(item.command, currentLang)
                                                }
                                            },
                                    ) {
                                        Row(
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 9.dp),
                                        ) {
                                            Icon(item.icon, null, tint = item.tint, modifier = Modifier.size(16.dp))
                                            Text(
                                                item.label,
                                                style = MaterialTheme.typography.labelMedium,
                                                fontWeight = FontWeight.Medium,
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // Context-Aware Bottom Action Row (Pause/Interrupt, Continue after pause, or Fallback Send)
                    if (uiVoiceState == VoiceState.SPEAKING) {
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                            Button(
                                onClick = {
                                    if (isGeminiLiveActive) {
                                        liveClient.sendBargeIn()
                                        liveSpeaking = false
                                        wasPaused = true
                                    } else {
                                        voiceManager.bargeIn(currentLang)
                                    }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = Brand.Danger),
                                shape = RoundedCornerShape(999.dp),
                                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp),
                                modifier = Modifier.weight(1f),
                            ) {
                                Icon(Icons.Filled.Mic, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(6.dp))
                                Text(ui.interrupt, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            }
                            OutlinedButton(
                                onClick = {
                                    if (isGeminiLiveActive) {
                                        liveClient.sendBargeIn()
                                        liveSpeaking = false
                                        wasPaused = true
                                    } else {
                                        voiceManager.stopAll()
                                    }
                                },
                                shape = RoundedCornerShape(999.dp),
                                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
                            ) {
                                Icon(Icons.Filled.Stop, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(4.dp))
                                Text(ui.stop)
                            }
                        }
                    } else if (wasPaused && isGeminiLiveActive && uiVoiceState == VoiceState.LISTENING) {
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                            Button(
                                onClick = {
                                    wasPaused = false
                                    liveThinking = true
                                    liveClient.sendContinue()
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = Brand.Teal),
                                shape = RoundedCornerShape(999.dp),
                                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp),
                                modifier = Modifier.weight(1f),
                            ) {
                                Icon(Icons.Filled.PlayArrow, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(6.dp))
                                Text(ui.continueLabel, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            }
                            OutlinedButton(
                                onClick = { endVoiceSession() },
                                shape = RoundedCornerShape(999.dp),
                                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
                            ) {
                                Icon(Icons.Filled.Stop, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(4.dp))
                                Text(ui.stop)
                            }
                        }
                    } else if (uiVoiceState == VoiceState.LISTENING && isAudioFallback) {
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                            Button(
                                onClick = { voiceManager.stopRecordingAndTranscribe() },
                                colors = ButtonDefaults.buttonColors(containerColor = Brand.Teal),
                                shape = RoundedCornerShape(999.dp),
                                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp),
                                modifier = Modifier.weight(1f),
                            ) {
                                Icon(Icons.AutoMirrored.Filled.Send, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(6.dp))
                                Text(ui.send)
                            }
                            OutlinedButton(
                                onClick = { voiceManager.stopListening() },
                                shape = RoundedCornerShape(999.dp),
                                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
                            ) {
                                Icon(Icons.Filled.Stop, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(4.dp))
                                Text(ui.cancel)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun VoiceHeroVisualizer(
    uiVoiceState: VoiceState,
    isGeminiLiveActive: Boolean,
    liveRmsState: State<Float>,
    fallbackRmsFlow: StateFlow<Float>,
    pulseState: State<Float>,
    heroBrush: Brush,
    ui: VoiceUiStrings,
    onOrbClick: () -> Unit,
) {
    val fallbackRms by fallbackRmsFlow.collectAsState()
    val targetRms = if (uiVoiceState == VoiceState.LISTENING) {
        if (isGeminiLiveActive) liveRmsState.value else fallbackRms
    } else {
        0f
    }
    val smoothRmsState = animateFloatAsState(
        targetValue = targetRms,
        animationSpec = tween(70),
        label = "smoothVoiceRms",
    )

    Box(
        modifier = Modifier
            .size(72.dp)
            .graphicsLayer {
                val s = when (uiVoiceState) {
                    VoiceState.LISTENING -> (1f + (smoothRmsState.value * 0.18f)).coerceAtMost(1.22f)
                    VoiceState.SPEAKING -> pulseState.value
                    else -> 1f
                }
                scaleX = s
                scaleY = s
            }
            .shadow(16.dp, CircleShape, ambientColor = Brand.Royal.copy(alpha = 0.35f))
            .clip(CircleShape)
            .background(heroBrush)
            .border(2.dp, Color.White.copy(alpha = 0.7f), CircleShape)
            .clickable {
                if (uiVoiceState != VoiceState.PROCESSING) {
                    onOrbClick()
                }
            },
        contentAlignment = Alignment.Center,
    ) {
        when (uiVoiceState) {
            VoiceState.PROCESSING -> CircularProgressIndicator(
                modifier = Modifier.size(28.dp),
                color = Color.White,
                strokeWidth = 2.8.dp,
            )
            VoiceState.SPEAKING -> Icon(
                Icons.AutoMirrored.Filled.VolumeUp,
                contentDescription = ui.speaking,
                tint = Color.White,
                modifier = Modifier.size(30.dp),
            )
            VoiceState.LISTENING -> Icon(
                Icons.Filled.GraphicEq,
                contentDescription = ui.listening,
                tint = Color.White,
                modifier = Modifier.size(32.dp),
            )
            VoiceState.IDLE -> Icon(
                Icons.Filled.Mic,
                contentDescription = ui.idle,
                tint = Color.White,
                modifier = Modifier.size(30.dp),
            )
        }
    }

    // 5 Smooth GPU-Animated Waveform Bars (draw-phase scaleY avoids layout/recomposition churn)
    if (uiVoiceState == VoiceState.LISTENING || uiVoiceState == VoiceState.SPEAKING) {
        val barColor = if (uiVoiceState == VoiceState.LISTENING) Brand.Danger else Brand.Teal
        val heights = listOf(0.55f, 0.9f, 1.0f, 0.85f, 0.6f)
        Row(
            horizontalArrangement = Arrangement.spacedBy(5.dp),
            verticalAlignment = Alignment.CenterVertically,
            modifier = Modifier.height(20.dp),
        ) {
            heights.forEachIndexed { idx, factor ->
                Box(
                    modifier = Modifier
                        .width(4.dp)
                        .height(18.dp)
                        .graphicsLayer {
                            val barScale = if (uiVoiceState == VoiceState.LISTENING) {
                                (0.35f + (smoothRmsState.value * factor * 1.4f)).coerceIn(0.3f, 1f)
                            } else {
                                val p = pulseState.value
                                val wave = if (idx % 2 == 0) p - 0.12f else (2.12f - p) - 0.12f
                                (wave * factor).coerceIn(0.35f, 1f)
                            }
                            scaleY = barScale
                        }
                        .clip(RoundedCornerShape(999.dp))
                        .background(barColor.copy(alpha = 0.85f)),
                )
            }
        }
    }
}
