package com.ncvbdc.malariamukt.ui.asr

import androidx.compose.foundation.BorderStroke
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
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.AssignmentTurnedIn
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.EventNote
import androidx.compose.material.icons.filled.FactCheck
import androidx.compose.material.icons.filled.Leaderboard
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.PestControl
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Schedule
import androidx.compose.material.icons.filled.Shield
import androidx.compose.material.icons.filled.TrendingUp
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.ApiException
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.FieldInspection
import com.ncvbdc.malariamukt.data.FieldInspectionCreate
import com.ncvbdc.malariamukt.data.FieldInspectionUpdate
import com.ncvbdc.malariamukt.data.OfflineSyncQueue
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.PhcRankingItem
import com.ncvbdc.malariamukt.data.PhcRankingResponse
import com.ncvbdc.malariamukt.data.StaffKpisResponse
import com.ncvbdc.malariamukt.data.StaffRoleKpi
import com.ncvbdc.malariamukt.data.VectorControlLog
import com.ncvbdc.malariamukt.data.VectorControlLogCreate
import com.ncvbdc.malariamukt.data.WorkCalendarTask
import com.ncvbdc.malariamukt.data.WorkCalendarTaskCreate
import com.ncvbdc.malariamukt.data.WorkCalendarTaskUpdate
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.DropdownField
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.InfoRow
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ProgressBar
import com.ncvbdc.malariamukt.ui.components.ResourceContent
import com.ncvbdc.malariamukt.ui.components.SectionTitle
import com.ncvbdc.malariamukt.ui.components.StatCard
import com.ncvbdc.malariamukt.ui.components.clean
import com.ncvbdc.malariamukt.ui.components.formatDate
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.theme.Brand
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun AsrSubScaffold(
    title: String,
    subtitle: String,
    onBack: () -> Unit,
    snackbarHostState: SnackbarHostState,
    onRefresh: (() -> Unit)? = null,
    floatingActionButton: @Composable () -> Unit = {},
    content: @Composable (Modifier) -> Unit,
) {
    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = { SnackbarHost(snackbarHostState) },
        floatingActionButton = floatingActionButton,
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(title, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                },
                navigationIcon = {
                    IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") }
                },
                actions = {
                    if (onRefresh != null) {
                        IconButton(onClick = onRefresh) { Icon(Icons.Filled.Refresh, "Refresh") }
                    }
                },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { pad ->
        content(Modifier.padding(pad).fillMaxSize().navigationBarsPadding())
    }
}

private fun inspectionStatusColor(status: String): Color = when (status) {
    "Compliant" -> Brand.Success
    "Needs Action" -> Brand.Warning
    "Critical Gap" -> Brand.Danger
    else -> Brand.Info
}

private fun taskStatusColor(status: String): Color = when (status) {
    "Completed" -> Brand.Success
    "In Progress" -> Brand.Info
    "Overdue" -> Brand.Danger
    else -> Brand.Warning
}

private fun kpiStatusColor(status: String): Color = when (status) {
    "On Track" -> Brand.Success
    "Watch" -> Brand.Warning
    else -> Brand.Danger
}

// =====================================================================
// 1. 9-Point Supervisory Field Inspection Checklist
// =====================================================================

