package com.ncvbdc.malariamukt.ui.cases

import android.net.Uri
import android.provider.OpenableColumns
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsBottomHeight
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.CloudSync
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.EventAvailable
import androidx.compose.material.icons.filled.HealthAndSafety
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.RadioButtonUnchecked
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Thermostat
import androidx.compose.material.icons.filled.UploadFile
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.material3.Slider
import com.ncvbdc.malariamukt.data.AiScanResult
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.AutoBookRequest
import com.ncvbdc.malariamukt.data.CarePlanCreate
import com.ncvbdc.malariamukt.data.CaseResponse137
import com.ncvbdc.malariamukt.data.CaseResponse137Update
import com.ncvbdc.malariamukt.data.MalariaCase
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.PatientDossier
import com.ncvbdc.malariamukt.data.ScheduleCreate
import com.ncvbdc.malariamukt.data.WeeklyReportCreate
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.DropdownField
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.InfoRow
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ProgressBar
import com.ncvbdc.malariamukt.ui.components.ResourceContent
import com.ncvbdc.malariamukt.ui.components.clean
import com.ncvbdc.malariamukt.ui.components.clinicalStateColor
import com.ncvbdc.malariamukt.ui.components.formatDate
import com.ncvbdc.malariamukt.ui.components.formatDateTime
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.riskColor
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.speciesShort
import com.ncvbdc.malariamukt.ui.components.statusColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.TextSanitizer
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone

