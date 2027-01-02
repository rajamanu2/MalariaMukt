package com.ncvbdc.malariamukt.ui.home

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material3.Switch
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.ContextCompat
import com.ncvbdc.malariamukt.data.PatientLocationRequest
import com.ncvbdc.malariamukt.util.GoogleMapsHelper
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Bed
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.Medication
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.Thermostat
import androidx.compose.material.icons.filled.WaterDrop
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.MalariaCase
import com.ncvbdc.malariamukt.data.PatientDossier
import com.ncvbdc.malariamukt.i18n.LocalLangCode
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.Routes
import com.ncvbdc.malariamukt.ui.cases.CaseCard
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.ErrorView
import com.ncvbdc.malariamukt.ui.components.GlassCard
import com.ncvbdc.malariamukt.ui.components.GradientHeader
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.LanguagePillButton
import com.ncvbdc.malariamukt.ui.components.ThemeToggleButton
import com.ncvbdc.malariamukt.ui.theme.ThemeMode
import com.ncvbdc.malariamukt.ui.components.LoadingView
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.SectionTitle
import com.ncvbdc.malariamukt.ui.components.UiState
import com.ncvbdc.malariamukt.ui.components.clinicalStateColor
import com.ncvbdc.malariamukt.ui.components.formatDate
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import kotlinx.coroutines.launch

private data class CitizenData(val cases: List<MalariaCase>, val dossier: PatientDossier?)

private data class Tip(val title: String, val body: String, val icon: ImageVector, val color: Color)

