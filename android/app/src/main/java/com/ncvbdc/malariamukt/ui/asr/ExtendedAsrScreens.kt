package com.ncvbdc.malariamukt.ui.asr

import androidx.compose.foundation.layout.Arrangement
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
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Assignment
import androidx.compose.material.icons.filled.Bed
import androidx.compose.material.icons.filled.BugReport
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.HomeWork
import androidx.compose.material.icons.filled.Inventory
import androidx.compose.material.icons.filled.LocalHospital
import androidx.compose.material.icons.filled.NotificationsActive
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.School
import androidx.compose.material.icons.filled.SwapHoriz
import androidx.compose.material.icons.filled.Timeline
import androidx.compose.material.icons.filled.Translate
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.ApiException
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.CorrectiveAction
import com.ncvbdc.malariamukt.data.CorrectiveActionCreate
import com.ncvbdc.malariamukt.data.CorrectiveActionUpdate
import com.ncvbdc.malariamukt.data.CrossNotification
import com.ncvbdc.malariamukt.data.CrossNotificationCreate
import com.ncvbdc.malariamukt.data.CrossNotificationUpdate
import com.ncvbdc.malariamukt.data.EntomologySite
import com.ncvbdc.malariamukt.data.EntomologySiteCreate
import com.ncvbdc.malariamukt.data.EntomologySiteUpdate
import com.ncvbdc.malariamukt.data.HouseholdCreate
import com.ncvbdc.malariamukt.data.HouseholdRecord
import com.ncvbdc.malariamukt.data.HouseholdUpdate
import com.ncvbdc.malariamukt.data.HouseholdsSummaryResponse
import com.ncvbdc.malariamukt.data.LogisticsIndent
import com.ncvbdc.malariamukt.data.LogisticsIndentCreate
import com.ncvbdc.malariamukt.data.LogisticsIndentUpdate
import com.ncvbdc.malariamukt.data.MonthlyReviewResponse
import com.ncvbdc.malariamukt.data.OfflineSyncQueue
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.PhcMicroplan
import com.ncvbdc.malariamukt.data.PhcMicroplanCreate
import com.ncvbdc.malariamukt.data.PhcMicroplanUpdate
import com.ncvbdc.malariamukt.data.SeasonalTrendsResponse
import com.ncvbdc.malariamukt.data.TrainingCompletionCreate
import com.ncvbdc.malariamukt.data.TrainingHubResponse
import com.ncvbdc.malariamukt.data.TrainingModule
import com.ncvbdc.malariamukt.data.UrgentEscalation
import com.ncvbdc.malariamukt.data.UrgentEscalationCreate
import com.ncvbdc.malariamukt.data.UrgentEscalationUpdate
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.DropdownField
import com.ncvbdc.malariamukt.ui.components.EmptyView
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
private fun ExtendedSubScaffold(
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
                        Text(
                            subtitle,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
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

private fun badgeColor(status: String): Color = when (status.lowercase()) {
    "on track", "closed", "resolved", "active", "approved", "dispatched", "verified", "notified", "cleared", "treated", "low" -> Brand.Success
    "needs attention", "in progress", "acknowledged", "draft", "urgent", "moderate", "pending" -> Brand.Warning
    "action required", "open", "critical", "severe malaria", "malaria death", "unusual cluster", "high" -> Brand.Danger
    else -> Brand.Info
}

// =====================================================================
// 1. District Review, Corrective Actions, Microplans & 5-Year Trends
// =====================================================================

private data class ReviewMicroplansBundle(
    val review: MonthlyReviewResponse,
    val actions: List<CorrectiveAction>,
    val microplans: List<PhcMicroplan>,
    val trends: SeasonalTrendsResponse,
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DistrictReviewMicroplansScreen(session: AuthSession, onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val district = session.scopeDistrict ?: "Alluri Sitharama Raju"
    var tab by remember { mutableIntStateOf(0) }
    var actionFilter by remember { mutableStateOf<String?>(null) }
    var showNewAction by remember { mutableStateOf(false) }
    var showNewMicroplan by remember { mutableStateOf(false) }
    var editingAction by remember { mutableStateOf<CorrectiveAction?>(null) }

    val res = rememberResource(district) {
        coroutineScope {
            val r = async { Api.monthlyReview(district) }
            val a = async { Api.correctiveActions(district = district) }
            val m = async { Api.microplans(district = district) }
            val t = async { Api.seasonalTrends(district) }
            ReviewMicroplansBundle(r.await(), a.await(), m.await(), t.await())
        }
    }

    ExtendedSubScaffold(
        title = "District Review & Microplans",
        subtitle = "12-Pt Sec. 8F Review · Actions · 5-Yr Trends",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
        floatingActionButton = {
            if (tab == 1 || tab == 2) {
                FloatingActionButton(
                    onClick = { if (tab == 1) showNewAction = true else showNewMicroplan = true },
                    containerColor = Brand.Navy,
                    contentColor = Color.White,
                ) {
                    Icon(Icons.Filled.Add, if (tab == 1) "Add corrective action" else "Add microplan")
                }
            }
        },
    ) { mod ->
        Column(mod) {
            TabRow(selectedTabIndex = tab) {
                Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("12-Pt Review", maxLines = 1) })
                Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Actions", maxLines = 1) })
                Tab(selected = tab == 2, onClick = { tab = 2 }, text = { Text("Microplans", maxLines = 1) })
            }
            PullToRefreshBox(res.refreshing, res.reload, Modifier.weight(1f)) {
                ResourceContent(res) { bundle ->
                    when (tab) {
                        0 -> MonthlyReviewTab(bundle.review)
                        1 -> CorrectiveActionsTab(
                            actions = bundle.actions,
                            statusFilter = actionFilter,
                            onFilter = { actionFilter = it },
                            onEdit = { editingAction = it },
                        )
                        else -> MicroplansTrendsTab(
                            microplans = bundle.microplans,
                            trends = bundle.trends,
                            onAdvanceStatus = { mp, next ->
                                scope.launch {
                                    try {
                                        Api.updateMicroplan(mp.id, PhcMicroplanUpdate(status = next))
                                        snackbar.showSnackbar("${mp.phc} marked $next")
                                        res.reload()
                                    } catch (e: Exception) {
                                        snackbar.showSnackbar(e.message ?: "Update failed")
                                    }
                                }
                            },
                        )
                    }
                }
            }
        }
    }

    if (showNewAction) {
        NewCorrectiveActionDialog(
            session = session,
            onDismiss = { showNewAction = false },
            onSubmit = { req ->
                showNewAction = false
                scope.launch {
                    try {
                        val created = Api.createCorrectiveAction(req)
                        snackbar.showSnackbar("Logged ${created.actionUid}")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to create action")
                    }
                }
            },
        )
    }

    editingAction?.let { act ->
        UpdateCorrectiveActionDialog(
            action = act,
            onDismiss = { editingAction = null },
            onSubmit = { status, notes ->
                editingAction = null
                scope.launch {
                    try {
                        Api.updateCorrectiveAction(act.id, CorrectiveActionUpdate(status = status, closureNotes = notes))
                        snackbar.showSnackbar("Updated ${act.actionUid} → $status")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Update failed")
                    }
                }
            },
        )
    }

    if (showNewMicroplan) {
        NewMicroplanDialog(
            session = session,
            onDismiss = { showNewMicroplan = false },
            onSubmit = { req ->
                showNewMicroplan = false
                scope.launch {
                    try {
                        val created = Api.createMicroplan(req)
                        snackbar.showSnackbar("Saved microplan ${created.microplanUid}")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to save microplan")
                    }
                }
            },
        )
    }
}

@Composable
private fun MonthlyReviewTab(review: MonthlyReviewResponse) {
    val onTrack = review.agendaItems.count { it.status == "On Track" }
    val needAction = review.agendaItems.count { it.status != "On Track" }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Banner(
                "${review.reviewPeriod} · ${review.mandateReference.ifBlank { "Sec. 8F Monthly District Review" }}",
                Brand.Navy,
                Icons.Filled.Assignment,
            )
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatCard("Agenda Pts", review.totalPoints.toString(), Icons.Filled.Assignment, Brand.Navy, Modifier.weight(1f))
                StatCard("On Track", onTrack.toString(), Icons.Filled.CheckCircle, Brand.Success, Modifier.weight(1f))
                StatCard("Attention", needAction.toString(), Icons.Filled.Warning, Brand.Warning, Modifier.weight(1f))
            }
        }
        items(review.agendaItems, key = { it.pointNumber }) { item ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        "${item.pointNumber}. ${item.title}",
                        style = MaterialTheme.typography.titleSmall,
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.weight(1f),
                    )
                    Spacer(Modifier.width(8.dp))
                    Pill(item.status, badgeColor(item.status), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                Text(item.metricSummary, style = MaterialTheme.typography.bodyMedium, color = Brand.Navy, fontWeight = FontWeight.Medium)
                if (item.actionRequired.isNotBlank()) {
                    Spacer(Modifier.height(4.dp))
                    Text("Action: ${item.actionRequired}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
    }
}

@Composable
private fun CorrectiveActionsTab(
    actions: List<CorrectiveAction>,
    statusFilter: String?,
    onFilter: (String?) -> Unit,
    onEdit: (CorrectiveAction) -> Unit,
) {
    val shown = actions.filter { statusFilter == null || it.status == statusFilter }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { FilterChip(statusFilter == null, { onFilter(null) }, { Text("All (${actions.size})") }) }
                items(Options.correctiveActionStatuses) { st ->
                    FilterChip(statusFilter == st, { onFilter(if (statusFilter == st) null else st) }, { Text(st) })
                }
            }
        }
        if (shown.isEmpty()) {
            item { EmptyView("No corrective actions", "Tap + to log a review observation and assign follow-up.", icon = Icons.Filled.Assignment) }
        }
        items(shown, key = { it.id }) { act ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("${act.phc} · ${act.block}", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text(act.actionUid, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Pill(act.status, badgeColor(act.status), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                Text(act.observation, style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(6.dp))
                InfoRow("Assigned to", act.assignedTo)
                if (act.dueDate.isNotBlank()) InfoRow("Due date", formatDate(act.dueDate))
                if (act.closureNotes.isNotBlank()) InfoRow("Closure notes", act.closureNotes)
                Spacer(Modifier.height(8.dp))
                OutlinedButton(onClick = { onEdit(act) }, modifier = Modifier.fillMaxWidth()) {
                    Text("Update status / closure notes")
                }
            }
        }
    }
}