private data class PickedFile(val uri: Uri, val name: String, val mime: String)

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun CaseDetailScreen(session: AuthSession, caseId: Int, onBack: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val res = rememberResource(caseId) { Api.dossier(caseId) }
    var tab by rememberSaveable { mutableStateOf(0) }
    var busy by remember { mutableStateOf(false) }

    var showCarePlan by remember { mutableStateOf(false) }
    var showWeekly by remember { mutableStateOf(false) }
    var showBooking by remember { mutableStateOf(false) }
    var picked by remember { mutableStateOf<PickedFile?>(null) }
    var scanResult by remember { mutableStateOf<AiScanResult?>(null) }

    val tabs = if (session.isCitizen) listOf("Overview", "1-3-7 SLA", "Care plan", "Reports", "Visits", "Progress")
    else listOf("Overview", "1-3-7 SLA", "Care plan", "Reports", "Weekly", "Visits", "Sync")

    fun act(success: String, block: suspend () -> Unit) {
        busy = true
        scope.launch {
            try {
                block()
                res.reload()
                scope.launch { snackbar.showSnackbar(success) }
            } catch (e: Exception) {
                snackbar.showSnackbar(e.message ?: "Action failed")
            }
            busy = false
        }
    }

    val picker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            var name = "report"
            context.contentResolver.query(uri, null, null, null, null)?.use { c ->
                val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (idx >= 0 && c.moveToFirst()) name = c.getString(idx)
            }
            picked = PickedFile(uri, name, context.contentResolver.getType(uri) ?: "application/octet-stream")
        }
    }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = { SnackbarHost(snackbar) },
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(res.data?.case?.patientName ?: "Patient dossier", maxLines = 1, overflow = TextOverflow.Ellipsis)
                        res.data?.case?.let { Text(it.caseUid, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                    }
                },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
                actions = {
                    if (busy || res.refreshing) CircularProgressIndicator(Modifier.size(20.dp).padding(end = 4.dp), strokeWidth = 2.dp)
                    IconButton(onClick = res.reload) { Icon(Icons.Filled.Refresh, "Refresh") }
                },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { pad ->
        Box(Modifier.padding(pad).fillMaxSize()) {
            ResourceContent(res) { d ->
                val c = d.case
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                    item { DossierHeader(c) }
                    stickyHeader {
                        ScrollableTabRow(
                            selectedTabIndex = tab,
                            edgePadding = 16.dp,
                            containerColor = MaterialTheme.colorScheme.background,
                            divider = { HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant) },
                        ) {
                            tabs.forEachIndexed { i, t ->
                                Tab(selected = tab == i, onClick = { tab = i }, text = { Text(t) })
                            }
                        }
                    }
                    when (tabs[tab]) {
                        "Overview" -> overviewTab(c, session, busy, ::act)
                        "1-3-7 SLA" -> sla137Tab(d, session, busy, ::act)
                        "Care plan" -> carePlanTab(d, session, onAdd = { showCarePlan = true }, act = ::act)
                        "Reports" -> reportsTab(d, session, busy, onUpload = { picker.launch("*/*") }) { reportId ->
                            busy = true
                            scope.launch {
                                try { scanResult = Api.scanReport(c.id, reportId); res.reload() } catch (e: Exception) { snackbar.showSnackbar(e.message ?: "Scan failed") }
                                busy = false
                            }
                        }
                        "Weekly", "Progress" -> weeklyTab(d, session) { showWeekly = true }
                        "Visits" -> visitsTab(d, session, onBook = { showBooking = true }, act = ::act)
                        "Sync" -> syncTab(d, busy, ::act)
                    }
                    item { Spacer(Modifier.windowInsetsBottomHeight(WindowInsets.navigationBars)) }
                }

                // ---------- Dialogs ----------
                if (showCarePlan) CarePlanDialog(onDismiss = { showCarePlan = false }) { req ->
                    showCarePlan = false
                    act("Care plan step added") { Api.addCarePlanStep(c.id, req) }
                }
                if (showWeekly) WeeklyDialog((d.weeklyReports.maxOfOrNull { it.weekNumber } ?: 0) + 1, session, onDismiss = { showWeekly = false }) { req ->
                    showWeekly = false
                    act("Weekly report saved") { Api.addWeeklyReport(c.id, req) }
                }
                if (showBooking) BookingDialog(c, session, onDismiss = { showBooking = false }) { req ->
                    showBooking = false
                    act("Visit booked") { Api.bookSchedule(c.id, req) }
                }
                picked?.let { file ->
                    UploadDialog(file.name, onDismiss = { picked = null }) { type, findings ->
                        picked = null
                        act("Report uploaded") {
                            val bytes = context.contentResolver.openInputStream(file.uri)?.use { it.readBytes() } ?: ByteArray(0)
                            Api.uploadReport(c.id, type, findings, session.userName, session.role, file.name, file.mime, bytes)
                        }
                    }
                }
                scanResult?.let { r ->
                    ScanResultDialog(r, canBook = session.canManage, onDismiss = { scanResult = null }) {
                        scanResult = null
                        act("${r.proposedVisits.size} visits auto-booked") {
                            Api.autoBook(
                                c.id,
                                AutoBookRequest(
                                    visits = r.proposedVisits.map {
                                        ScheduleCreate(it.visitType, it.scheduledDate, it.timeSlot, it.facilityOrLocation, it.assignedTo, "AI Auto-Scheduler", it.notes)
                                    },
                                    recommendedState = r.recommendedState.ifBlank { null },
                                    bookedBy = session.userName,
                                )
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun DossierHeader(c: MalariaCase) {
    val color = speciesColor(c.species)
    Box(
        Modifier
            .padding(horizontal = 16.dp, vertical = 8.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(24.dp))
            .background(Brush.linearGradient(listOf(color.copy(alpha = 0.95f), color.copy(alpha = 0.7f), Brand.Navy)))
            .padding(18.dp)
    ) {
        Column {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(54.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.2f)), contentAlignment = Alignment.Center) {
                    Text(speciesShort(c.species), color = Color.White, style = MaterialTheme.typography.titleLarge)
                }
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text(c.patientName, style = MaterialTheme.typography.titleLarge, color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text("${c.ageYears.clean()} y · ${c.sex} · ${c.weightKg.clean()} kg", color = Color.White.copy(alpha = 0.85f), style = MaterialTheme.typography.bodyMedium)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Filled.LocationOn, null, tint = Color.White.copy(alpha = 0.8f), modifier = Modifier.size(14.dp))
                        Text("${c.village}, ${c.block}", color = Color.White.copy(alpha = 0.85f), style = MaterialTheme.typography.bodySmall, maxLines = 1)
                    }
                }
                if (c.severeDangerSigns) Icon(Icons.Filled.ReportProblem, "Severe", tint = Color.White, modifier = Modifier.size(28.dp))
            }
            Spacer(Modifier.height(16.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                HeaderStat("Species", c.species, Modifier.weight(1f))
                HeaderStat("Status", c.clinicalState.ifBlank { "Under Treatment" }, Modifier.weight(1f))
                HeaderStat("IHIP", c.ihipSyncStatus.ifBlank { "Pending" }, Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun HeaderStat(label: String, value: String, modifier: Modifier) {
    Surface(modifier, shape = RoundedCornerShape(14.dp), color = Color.White.copy(alpha = 0.16f)) {
        Column(Modifier.padding(horizontal = 10.dp, vertical = 8.dp)) {
            Text(label, color = Color.White.copy(alpha = 0.7f), style = MaterialTheme.typography.labelSmall)
            Text(value, color = Color.White, style = MaterialTheme.typography.labelLarge, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

// ---------------- Tabs ----------------

private fun LazyListScope.overviewTab(c: MalariaCase, session: AuthSession, busy: Boolean, act: (String, suspend () -> Unit) -> Unit) {
    item {
        val color = speciesColor(c.species)
        AppCard(Modifier.padding(16.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconBadge(Icons.Filled.HealthAndSafety, color)
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("ICMR CDSS regimen", style = MaterialTheme.typography.labelMedium, color = color)
                    Text(c.regimenName.ifBlank { "Not assigned" }, style = MaterialTheme.typography.titleMedium)
                }
            }
            if (c.regimenNotes.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Text(c.regimenNotes, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (c.primaquineBlocked) {
                Spacer(Modifier.height(10.dp))
                Banner("Primaquine blocked: ${c.primaquineBlockReason}", Brand.Danger)
            }
            if (c.treatmentFailure72h) {
                Spacer(Modifier.height(10.dp))
                Banner("72-hour treatment failure flagged — refer for review", Brand.Danger, Icons.Filled.Thermostat)
            }
            if (c.pqTotalDays > 0) {
                Spacer(Modifier.height(14.dp))
                Row {
                    Text("Primaquine adherence", style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                    Text("Day ${c.pqDaysCompleted} of ${c.pqTotalDays}", style = MaterialTheme.typography.labelLarge, color = color)
                }
                Spacer(Modifier.height(6.dp))
                ProgressBar(c.pqDaysCompleted.toFloat() / c.pqTotalDays, color)
            }
            Spacer(Modifier.height(14.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Button(onClick = { act("Dose logged") { Api.logFollowup(c.id, false) } }, enabled = !busy, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Filled.Check, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Dose taken")
                }
                OutlinedButton(onClick = { act("Fever follow-up logged") { Api.logFollowup(c.id, true) } }, enabled = !busy, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Filled.Thermostat, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("With fever")
                }
            }
        }
    }
    if (session.canClinicalOverride) {
        item {
            AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
                Text("Clinical status (L6+ MO Override)", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(10.dp))
                DropdownField("Clinical state", Options.clinicalStates, c.clinicalState.ifBlank { "Under Treatment" }, { st ->
                    act("Clinical state updated") { Api.updateClinicalState(c.id, st) }
                }, Modifier.fillMaxWidth(), enabled = !busy)
                Spacer(Modifier.height(10.dp))
                DropdownField("Microscopy slide", Options.slideStatuses, c.microscopySlideStatus.ifBlank { "Pending" }, { sl ->
                    act("Slide status updated") { Api.updateClinicalState(c.id, c.clinicalState.ifBlank { "Under Treatment" }, sl) }
                }, Modifier.fillMaxWidth(), enabled = !busy)
            }
        }
    } else if (session.canManage) {
        item {
            AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
                Text("Clinical status", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                InfoRow("Clinical state", c.clinicalState.ifBlank { "Under Treatment" }, clinicalStateColor(c.clinicalState))
                InfoRow("Microscopy slide", c.microscopySlideStatus.ifBlank { "Pending" })
                Spacer(Modifier.height(6.dp))
                Text(
                    "Clinical state & slide overrides require PHC Medical Officer (Level 6) or above.",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
    item {
        AppCard(Modifier.padding(16.dp).fillMaxWidth()) {
            Text("Patient profile", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(6.dp))
            InfoRow("ABHA ID", c.abhaId)
            InfoRow("Location", "${c.village}, ${c.block}, ${c.district}, ${c.state}")
            InfoRow("GPS", "${c.latitude}, ${c.longitude}")
            InfoRow("Test", "${c.testType} · ${c.species}")
            InfoRow("Classification", c.caseClassification)
            InfoRow("Slide status", c.microscopySlideStatus)
            InfoRow("Pregnancy", if (c.pregnant) "Yes · trimester ${c.pregnancyTrimester}" else "No")
            InfoRow("G6PD deficient", if (c.g6pdDeficient) "Yes" else "No", if (c.g6pdDeficient) Brand.Danger else MaterialTheme.colorScheme.onSurface)
            InfoRow("Danger signs", if (c.severeDangerSigns) "Present" else "None", if (c.severeDangerSigns) Brand.Danger else MaterialTheme.colorScheme.onSurface)
            InfoRow("Reported by", c.reportedBy)
            InfoRow("Logged on", formatDateTime(c.createdAt))
        }
    }
    item {
        AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("DPDP Act 2023 consent", style = MaterialTheme.typography.titleSmall)
                    Text("ABHA linking, IHIP reporting & GIS surveillance", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Switch(checked = c.dpdpConsentGiven, enabled = !busy, onCheckedChange = { v -> act(if (v) "Consent recorded" else "Consent withdrawn") { Api.updateConsent(c.id, v) } })
            }
        }
    }
}

private fun LazyListScope.sla137Tab(
    d: PatientDossier,
    session: AuthSession,
    busy: Boolean,
    act: (String, suspend () -> Unit) -> Unit,
) {
    val c = d.case
    val r = d.response137 ?: CaseResponse137(caseId = c.id)
    val slaColor = when {
        r.overallSlaStatus == "Completed (1-3-7)" -> Brand.Success
        r.overallSlaStatus == "Overdue" -> Brand.Danger
        r.overallSlaStatus.contains("Done") -> Brand.Teal
        else -> Brand.Info
    }

    item {
        AppCard(Modifier.padding(16.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("1–3–7 Elimination SLA", style = MaterialTheme.typography.titleMedium)
                    Text("Day 1 Notification · Day 3 Investigation · Day 7 Focus Response", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Pill(r.overallSlaStatus, slaColor, filled = true)
            }
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Pill(
                    if (r.day1NotifiedAt != null) "✓ D1 <=24h" else "D1 Pending",
                    if (r.day1WithinSla && r.day1NotifiedAt != null) Brand.Success else Brand.Warning,
                )
                Pill(
                    if (r.day3InvestigatedAt != null) "✓ D3 <=72h" else "D3 Pending",
                    if (r.day3InvestigatedAt != null && r.day3WithinSla) Brand.Success else if (r.day3InvestigatedAt != null) Brand.Warning else Color.Gray,
                )
                Pill(
                    if (r.day7CompletedAt != null) "✓ D7 <=7d" else "D7 Pending",
                    if (r.day7CompletedAt != null && r.day7WithinSla) Brand.Success else if (r.day7CompletedAt != null) Brand.Warning else Color.Gray,
                )
            }
        }
    }

    // Day 1 Card
    item {
        var day1By by remember(r.day1NotifiedBy, session.userName) {
            mutableStateOf(r.day1NotifiedBy.ifBlank { session.userName })
        }
        var day1Notes by remember(r.day1Notes) { mutableStateOf(r.day1Notes) }

        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Day 1 — Case Notification (<=24h)", style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                Pill(
                    if (r.day1NotifiedAt != null) (if (r.day1WithinSla) "Within SLA" else "Late") else "Pending",
                    if (r.day1NotifiedAt != null && r.day1WithinSla) Brand.Success else Brand.Warning,
                )
            }
            Spacer(Modifier.height(6.dp))
            InfoRow("Notified at", formatDateTime(r.day1NotifiedAt))
            InfoRow("Notified by", r.day1NotifiedBy)
            if (r.day1Notes.isNotBlank()) InfoRow("Notes", r.day1Notes)

            if (session.canManage) {
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(day1By, { day1By = it }, label = { Text("Day 1 notified by") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(day1Notes, { day1Notes = it }, label = { Text("Day 1 notification notes") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(10.dp))
                OutlinedButton(
                    onClick = {
                        act("Day 1 notification updated") {
                            Api.updateCaseResponse137(
                                c.id,
                                CaseResponse137Update(
                                    day1NotifiedBy = day1By.trim(),
                                    day1Notes = day1Notes.trim(),
                                    markDay1Done = true,
                                ),
                            )
                        }
                    },
                    enabled = !busy,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text("Save Day 1 Notification")
                }
            }
        }
    }

    // Day 3 Card
    item {
        var day3By by remember(r.day3InvestigatedBy, session.userName) {
            mutableStateOf(r.day3InvestigatedBy.ifBlank { session.userName })
        }
        var travelHistory by remember(r.day3TravelHistory) {
            mutableStateOf(r.day3TravelHistory.ifBlank { Options.travelHistoryPresets.first() })
        }
        var likelySource by remember(r.day3LikelySource) {
            mutableStateOf(r.day3LikelySource)
        }
        var classification by remember(r.day3ClassificationConfirmed, c.caseClassification) {
            mutableStateOf(r.day3ClassificationConfirmed.ifBlank { c.caseClassification.ifBlank { "Indigenous" } })
        }
        var day3Notes by remember(r.day3Notes) { mutableStateOf(r.day3Notes) }

        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Day 3 — Case Investigation (<=72h)", style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                Pill(
                    if (r.day3InvestigatedAt != null) (if (r.day3WithinSla) "Within SLA" else "Overdue") else "Pending",
                    if (r.day3InvestigatedAt != null && r.day3WithinSla) Brand.Success else if (r.day3InvestigatedAt != null) Brand.Danger else Brand.Warning,
                )
            }
            Spacer(Modifier.height(6.dp))
            InfoRow("Investigated at", formatDateTime(r.day3InvestigatedAt))
            InfoRow("Travel history", r.day3TravelHistory)
            InfoRow("Likely source", r.day3LikelySource)
            InfoRow("Confirmed class", r.day3ClassificationConfirmed)

            if (session.canManage) {
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(day3By, { day3By = it }, label = { Text("Investigated by") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                DropdownField("Travel history", Options.travelHistoryPresets, if (travelHistory in Options.travelHistoryPresets) travelHistory else Options.travelHistoryPresets.first(), { travelHistory = it }, Modifier.fillMaxWidth(), enabled = !busy)
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(likelySource, { likelySource = it }, label = { Text("Likely source (e.g. Local stream / Border)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                DropdownField("Confirmed classification", Options.classifications137, if (classification in Options.classifications137) classification else "Indigenous", { classification = it }, Modifier.fillMaxWidth(), enabled = !busy)
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(day3Notes, { day3Notes = it }, label = { Text("Day 3 investigation notes") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(10.dp))
                Button(
                    onClick = {
                        act("Day 3 investigation saved") {
                            Api.updateCaseResponse137(
                                c.id,
                                CaseResponse137Update(
                                    day3InvestigatedBy = day3By.trim(),
                                    day3TravelHistory = travelHistory.trim(),
                                    day3LikelySource = likelySource.trim(),
                                    day3ClassificationConfirmed = classification,
                                    day3Notes = day3Notes.trim(),
                                    markDay3Done = true,
                                ),
                            )
                        }
                    },
                    enabled = !busy,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text("Save Day 3 Investigation")
                }
            }
        }
    }

    // Day 7 Card
    item {
        var day7By by remember(r.day7CompletedBy, session.userName) {
            mutableStateOf(r.day7CompletedBy.ifBlank { session.userName })
        }
        var households by remember(r.day7RacdScreenedHouseholds) {
            mutableStateOf(r.day7RacdScreenedHouseholds.toString())
        }
        var slidesOrRdts by remember(r.day7RacdSlidesOrRdts) {
            mutableStateOf(r.day7RacdSlidesOrRdts.toString())
        }
        var vcActions by remember(r.day7VectorControlActions) {
            mutableStateOf(r.day7VectorControlActions.ifBlank { "Focal IRS + LLIN check + Friday Dry Day + Temephos" })
        }
        var day7Notes by remember(r.day7Notes) { mutableStateOf(r.day7Notes) }

        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Day 7 — Focus Response & RACD (<=7d)", style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                Pill(
                    if (r.day7CompletedAt != null) (if (r.day7WithinSla) "Within SLA" else "Overdue") else "Pending",
                    if (r.day7CompletedAt != null && r.day7WithinSla) Brand.Success else if (r.day7CompletedAt != null) Brand.Danger else Brand.Warning,
                )
            }
            Spacer(Modifier.height(6.dp))
            InfoRow("Completed at", formatDateTime(r.day7CompletedAt))
            InfoRow("RACD households", r.day7RacdScreenedHouseholds.toString())
            InfoRow("RACD slides / RDTs", r.day7RacdSlidesOrRdts.toString())
            InfoRow("Vector control", r.day7VectorControlActions)

            if (session.canManage) {
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(day7By, { day7By = it }, label = { Text("Focus response lead") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(households, { households = it.filter(Char::isDigit) }, label = { Text("RACD households") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true, modifier = Modifier.weight(1f))
                    OutlinedTextField(slidesOrRdts, { slidesOrRdts = it.filter(Char::isDigit) }, label = { Text("Slides / RDTs") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true, modifier = Modifier.weight(1f))
                }
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(vcActions, { vcActions = it }, label = { Text("Focal vector control actions") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(day7Notes, { day7Notes = it }, label = { Text("Day 7 focus response notes") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(10.dp))
                Button(
                    onClick = {
                        act("Day 7 focus response saved") {
                            Api.updateCaseResponse137(
                                c.id,
                                CaseResponse137Update(
                                    day7CompletedBy = day7By.trim(),
                                    day7RacdScreenedHouseholds = households.toIntOrNull() ?: 0,
                                    day7RacdSlidesOrRdts = slidesOrRdts.toIntOrNull() ?: 0,
                                    day7VectorControlActions = vcActions.trim(),
                                    day7Notes = day7Notes.trim(),
                                    markDay7Done = true,
                                ),
                            )
                        }
                    },
                    enabled = !busy,
                    colors = ButtonDefaults.buttonColors(containerColor = Brand.IndiaGreen),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text("Complete Day 7 Focus Response")
                }
            }
        }
    }
}

private fun LazyListScope.carePlanTab(d: PatientDossier, session: AuthSession, onAdd: () -> Unit, act: (String, suspend () -> Unit) -> Unit) {
    val steps = d.carePlan
    item {
        Row(Modifier.padding(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Treatment timeline", style = MaterialTheme.typography.titleMedium)
                Text("${steps.count { it.completed }} of ${steps.size} steps done", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (session.canClinicalOverride) FilledTonalButton(onClick = onAdd) { Icon(Icons.Filled.Add, null, Modifier.size(18.dp)); Text("Add step") }
        }
        if (steps.isNotEmpty()) ProgressBar(steps.count { it.completed }.toFloat() / steps.size, Brand.Success, Modifier.padding(horizontal = 16.dp, vertical = 8.dp))
    }
    if (steps.isEmpty()) item { EmptyView("No care plan yet", "Steps from the ICMR CDSS regimen will appear here.") }
    items(steps, key = { "cp${it.id}" }) { s ->
        Row(Modifier.padding(horizontal = 16.dp, vertical = 4.dp)) {
            IconButton(onClick = { act(if (s.completed) "Marked pending" else "Step completed") { Api.toggleCarePlanStep(s.caseId, s.id, !s.completed, session.userName) } }) {
                Icon(
                    if (s.completed) Icons.Filled.CheckCircle else Icons.Filled.RadioButtonUnchecked,
                    contentDescription = if (s.completed) "Completed" else "Mark complete",
                    tint = if (s.completed) Brand.Success else MaterialTheme.colorScheme.outline,
                    modifier = Modifier.size(28.dp),
                )
            }
            AppCard(Modifier.weight(1f)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Pill(s.dayLabel, MaterialTheme.colorScheme.primary)
                    Spacer(Modifier.width(6.dp))
                    Pill(s.category, MaterialTheme.colorScheme.secondary)
                }
                Spacer(Modifier.height(8.dp))
                Text(s.title, style = MaterialTheme.typography.titleSmall, textDecoration = if (s.completed) TextDecoration.LineThrough else null)
                Text(s.instructions, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                if (s.completed && s.completedBy.isNotBlank()) {
                    Spacer(Modifier.height(4.dp))
                    Text("✓ ${s.completedBy} · ${formatDate(s.completedAt)}", style = MaterialTheme.typography.labelSmall, color = Brand.Success)
                }
            }
        }
    }
}

private fun LazyListScope.reportsTab(d: PatientDossier, session: AuthSession, busy: Boolean, onUpload: () -> Unit, onScan: (Int) -> Unit) {
    item {
        AppCard(Modifier.padding(16.dp).fillMaxWidth(), containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.5f)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconBadge(Icons.Filled.UploadFile, MaterialTheme.colorScheme.primary)
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("Diagnostic documents", style = MaterialTheme.typography.titleSmall)
                    Text("Upload RDT, smear, CBC or G6PD reports (PDF / image / text)", style = MaterialTheme.typography.bodySmall)
                }
            }
            Spacer(Modifier.height(10.dp))
            Button(onClick = onUpload, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("Upload report") }
        }
    }
    if (d.reports.isEmpty()) item { EmptyView("No reports uploaded", "Uploaded lab reports and AI findings appear here.", icon = Icons.Filled.Description) }
    items(d.reports.sortedByDescending { it.createdAt }, key = { "rp${it.id}" }) { r ->
        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconBadge(Icons.Filled.Description, Brand.Info)
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text(r.reportType, style = MaterialTheme.typography.titleSmall)
                    Text(r.fileName, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
                if (r.aiRiskLevel.isNotBlank()) Pill("${r.aiRiskLevel} risk", riskColor(r.aiRiskLevel))
            }
            if (r.clinicalFindings.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Text(r.clinicalFindings, style = MaterialTheme.typography.bodySmall)
            }
            if (r.aiSummary.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Surface(shape = MaterialTheme.shapes.small, color = Brand.Mixed.copy(alpha = 0.08f)) {
                    Row(Modifier.padding(10.dp)) {
                        Icon(Icons.Filled.AutoAwesome, null, tint = Brand.Mixed, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(TextSanitizer.cleanUserText(r.aiSummary), style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("${r.uploadedBy} · ${formatDate(r.createdAt)}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis)
                TextButton(onClick = { onScan(r.id) }, enabled = !busy) {
                    Icon(Icons.Filled.AutoAwesome, null, Modifier.size(16.dp)); Spacer(Modifier.width(4.dp)); Text("AI scan")
                }
            }
        }
    }
}

private fun LazyListScope.weeklyTab(d: PatientDossier, session: AuthSession, onAdd: () -> Unit) {
    item {
        Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("Weekly clinical reports", style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            if (session.canManage) FilledTonalButton(onClick = onAdd) { Icon(Icons.Filled.Add, null, Modifier.size(18.dp)); Text("Add week") }
        }
    }
    if (d.weeklyReports.isEmpty()) item { EmptyView("No weekly reports", "Weekly progress (fever, adherence, clearance) will be tracked here.") }
    items(d.weeklyReports.sortedByDescending { it.weekNumber }, key = { "wk${it.id}" }) { w ->
        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(44.dp).clip(RoundedCornerShape(12.dp)).background(MaterialTheme.colorScheme.primaryContainer), contentAlignment = Alignment.Center) {
                    Text("W${w.weekNumber}", style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                }
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Pill(w.patientState, clinicalStateColor(w.patientState))
                    Spacer(Modifier.height(4.dp))
                    Text("${w.feverStatus} · Clearance: ${w.parasiteClearance}", style = MaterialTheme.typography.bodySmall)
                }
            }
            Spacer(Modifier.height(10.dp))
            Row {
                Text("Adherence", style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))
                Text("${w.adherencePct}%", style = MaterialTheme.typography.labelMedium)
            }
            Spacer(Modifier.height(4.dp))
            ProgressBar(w.adherencePct / 100f, if (w.adherencePct >= 80) Brand.Success else Brand.Warning)
            if (w.notes.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Text(w.notes, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Spacer(Modifier.height(6.dp))
            Text("${w.reportedBy} · ${formatDate(w.createdAt)}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

private fun LazyListScope.visitsTab(d: PatientDossier, session: AuthSession, onBook: () -> Unit, act: (String, suspend () -> Unit) -> Unit) {
    item {
        Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("Follow-up visits", style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            FilledTonalButton(onClick = onBook) { Icon(Icons.Filled.Add, null, Modifier.size(18.dp)); Text("Book") }
        }
    }
    if (d.schedules.isEmpty()) item { EmptyView("No visits scheduled", "Book a PHC or ANM follow-up visit.", icon = Icons.Filled.CalendarMonth) }
    items(d.schedules.sortedBy { it.scheduledDate }, key = { "vs${it.id}" }) { v ->
        var menu by remember { mutableStateOf(false) }
        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
            Row(verticalAlignment = Alignment.Top) {
                IconBadge(Icons.Filled.EventAvailable, statusColor(v.status))
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text(v.visitType, style = MaterialTheme.typography.titleSmall)
                    Text("${formatDate(v.scheduledDate)} · ${v.timeSlot}", style = MaterialTheme.typography.bodySmall)
                    Text(v.facilityOrLocation, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text("With ${v.assignedTo}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Spacer(Modifier.height(6.dp))
                    Pill(v.status, statusColor(v.status))
                }
                Box {
                    IconButton(onClick = { menu = true }) { Icon(Icons.Filled.MoreVert, "Update status") }
                    DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                        val options = if (session.isCitizen) listOf("Cancelled") else listOf("Scheduled", "Completed", "Missed", "Cancelled")
                        options.forEach { st ->
                            DropdownMenuItem(text = { Text("Mark $st") }, onClick = {
                                menu = false
                                act("Visit marked $st") { Api.updateScheduleStatus(v.caseId, v.id, st) }
                            })
                        }
                    }
                }
            }
        }
    }
}

private fun LazyListScope.syncTab(d: PatientDossier, busy: Boolean, act: (String, suspend () -> Unit) -> Unit) {
    val c = d.case
    item {
        AppCard(Modifier.padding(16.dp).fillMaxWidth()) {
            Text("Government integrations", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(6.dp))
            InfoRow("IHIP form", c.ihipFormType)
            InfoRow("IHIP status", c.ihipSyncStatus, statusColor(c.ihipSyncStatus))
            InfoRow("ABHA ID", c.abhaId)
            Spacer(Modifier.height(10.dp))
            Button(onClick = { act("Submitted to IHIP-NCVBDC") { Api.syncIhip(c.id) } }, enabled = !busy, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Filled.CloudSync, null); Spacer(Modifier.width(8.dp)); Text("Sync to IHIP (Form ${c.ihipFormType.ifBlank { "S/P/L" }})")
            }
            Spacer(Modifier.height(8.dp))
            OutlinedButton(onClick = { act("FHIR R4 bundle pushed to ABDM") { Api.pushAbdm(c.id) } }, enabled = !busy, modifier = Modifier.fillMaxWidth()) {
                Icon(Icons.Filled.Share, null); Spacer(Modifier.width(8.dp)); Text("Push ABDM FHIR R4 bundle")
            }
        }
    }
    item { Text("Transaction log", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp)) }
    if (d.integrationLogs.isEmpty()) item { EmptyView("No transactions yet", "IHIP and ABDM acknowledgements will appear here.") }
    items(d.integrationLogs.sortedByDescending { it.createdAt }, key = { "lg${it.id}" }) { log -> IntegrationLogRow(log) }
}

@Composable
fun IntegrationLogRow(log: com.ncvbdc.malariamukt.data.IntegrationLog, modifier: Modifier = Modifier) {
    AppCard(modifier.padding(horizontal = 16.dp, vertical = 5.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(if (log.targetSystem.startsWith("ABDM")) Icons.Filled.Share else Icons.Filled.CloudSync, if (log.targetSystem.startsWith("ABDM")) Brand.Mixed else Brand.Teal, 36)
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(log.targetSystem, style = MaterialTheme.typography.titleSmall)
                Text("${log.caseUid} · ${formatDateTime(log.createdAt)}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Pill(log.status, statusColor(log.status))
        }
        if (log.payloadSummary.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text(log.payloadSummary, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 3, overflow = TextOverflow.Ellipsis)
        }
        Text("ACK ${log.ackId}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
    }
}

// ---------------- Dialogs ----------------

@Composable
private fun CarePlanDialog(onDismiss: () -> Unit, onSave: (CarePlanCreate) -> Unit) {
    var day by remember { mutableStateOf("Day 1") }
    var title by remember { mutableStateOf("") }
    var instructions by remember { mutableStateOf("") }
    var category by remember { mutableStateOf("Medication") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Add care plan step") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(day, { day = it }, label = { Text("Day label") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(title, { title = it }, label = { Text("Title") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(instructions, { instructions = it }, label = { Text("Instructions") }, minLines = 3, modifier = Modifier.fillMaxWidth())
                DropdownField("Category", Options.carePlanCategories, category, { category = it }, Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(onClick = { onSave(CarePlanCreate(day.trim(), title.trim(), instructions.trim(), category)) }, enabled = day.isNotBlank() && title.trim().length >= 2 && instructions.trim().length >= 2) { Text("Add") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun WeeklyDialog(nextWeek: Int, session: AuthSession, onDismiss: () -> Unit, onSave: (WeeklyReportCreate) -> Unit) {
    var week by remember { mutableStateOf(nextWeek.toString()) }
    var state by remember { mutableStateOf("Improving") }
    var fever by remember { mutableStateOf("Afebrile") }
    var adherence by remember { mutableFloatStateOf(100f) }
    var clearance by remember { mutableStateOf("Pending") }
    var notes by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Weekly clinical report") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(week, { week = it.filter(Char::isDigit) }, label = { Text("Week number") }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.fillMaxWidth())
                DropdownField("Patient state", Options.clinicalStates, state, { state = it }, Modifier.fillMaxWidth())
                DropdownField("Fever", Options.feverStatuses, fever, { fever = it }, Modifier.fillMaxWidth())
                DropdownField("Parasite clearance", Options.clearance, clearance, { clearance = it }, Modifier.fillMaxWidth())
                Text("Adherence: ${adherence.toInt()}%", style = MaterialTheme.typography.labelLarge)
                Slider(value = adherence, onValueChange = { adherence = it }, valueRange = 0f..100f, steps = 19)
                OutlinedTextField(notes, { notes = it }, label = { Text("Notes") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(onClick = {
                onSave(WeeklyReportCreate(week.toIntOrNull()?.coerceIn(1, 52) ?: 1, state, fever, adherence.toInt(), clearance, notes.trim(), session.userName, session.role))
            }) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BookingDialog(c: MalariaCase, session: AuthSession, onDismiss: () -> Unit, onSave: (ScheduleCreate) -> Unit) {
    val fmt = remember { SimpleDateFormat("yyyy-MM-dd", Locale.US).apply { timeZone = TimeZone.getTimeZone("UTC") } }
    var type by remember { mutableStateOf(Options.visitTypes.first()) }
    var date by remember { mutableStateOf(fmt.format(Date(System.currentTimeMillis() + 2L * 24 * 3600 * 1000))) }
    var slot by remember { mutableStateOf(Options.timeSlots.first()) }
    var location by remember { mutableStateOf("${c.block} PHC") }
    var assigned by remember { mutableStateOf("Village ASHA / ANM") }
    var notes by remember { mutableStateOf("") }
    var pickDate by remember { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Book follow-up visit") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Visit type", Options.visitTypes, type, { type = it }, Modifier.fillMaxWidth())
                OutlinedButton(onClick = { pickDate = true }, modifier = Modifier.fillMaxWidth()) {
                    Icon(Icons.Filled.CalendarMonth, null); Spacer(Modifier.width(8.dp)); Text(formatDate(date))
                }
                DropdownField("Time slot", Options.timeSlots, slot, { slot = it }, Modifier.fillMaxWidth())
                OutlinedTextField(location, { location = it }, label = { Text("Facility / location") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(assigned, { assigned = it }, label = { Text("Assigned to") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(notes, { notes = it }, label = { Text("Notes") }, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(onClick = { onSave(ScheduleCreate(type, date, slot, location.trim(), assigned.trim(), session.userName, notes.trim())) }, enabled = location.trim().length >= 2) { Text("Book") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )

    if (pickDate) {
        val state = rememberDatePickerState(initialSelectedDateMillis = runCatching { fmt.parse(date)?.time }.getOrNull())
        DatePickerDialog(
            onDismissRequest = { pickDate = false },
            confirmButton = {
                TextButton(onClick = {
                    state.selectedDateMillis?.let { date = fmt.format(Date(it)) }
                    pickDate = false
                }) { Text("OK") }
            },
            dismissButton = { TextButton(onClick = { pickDate = false }) { Text("Cancel") } },
        ) { DatePicker(state) }
    }
}

@Composable
private fun UploadDialog(fileName: String, onDismiss: () -> Unit, onUpload: (String, String) -> Unit) {
    var type by remember { mutableStateOf(Options.reportTypes.first()) }
    var findings by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        icon = { Icon(Icons.Filled.UploadFile, null) },
        title = { Text("Upload report") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(fileName, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                DropdownField("Report type", Options.reportTypes, type, { type = it }, Modifier.fillMaxWidth())
                OutlinedTextField(findings, { findings = it }, label = { Text("Clinical findings (optional)") }, minLines = 3, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { Button(onClick = { onUpload(type, findings.trim()) }) { Text("Upload") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ScanResultDialog(r: AiScanResult, canBook: Boolean, onDismiss: () -> Unit, onAutoBook: () -> Unit) {
    AlertDialog(
        onDismissRequest = onDismiss,
        icon = { Icon(Icons.Filled.AutoAwesome, null, tint = Brand.Mixed) },
        title = { Text("AI report scan") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    val label = when (r.riskLevel.lowercase()) {
                        "invalid" -> "Not a Medical Report"
                        "unknown" -> "Needs Review"
                        else -> "${r.riskLevel} risk"
                    }
                    Pill(label, riskColor(r.riskLevel), filled = true)
                    if (r.confidencePct > 0) Pill("${r.confidencePct.clean()}% confidence", Brand.Info)
                }
                if (r.extractedSpecies.isNotBlank()) InfoRow("Species detected", r.extractedSpecies)
                if (r.recommendedState.isNotBlank()) InfoRow("Recommended state", r.recommendedState)
                Text(TextSanitizer.cleanUserText(r.summary), style = MaterialTheme.typography.bodyMedium)
                if (r.biomarkers.isNotEmpty()) {
                    Text("Biomarkers", style = MaterialTheme.typography.labelLarge)
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        r.biomarkers.forEach { Pill(it, Brand.Teal) }
                    }
                }
                if (r.redFlags.isNotEmpty()) {
                    Text("Red flags", style = MaterialTheme.typography.labelLarge, color = Brand.Danger)
                    r.redFlags.forEach { Text("• $it", style = MaterialTheme.typography.bodySmall, color = Brand.Danger) }
                }
                if (r.proposedVisits.isNotEmpty()) {
                    Text("Proposed follow-ups", style = MaterialTheme.typography.labelLarge)
                    r.proposedVisits.forEach { v ->
                        Text("• ${v.visitType} — ${formatDate(v.scheduledDate)}, ${v.timeSlot}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        },
        confirmButton = {
            if (canBook && r.proposedVisits.isNotEmpty()) {
                Button(onClick = onAutoBook, colors = ButtonDefaults.buttonColors(containerColor = Brand.Mixed)) { Text("Auto-book ${r.proposedVisits.size} visits") }
            } else {
                TextButton(onClick = onDismiss) { Text("Close") }
            }
        },
        dismissButton = { if (canBook && r.proposedVisits.isNotEmpty()) TextButton(onClick = onDismiss) { Text("Close") } },
    )
}