private val tips = listOf(
    Tip("Sleep under LLIN", "Use your long-lasting insecticidal net every night.", Icons.Filled.Bed, Brand.Teal),
    Tip("No stagnant water", "Empty coolers, pots and tyres weekly to stop mosquito breeding.", Icons.Filled.WaterDrop, Brand.Info),
    Tip("Test fever early", "Any fever? Get an RDT from your ASHA within 24 hours.", Icons.Filled.Thermostat, Brand.Pf),
    Tip("Finish your course", "Take every dose of Primaquine even after you feel better.", Icons.Filled.Medication, Brand.IndiaGreen),
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CitizenHomeScreen(
    session: AuthSession,
    onOpenCase: (Int) -> Unit,
    onNavigate: (String) -> Unit,
    onOpenLanguage: () -> Unit = {},
    themeMode: ThemeMode = ThemeMode.LIGHT,
    onToggleTheme: () -> Unit = {},
    refreshTrigger: Int = 0,
) {
    val scope = rememberCoroutineScope()
    val str = LocalStrings.current
    val langCode = LocalLangCode.current
    val context = LocalContext.current
    var actionMsg by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var locationShared by remember { mutableStateOf(false) }
    var locationCoords by remember { mutableStateOf<String?>(null) }
    var locationBusy by remember { mutableStateOf(false) }

    fun pushPatientLocation(enable: Boolean) {
        locationBusy = true
        val loc = if (enable) GoogleMapsHelper.getBestLastKnownLocation(context) else null
        scope.launch {
            runCatching {
                Api.updatePatientLocation(
                    PatientLocationRequest(
                        abhaId = session.identifier,
                        latitude = loc?.latitude,
                        longitude = loc?.longitude,
                        enabled = enable,
                    )
                )
            }.onSuccess { resp ->
                locationShared = resp.locationShared
                if (resp.latitude != null && resp.longitude != null) {
                    locationCoords = String.format("%.4f, %.4f", resp.latitude, resp.longitude)
                }
                actionMsg = if (resp.locationShared) {
                    "Live GPS location shared with ASHA & PHC team."
                } else {
                    "Live GPS location sharing paused."
                }
            }.onFailure { e ->
                actionMsg = e.message ?: "Unable to update location."
            }
            locationBusy = false
        }
    }

    val locPermLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { perms ->
        val granted = perms[Manifest.permission.ACCESS_FINE_LOCATION] == true ||
            perms[Manifest.permission.ACCESS_COARSE_LOCATION] == true
        if (granted) {
            pushPatientLocation(true)
        } else {
            actionMsg = "Location permission is required to share your GPS with ASHA/PHC."
        }
    }

    LaunchedEffect(session.identifier) {
        runCatching { Api.getPatientLocation(session.identifier) }.onSuccess { resp ->
            locationShared = resp.locationShared
            if (resp.latitude != null && resp.longitude != null) {
                locationCoords = String.format("%.4f, %.4f", resp.latitude, resp.longitude)
            }
        }
    }
    val res = rememberResource(session.identifier) {
        val cases = Api.cases(abhaId = session.identifier)
        val latest = cases.maxByOrNull { it.createdAt }
        CitizenData(cases, latest?.let { Api.dossier(it.id) })
    }

    LaunchedEffect(refreshTrigger) {
        if (refreshTrigger > 0) res.reload()
    }

    PullToRefreshBox(isRefreshing = res.refreshing, onRefresh = res.reload, modifier = Modifier.fillMaxSize()) {
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
            item {
                GradientHeader(
                    title = "${str.greeting}, ${session.firstName}",
                    subtitle = str.citizenSubtitle,
                    actions = {
                        LanguagePillButton(langCode = langCode, onClick = onOpenLanguage)
                        ThemeToggleButton(themeMode = themeMode, onClick = onToggleTheme)
                        IconButton(onClick = { onNavigate(Routes.MORE) }) {
                            Icon(Icons.Filled.AccountCircle, "Profile & settings", tint = Color.White)
                        }
                    },
                ) {
                    Spacer(Modifier.height(14.dp))
                    Surface(
                        shape = RoundedCornerShape(50),
                        color = Color.White.copy(alpha = 0.15f),
                        border = BorderStroke(1.dp, Color.White.copy(alpha = 0.30f)),
                    ) {
                        Row(Modifier.padding(horizontal = 12.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Filled.Badge, null, tint = Color.White, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("ABHA ${session.identifier}", color = Color.White, style = MaterialTheme.typography.labelMedium)
                        }
                    }
                }
            }
            item {
                Row(Modifier.padding(horizontal = 16.dp).padding(top = 14.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    QuickActionGlassCard(
                        title = str.healthVault,
                        subtitle = str.healthVaultSub,
                        icon = Icons.Filled.Folder,
                        tint = Brand.Royal,
                        iconTint = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.weight(1f),
                        onClick = { onNavigate(Routes.VAULT) },
                    )
                    QuickActionGlassCard(
                        title = str.reportDanger,
                        subtitle = str.reportDangerSub,
                        icon = Icons.Filled.ReportProblem,
                        tint = Brand.Danger,
                        iconTint = Brand.Danger,
                        modifier = Modifier.weight(1f),
                        onClick = { onNavigate(Routes.HAZARDS) },
                    )
                }
            }
            item {
                val locTitle = when (langCode.lowercase().take(2)) {
                    "te" -> "నా లైవ్ లొకేషన్ షేర్ చేయండి"
                    "hi" -> "मेरा लाइव लोकेशन साझा करें"
                    else -> "Share My Live Location"
                }
                val locSub = when (langCode.lowercase().take(2)) {
                    "te" -> if (locationShared) "ASHA & PHC మ్యాప్‌లో కనిపిస్తోంది" else "ASHA & DMHO సహాయం కోసం GPS ఆన్ చేయండి"
                    "hi" -> if (locationShared) "ASHA और PHC मानचित्र पर सक्रिय" else "ASHA और DMHO मदद के लिए GPS चालू करें"
                    else -> if (locationShared) "Visible on ASHA & DMHO outbreak map" else "Allow ASHA & PHC team to find you faster"
                }
                GlassCard(Modifier.padding(horizontal = 16.dp).padding(top = 12.dp).fillMaxWidth()) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconBadge(Icons.Filled.LocationOn, if (locationShared) Brand.Teal else Brand.Royal)
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text(locTitle, style = MaterialTheme.typography.titleSmall)
                            Text(locSub, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            locationCoords?.let { coords ->
                                Text("GPS: $coords", style = MaterialTheme.typography.labelSmall, color = Brand.Teal)
                            }
                        }
                        Switch(
                            checked = locationShared,
                            enabled = !locationBusy,
                            onCheckedChange = { checked ->
                                if (checked) {
                                    val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                                    val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
                                    if (fine || coarse) pushPatientLocation(true)
                                    else locPermLauncher.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION))
                                } else {
                                    pushPatientLocation(false)
                                }
                            },
                        )
                    }
                }
            }
            when (val s = res.state) {
                is UiState.Loading -> item { LoadingView() }
                is UiState.Error -> item { ErrorView(s.message, onRetry = res.reload) }
                is UiState.Success -> {
                    val d = s.data
                    val case = d.dossier?.case
                    if (case == null) {
                        item { EmptyView("No malaria records yet", "No test results are linked to your ABHA ID. Stay protected with the tips below.") }
                    } else {
                        item {
                            AppCard(Modifier.padding(16.dp).fillMaxWidth()) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Column(Modifier.weight(1f)) {
                                        Text(str.myTreatment, style = MaterialTheme.typography.titleMedium)
                                        Text(case.regimenName.ifBlank { "Awaiting prescription" }, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                        Spacer(Modifier.height(8.dp))
                                        Pill(case.clinicalState.ifBlank { "Under Treatment" }, clinicalStateColor(case.clinicalState))
                                    }
                                    ProgressRing(
                                        if (case.pqTotalDays > 0) case.pqDaysCompleted.toFloat() / case.pqTotalDays else 1f,
                                        speciesColor(case.species),
                                        if (case.pqTotalDays > 0) "${case.pqDaysCompleted}/${case.pqTotalDays}" else "—",
                                        "PQ days",
                                    )
                                }
                                if (case.primaquineBlocked) {
                                    Spacer(Modifier.height(10.dp))
                                    Banner("Primaquine paused: ${case.primaquineBlockReason}", Brand.Warning)
                                }
                                Spacer(Modifier.height(14.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Button(
                                        onClick = {
                                            busy = true
                                            scope.launch {
                                                actionMsg = try { Api.logFollowup(case.id, false); "Dose recorded. Well done!" } catch (e: Exception) { e.message }
                                                busy = false; res.reload()
                                            }
                                        },
                                        enabled = !busy,
                                        modifier = Modifier.weight(1f),
                                    ) {
                                        Icon(Icons.Filled.Check, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text(str.tookDose)
                                    }
                                    OutlinedButton(
                                        onClick = {
                                            busy = true
                                            scope.launch {
                                                actionMsg = try { Api.logFollowup(case.id, true); "Fever reported. Your ANM will contact you." } catch (e: Exception) { e.message }
                                                busy = false; res.reload()
                                            }
                                        },
                                        enabled = !busy,
                                        modifier = Modifier.weight(1f),
                                    ) { Text(str.reportFever) }
                                }
                                actionMsg?.let { Spacer(Modifier.height(8.dp)); Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary) }
                            }
                        }
                        val upcoming = d.dossier?.schedules.orEmpty().filter { it.status == "Scheduled" }.sortedBy { it.scheduledDate }
                        if (upcoming.isNotEmpty()) {
                            item { SectionTitle(str.upcomingVisits, Modifier.padding(horizontal = 16.dp)) }
                            items(upcoming.take(3)) { v ->
                                AppCard(Modifier.padding(horizontal = 16.dp, vertical = 5.dp).fillMaxWidth()) {
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        IconBadge(Icons.Filled.CalendarMonth, Brand.Info)
                                        Spacer(Modifier.width(12.dp))
                                        Column(Modifier.weight(1f)) {
                                            Text(v.visitType, style = MaterialTheme.typography.titleSmall)
                                            Text("${formatDate(v.scheduledDate)} · ${v.timeSlot}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                            Text(v.facilityOrLocation, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                        }
                                    }
                                }
                            }
                        }
                        item { SectionTitle("My records", Modifier.padding(start = 16.dp, end = 8.dp, top = 12.dp), action = "View all") { onNavigate(Routes.CASES) } }
                        items(d.cases.take(3), key = { it.id }) { c ->
                            CaseCard(c, Modifier.padding(horizontal = 16.dp, vertical = 5.dp)) { onOpenCase(c.id) }
                        }
                    }
                    item { SectionTitle(str.stayProtected, Modifier.padding(horizontal = 16.dp).padding(top = 16.dp, bottom = 4.dp)) }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            items(tips) { t ->
                                GlassCard(Modifier.width(210.dp), tint = t.color) {
                                    IconBadge(t.icon, t.color)
                                    Spacer(Modifier.height(10.dp))
                                    Text(t.title, style = MaterialTheme.typography.titleSmall)
                                    Text(t.body, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, minLines = 3)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun QuickActionGlassCard(
    title: String,
    subtitle: String,
    icon: ImageVector,
    tint: Color,
    iconTint: Color,
    modifier: Modifier = Modifier,
    onClick: () -> Unit,
) {
    GlassCard(modifier = modifier, onClick = onClick, tint = tint) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(iconTint.copy(alpha = 0.14f))
                    .border(1.dp, Color.White.copy(alpha = 0.45f), CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Icon(icon, contentDescription = null, tint = iconTint, modifier = Modifier.size(26.dp))
            }
            Spacer(Modifier.weight(1f))
            Icon(
                Icons.AutoMirrored.Filled.KeyboardArrowRight,
                contentDescription = null,
                tint = iconTint.copy(alpha = 0.75f),
                modifier = Modifier.size(20.dp),
            )
        }
        Spacer(Modifier.height(12.dp))
        Text(title, style = MaterialTheme.typography.titleSmall)
        Spacer(Modifier.height(2.dp))
        Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
fun ProgressRing(progress: Float, color: Color, center: String, label: String, sizeDp: Int = 96) {
    Box(Modifier.size(sizeDp.dp), contentAlignment = Alignment.Center) {
        Canvas(Modifier.size(sizeDp.dp)) {
            val stroke = 10.dp.toPx()
            val s = Size(size.width - stroke, size.height - stroke)
            val o = Offset(stroke / 2, stroke / 2)
            drawArc(color.copy(alpha = 0.15f), 0f, 360f, false, o, s, style = Stroke(stroke))
            drawArc(color, -90f, 360f * progress.coerceIn(0f, 1f), false, o, s, style = Stroke(stroke, cap = StrokeCap.Round))
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text(center, style = MaterialTheme.typography.titleMedium)
            Text(label, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