@Composable
private fun MicroplansTrendsTab(
    microplans: List<PhcMicroplan>,
    trends: SeasonalTrendsResponse,
    onAdvanceStatus: (PhcMicroplan, String) -> Unit,
) {
    val surge = trends.monsoonSurgeSummary
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("5-Year ASR Reduction (2022–2026)", style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
                    Pill("-${trends.fiveYearReductionPct.clean()}%", Brand.Success, filled = true)
                }
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    trends.years.forEach { yr ->
                        val tot = trends.annualTotals[yr.toString()] ?: 0
                        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                            Text(tot.toString(), style = MaterialTheme.typography.titleSmall, color = Brand.Navy, fontWeight = FontWeight.Bold)
                            Text(yr.toString(), style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
                HorizontalDivider(Modifier.padding(vertical = 8.dp))
                InfoRow("Monsoon share", "${surge.monsoonSharePct.clean()}% (${surge.peakMonths.joinToString(", ")})")
                InfoRow("IRS Round-1", surge.irsRound1Window)
                InfoRow("IRS Round-2", surge.irsRound2Window)
                if (surge.advisory.isNotBlank()) {
                    Spacer(Modifier.height(4.dp))
                    Text(surge.advisory, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
        if (trends.highRiskForestFringeVillages.isNotEmpty()) {
            item { SectionTitle("High-Risk Forest-Fringe Villages", Modifier.padding(top = 4.dp)) }
            items(trends.highRiskForestFringeVillages) { v ->
                AppCard(Modifier.fillMaxWidth()) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("${v.village} (${v.block})", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                            Text("${v.phc} · ${v.dominantVector}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Pill("API ${v.apiPer1000.clean()}", Brand.Danger, filled = true)
                    }
                    Spacer(Modifier.height(4.dp))
                    Text(v.priorityAction, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
        item { SectionTitle("PHC Microplans (${microplans.size})", Modifier.padding(top = 4.dp)) }
        if (microplans.isEmpty()) {
            item { EmptyView("No PHC microplans", "Tap + to prepare a PHC/Sub-unit microplan.", icon = Icons.Filled.Timeline) }
        }
        items(microplans, key = { it.id }) { mp ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("${mp.phc} (${mp.block})", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${mp.microplanUid} · ${mp.subunit.ifBlank { "All Sub-units" }}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Pill(mp.status, badgeColor(mp.status), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                InfoRow("High-risk villages", "${mp.highRiskVillagesCount} (${mp.priorityVillages})")
                InfoRow("Monthly targets", "Fever ${mp.monthlyFeverTarget} · RDT ${mp.monthlyRdtTarget} · LLIN ${mp.llinTarget}")
                InfoRow("IRS windows", "R1 ${formatDate(mp.irsRound1Date)} · R2 ${formatDate(mp.irsRound2Date)}")
                if (mp.status != "Active") {
                    val nextStatus = if (mp.status == "Draft") "Approved" else "Active"
                    Spacer(Modifier.height(8.dp))
                    OutlinedButton(onClick = { onAdvanceStatus(mp, nextStatus) }, modifier = Modifier.fillMaxWidth()) {
                        Text("Mark $nextStatus")
                    }
                }
            }
        }
    }
}

@Composable
private fun NewCorrectiveActionDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (CorrectiveActionCreate) -> Unit,
) {
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var phc by remember { mutableStateOf("$block PHC") }
    var observation by remember { mutableStateOf("") }
    var assignedTo by remember { mutableStateOf("MO, $block PHC") }
    var dueDate by remember { mutableStateOf("2027-01-15") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("New Corrective Action") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Block", Options.asrBlocks, block, { block = it; phc = "$it PHC"; assignedTo = "MO, $it PHC" }, Modifier.fillMaxWidth())
                OutlinedTextField(phc, { phc = it }, label = { Text("PHC") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(observation, { observation = it }, label = { Text("Review Observation *") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(assignedTo, { assignedTo = it }, label = { Text("Assigned To *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(dueDate, { dueDate = it }, label = { Text("Due Date (YYYY-MM-DD)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        CorrectiveActionCreate(
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            phc = phc.trim(),
                            block = block,
                            observation = observation.trim(),
                            assignedTo = assignedTo.trim(),
                            dueDate = dueDate.trim().ifBlank { null },
                        ),
                    )
                },
                enabled = observation.trim().length >= 3 && assignedTo.trim().length >= 2,
            ) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun UpdateCorrectiveActionDialog(
    action: CorrectiveAction,
    onDismiss: () -> Unit,
    onSubmit: (String, String) -> Unit,
) {
    var status by remember { mutableStateOf(action.status) }
    var notes by remember { mutableStateOf(action.closureNotes) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Update ${action.actionUid}") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Status", Options.correctiveActionStatuses, status, { status = it }, Modifier.fillMaxWidth())
                OutlinedTextField(notes, { notes = it }, label = { Text("Closure / follow-up notes") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { Button(onClick = { onSubmit(status, notes.trim()) }) { Text("Update") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun NewMicroplanDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (PhcMicroplanCreate) -> Unit,
) {
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var phc by remember { mutableStateOf("$block PHC") }
    var subunit by remember { mutableStateOf("$block Sub-Unit") }
    var villages by remember { mutableStateOf("Chintalaveedhi, Lothugedda") }
    var hrCount by remember { mutableStateOf("5") }
    var feverTarget by remember { mutableStateOf("500") }
    var rdtTarget by remember { mutableStateOf("450") }
    var llinTarget by remember { mutableStateOf("1200") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("New PHC Microplan") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Block", Options.asrBlocks, block, { block = it; phc = "$it PHC"; subunit = "$it Sub-Unit" }, Modifier.fillMaxWidth())
                OutlinedTextField(phc, { phc = it }, label = { Text("PHC *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(subunit, { subunit = it }, label = { Text("Sub-Unit") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(villages, { villages = it }, label = { Text("Priority Villages (comma-separated)") }, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(hrCount, { hrCount = it }, label = { Text("HR Villages") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                    OutlinedTextField(llinTarget, { llinTarget = it }, label = { Text("LLIN Target") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(feverTarget, { feverTarget = it }, label = { Text("Fever/mo") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                    OutlinedTextField(rdtTarget, { rdtTarget = it }, label = { Text("RDT/mo") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                }
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        PhcMicroplanCreate(
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            phc = phc.trim(),
                            subunit = subunit.trim(),
                            block = block,
                            highRiskVillagesCount = hrCount.toIntOrNull() ?: 5,
                            priorityVillages = villages.trim(),
                            monthlyFeverTarget = feverTarget.toIntOrNull() ?: 500,
                            monthlyRdtTarget = rdtTarget.toIntOrNull() ?: 450,
                            llinTarget = llinTarget.toIntOrNull() ?: 1200,
                            preparedBy = session.userName,
                        ),
                    )
                },
                enabled = phc.trim().length >= 2,
            ) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

// =====================================================================
// 2. Field Ops & Alerts: Households/LLIN, Urgent Escalations, Cross-Notify
// =====================================================================

private data class FieldOpsBundle(
    val households: List<HouseholdRecord>,
    val hhSummary: HouseholdsSummaryResponse,
    val escalations: List<UrgentEscalation>,
    val crossNotes: List<CrossNotification>,
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FieldOpsAlertsScreen(session: AuthSession, initialTab: Int = 0, onBack: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val district = session.scopeDistrict ?: "Alluri Sitharama Raju"
    var tab by remember { mutableIntStateOf(initialTab.coerceIn(0, 2)) }
    var missedOnly by remember { mutableStateOf(false) }
    var severityFilter by remember { mutableStateOf<String?>(null) }
    var crossTypeFilter by remember { mutableStateOf<String?>(null) }
    var showNewHousehold by remember { mutableStateOf(false) }
    var showNewEscalation by remember { mutableStateOf(false) }
    var showNewCross by remember { mutableStateOf(false) }
    var editingEscalation by remember { mutableStateOf<UrgentEscalation?>(null) }

    val res = rememberResource(district) {
        coroutineScope {
            val h = async { Api.households(district = district) }
            val hs = async { Api.householdsSummary(district = district) }
            val e = async { Api.escalations(district = district) }
            val cn = async { Api.crossNotifications(district = district) }
            FieldOpsBundle(h.await(), hs.await(), e.await(), cn.await())
        }
    }

    ExtendedSubScaffold(
        title = "Field Ops & Urgent Alerts",
        subtitle = "Households/LLIN · Escalations · Cross-Notify",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
        floatingActionButton = {
            FloatingActionButton(
                onClick = {
                    when (tab) {
                        0 -> showNewHousehold = true
                        1 -> showNewEscalation = true
                        else -> showNewCross = true
                    }
                },
                containerColor = if (tab == 1) Brand.Danger else Brand.Navy,
                contentColor = Color.White,
            ) {
                Icon(Icons.Filled.Add, "Add record")
            }
        },
    ) { mod ->
        Column(mod) {
            TabRow(selectedTabIndex = tab) {
                Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("Households", maxLines = 1) })
                Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Escalations", maxLines = 1) })
                Tab(selected = tab == 2, onClick = { tab = 2 }, text = { Text("Cross-Notify", maxLines = 1) })
            }
            PullToRefreshBox(res.refreshing, res.reload, Modifier.weight(1f)) {
                ResourceContent(res) { bundle ->
                    when (tab) {
                        0 -> HouseholdsTab(
                            households = bundle.households,
                            summary = bundle.hhSummary,
                            missedOnly = missedOnly,
                            onToggleMissed = { missedOnly = it },
                            onVerifyLlin = { hh ->
                                scope.launch {
                                    try {
                                        Api.updateHousehold(hh.id, HouseholdUpdate(llinSleepingVerified = true, missedHabitation = false))
                                        snackbar.showSnackbar("Verified evening LLIN use for ${hh.headOfHousehold}")
                                        res.reload()
                                    } catch (e: Exception) {
                                        snackbar.showSnackbar(e.message ?: "Update failed")
                                    }
                                }
                            },
                        )
                        1 -> EscalationsTab(
                            escalations = bundle.escalations,
                            severityFilter = severityFilter,
                            onFilter = { severityFilter = it },
                            onEdit = { editingEscalation = it },
                        )
                        else -> CrossNotificationsTab(
                            items = bundle.crossNotes,
                            typeFilter = crossTypeFilter,
                            onFilter = { crossTypeFilter = it },
                            onUpdateStatus = { cn, nextStatus ->
                                scope.launch {
                                    try {
                                        Api.updateCrossNotification(cn.id, CrossNotificationUpdate(status = nextStatus))
                                        snackbar.showSnackbar("${cn.notificationUid} marked $nextStatus")
                                        res.reload()
                                    } catch (e: Exception) {
                                        snackbar.showSnackbar(e.message ?: "Update failed")
                                    }
                                }
                            },
                        )
                    }
                }
            }
        }
    }

    if (showNewHousehold) {
        NewHouseholdDialog(
            session = session,
            onDismiss = { showNewHousehold = false },
            onSubmit = { req ->
                showNewHousehold = false
                scope.launch {
                    try {
                        val created = Api.createHousehold(req)
                        snackbar.showSnackbar("Logged ${created.householdUid} (${created.habitation})")
                        res.reload()
                    } catch (e: ApiException) {
                        OfflineSyncQueue.enqueueObject(
                            context = context,
                            entityType = "household",
                            payloadObj = req,
                            label = "Household · ${req.headOfHousehold} (${req.habitation})",
                        )
                        val count = OfflineSyncQueue.pendingCount(context)
                        snackbar.showSnackbar("Offline — saved household survey to Sync Queue ($count pending)")
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to save household")
                    }
                }
            },
        )
    }

    if (showNewEscalation) {
        NewEscalationDialog(
            session = session,
            onDismiss = { showNewEscalation = false },
            onSubmit = { req ->
                showNewEscalation = false
                scope.launch {
                    try {
                        val created = Api.createEscalation(req)
                        snackbar.showSnackbar("Escalated ${created.escalationUid} to ${created.escalatedTo}")
                        res.reload()
                    } catch (e: ApiException) {
                        OfflineSyncQueue.enqueueObject(
                            context = context,
                            entityType = "escalation",
                            payloadObj = req,
                            label = "${req.severity} · ${req.patientName.ifBlank { req.village }}",
                        )
                        val count = OfflineSyncQueue.pendingCount(context)
                        snackbar.showSnackbar("Offline — saved urgent escalation to Sync Queue ($count pending)")
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to escalate")
                    }
                }
            },
        )
    }

    editingEscalation?.let { esc ->
        UpdateEscalationDialog(
            escalation = esc,
            onDismiss = { editingEscalation = null },
            onSubmit = { status, findings, referral ->
                editingEscalation = null
                scope.launch {
                    try {
                        Api.updateEscalation(
                            esc.id,
                            UrgentEscalationUpdate(status = status, auditFindings = findings, referralFacility = referral),
                        )
                        snackbar.showSnackbar("Updated ${esc.escalationUid} → $status")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Update failed")
                    }
                }
            },
        )
    }

    if (showNewCross) {
        NewCrossNotificationDialog(
            session = session,
            onDismiss = { showNewCross = false },
            onSubmit = { req ->
                showNewCross = false
                scope.launch {
                    try {
                        val created = Api.createCrossNotification(req)
                        snackbar.showSnackbar("Logged ${created.notificationUid}")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to save report")
                    }
                }
            },
        )
    }
}

@Composable
private fun HouseholdsTab(
    households: List<HouseholdRecord>,
    summary: HouseholdsSummaryResponse,
    missedOnly: Boolean,
    onToggleMissed: (Boolean) -> Unit,
    onVerifyLlin: (HouseholdRecord) -> Unit,
) {
    val shown = if (missedOnly) households.filter { it.missedHabitation } else households
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatCard("ACD Coverage", "${summary.fortnightlyCoveragePct.clean()}%", Icons.Filled.HomeWork, Brand.Navy, Modifier.weight(1f), caption = "${summary.surveyedHouseholds}/${summary.totalHouseholds} HH")
                StatCard("LLIN Sleeping", "${summary.actualLlinSleepingPct.clean()}%", Icons.Filled.Bed, Brand.Teal, Modifier.weight(1f), caption = "${summary.totalLlinDistributed} nets")
            }
        }
        if (summary.missedHabitationsCount > 0) {
            item {
                Banner(
                    "${summary.missedHabitationsCount} missed habitation${if (summary.missedHabitationsCount > 1) "s" else ""} flagged for mobile fever team mop-up.",
                    Brand.Danger,
                    Icons.Filled.Warning,
                ) { onToggleMissed(!missedOnly) }
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(!missedOnly, { onToggleMissed(false) }, { Text("All (${households.size})") })
                FilterChip(missedOnly, { onToggleMissed(true) }, { Text("Missed Only (${summary.missedHabitationsCount})") })
            }
        }
        if (shown.isEmpty()) {
            item { EmptyView("No household records", "Tap + to log a fortnightly household survey.", icon = Icons.Filled.HomeWork) }
        }
        items(shown, key = { it.id }) { hh ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("${hh.headOfHousehold} · ${hh.habitation}", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${hh.village}, ${hh.block} · ${hh.householdUid}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (hh.missedHabitation) {
                        Pill("Missed", Brand.Danger, filled = true)
                    } else {
                        Pill(if (hh.llinSleepingVerified) "LLIN Verified" else "Unverified", if (hh.llinSleepingVerified) Brand.Success else Brand.Warning, filled = true)
                    }
                }
                Spacer(Modifier.height(6.dp))
                InfoRow("Members / Nets", "${hh.membersCount} members · ${hh.llinDistributed} LLINs · Fever: ${hh.feverCasesFound}")
                if (hh.lastFortnightlySurveyDate.isNotBlank()) InfoRow("Last ACD", formatDate(hh.lastFortnightlySurveyDate))
                if (!hh.llinSleepingVerified || hh.missedHabitation) {
                    Spacer(Modifier.height(8.dp))
                    OutlinedButton(onClick = { onVerifyLlin(hh) }, modifier = Modifier.fillMaxWidth()) {
                        Text("Verify evening LLIN use & mark surveyed")
                    }
                }
            }
        }
    }
}

@Composable
private fun EscalationsTab(
    escalations: List<UrgentEscalation>,
    severityFilter: String?,
    onFilter: (String?) -> Unit,
    onEdit: (UrgentEscalation) -> Unit,
) {
    val shown = escalations.filter { severityFilter == null || it.severity == severityFilter }
    val openCount = escalations.count { it.status != "Resolved" }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        if (openCount > 0) {
            item {
                Banner(
                    "$openCount active urgent escalation${if (openCount > 1) "s" else ""} requiring 48h audit / referral verification.",
                    Brand.Danger,
                    Icons.Filled.NotificationsActive,
                )
            }
        }
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { FilterChip(severityFilter == null, { onFilter(null) }, { Text("All (${escalations.size})") }) }
                items(Options.escalationSeverities) { sev ->
                    FilterChip(severityFilter == sev, { onFilter(if (severityFilter == sev) null else sev) }, { Text(sev) })
                }
            }
        }
        if (shown.isEmpty()) {
            item { EmptyView("No urgent escalations", "Tap + to report severe malaria, death audit, or unusual cluster.", icon = Icons.Filled.LocalHospital) }
        }
        items(shown, key = { it.id }) { esc ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("${esc.severity} · ${esc.patientName.ifBlank { esc.village }}", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${esc.escalationUid} · ${esc.phc} (${esc.block})", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Pill(esc.status, badgeColor(esc.status), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                if (esc.dangerSigns.isNotBlank()) InfoRow("Danger signs", esc.dangerSigns)
                InfoRow("Escalated to", esc.escalatedTo)
                if (esc.referralFacility.isNotBlank()) InfoRow("Referral", esc.referralFacility)
                if (esc.auditFindings.isNotBlank()) InfoRow("Audit findings", esc.auditFindings)
                if (esc.status != "Resolved") {
                    Spacer(Modifier.height(8.dp))
                    OutlinedButton(onClick = { onEdit(esc) }, modifier = Modifier.fillMaxWidth()) {
                        Text("Update status / audit findings")
                    }
                }
            }
        }
    }
}

@Composable
private fun CrossNotificationsTab(
    items: List<CrossNotification>,
    typeFilter: String?,
    onFilter: (String?) -> Unit,
    onUpdateStatus: (CrossNotification, String) -> Unit,
) {
    val shown = items.filter { typeFilter == null || it.recordType == typeFilter }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { FilterChip(typeFilter == null, { onFilter(null) }, { Text("All (${items.size})") }) }
                items(Options.crossNotificationTypes) { t ->
                    FilterChip(typeFilter == t, { onFilter(if (typeFilter == t) null else t) }, { Text(t) })
                }
            }
        }
        if (shown.isEmpty()) {
            item { EmptyView("No cross-notifications", "Tap + to log a migrant cross-notification or private clinic report.", icon = Icons.Filled.SwapHoriz) }
        }
        items(shown, key = { it.id }) { cn ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("${cn.patientName} (${cn.species})", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${cn.notificationUid} · ${cn.recordType}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Pill(cn.status, badgeColor(cn.status), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                InfoRow("Source / Clinic", cn.facilityOrSource)
                if (cn.originDistrictOrState.isNotBlank()) InfoRow("Origin", cn.originDistrictOrState)
                InfoRow("Current location", "${cn.village.ifBlank { "—" }}, ${cn.currentBlock} · ${cn.testType}")
                if (cn.notes.isNotBlank()) InfoRow("Notes", cn.notes)
                if (cn.status != "Notified") {
                    val next = if (cn.status == "Pending") "Verified" else "Notified"
                    Spacer(Modifier.height(8.dp))
                    OutlinedButton(onClick = { onUpdateStatus(cn, next) }, modifier = Modifier.fillMaxWidth()) {
                        Text("Mark $next")
                    }
                }
            }
        }
    }
}

@Composable
private fun NewHouseholdDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (HouseholdCreate) -> Unit,
) {
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var village by remember { mutableStateOf("Chintalaveedhi") }
    var habitation by remember { mutableStateOf("Main Hamlet") }
    var head by remember { mutableStateOf("") }
    var members by remember { mutableStateOf("4") }
    var llins by remember { mutableStateOf("2") }
    var feverFound by remember { mutableStateOf("0") }
    var llinVerified by remember { mutableStateOf(true) }
    var missed by remember { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Fortnightly Household Survey") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Block", Options.asrBlocks, block, { block = it }, Modifier.fillMaxWidth())
                OutlinedTextField(village, { village = it }, label = { Text("Village *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(habitation, { habitation = it }, label = { Text("Habitation / Hamlet *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(head, { head = it }, label = { Text("Head of Household *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(members, { members = it }, label = { Text("Members") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                    OutlinedTextField(llins, { llins = it }, label = { Text("LLINs") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                    OutlinedTextField(feverFound, { feverFound = it }, label = { Text("Fever") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                }
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                    Text("Evening LLIN sleeping verified", modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
                    Switch(checked = llinVerified, onCheckedChange = { llinVerified = it })
                }
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                    Text("Flag as Missed Habitation", modifier = Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium)
                    Switch(checked = missed, onCheckedChange = { missed = it })
                }
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        HouseholdCreate(
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            block = block,
                            village = village.trim(),
                            habitation = habitation.trim(),
                            headOfHousehold = head.trim(),
                            membersCount = members.toIntOrNull() ?: 4,
                            llinDistributed = llins.toIntOrNull() ?: 2,
                            llinSleepingVerified = llinVerified,
                            feverCasesFound = feverFound.toIntOrNull() ?: 0,
                            missedHabitation = missed,
                            surveyedBy = session.userName,
                        ),
                    )
                },
                enabled = head.trim().length >= 2 && village.trim().length >= 2 && habitation.trim().length >= 2,
            ) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun NewEscalationDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (UrgentEscalationCreate) -> Unit,
) {
    var severity by remember { mutableStateOf(Options.escalationSeverities.first()) }
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var phc by remember { mutableStateOf("$block PHC") }
    var village by remember { mutableStateOf("") }
    var patientName by remember { mutableStateOf("") }
    var dangerSigns by remember { mutableStateOf("") }
    var escalatedTo by remember { mutableStateOf("DMO") }
    var referral by remember { mutableStateOf("Area Hospital Paderu") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Urgent Escalation / Audit") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Severity", Options.escalationSeverities, severity, { severity = it }, Modifier.fillMaxWidth())
                DropdownField("Block", Options.asrBlocks, block, { block = it; phc = "$it PHC" }, Modifier.fillMaxWidth())
                OutlinedTextField(phc, { phc = it }, label = { Text("PHC") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(village, { village = it }, label = { Text("Village / Habitation") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(patientName, { patientName = it }, label = { Text("Patient Name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(dangerSigns, { dangerSigns = it }, label = { Text("Danger Signs / Cluster Details *") }, minLines = 2, modifier = Modifier.fillMaxWidth())
                DropdownField("Escalate To", Options.escalationTargets, escalatedTo, { escalatedTo = it }, Modifier.fillMaxWidth())
                OutlinedTextField(referral, { referral = it }, label = { Text("Referral Facility") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        UrgentEscalationCreate(
                            severity = severity,
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            block = block,
                            phc = phc.trim(),
                            village = village.trim(),
                            patientName = patientName.trim(),
                            dangerSigns = dangerSigns.trim(),
                            reportedBy = session.userName,
                            escalatedTo = escalatedTo,
                            referralFacility = referral.trim(),
                        ),
                    )
                },
                enabled = dangerSigns.trim().length >= 3,
            ) { Text("Escalate") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun UpdateEscalationDialog(
    escalation: UrgentEscalation,
    onDismiss: () -> Unit,
    onSubmit: (String, String, String) -> Unit,
) {
    var status by remember { mutableStateOf(escalation.status) }
    var findings by remember { mutableStateOf(escalation.auditFindings) }
    var referral by remember { mutableStateOf(escalation.referralFacility) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Audit ${escalation.escalationUid}") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Status", Options.escalationStatuses, status, { status = it }, Modifier.fillMaxWidth())
                OutlinedTextField(referral, { referral = it }, label = { Text("Referral Facility") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(findings, { findings = it }, label = { Text("Severe / Death Audit Findings") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { Button(onClick = { onSubmit(status, findings.trim(), referral.trim()) }) { Text("Save") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun NewCrossNotificationDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (CrossNotificationCreate) -> Unit,
) {
    var recordType by remember { mutableStateOf(Options.crossNotificationTypes.first()) }
    var facility by remember { mutableStateOf("") }
    var origin by remember { mutableStateOf("Koraput, Odisha") }
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var village by remember { mutableStateOf("") }
    var patient by remember { mutableStateOf("") }
    var species by remember { mutableStateOf("P. falciparum") }
    var notes by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Cross-Notification / Private Clinic") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Record Type", Options.crossNotificationTypes, recordType, { recordType = it }, Modifier.fillMaxWidth())
                OutlinedTextField(facility, { facility = it }, label = { Text("Private Clinic / Source *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(origin, { origin = it }, label = { Text("Origin District / State") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                DropdownField("Current Block", Options.asrBlocks, block, { block = it }, Modifier.fillMaxWidth())
                OutlinedTextField(village, { village = it }, label = { Text("Village") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(patient, { patient = it }, label = { Text("Patient Name *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                DropdownField("Species", listOf("P. falciparum", "P. vivax", "Mixed"), species, { species = it }, Modifier.fillMaxWidth())
                OutlinedTextField(notes, { notes = it }, label = { Text("Notes") }, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        CrossNotificationCreate(
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            recordType = recordType,
                            facilityOrSource = facility.trim(),
                            originDistrictOrState = origin.trim(),
                            currentBlock = block,
                            village = village.trim(),
                            patientName = patient.trim(),
                            species = species,
                            reportedBy = session.userName,
                            notes = notes.trim(),
                        ),
                    )
                },
                enabled = facility.trim().length >= 2 && patient.trim().length >= 2,
            ) { Text("Submit") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

// =====================================================================
// 3. Entomology, Extended Indents & Bilingual EN/TE Training Hub
// =====================================================================

private data class EntoIndentTrainBundle(
    val sites: List<EntomologySite>,
    val indents: List<LogisticsIndent>,
    val training: TrainingHubResponse,
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun EntomologyIndentsTrainingScreen(session: AuthSession, initialTab: Int = 0, onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }
    val district = session.scopeDistrict ?: "Alluri Sitharama Raju"
    var tab by remember { mutableIntStateOf(initialTab.coerceIn(0, 2)) }
    var teluguMode by remember { mutableStateOf(false) }
    var indentCategoryFilter by remember { mutableStateOf<String?>(null) }
    var showNewSite by remember { mutableStateOf(false) }
    var showNewIndent by remember { mutableStateOf(false) }
    var quizModule by remember { mutableStateOf<TrainingModule?>(null) }

    val res = rememberResource(district) {
        coroutineScope {
            val s = async { Api.entomology(district = district) }
            val i = async { Api.indents(district = district) }
            val t = async { Api.training() }
            EntoIndentTrainBundle(s.await(), i.await(), t.await())
        }
    }

    ExtendedSubScaffold(
        title = "Entomology, Indents & Training",
        subtitle = "Larval Sites · PPE/Manpower · EN/TE Hub",
        onBack = onBack,
        snackbarHostState = snackbar,
        onRefresh = res.reload,
        floatingActionButton = {
            if (tab == 0 || tab == 1) {
                FloatingActionButton(
                    onClick = { if (tab == 0) showNewSite = true else showNewIndent = true },
                    containerColor = Brand.Navy,
                    contentColor = Color.White,
                ) {
                    Icon(Icons.Filled.Add, if (tab == 0) "Map breeding site" else "Raise indent")
                }
            }
        },
    ) { mod ->
        Column(mod) {
            TabRow(selectedTabIndex = tab) {
                Tab(selected = tab == 0, onClick = { tab = 0 }, text = { Text("Entomology", maxLines = 1) })
                Tab(selected = tab == 1, onClick = { tab = 1 }, text = { Text("Indents", maxLines = 1) })
                Tab(selected = tab == 2, onClick = { tab = 2 }, text = { Text("Training", maxLines = 1) })
            }
            PullToRefreshBox(res.refreshing, res.reload, Modifier.weight(1f)) {
                ResourceContent(res) { bundle ->
                    when (tab) {
                        0 -> EntomologyTab(
                            sites = bundle.sites,
                            onTreat = { site, intervention, status ->
                                scope.launch {
                                    try {
                                        Api.updateEntomologySite(
                                            site.id,
                                            EntomologySiteUpdate(intervention = intervention, status = status),
                                        )
                                        snackbar.showSnackbar("${site.siteUid} updated: $intervention ($status)")
                                        res.reload()
                                    } catch (e: Exception) {
                                        snackbar.showSnackbar(e.message ?: "Update failed")
                                    }
                                }
                            },
                        )
                        1 -> IndentsTab(
                            indents = bundle.indents,
                            categoryFilter = indentCategoryFilter,
                            onFilter = { indentCategoryFilter = it },
                            onAdvanceStatus = { ind, next ->
                                scope.launch {
                                    try {
                                        Api.updateIndent(ind.id, LogisticsIndentUpdate(status = next))
                                        snackbar.showSnackbar("${ind.indentUid} marked $next")
                                        res.reload()
                                    } catch (e: Exception) {
                                        snackbar.showSnackbar(e.message ?: "Update failed")
                                    }
                                }
                            },
                        )
                        else -> TrainingHubTab(
                            hub = bundle.training,
                            teluguMode = teluguMode,
                            onToggleLang = { teluguMode = it },
                            onStartQuiz = { quizModule = it },
                        )
                    }
                }
            }
        }
    }

    if (showNewSite) {
        NewEntomologySiteDialog(
            session = session,
            onDismiss = { showNewSite = false },
            onSubmit = { req ->
                showNewSite = false
                scope.launch {
                    try {
                        val created = Api.createEntomologySite(req)
                        snackbar.showSnackbar("Mapped ${created.siteUid} (${created.habitatType})")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to map site")
                    }
                }
            },
        )
    }

    if (showNewIndent) {
        NewIndentDialog(
            session = session,
            onDismiss = { showNewIndent = false },
            onSubmit = { req ->
                showNewIndent = false
                scope.launch {
                    try {
                        val created = Api.createIndent(req)
                        snackbar.showSnackbar("Raised ${created.indentUid} → ${created.escalatedTo}")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to raise indent")
                    }
                }
            },
        )
    }

    quizModule?.let { modItem ->
        CompleteTrainingDialog(
            module = modItem,
            session = session,
            teluguMode = teluguMode,
            onDismiss = { quizModule = null },
            onSubmit = { scorePct ->
                quizModule = null
                scope.launch {
                    try {
                        val comp = Api.completeTraining(
                            TrainingCompletionCreate(
                                staffName = session.userName,
                                role = session.role,
                                block = session.block.takeIf { it in Options.asrBlocks } ?: "Paderu",
                                district = district,
                                moduleCode = modItem.moduleCode,
                                quizScorePct = scorePct,
                            ),
                        )
                        val cert = if (comp.certified) "CERTIFIED ✓" else "Score recorded (need >=70%)"
                        snackbar.showSnackbar("${comp.completionUid}: ${comp.quizScorePct.clean()}% · $cert")
                        res.reload()
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Failed to record completion")
                    }
                }
            },
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun EntomologyTab(
    sites: List<EntomologySite>,
    onTreat: (EntomologySite, String, String) -> Unit,
) {
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        if (sites.isEmpty()) {
            item { EmptyView("No larval breeding sites", "Tap + to map a hill stream, check dam, or stagnant pool.", icon = Icons.Filled.BugReport) }
        }
        items(sites, key = { it.id }) { site ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("${site.village} (${site.block})", style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${site.siteUid} · ${site.habitatType}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Pill(site.status, badgeColor(site.status), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Pill(site.vectorSpecies, Brand.Navy)
                    Pill("Density: ${site.larvalDensity}", badgeColor(site.larvalDensity))
                    Pill(site.intervention, Brand.Teal)
                }
                Spacer(Modifier.height(6.dp))
                if (site.insecticideSusceptibility.isNotBlank()) InfoRow("Susceptibility", site.insecticideSusceptibility)
                if (site.status != "Cleared") {
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(
                            onClick = { onTreat(site, "Temephos Larvicide", "Treated") },
                            modifier = Modifier.weight(1f),
                        ) { Text("Temephos", maxLines = 1) }
                        OutlinedButton(
                            onClick = { onTreat(site, "Gambusia Fish", "Treated") },
                            modifier = Modifier.weight(1f),
                        ) { Text("Gambusia", maxLines = 1) }
                        Button(
                            onClick = { onTreat(site, site.intervention, "Cleared") },
                            modifier = Modifier.weight(1f),
                        ) { Text("Cleared", maxLines = 1) }
                    }
                }
            }
        }
    }
}

@Composable
private fun IndentsTab(
    indents: List<LogisticsIndent>,
    categoryFilter: String?,
    onFilter: (String?) -> Unit,
    onAdvanceStatus: (LogisticsIndent, String) -> Unit,
) {
    val shown = indents.filter { categoryFilter == null || it.category == categoryFilter }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { FilterChip(categoryFilter == null, { onFilter(null) }, { Text("All (${indents.size})") }) }
                items(Options.indentCategories) { cat ->
                    FilterChip(categoryFilter == cat, { onFilter(if (categoryFilter == cat) null else cat) }, { Text(cat) })
                }
            }
        }
        if (shown.isEmpty()) {
            item { EmptyView("No indents found", "Tap + to raise an IRS, PPE, IEC, Lab, or Manpower indent.", icon = Icons.Filled.Inventory) }
        }
        items(shown, key = { it.id }) { ind ->
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(ind.itemName, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${ind.indentUid} · ${ind.category}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    Pill(ind.urgency, badgeColor(ind.urgency), filled = true)
                }
                Spacer(Modifier.height(6.dp))
                InfoRow("PHC / Block", "${ind.phc}, ${ind.block}")
                InfoRow("Quantity", "Current ${ind.currentQty} / Required ${ind.requiredQty}")
                InfoRow("Status & Target", "${ind.status} · Escalated to ${ind.escalatedTo}")
                if (ind.remarks.isNotBlank()) InfoRow("Remarks", ind.remarks)
                if (ind.status != "Dispatched") {
                    val next = if (ind.status == "Pending") "Approved" else "Dispatched"
                    Spacer(Modifier.height(8.dp))
                    OutlinedButton(onClick = { onAdvanceStatus(ind, next) }, modifier = Modifier.fillMaxWidth()) {
                        Text("Mark $next")
                    }
                }
            }
        }
    }
}

@Composable
private fun TrainingHubTab(
    hub: TrainingHubResponse,
    teluguMode: Boolean,
    onToggleLang: (Boolean) -> Unit,
    onStartQuiz: (TrainingModule) -> Unit,
) {
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 88.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatCard("Modules", hub.summary.totalModules.toString(), Icons.Filled.School, Brand.Navy, Modifier.weight(1f))
                StatCard("Certified", hub.summary.certifiedCount.toString(), Icons.Filled.CheckCircle, Brand.Success, Modifier.weight(1f), caption = ">=${hub.summary.passingThresholdPct.clean()}%")
                StatCard("Avg Score", "${hub.summary.averageQuizScorePct.clean()}%", Icons.Filled.Translate, Brand.Teal, Modifier.weight(1f))
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                FilterChip(!teluguMode, { onToggleLang(false) }, { Text("English") })
                FilterChip(teluguMode, { onToggleLang(true) }, { Text("తెలుగు (Telugu)") })
            }
        }
        items(hub.modules, key = { it.id }) { mod ->
            val title = if (teluguMode && mod.titleTe.isNotBlank()) mod.titleTe else mod.titleEn
            val summaryText = if (teluguMode && mod.summaryTe.isNotBlank()) mod.summaryTe else mod.summaryEn
            val points = if (teluguMode && mod.keyPointsTe.isNotBlank()) mod.keyPointsTe else mod.keyPointsEn
            AppCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(title, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.SemiBold)
                        Text("${mod.moduleCode} · ${mod.durationMins} mins · ${mod.targetRoles.uppercase()}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                Spacer(Modifier.height(6.dp))
                Text(summaryText, style = MaterialTheme.typography.bodySmall)
                if (points.isNotBlank()) {
                    Spacer(Modifier.height(6.dp))
                    Text(points, style = MaterialTheme.typography.bodySmall, color = Brand.Navy)
                }
                if (mod.guidelineRef.isNotBlank()) {
                    Spacer(Modifier.height(4.dp))
                    Text("Ref: ${mod.guidelineRef}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Spacer(Modifier.height(8.dp))
                Button(onClick = { onStartQuiz(mod) }, modifier = Modifier.fillMaxWidth()) {
                    Text(if (teluguMode) "క్విజ్ పూర్తి చేసి సర్టిఫికెట్ పొందండి" else "Complete Refresher & Record Score")
                }
            }
        }
        if (hub.completions.isNotEmpty()) {
            item { SectionTitle("Recent Certifications (${hub.completions.size})", Modifier.padding(top = 4.dp)) }
            items(hub.completions.take(10), key = { it.id }) { c ->
                AppCard(Modifier.fillMaxWidth()) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("${c.staffName} (${c.role.uppercase()})", style = MaterialTheme.typography.titleSmall)
                            Text("${c.moduleCode} · ${c.block} · ${formatDate(c.completedAt)}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Pill(
                            "${c.quizScorePct.clean()}% ${if (c.certified) "✓" else ""}",
                            if (c.certified) Brand.Success else Brand.Warning,
                            filled = true,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun NewEntomologySiteDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (EntomologySiteCreate) -> Unit,
) {
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var village by remember { mutableStateOf("Chintalaveedhi") }
    var habitat by remember { mutableStateOf(Options.habitatTypes.first()) }
    var vector by remember { mutableStateOf(Options.vectorSpecies.first()) }
    var density by remember { mutableStateOf("Moderate") }
    var intervention by remember { mutableStateOf("Pending") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Map Larval Breeding Site") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Block", Options.asrBlocks, block, { block = it }, Modifier.fillMaxWidth())
                OutlinedTextField(village, { village = it }, label = { Text("Village *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                DropdownField("Habitat Type", Options.habitatTypes, habitat, { habitat = it }, Modifier.fillMaxWidth())
                DropdownField("Vector Species", Options.vectorSpecies, vector, { vector = it }, Modifier.fillMaxWidth())
                DropdownField("Larval Density", Options.larvalDensities, density, { density = it }, Modifier.fillMaxWidth())
                DropdownField("Intervention", Options.larvalInterventions, intervention, { intervention = it }, Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        EntomologySiteCreate(
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            village = village.trim(),
                            block = block,
                            habitatType = habitat,
                            vectorSpecies = vector,
                            larvalDensity = density,
                            intervention = intervention,
                            surveyedBy = session.userName,
                        ),
                    )
                },
                enabled = village.trim().length >= 2,
            ) { Text("Save") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun NewIndentDialog(
    session: AuthSession,
    onDismiss: () -> Unit,
    onSubmit: (LogisticsIndentCreate) -> Unit,
) {
    var category by remember { mutableStateOf(Options.indentCategories.first()) }
    var itemName by remember { mutableStateOf("") }
    var block by remember { mutableStateOf(session.block.takeIf { it in Options.asrBlocks } ?: Options.asrBlocks.first()) }
    var phc by remember { mutableStateOf("$block PHC") }
    var currentQty by remember { mutableStateOf("0") }
    var requiredQty by remember { mutableStateOf("50") }
    var urgency by remember { mutableStateOf("Urgent") }
    var escalatedTo by remember { mutableStateOf("DMO") }
    var remarks by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Raise Logistics / Manpower Indent") },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                DropdownField("Category", Options.indentCategories, category, { category = it }, Modifier.fillMaxWidth())
                OutlinedTextField(itemName, { itemName = it }, label = { Text("Item / Vacancy Name *") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                DropdownField("Block", Options.asrBlocks, block, { block = it; phc = "$it PHC" }, Modifier.fillMaxWidth())
                OutlinedTextField(phc, { phc = it }, label = { Text("PHC") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(currentQty, { currentQty = it }, label = { Text("Current") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                    OutlinedTextField(requiredQty, { requiredQty = it }, label = { Text("Required") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.weight(1f))
                }
                DropdownField("Urgency", Options.indentUrgencies, urgency, { urgency = it }, Modifier.fillMaxWidth())
                DropdownField("Escalate To", Options.escalationTargets, escalatedTo, { escalatedTo = it }, Modifier.fillMaxWidth())
                OutlinedTextField(remarks, { remarks = it }, label = { Text("Remarks") }, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSubmit(
                        LogisticsIndentCreate(
                            district = session.scopeDistrict ?: "Alluri Sitharama Raju",
                            category = category,
                            itemName = itemName.trim(),
                            phc = phc.trim(),
                            block = block,
                            currentQty = currentQty.toIntOrNull() ?: 0,
                            requiredQty = requiredQty.toIntOrNull() ?: 1,
                            urgency = urgency,
                            escalatedTo = escalatedTo,
                            remarks = remarks.trim(),
                        ),
                    )
                },
                enabled = itemName.trim().length >= 2,
            ) { Text("Submit") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun CompleteTrainingDialog(
    module: TrainingModule,
    session: AuthSession,
    teluguMode: Boolean,
    onDismiss: () -> Unit,
    onSubmit: (Double) -> Unit,
) {
    var scoreText by remember { mutableStateOf("85") }
    val title = if (teluguMode && module.titleTe.isNotBlank()) module.titleTe else module.titleEn
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title, maxLines = 2) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Staff: ${session.userName} (${session.role.uppercase()})", style = MaterialTheme.typography.bodySmall)
                Text("Passing threshold: 70% for NCVBDC 2025 Refresher Certificate.", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                OutlinedTextField(
                    value = scoreText,
                    onValueChange = { scoreText = it },
                    label = { Text("Quiz Score (%)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        },
        confirmButton = {
            val score = scoreText.toDoubleOrNull()?.coerceIn(0.0, 100.0)
            Button(onClick = { if (score != null) onSubmit(score) }, enabled = score != null) {
                Text("Submit Score")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