private val nineCheckpoints = listOf(
    "1. Household coverage" to "Fortnightly house-to-house ACD (NCVBDC 26 Sep 2025)",
    "2. Fever surveillance" to "Active/passive fever screening & bivalent RDT <=24h",
    "3. Testing quality" to "RDT/microscopy quality & IHIP M1/M2 register logging",
    "4. Treatment compliance" to "ICMR CDSS regimen, weight/age dosing & G6PD checks",
    "5. Follow-up & 1-3-7 SLA" to "72h check, 14-day PQ adherence & Day 1/3/7 timeliness",
    "6. LLIN usage & IEC" to "Net availability, nocturnal use & cold-water shade-drying",
    "7. IRS coverage" to "Spray round coverage >=80-85% & wall integrity",
    "8. Registers & Friday Dry Day" to "M1-M4, VC1-VC6, Friday Dry Day & stock registers",
    "9. Reporting & feedback" to "Timely IHIP Form S/P/L & supervisory feedback",
)

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun InspectionScreen(session: AuthSession, onBack: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    var statusFilter by remember { mutableStateOf<String?>(null) }
    var blockFilter by remember { mutableStateOf<String?>(null) }
    var showCreate by remember { mutableStateOf(false) }
    var editing by remember { mutableStateOf<FieldInspection?>(null) }

    val res = rememberResource(session.scopeDistrict) {
        Api.inspections(district = session.scopeDistrict)
    }

    AsrSubScaffold(
        title = "9-Point Field Inspection",
        subtitle = "ASR Supervisory Checklist · M1–M4 & 1–3–7",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
        floatingActionButton = {
            if (session.level >= 3) {
                FloatingActionButton(
                    onClick = { showCreate = true },
                    containerColor = Brand.Navy,
                    contentColor = Color.White,
                ) {
                    Icon(Icons.Filled.Add, "New inspection")
                }
            }
        },
    ) { mod ->
        PullToRefreshBox(res.refreshing, res.reload, mod) {
            ResourceContent(res) { all ->
                val shown = all.filter {
                    (statusFilter == null || it.status == statusFilter) &&
                        (blockFilter == null || it.block == blockFilter)
                }
                val avgScore = if (all.isEmpty()) 0.0 else all.map { it.scoreOutOf9 }.average()
                val compliantCount = all.count { it.status == "Compliant" }

                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 88.dp)) {
                    item {
                        Row(Modifier.padding(16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            StatCard("Inspections", all.size.toString(), Icons.Filled.FactCheck, Brand.Navy, Modifier.weight(1f))
                            StatCard("Avg score", if (all.isEmpty()) "—" else "${avgScore.clean()}/9", Icons.Filled.AssignmentTurnedIn, Brand.Teal, Modifier.weight(1f))
                            StatCard("Compliant", compliantCount.toString(), Icons.Filled.CheckCircle, Brand.Success, Modifier.weight(1f), caption = ">=8 / 9")
                        }
                    }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(statusFilter == null, { statusFilter = null }, { Text("All statuses") }) }
                            items(Options.inspectionStatuses) { st ->
                                FilterChip(statusFilter == st, { statusFilter = if (statusFilter == st) null else st }, { Text(st) })
                            }
                        }
                        Spacer(Modifier.height(6.dp))
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(blockFilter == null, { blockFilter = null }, { Text("All blocks") }) }
                            items(Options.asrBlocks) { blk ->
                                FilterChip(blockFilter == blk, { blockFilter = if (blockFilter == blk) null else blk }, { Text(blk) })
                            }
                        }
                        Spacer(Modifier.height(8.dp))
                    }
                    if (shown.isEmpty()) {
                        item { EmptyView("No inspections found", "Tap + to submit a 9-Point supervisory field inspection.", icon = Icons.Filled.FactCheck) }
                    }
                    items(shown, key = { it.id }) { insp ->
                        InspectionCard(insp, canEdit = session.level >= 3) { editing = insp }
                    }
                }
            }
        }
    }

    if (showCreate) {
        NewInspectionDialog(
            session = session,
            onDismiss = { showCreate = false },
            onSubmit = { req ->
                showCreate = false
                scope.launch {
                    try {
                        val created = Api.createInspection(req)
                        snackbar.showSnackbar("Saved ${created.inspectionUid} (${created.scoreOutOf9}/9 · ${created.status})")
                        res.reload()
                    } catch (e: ApiException) {
                        OfflineSyncQueue.enqueueObject(
                            context = context,
                            entityType = "inspection",
                            payloadObj = req,
                            label = "9-Pt Inspection · ${req.phcName} (${req.village.ifBlank { req.block }})",
                        )
                        val count = OfflineSyncQueue.pendingCount(context)
                        snackbar.showSnackbar("Offline — saved inspection to local Sync Queue ($count pending)")
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to save inspection")
                    }
                }
            },
        )
    }

    editing?.let { insp ->
        EditInspectionActionDialog(
            insp = insp,
            onDismiss = { editing = null },
            onSave = { obs, action ->
                editing = null
                scope.launch {
                    try {
                        Api.updateInspection(insp.id, FieldInspectionUpdate(observations = obs, correctiveAction = action))
                        snackbar.showSnackbar("Updated ${insp.inspectionUid}")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Update failed")
                    }
                }
            },
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun InspectionCard(insp: FieldInspection, canEdit: Boolean, onEdit: () -> Unit) {
    val stColor = inspectionStatusColor(insp.status)
    val checks = listOf(
        "1. HH Cov" to insp.householdCoverageOk,
        "2. Fever" to insp.feverSurveillanceOk,
        "3. Testing" to insp.testingOk,
        "4. Tx CDSS" to insp.treatmentOk,
        "5. 1-3-7" to insp.followupOk,
        "6. LLIN" to insp.llinOk,
        "7. IRS" to insp.irsOk,
        "8. Registers" to insp.registersOk,
        "9. IHIP" to insp.reportingOk,
    )
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier.size(46.dp).clip(RoundedCornerShape(14.dp)).background(stColor.copy(alpha = 0.14f)),
                contentAlignment = Alignment.Center,
            ) {
                Text("${insp.scoreOutOf9}/9", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, color = stColor)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("${insp.phcName} · ${insp.block}", style = MaterialTheme.typography.titleSmall)
                Text(
                    "${insp.inspectionUid} · ${formatDate(insp.inspectionDate)} · ${insp.village.ifBlank { insp.subCenter }}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            Pill(insp.status, stColor, filled = insp.status == "Critical Gap")
        }
        Spacer(Modifier.height(10.dp))
        ProgressBar(insp.scoreOutOf9 / 9f, stColor)
        Spacer(Modifier.height(10.dp))
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            checks.forEach { (label, ok) ->
                Pill(if (ok) "✓ $label" else "✕ $label", if (ok) Brand.Success else Brand.Danger)
            }
        }
        Spacer(Modifier.height(8.dp))
        Text(
            "Inspector: ${insp.inspectorName} (${insp.inspectorRole.uppercase()}) · Staff: ${insp.inspectedStaffName.ifBlank { insp.inspectedStaffRole.uppercase() }}",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (insp.observations.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text("Observations: ${insp.observations}", style = MaterialTheme.typography.bodySmall)
        }
        if (insp.correctiveAction.isNotBlank()) {
            Spacer(Modifier.height(4.dp))
            Text("Action: ${insp.correctiveAction}", style = MaterialTheme.typography.bodySmall, color = Brand.Navy, fontWeight = FontWeight.Medium)
        }
        if (canEdit) {
            Spacer(Modifier.height(8.dp))
            OutlinedButton(onClick = onEdit, modifier = Modifier.fillMaxWidth()) {
                Text("Update observations / corrective action")
            }
        }
    }
}

@Composable
private fun NewInspectionDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (FieldInspectionCreate) -> Unit,
) {
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var phc by remember { mutableStateOf("$block PHC") }
    var subCenter by remember { mutableStateOf(session.subCenter.ifBlank { "Chintalaveedhi SC" }) }
    var village by remember { mutableStateOf("Chintalaveedhi") }
    var staffRole by remember { mutableStateOf("asha") }
    var staffName by remember { mutableStateOf("ASHA Satyavati") }

    var c1 by remember { mutableStateOf(true) }
    var c2 by remember { mutableStateOf(true) }
    var c3 by remember { mutableStateOf(true) }
    var c4 by remember { mutableStateOf(true) }
    var c5 by remember { mutableStateOf(true) }
    var c6 by remember { mutableStateOf(true) }
    var c7 by remember { mutableStateOf(false) }
    var c8 by remember { mutableStateOf(true) }
    var c9 by remember { mutableStateOf(true) }

    var observations by remember { mutableStateOf("") }
    var correctiveAction by remember { mutableStateOf("") }

    val states = listOf(c1, c2, c3, c4, c5, c6, c7, c8, c9)
    val score = states.count { it }
    val previewStatus = when {
        score >= 8 -> "Compliant"
        score >= 5 -> "Needs Action"
        else -> "Critical Gap"
    }
    val previewColor = inspectionStatusColor(previewStatus)

    AlertDialog(
        onDismissRequest = onDismiss,
        title = {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("9-Point Inspection", modifier = Modifier.weight(1f))
                Pill("$score/9 · $previewStatus", previewColor, filled = true)
            }
        },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Block", Options.asrBlocks, block, { block = it; phc = "$it PHC" }, Modifier.fillMaxWidth())
                OutlinedTextField(phc, { phc = it }, label = { Text("PHC name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(subCenter, { subCenter = it }, label = { Text("Sub-Centre") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(village, { village = it }, label = { Text("Village / Habitation") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                DropdownField(
                    "Inspected staff role",
                    listOf("asha", "anm", "mphw", "health_supervisor", "mts", "mpheo", "phc_mo"),
                    staffRole,
                    { staffRole = it },
                    Modifier.fillMaxWidth(),
                )
                OutlinedTextField(staffName, { staffName = it }, label = { Text("Inspected staff name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                HorizontalDivider()
                Text("9 Checkpoints ($score / 9 selected)", style = MaterialTheme.typography.titleSmall)

                val setters: List<Pair<Boolean, (Boolean) -> Unit>> = listOf(
                    c1 to { c1 = it },
                    c2 to { c2 = it },
                    c3 to { c3 = it },
                    c4 to { c4 = it },
                    c5 to { c5 = it },
                    c6 to { c6 = it },
                    c7 to { c7 = it },
                    c8 to { c8 = it },
                    c9 to { c9 = it },
                )
                nineCheckpoints.forEachIndexed { idx, (label, desc) ->
                    val (checked, onCheck) = setters[idx]
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                        Column(Modifier.weight(1f).padding(end = 8.dp)) {
                            Text(label, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                            Text(desc, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Switch(checked = checked, onCheckedChange = onCheck)
                    }
                }
                OutlinedTextField(observations, { observations = it }, label = { Text("Field observations") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(correctiveAction, { correctiveAction = it }, label = { Text("Corrective action") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        FieldInspectionCreate(
                            district = session.district.ifBlank { "Alluri Sitharama Raju" },
                            block = block,
                            phcName = phc.trim().ifBlank { "$block PHC" },
                            subCenter = subCenter.trim(),
                            village = village.trim(),
                            inspectorRole = session.role,
                            inspectorName = session.userName,
                            inspectedStaffRole = staffRole,
                            inspectedStaffName = staffName.trim(),
                            householdCoverageOk = c1,
                            feverSurveillanceOk = c2,
                            testingOk = c3,
                            treatmentOk = c4,
                            followupOk = c5,
                            llinOk = c6,
                            irsOk = c7,
                            registersOk = c8,
                            reportingOk = c9,
                            observations = observations.trim(),
                            correctiveAction = correctiveAction.trim(),
                        )
                    )
                },
                enabled = phc.isNotBlank(),
            ) {
                Text("Submit ($score/9)")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun EditInspectionActionDialog(
    insp: FieldInspection,
    onDismiss: () -> Unit,
    onSave: (String, String) -> Unit,
) {
    var obs by remember { mutableStateOf(insp.observations) }
    var action by remember { mutableStateOf(insp.correctiveAction) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Update ${insp.inspectionUid}") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(obs, { obs = it }, label = { Text("Observations") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(action, { action = it }, label = { Text("Corrective action") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { Button(onClick = { onSave(obs.trim(), action.trim()) }) { Text("Save") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

// =====================================================================
// 2. Role Work Calendar & Pending Alerts
// =====================================================================

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WorkCalendarScreen(session: AuthSession, onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    var selectedRole by remember { mutableStateOf(if (session.isCitizen) "asha" else session.role) }
    var cadenceFilter by remember { mutableStateOf<String?>(null) }
    var showCreate by remember { mutableStateOf(false) }

    val res = rememberResource(selectedRole, cadenceFilter, session.scopeDistrict) {
        Api.workCalendar(
            role = selectedRole,
            cadence = cadenceFilter,
            district = session.scopeDistrict,
        )
    }

    val roleOptions = remember {
        listOf("all") + Options.fallbackRoles.filter { it.role != "citizen" }.map { it.role }
    }

    AsrSubScaffold(
        title = "Work Calendar & Alerts",
        subtitle = "Daily / Weekly / Monthly · Friday Dry Day",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
        floatingActionButton = {
            if (session.canManage) {
                FloatingActionButton(
                    onClick = { showCreate = true },
                    containerColor = Brand.Navy,
                    contentColor = Color.White,
                ) {
                    Icon(Icons.Filled.Add, "Add task")
                }
            }
        },
    ) { mod ->
        PullToRefreshBox(res.refreshing, res.reload, mod) {
            ResourceContent(res) { data ->
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 88.dp)) {
                    item {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            if (data.pendingAlertsCount > 0 || data.overdueCount > 0) {
                                Banner(
                                    "${data.pendingAlertsCount} pending alert${if (data.pendingAlertsCount == 1) "" else "s"} · ${data.overdueCount} overdue",
                                    if (data.overdueCount > 0) Brand.Danger else Brand.Warning,
                                    Icons.Filled.NotificationsActive,
                                )
                            }
                            Banner(
                                "NCVBDC 26 Sep 2025: Fortnightly house-to-house ACD (1st & 15th) & Friday Dry Day weekly source reduction.",
                                Brand.Teal,
                                Icons.Filled.EventNote,
                            )
                        }
                    }
                    item {
                        Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            StatCard("Daily", (data.cadenceSummary["Daily"] ?: 0).toString(), Icons.Filled.Schedule, Brand.Navy, Modifier.weight(1f))
                            StatCard("Weekly", (data.cadenceSummary["Weekly"] ?: 0).toString(), Icons.Filled.CalendarMonth, Brand.Teal, Modifier.weight(1f), caption = "Fri Dry Day")
                            StatCard("Monthly", (data.cadenceSummary["Monthly"] ?: 0).toString(), Icons.Filled.EventNote, Brand.Info, Modifier.weight(1f))
                        }
                    }
                    if (session.level >= 3) {
                        item {
                            Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
                                DropdownField(
                                    label = "Filter by role",
                                    options = roleOptions,
                                    selected = selectedRole,
                                    onSelect = { selectedRole = it },
                                    modifier = Modifier.fillMaxWidth(),
                                )
                            }
                        }
                    }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(cadenceFilter == null, { cadenceFilter = null }, { Text("All cadences") }) }
                            items(Options.calendarCadences) { cad ->
                                FilterChip(cadenceFilter == cad, { cadenceFilter = if (cadenceFilter == cad) null else cad }, { Text(cad) })
                            }
                        }
                    }
                    if (data.alerts.isNotEmpty()) {
                        item { SectionTitle("Priority & overdue alerts", Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp)) }
                        items(data.alerts, key = { "al${it.taskId}" }) { alert ->
                            AppCard(
                                Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth(),
                                containerColor = Brand.Danger.copy(alpha = 0.06f),
                            ) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Icon(Icons.Filled.Warning, null, tint = Brand.Danger, modifier = Modifier.size(20.dp))
                                    Spacer(Modifier.width(10.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text(alert.title, style = MaterialTheme.typography.titleSmall)
                                        Text("${alert.cadence} · ${alert.scheduledDayHint.ifBlank { formatDate(alert.dueDate) }} · ${alert.block}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                    Pill(alert.status, taskStatusColor(alert.status), filled = alert.status == "Overdue")
                                }
                            }
                        }
                    }
                    item { SectionTitle("Calendar tasks (${data.tasks.size})", Modifier.padding(start = 16.dp, end = 16.dp, top = 12.dp)) }
                    if (data.tasks.isEmpty()) {
                        item { EmptyView("No scheduled tasks", "No calendar tasks match the active role/cadence filter.", icon = Icons.Filled.CalendarMonth) }
                    }
                    items(data.tasks, key = { it.id }) { task ->
                        CalendarTaskCard(
                            task = task,
                            canManage = session.canManage,
                            onStatusChange = { newStatus ->
                                scope.launch {
                                    try {
                                        Api.updateCalendarTask(task.id, WorkCalendarTaskUpdate(newStatus, session.userName))
                                        snackbar.showSnackbar("${task.taskUid} marked $newStatus")
                                        res.reload()
                                    } catch (e: Exception) {
                                        snackbar.showSnackbar(e.message ?: "Failed to update task")
                                    }
                                }
                            },
                        )
                    }
                }
            }
        }
    }

    if (showCreate) {
        NewCalendarTaskDialog(
            defaultRole = if (selectedRole == "all") session.role else selectedRole,
            session = session,
            onDismiss = { showCreate = false },
            onSave = { req ->
                showCreate = false
                scope.launch {
                    try {
                        val created = Api.createCalendarTask(req)
                        snackbar.showSnackbar("Created ${created.taskUid}")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to create task")
                    }
                }
            },
        )
    }
}

@Composable
private fun CalendarTaskCard(
    task: WorkCalendarTask,
    canManage: Boolean,
    onStatusChange: (String) -> Unit,
) {
    val stCol = taskStatusColor(task.status)
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(
                if (task.status == "Completed") Icons.Filled.CheckCircle else Icons.Filled.CalendarMonth,
                stCol,
            )
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(task.title, style = MaterialTheme.typography.titleSmall)
                Text(
                    "${task.role.uppercase()} · ${task.cadence} · ${task.scheduledDayHint.ifBlank { formatDate(task.dueDate) }}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            Pill(task.status, stCol, filled = task.status == "Overdue")
        }
        if (task.description.isNotBlank()) {
            Spacer(Modifier.height(8.dp))
            Text(task.description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
            Pill(task.priority, if (task.priority == "Critical") Brand.Danger else Brand.Navy)
            if (task.block.isNotBlank()) Pill(task.block, Brand.Teal)
            Spacer(Modifier.weight(1f))
            if (task.completedBy.isNotBlank() && task.status == "Completed") {
                Text("✓ ${task.completedBy}", style = MaterialTheme.typography.labelSmall, color = Brand.Success)
            }
        }
        if (canManage && task.status != "Completed") {
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (task.status != "In Progress") {
                    OutlinedButton(onClick = { onStatusChange("In Progress") }, modifier = Modifier.weight(1f)) {
                        Icon(Icons.Filled.PlayArrow, null, Modifier.size(16.dp))
                        Spacer(Modifier.width(4.dp))
                        Text("In Progress")
                    }
                }
                Button(
                    onClick = { onStatusChange("Completed") },
                    colors = ButtonDefaults.buttonColors(containerColor = Brand.Success),
                    modifier = Modifier.weight(1f),
                ) {
                    Icon(Icons.Filled.Check, null, Modifier.size(16.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("Complete")
                }
            }
        }
    }
}

@Composable
private fun NewCalendarTaskDialog(
    defaultRole: String,
    session: AuthSession,
    onDismiss: () -> Unit,
    onSave: (WorkCalendarTaskCreate) -> Unit,
) {
    var role by remember { mutableStateOf(defaultRole.ifBlank { "asha" }) }
    var cadence by remember { mutableStateOf("Weekly") }
    var title by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var hint by remember { mutableStateOf("Every Friday (Dry Day)") }
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: "Paderu") }
    var priority by remember { mutableStateOf("High") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Add work calendar task") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Staff role", Options.fallbackRoles.filter { it.role != "citizen" }.map { it.role }, role, { role = it }, Modifier.fillMaxWidth())
                DropdownField("Cadence", Options.calendarCadences, cadence, { cadence = it }, Modifier.fillMaxWidth())
                OutlinedTextField(title, { title = it }, label = { Text("Task title") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(description, { description = it }, label = { Text("Description") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(hint, { hint = it }, label = { Text("Schedule hint") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                DropdownField("Block", Options.asrBlocks, block, { block = it }, Modifier.fillMaxWidth())
                DropdownField("Priority", listOf("Normal", "High", "Critical"), priority, { priority = it }, Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSave(
                        WorkCalendarTaskCreate(
                            role = role,
                            cadence = cadence,
                            title = title.trim(),
                            description = description.trim(),
                            scheduledDayHint = hint.trim(),
                            district = session.district.ifBlank { "Alluri Sitharama Raju" },
                            block = block,
                            subCenter = session.subCenter,
                            priority = priority,
                        )
                    )
                },
                enabled = title.trim().length >= 2,
            ) {
                Text("Add task")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

// =====================================================================
// 3. DMO PHC Ranking & Non-Punitive Role KPIs
// =====================================================================

private data class AnalyticsData(
    val ranking: PhcRankingResponse,
    val staffKpis: StaffKpisResponse,
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AnalyticsScreen(session: AuthSession, onBack: () -> Unit) {
    val snackbar = remember { SnackbarHostState() }
    var tab by remember { mutableStateOf(0) }
    var roleFilter by remember { mutableStateOf<String?>(null) }

    val res = rememberResource(session.scopeDistrict) {
        coroutineScope {
            val r = async { Api.phcRanking(session.scopeDistrict) }
            val k = async { Api.staffKpis(district = session.scopeDistrict) }
            AnalyticsData(r.await(), k.await())
        }
    }

    AsrSubScaffold(
        title = "DMO PHC Ranking & KPIs",
        subtitle = "Non-Punitive Multi-Metric Evaluation",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
    ) { mod ->
        Column(mod) {
            TabRow(selectedTabIndex = tab) {
                Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("PHC Ranking") })
                Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Role Staff KPIs") })
            }
            PullToRefreshBox(res.refreshing, res.reload, Modifier.fillMaxSize()) {
                ResourceContent(res) { d ->
                    if (tab == 0) {
                        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                            item {
                                Column(Modifier.padding(16.dp)) {
                                    Banner(
                                        d.ranking.methodologyNote.ifBlank {
                                            "Ranked across coverage, testing quality, treatment quality, 1-3-7 timeliness, zero mortality, vector control (LLIN/IRS/Friday Dry Day), and trends."
                                        },
                                        Brand.Navy,
                                        Icons.Filled.Leaderboard,
                                    )
                                }
                            }
                            if (d.ranking.phcs.isEmpty()) {
                                item { EmptyView("No PHC rankings", "No PHC performance metrics found for this district.") }
                            }
                            items(d.ranking.phcs, key = { it.phcName }) { phc ->
                                PhcRankCard(phc)
                            }
                        }
                    } else {
                        val shownRoles = d.staffKpis.roles.filter { roleFilter == null || it.role == roleFilter }
                        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                            item {
                                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Banner(
                                        d.staffKpis.evaluationPrinciple.ifBlank {
                                            "Non-punitive multi-metric evaluation — never judging staff solely by case count changes."
                                        },
                                        Brand.Teal,
                                        Icons.Filled.TrendingUp,
                                    )
                                    LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        item { FilterChip(roleFilter == null, { roleFilter = null }, { Text("All 10 staff") }) }
                                        items(d.staffKpis.roles) { rk ->
                                            FilterChip(
                                                selected = roleFilter == rk.role,
                                                onClick = { roleFilter = if (roleFilter == rk.role) null else rk.role },
                                                label = { Text("L${rk.level} ${rk.role.uppercase()}") },
                                            )
                                        }
                                    }
                                }
                            }
                            items(shownRoles, key = { it.role }) { rk ->
                                StaffRoleKpiCard(rk)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun PhcRankCard(phc: PhcRankingItem) {
    val trendCol = when (phc.trendLabel) {
        "Improving" -> Brand.Success
        "Stable" -> Brand.Info
        else -> Brand.Warning
    }
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier.size(44.dp).clip(CircleShape).background(Brand.Navy.copy(alpha = 0.14f)),
                contentAlignment = Alignment.Center,
            ) {
                Text("#${phc.rank}", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold, color = Brand.Navy)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(phc.phcName, style = MaterialTheme.typography.titleSmall)
                Text("${phc.block} · ${phc.casesTested} tested · ${phc.positives} pos (${phc.tprPct.clean()}% TPR)", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Column(horizontalAlignment = Alignment.End) {
                Text("${phc.compositeScore.clean()}%", style = MaterialTheme.typography.titleLarge, color = trendCol)
                Pill(phc.trendLabel, trendCol)
            }
        }
        Spacer(Modifier.height(12.dp))
        MetricBarRow("Surveillance coverage", phc.surveillanceCoveragePct, Brand.Navy)
        MetricBarRow("Testing quality", phc.testingQualityPct, Brand.Info)
        MetricBarRow("Treatment quality", phc.treatmentQualityPct, Brand.Teal)
        MetricBarRow("1-3-7 SLA timeliness", phc.timeliness137Pct, Brand.Success)
        MetricBarRow("Vector control (LLIN/IRS/Fri)", phc.vectorControlPct, Color(0xFF5E35B1))
        MetricBarRow("Zero mortality score", phc.mortalityZeroScore, Brand.IndiaGreen)
        if (phc.evaluationNote.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text(phc.evaluationNote, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@Composable
private fun MetricBarRow(label: String, pct: Double, color: Color) {
    Column(Modifier.padding(vertical = 3.dp)) {
        Row {
            Text(label, style = MaterialTheme.typography.labelSmall, modifier = Modifier.weight(1f))
            Text("${pct.clean()}%", style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.Bold, color = color)
        }
        Spacer(Modifier.height(2.dp))
        ProgressBar((pct / 100.0).toFloat(), color)
    }
}

@Composable
private fun StaffRoleKpiCard(rk: StaffRoleKpi) {
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Pill("L${rk.level}", Brand.Navy, filled = true)
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(rk.title, style = MaterialTheme.typography.titleSmall)
                Text("1-3-7 SLA: ${rk.sla137Pct.clean()}% · 9-Pt Avg: ${rk.inspectionAvgScore.clean()}/9 · ${rk.pendingTasks} pending", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Text("${rk.compositeScore.clean()}%", style = MaterialTheme.typography.titleMedium, color = Brand.Teal, fontWeight = FontWeight.Bold)
        }
        Spacer(Modifier.height(10.dp))
        rk.kpis.forEach { kpi ->
            Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f).padding(end = 8.dp)) {
                    Text(kpi.metric, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Medium)
                    Text("Target: ${kpi.target.clean()} ${kpi.unit} · Actual: ${kpi.actual.clean()} ${kpi.unit}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Pill(kpi.status, kpiStatusColor(kpi.status))
            }
        }
    }
}

// =====================================================================
// 4. NCVBDC VC1-VC6 Vector Control Formats & Friday Dry Day
// =====================================================================

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun VectorControlScreen(session: AuthSession, onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    var formatFilter by remember { mutableStateOf<String?>(null) }
    var showCreate by remember { mutableStateOf(false) }

    val res = rememberResource(formatFilter, session.scopeDistrict) {
        Api.vectorControlFormats(formatCode = formatFilter, district = session.scopeDistrict)
    }

    AsrSubScaffold(
        title = "VC1–VC6 Vector Control",
        subtitle = "NCVBDC Registers · Friday Dry Day",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
        floatingActionButton = {
            if (session.canManage) {
                FloatingActionButton(
                    onClick = { showCreate = true },
                    containerColor = Brand.Teal,
                    contentColor = Color.White,
                ) {
                    Icon(Icons.Filled.Add, "Log VC entry")
                }
            }
        },
    ) { mod ->
        PullToRefreshBox(res.refreshing, res.reload, mod) {
            ResourceContent(res) { data ->
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 88.dp)) {
                    item {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Banner(
                                "Every Friday is Friday Dry Day (NCVBDC 26 Sep 2025 advisory): empty containers, Temephos/Bti larvicide & VC1–VC6 logging.",
                                Brand.Teal,
                                Icons.Filled.Shield,
                            )
                            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                item { FilterChip(formatFilter == null, { formatFilter = null }, { Text("All VC1–VC6") }) }
                                items(Options.vcFormatCodes) { code ->
                                    FilterChip(formatFilter == code, { formatFilter = if (formatFilter == code) null else code }, { Text(code) })
                                }
                            }
                        }
                    }
                    if (data.formatsMeta.isNotEmpty()) {
                        item { SectionTitle("Official NCVBDC formats", Modifier.padding(horizontal = 16.dp)) }
                        item {
                            LazyRow(contentPadding = PaddingValues(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                items(data.formatsMeta, key = { it.formatCode }) { meta ->
                                    Surface(
                                        shape = RoundedCornerShape(18.dp),
                                        color = MaterialTheme.colorScheme.surface,
                                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                                        modifier = Modifier.width(260.dp),
                                        onClick = { formatFilter = if (formatFilter == meta.formatCode) null else meta.formatCode },
                                    ) {
                                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                            Row(verticalAlignment = Alignment.CenterVertically) {
                                                Pill(meta.formatCode, Brand.Navy, filled = true)
                                                Spacer(Modifier.width(8.dp))
                                                Text(meta.frequency, style = MaterialTheme.typography.labelSmall, color = Brand.Teal, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                            }
                                            Text(meta.formatTitle, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                            Text(meta.description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 3, overflow = TextOverflow.Ellipsis)
                                        }
                                    }
                                }
                            }
                        }
                    }
                    item { SectionTitle("Recorded logs (${data.records.size})", Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp)) }
                    if (data.records.isEmpty()) {
                        item { EmptyView("No VC1–VC6 logs", "Tap + to log a vector control & Friday Dry Day activity.", icon = Icons.Filled.PestControl) }
                    }
                    items(data.records, key = { it.id }) { rec ->
                        VectorControlLogCard(rec)
                    }
                }
            }
        }
    }

    if (showCreate) {
        NewVectorControlDialog(
            session = session,
            initialCode = formatFilter ?: "VC1",
            onDismiss = { showCreate = false },
            onSave = { req ->
                showCreate = false
                scope.launch {
                    try {
                        val created = Api.createVectorControlLog(req)
                        snackbar.showSnackbar("Logged ${created.recordUid} (${created.coveragePct.clean()}%)")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to save log")
                    }
                }
            },
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun VectorControlLogCard(rec: VectorControlLog) {
    val covCol = when {
        rec.coveragePct >= 85.0 -> Brand.Success
        rec.coveragePct >= 65.0 -> Brand.Warning
        else -> Brand.Danger
    }
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Pill(rec.formatCode, Brand.Navy, filled = true)
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(rec.formatTitle.ifBlank { rec.formatCode }, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text("${rec.village.ifBlank { rec.phcName }} · ${rec.block} · ${rec.reportingPeriod}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Text("${rec.coveragePct.clean()}%", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold, color = covCol)
        }
        Spacer(Modifier.height(8.dp))
        ProgressBar((rec.coveragePct / 100.0).toFloat(), covCol)
        Spacer(Modifier.height(8.dp))
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Pill("${rec.coveredUnits}/${rec.targetUnits} units", Brand.Info)
            if (rec.dryDayObserved) Pill("✓ Friday Dry Day", Brand.Success)
            if (rec.llinDistributed > 0) Pill("LLIN: ${rec.llinDistributed}", Brand.Teal)
            if (rec.irsRoomsSprayed > 0) Pill("IRS rooms: ${rec.irsRoomsSprayed}", Brand.Royal)
            if (rec.larvicideUsed.isNotBlank()) Pill(rec.larvicideUsed, Brand.Warning)
        }
        if (rec.remarks.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text(rec.remarks, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Spacer(Modifier.height(4.dp))
        Text("${rec.recordUid} · ${rec.submittedBy} (${rec.submittedRole.uppercase()})", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun NewVectorControlDialog(
    session: AuthSession,
    initialCode: String,
    onDismiss: () -> Unit,
    onSave: (VectorControlLogCreate) -> Unit,
) {
    var code by remember { mutableStateOf(initialCode) }
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: "Paderu") }
    var phc by remember { mutableStateOf("$block PHC") }
    var village by remember { mutableStateOf("Chintalaveedhi") }
    var target by remember { mutableStateOf("100") }
    var covered by remember { mutableStateOf("90") }
    var dryDay by remember { mutableStateOf(true) }
    var larvicide by remember { mutableStateOf("Temephos 50% EC") }
    var llin by remember { mutableStateOf("0") }
    var irs by remember { mutableStateOf("0") }
    var remarks by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Log VC1–VC6 Entry") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Format", Options.vcFormatCodes, code, { code = it }, Modifier.fillMaxWidth())
                DropdownField("Block", Options.asrBlocks, block, { block = it; phc = "$it PHC" }, Modifier.fillMaxWidth())
                OutlinedTextField(phc, { phc = it }, label = { Text("PHC") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(village, { village = it }, label = { Text("Village") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(target, { target = it.filter(Char::isDigit) }, label = { Text("Target units") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true, modifier = Modifier.weight(1f))
                    OutlinedTextField(covered, { covered = it.filter(Char::isDigit) }, label = { Text("Covered units") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true, modifier = Modifier.weight(1f))
                }
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                    Text("Friday Dry Day observed", style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
                    Switch(checked = dryDay, onCheckedChange = { dryDay = it })
                }
                OutlinedTextField(larvicide, { larvicide = it }, label = { Text("Larvicide / bio-control") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(llin, { llin = it.filter(Char::isDigit) }, label = { Text("LLINs") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true, modifier = Modifier.weight(1f))
                    OutlinedTextField(irs, { irs = it.filter(Char::isDigit) }, label = { Text("IRS rooms") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), singleLine = true, modifier = Modifier.weight(1f))
                }
                OutlinedTextField(remarks, { remarks = it }, label = { Text("Remarks") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSave(
                        VectorControlLogCreate(
                            formatCode = code,
                            district = session.district.ifBlank { "Alluri Sitharama Raju" },
                            block = block,
                            phcName = phc.trim(),
                            village = village.trim(),
                            targetUnits = target.toIntOrNull() ?: 0,
                            coveredUnits = covered.toIntOrNull() ?: 0,
                            dryDayObserved = dryDay,
                            larvicideUsed = larvicide.trim(),
                            llinDistributed = llin.toIntOrNull() ?: 0,
                            irsRoomsSprayed = irs.toIntOrNull() ?: 0,
                            submittedBy = session.userName,
                            submittedRole = session.role,
                            remarks = remarks.trim(),
                        )
                    )
                },
            ) {
                Text("Save log")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
