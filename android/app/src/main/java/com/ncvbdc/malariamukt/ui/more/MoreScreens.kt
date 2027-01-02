package com.ncvbdc.malariamukt.ui.more

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Assignment
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material.icons.filled.BugReport
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.CloudSync
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.FactCheck
import androidx.compose.material.icons.filled.HomeWork
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Inventory2
import androidx.compose.material.icons.filled.Leaderboard
import androidx.compose.material.icons.filled.LightMode
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.Biotech
import androidx.compose.material.icons.filled.GraphicEq
import androidx.compose.material.icons.filled.Medication
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.PestControl
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.Science
import androidx.compose.material.icons.filled.SmartToy
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material.icons.filled.Translate
import androidx.compose.material.icons.filled.Vaccines
import androidx.compose.material.icons.filled.VerifiedUser
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ListItem
import androidx.compose.material3.ListItemDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SuggestionChip
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.ncvbdc.malariamukt.AppViewModel
import com.ncvbdc.malariamukt.BuildConfig
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.ChatResponse
import com.ncvbdc.malariamukt.data.ClientAction
import com.ncvbdc.malariamukt.data.DiseaseInfo
import com.ncvbdc.malariamukt.data.IhipSummary
import com.ncvbdc.malariamukt.data.IntegrationLog
import com.ncvbdc.malariamukt.data.MalariaCase
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.PrescriptionGuidance
import com.ncvbdc.malariamukt.data.RiskMetrics
import com.ncvbdc.malariamukt.data.StockItem
import com.ncvbdc.malariamukt.i18n.LanguageCatalog
import com.ncvbdc.malariamukt.i18n.LocalLangCode
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.Routes
import com.ncvbdc.malariamukt.ui.cases.IntegrationLogRow
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Avatar
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.GradientHeader
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.InfoRow
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ProgressBar
import com.ncvbdc.malariamukt.ui.components.ResourceContent
import com.ncvbdc.malariamukt.ui.components.SectionTitle
import com.ncvbdc.malariamukt.ui.components.StatCard
import com.ncvbdc.malariamukt.ui.components.TypingDots
import com.ncvbdc.malariamukt.ui.components.clean
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.riskColor
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.statusColor
import com.ncvbdc.malariamukt.ui.login.roleColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.TextSanitizer
import com.ncvbdc.malariamukt.util.VoiceAssistantManager
import com.ncvbdc.malariamukt.util.VoiceState
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch

// =====================================================================
// More / Profile
// =====================================================================

@Composable
fun MoreScreen(
    vm: AppViewModel,
    session: AuthSession,
    onNavigate: (String) -> Unit,
    onOpenLanguage: () -> Unit = {},
    onOpenTheme: () -> Unit = {},
    onBack: (() -> Unit)? = null,
) {
    var confirmLogout by remember { mutableStateOf(false) }
    val color = roleColor(session.role)
    val str = LocalStrings.current
    val lang = LanguageCatalog.find(LocalLangCode.current)

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
        item {
            GradientHeader(title = if (session.isCitizen) "My profile" else str.tabMore, onBack = onBack) {
                Spacer(Modifier.height(16.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(60.dp).clip(CircleShape).background(Color.White), contentAlignment = Alignment.Center) {
                        Avatar(session.userName, color, 56)
                    }
                    Spacer(Modifier.width(14.dp))
                    Column(Modifier.weight(1f)) {
                        Text(session.userName, style = MaterialTheme.typography.titleMedium, color = Color.White)
                        Text(session.roleTitle, style = MaterialTheme.typography.bodySmall, color = Color.White.copy(alpha = 0.8f))
                        Spacer(Modifier.height(6.dp))
                        Surface(shape = RoundedCornerShape(50), color = Color.White.copy(alpha = 0.15f)) {
                            Text("Level ${session.level} · ${session.identifier}", color = Color.White, style = MaterialTheme.typography.labelSmall, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                        }
                    }
                }
            }
        }
        if (!session.isCitizen) {
            item { SectionTitle("ASR Field & Accountability", Modifier.padding(start = 16.dp, top = 16.dp, bottom = 4.dp)) }
            item {
                Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    ModuleTile("District Review & Microplans", "12-point Sec. 8F review, corrective actions & 5-year trends", Icons.Filled.Assignment, Brand.Navy) { onNavigate(Routes.DISTRICT_REVIEW) }
                    ModuleTile("Field Ops & Urgent Alerts", "Household fortnightly LLIN register, escalations & cross-notify", Icons.Filled.HomeWork, Brand.Danger) { onNavigate(Routes.FIELD_OPS) }
                    ModuleTile("Entomology, Indents & Training", "Larval sites, PPE/manpower indents & bilingual EN/TE hub", Icons.Filled.BugReport, Brand.Teal) { onNavigate(Routes.ENTOMOLOGY_TRAINING) }
                    ModuleTile("9-Point Field Inspection", "Supervisory checklist (0–9 score) & corrective actions", Icons.Filled.FactCheck, Brand.Navy) { onNavigate(Routes.INSPECTIONS) }
                    ModuleTile("Role Work Calendar", "Daily, Weekly (Friday Dry Day) & Monthly alerts", Icons.Filled.CalendarMonth, Brand.Teal) { onNavigate(Routes.CALENDAR) }
                    ModuleTile("DMO PHC Ranking & KPIs", "Non-punitive evaluation across 1-3-7, testing & coverage", Icons.Filled.Leaderboard, Brand.Royal) { onNavigate(Routes.ANALYTICS) }
                    ModuleTile("VC1–VC6 Vector Control", "Breeding sites, IRS, LLIN, larvicide & Friday Dry Day logs", Icons.Filled.PestControl, Brand.IndiaGreen) { onNavigate(Routes.VECTOR_CONTROL) }
                }
            }
            item { SectionTitle("Modules", Modifier.padding(start = 16.dp, top = 16.dp, bottom = 4.dp)) }
            item {
                Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    ModuleTile(str.stockVector, "ACT, CQ, PQ, RDT, LLIN, IRS coverage (IHIP M3)", Icons.Filled.Inventory2, Brand.Warning) { onNavigate(Routes.STOCK) }
                    ModuleTile(str.cleanupHazards, "Citizen stagnant water & mosquito breeding reports", Icons.Filled.ReportProblem, Brand.Danger) { onNavigate(Routes.HAZARDS) }
                    ModuleTile(str.ihipAbdmSync, "M1–M4 reports, FHIR R4 bundles, transaction log", Icons.Filled.CloudSync, Brand.Teal) { onNavigate(Routes.IHIP) }
                    ModuleTile(str.assistantTitle, "Ask about ICMR drug policy, IEC & live stats", Icons.Filled.SmartToy, Brand.Mixed) { onNavigate(Routes.CHAT) }
                    ModuleTile("GIS foci map", "Hotspots, 1 km clusters & RRT dispatch", Icons.Filled.Map, Brand.Info) { onNavigate(Routes.MAP) }
                }
            }
        }
        item { SectionTitle("Account", Modifier.padding(start = 16.dp, top = 16.dp, bottom = 4.dp)) }
        item {
            AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
                InfoRow("District", session.district)
                InfoRow("Block", session.block)
                if (session.subCenter.isNotBlank()) InfoRow("Sub-centre", session.subCenter)
                InfoRow("Data scope", if (session.defaultScope == "india") "All India" else "ASR district")
            }
        }
        item { SectionTitle("Settings", Modifier.padding(start = 16.dp, top = 16.dp, bottom = 4.dp)) }
        item {
            AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
                SettingRow(Icons.Filled.LightMode, "Theme", vm.themeMode.label) { onOpenTheme() }
                HorizontalDivider(Modifier.padding(vertical = 4.dp), color = MaterialTheme.colorScheme.outlineVariant)
                SettingRow(Icons.Filled.Translate, str.languageLabel, "${lang.nativeName} (${lang.englishName})") { onOpenLanguage() }
                HorizontalDivider(Modifier.padding(vertical = 4.dp), color = MaterialTheme.colorScheme.outlineVariant)
                SettingRow(
                    Icons.Filled.SystemUpdate,
                    "App updates",
                    vm.updateStatusMsg ?: "v${BuildConfig.VERSION_NAME} · Tap to check",
                ) { vm.checkForUpdates(manual = true) }
                HorizontalDivider(Modifier.padding(vertical = 4.dp), color = MaterialTheme.colorScheme.outlineVariant)
                SettingRow(Icons.Filled.Info, "Standards", "ICMR-NIMR · NCVBDC-IHIP · ABDM FHIR R4 · GIGW 3.0 · DPDP 2023")
            }
        }
        item {
            OutlinedButton(
                onClick = { confirmLogout = true },
                modifier = Modifier.padding(16.dp).fillMaxWidth().height(52.dp),
                shape = MaterialTheme.shapes.medium,
            ) {
                Icon(Icons.AutoMirrored.Filled.Logout, null, tint = MaterialTheme.colorScheme.error)
                Spacer(Modifier.width(8.dp))
                Text(str.signOut, color = MaterialTheme.colorScheme.error)
            }
        }
        item {
            Text(
                "Malaria Mukt v${BuildConfig.VERSION_NAME} · Government of India · MoHFW / NCVBDC",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.fillMaxWidth().padding(8.dp),
                textAlign = androidx.compose.ui.text.style.TextAlign.Center,
            )
        }
    }

    if (confirmLogout) {
        AlertDialog(
            onDismissRequest = { confirmLogout = false },
            title = { Text("Sign out?") },
            text = { Text("You will need to verify with OTP again.") },
            confirmButton = { Button(onClick = { confirmLogout = false; vm.logout() }) { Text("Sign out") } },
            dismissButton = { TextButton(onClick = { confirmLogout = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun ModuleTile(title: String, subtitle: String, icon: ImageVector, color: Color, onClick: () -> Unit) {
    AppCard(Modifier.fillMaxWidth(), onClick = onClick) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(icon, color, 46)
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text(title, style = MaterialTheme.typography.titleSmall)
                Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Icon(Icons.Filled.ChevronRight, null, tint = MaterialTheme.colorScheme.outline)
        }
    }
}

@Composable
private fun SettingRow(icon: ImageVector, title: String, value: String, onClick: (() -> Unit)? = null) {
    ListItem(
        headlineContent = { Text(title) },
        supportingContent = { Text(value) },
        leadingContent = { Icon(icon, null, tint = MaterialTheme.colorScheme.primary) },
        colors = ListItemDefaults.colors(containerColor = Color.Transparent),
        modifier = Modifier
            .clip(MaterialTheme.shapes.small)
            .clickable(enabled = onClick != null) { onClick?.invoke() },
        trailingContent = if (onClick != null) {
            { Icon(Icons.Filled.ChevronRight, null, tint = MaterialTheme.colorScheme.outline) }
        } else null,
    )
}

// =====================================================================
// Stock & vector control
// =====================================================================

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun StockScreen(session: AuthSession, onBack: () -> Unit) {
    val res = rememberResource(session.scopeDistrict) { Api.stock(session.scopeDistrict) }
    val scope = rememberCoroutineScope()
    var category by remember { mutableStateOf<String?>(null) }
    var editing by remember { mutableStateOf<StockItem?>(null) }
    var msg by remember { mutableStateOf<String?>(null) }

    SubScreen("Stock & vector control", session.scopeDistrict ?: "All India", onBack) { mod ->
        PullToRefreshBox(res.refreshing, res.reload, mod) {
            ResourceContent(res) { items ->
                val cats = items.map { it.category }.distinct()
                val shown = items.filter { category == null || it.category == category }
                    .sortedWith(compareByDescending<StockItem> { it.lowStock || it.quantityAvailable < it.reorderThreshold }.thenBy { it.commodity })
                val low = items.count { it.lowStock || it.quantityAvailable < it.reorderThreshold }
                val irs = items.filter { it.irsCoveragePct > 0 }.map { it.irsCoveragePct }
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                    item {
                        Row(Modifier.padding(16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            StatCard("Items tracked", items.size.toString(), Icons.Filled.Inventory2, Brand.Navy, Modifier.weight(1f))
                            StatCard("Below reorder", low.toString(), Icons.Filled.Warning, if (low > 0) Brand.Danger else Brand.Success, Modifier.weight(1f))
                            StatCard("Avg IRS", if (irs.isEmpty()) "—" else "${irs.average().clean()}%", Icons.Filled.Vaccines, Brand.Teal, Modifier.weight(1f))
                        }
                    }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(category == null, { category = null }, { Text("All") }) }
                            items(cats) { c -> FilterChip(category == c, { category = if (category == c) null else c }, { Text(c) }) }
                        }
                        msg?.let { Text(it, color = Brand.Success, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) }
                    }
                    if (shown.isEmpty()) item { EmptyView("No stock records", "No inventory found for this scope.") }
                    items(shown, key = { it.id }) { s -> StockCard(s, session.canEditStock) { editing = s } }
                }
            }
        }
    }

    editing?.let { item ->
        StockEditDialog(item, onDismiss = { editing = null }) { qty, irs ->
            editing = null
            scope.launch {
                msg = try { Api.updateStock(item.id, qty, irs); "${item.commodity} updated" } catch (e: Exception) { e.message }
                res.reload()
            }
        }
    }
}

@Composable
private fun StockCard(s: StockItem, canEdit: Boolean, onEdit: () -> Unit) {
    val low = s.lowStock || s.quantityAvailable < s.reorderThreshold
    val color = if (low) Brand.Danger else Brand.Success
    val ratio = if (s.reorderThreshold > 0) s.quantityAvailable.toFloat() / (s.reorderThreshold * 3f) else 1f
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth(), onClick = if (canEdit) onEdit else null) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(if (s.category.contains("vector", true) || s.commodity.contains("LLIN") || s.commodity.contains("IRS")) Icons.Filled.Science else Icons.Filled.Vaccines, color)
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(s.commodity, style = MaterialTheme.typography.titleSmall)
                Text("${s.block} · ${s.category}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Column(horizontalAlignment = Alignment.End) {
                Text("${s.quantityAvailable}", style = MaterialTheme.typography.titleLarge, color = color)
                Text(s.unit, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        Spacer(Modifier.height(10.dp))
        ProgressBar(ratio, color)
        Spacer(Modifier.height(6.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Reorder at ${s.reorderThreshold}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.weight(1f))
            if (s.irsCoveragePct > 0) Pill("IRS ${s.irsCoveragePct.clean()}%", Brand.Teal)
            if (low) { Spacer(Modifier.width(6.dp)); Pill("Low stock", Brand.Danger, filled = true) }
        }
    }
}

@Composable
private fun StockEditDialog(s: StockItem, onDismiss: () -> Unit, onSave: (Int, Double?) -> Unit) {
    var qty by remember { mutableStateOf(s.quantityAvailable.toString()) }
    var irs by remember { mutableStateOf(if (s.irsCoveragePct > 0) s.irsCoveragePct.clean() else "") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Update ${s.commodity}") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("${s.block}, ${s.district}", style = MaterialTheme.typography.bodySmall)
                OutlinedTextField(qty, { qty = it.filter(Char::isDigit) }, label = { Text("Quantity (${s.unit})") }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.fillMaxWidth())
                OutlinedTextField(irs, { irs = it }, label = { Text("IRS coverage % (optional)") }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal), modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { Button(onClick = { onSave(qty.toIntOrNull() ?: 0, irs.toDoubleOrNull()?.coerceIn(0.0, 100.0)) }, enabled = qty.isNotBlank()) { Text("Save") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

// =====================================================================
// IHIP & ABDM
// =====================================================================

private data class IhipData(val summary: IhipSummary, val logs: List<IntegrationLog>, val pending: List<MalariaCase>)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun IhipScreen(session: AuthSession, onBack: () -> Unit, onOpenCase: (Int) -> Unit) {
    val scope = rememberCoroutineScope()
    var msg by remember { mutableStateOf<String?>(null) }
    var syncing by remember { mutableStateOf<Int?>(null) }
    val res = rememberResource(session.scopeDistrict) {
        coroutineScope {
            val s = async { Api.ihipSummary(session.scopeDistrict) }
            val l = async { Api.integrationLogs() }
            val c = async { Api.cases(session.scopeDistrict) }
            IhipData(s.await(), l.await(), c.await().filter { !it.ihipSyncStatus.contains("sync", true) && !it.ihipSyncStatus.contains("ack", true) })
        }
    }

    SubScreen("IHIP & ABDM sync", "M1–M4 surveillance · FHIR R4", onBack) { mod ->
        PullToRefreshBox(res.refreshing, res.reload, mod) {
            ResourceContent(res) { d ->
                val m4 = d.summary.m4Consolidated
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                    item {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                StatCard("M1 fever cases", d.summary.m1FeverCasesTotal.toString(), Icons.Filled.Badge, Brand.Navy, Modifier.weight(1f), caption = "Form S")
                                StatCard("M2 slides", d.summary.m2MicroscopySlides.toString(), Icons.Filled.Biotech, Brand.Info, Modifier.weight(1f), caption = "Form P/L")
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                StatCard("M3 stock items", d.summary.m3StockItems.toString(), Icons.Filled.Inventory2, Brand.Teal, Modifier.weight(1f))
                                StatCard("M3 low stock", d.summary.m3LowStockAlerts.toString(), Icons.Filled.Warning, Brand.Danger, Modifier.weight(1f))
                            }
                        }
                    }
                    item {
                        AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
                            Text("M4 consolidated report", style = MaterialTheme.typography.titleMedium)
                            Spacer(Modifier.height(4.dp))
                            InfoRow("Suspects tested", m4.totalSuspectsTested.toString())
                            InfoRow("Total positive", m4.totalPositive.toString(), Brand.Danger)
                            InfoRow("Pf / Pv", "${m4.pfCases} / ${m4.pvCases}")
                            InfoRow("Indigenous / Imported", "${m4.indigenousCases} / ${m4.importedCases}")
                            InfoRow("Test positivity rate", "${m4.testPositivityRatePct.clean()}%")
                            InfoRow("Avg 14-day PQ adherence", "${m4.avg14dPqAdherencePct.clean()}%", Brand.Success)
                            InfoRow("72h treatment failures", m4.treatmentFailures72h.toString())
                        }
                    }
                    item {
                        SectionTitle("Pending sync (${d.pending.size})", Modifier.padding(start = 16.dp, top = 16.dp))
                        msg?.let { Text(it, color = Brand.Success, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(horizontal = 16.dp)) }
                    }
                    if (d.pending.isEmpty()) item { EmptyView("All cases synced", "Every case in scope has been acknowledged by IHIP.", icon = Icons.Filled.CloudSync) }
                    items(d.pending, key = { "p${it.id}" }) { c ->
                        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 5.dp).fillMaxWidth(), onClick = { onOpenCase(c.id) }) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Avatar(c.patientName, speciesColor(c.species), 40)
                                Spacer(Modifier.width(12.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(c.patientName, style = MaterialTheme.typography.titleSmall)
                                    Text("${c.caseUid} · Form ${c.ihipFormType}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    Pill(c.ihipSyncStatus.ifBlank { "Pending" }, statusColor(c.ihipSyncStatus))
                                }
                                Button(onClick = {
                                    syncing = c.id
                                    scope.launch {
                                        msg = try { val r = Api.syncIhip(c.id); "${c.caseUid}: ${r.status} (ACK ${r.ackId})" } catch (e: Exception) { e.message }
                                        syncing = null; res.reload()
                                    }
                                }, enabled = syncing == null) { Text(if (syncing == c.id) "…" else "Sync") }
                            }
                        }
                    }
                    item { SectionTitle("Transaction log", Modifier.padding(start = 16.dp, top = 16.dp)) }
                    if (d.logs.isEmpty()) item { EmptyView("No transactions", "Sync a case to IHIP or push to ABDM to see acknowledgements.") }
                    items(d.logs.sortedByDescending { it.createdAt }.take(50), key = { "l${it.id}" }) { IntegrationLogRow(it) }
                }
            }
        }
    }
}

// =====================================================================
// RAG assistant
// =====================================================================

private data class ChatMsg(val fromUser: Boolean, val text: String, val response: ChatResponse? = null, val error: Boolean = false)

private val suggestions = listOf(
    "What is the treatment for P. vivax?",
    "Primaquine in G6PD deficiency?",
    "How many active RRT alerts?",
    "Malaria treatment in pregnancy",
    "How to prevent mosquito breeding?",
)

private val citizenSuggestions = listOf(
    "Summarize my reports",
    "My treatment plan",
    "Fever guidance",
    "Prevention tips",
)

private val quickPromptChips = listOf(
    "Summarize my reports",
    "My treatment plan",
    "Fever guidance",
    "Prevention tips",
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChatScreen(
    session: AuthSession,
    langCode: String = "en",
    initialDocId: Int? = null,
    onExecuteAction: (ClientAction) -> Unit = {},
    onBack: (() -> Unit)?,
) {
    val context = LocalContext.current
    val messages = remember { mutableStateListOf<ChatMsg>() }
    var input by remember { mutableStateOf("") }
    var thinking by remember { mutableStateOf(false) }
    var lastAutoDocId by remember { mutableStateOf<Int?>(null) }
    var selectedDisease by remember { mutableStateOf<String?>(null) }
    var diseaseCatalog by remember { mutableStateOf<List<DiseaseInfo>>(emptyList()) }
    val scope = rememberCoroutineScope()
    val listState = rememberLazyListState()
    val activeSuggestions = remember(selectedDisease, session.isCitizen) {
        if (selectedDisease != null) {
            listOf(
                "Symptoms and warning signs of $selectedDisease?",
                "Diagnostic test for $selectedDisease?",
                "ICMR / NCVBDC treatment protocol for $selectedDisease?",
                "Prevention and vector control for $selectedDisease?",
            )
        } else if (session.isCitizen) citizenSuggestions else suggestions
    }
    val activeQuickPrompts = remember(selectedDisease) {
        if (selectedDisease != null) {
            listOf(
                "$selectedDisease treatment",
                "$selectedDisease danger signs",
                "$selectedDisease lab test",
                "$selectedDisease prevention",
            )
        } else quickPromptChips
    }
    val currentLang by rememberUpdatedState(langCode)
    val actionHandler by rememberUpdatedState(onExecuteAction)

    LaunchedEffect(Unit) {
        diseaseCatalog = runCatching { Api.listDiseases().diseases }.getOrDefault(emptyList())
    }

    lateinit var voiceManager: VoiceAssistantManager

    fun send(text: String, docId: Int? = null, speakReply: Boolean = false) {
        val q = text.trim()
        if (q.isEmpty() || thinking) return
        messages.add(ChatMsg(true, q))
        input = ""
        thinking = true
        scope.launch {
            try {
                val r = Api.chat(
                    message = q,
                    abhaId = if (session.isCitizen) session.identifier else null,
                    patientName = if (session.isCitizen) session.userName else null,
                    docId = docId,
                    langCode = currentLang,
                    role = session.role,
                    currentScreen = "chat",
                    disease = selectedDisease,
                )
                messages.add(ChatMsg(false, r.answer, r))
                r.clientAction?.let { actionHandler(it) }
                if (speakReply) {
                    val replyLang = r.langCode.ifBlank { currentLang }
                    val toSpeak = TextSanitizer.cleanUserText(r.spokenText.ifBlank { r.answer })
                    val wavBytes = Api.voiceTts(toSpeak, replyLang)
                    if (wavBytes != null) {
                        voiceManager.playWavBytes(wavBytes, toSpeak, replyLang)
                    } else {
                        voiceManager.speak(toSpeak, replyLang)
                    }
                } else {
                    voiceManager.markIdle()
                }
            } catch (e: Exception) {
                val err = e.message ?: "Something went wrong"
                messages.add(ChatMsg(false, err, error = true))
                voiceManager.markIdle(err)
            }
            thinking = false
        }
    }

    voiceManager = remember {
        VoiceAssistantManager(
            context = context,
            onFinalTranscript = { transcript, _ ->
                send(transcript, docId = initialDocId, speakReply = true)
            },
            onAudioRecorded = { wavBytes, spokenLang ->
                scope.launch {
                    thinking = true
                    try {
                        val r = Api.voiceAudioCommand(
                            audioBytes = wavBytes,
                            lang = spokenLang,
                            patientId = if (session.isCitizen) session.identifier else null,
                            role = session.role,
                            currentScreen = "chat",
                        )
                        val userText = r.transcript?.takeIf { it.isNotBlank() } ?: "Voice message"
                        messages.add(ChatMsg(true, userText))
                        messages.add(ChatMsg(false, r.answer, r))
                        r.clientAction?.let { actionHandler(it) }
                        val toSpeak = TextSanitizer.cleanUserText(r.spokenText.ifBlank { r.answer })
                        voiceManager.playWavOrSpeak(r.ttsAudioB64, toSpeak, r.langCode.ifBlank { spokenLang })
                    } catch (e: Exception) {
                        val err = e.message ?: "Unable to process voice audio."
                        messages.add(ChatMsg(false, err, error = true))
                        voiceManager.markIdle(err)
                    }
                    thinking = false
                }
            },
        )
    }

    DisposableEffect(Unit) {
        onDispose { voiceManager.release() }
    }

    val voiceState by voiceManager.state.collectAsState()
    val partialTranscript by voiceManager.partialTranscript.collectAsState()
    val voiceError by voiceManager.errorMessage.collectAsState()
    val isAudioFallback by voiceManager.isAudioFallbackMode.collectAsState()

    val micPermLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            voiceManager.startListening(currentLang)
        } else {
            voiceManager.markIdle("Microphone permission is required for voice chat.")
        }
    }

    fun triggerMicOrBargeIn() {
        val hasPerm = ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        if (!hasPerm) {
            micPermLauncher.launch(Manifest.permission.RECORD_AUDIO)
            return
        }
        when (voiceState) {
            VoiceState.SPEAKING -> voiceManager.bargeIn(currentLang)
            VoiceState.LISTENING -> if (isAudioFallback) voiceManager.stopRecordingAndTranscribe() else voiceManager.stopListening()
            VoiceState.PROCESSING -> Unit
            VoiceState.IDLE -> voiceManager.startListening(currentLang)
        }
    }

    LaunchedEffect(initialDocId) {
        if (initialDocId != null && initialDocId != lastAutoDocId) {
            lastAutoDocId = initialDocId
            send("Analyze my selected report", docId = initialDocId, speakReply = false)
        }
    }

    LaunchedEffect(messages.size, thinking) {
        val count = messages.size + (if (thinking) 1 else 0)
        if (count > 0) listState.animateScrollToItem(count - 1 + 1)
    }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconBadge(Icons.Filled.SmartToy, Brand.Mixed, 38)
                        Spacer(Modifier.width(10.dp))
                        Column {
                            Text(LocalStrings.current.assistantTitle, style = MaterialTheme.typography.titleMedium)
                            Text(
                                if (session.isCitizen) "Personal Health Assistant · ${session.firstName}"
                                else "ICMR & NCVBDC Health Guide",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                },
                navigationIcon = { if (onBack != null) IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { pad ->
        Column(Modifier.padding(pad).fillMaxSize().imePadding()) {
            // Disease / Syndrome Selector chip bar (NCVBDC + IDSP)
            LazyRow(
                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                modifier = Modifier.fillMaxWidth(),
            ) {
                item {
                    FilterChip(
                        selected = selectedDisease == null,
                        onClick = { selectedDisease = null },
                        label = { Text("All Diseases") },
                    )
                }
                items(Options.diseases) { dis ->
                    FilterChip(
                        selected = selectedDisease == dis,
                        onClick = { selectedDisease = if (selectedDisease == dis) null else dis },
                        label = { Text(dis, maxLines = 1) },
                    )
                }
            }
            val selectedInfo = remember(selectedDisease, diseaseCatalog) {
                selectedDisease?.let { sel -> diseaseCatalog.firstOrNull { it.name.equals(sel, ignoreCase = true) } }
            }
            if (selectedInfo != null) {
                AppCard(Modifier.padding(horizontal = 12.dp, vertical = 4.dp).fillMaxWidth()) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(selectedInfo.name, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                        Pill(selectedInfo.program.ifBlank { selectedInfo.category }, Brand.Teal, filled = true)
                    }
                    Spacer(Modifier.height(4.dp))
                    InfoRow("Vector", selectedInfo.vector)
                    InfoRow("Test", selectedInfo.diagnosticTest)
                    InfoRow("Treatment", selectedInfo.primaryTreatment)
                    InfoRow("Danger signs", selectedInfo.dangerSigns)
                }
            }
            LazyColumn(Modifier.weight(1f).fillMaxWidth(), state = listState, contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                item {
                    if (messages.isEmpty()) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.fillMaxWidth().padding(top = 24.dp)) {
                            IconBadge(Icons.Filled.SmartToy, Brand.Mixed, 72)
                            Spacer(Modifier.height(12.dp))
                            Text("Namaste! How can I help?", style = MaterialTheme.typography.titleLarge)
                            Text(
                                "Ask about drug policy, treatment regimens, prevention or live surveillance numbers.",
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                textAlign = androidx.compose.ui.text.style.TextAlign.Center,
                            )
                            Spacer(Modifier.height(14.dp))
                            if (selectedDisease == null && diseaseCatalog.isNotEmpty()) {
                                Text(
                                    "NCVBDC & IDSP Quick Clinical Guides (${diseaseCatalog.size})",
                                    style = MaterialTheme.typography.labelLarge,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp),
                                )
                                LazyRow(
                                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                                    modifier = Modifier.fillMaxWidth().padding(bottom = 14.dp),
                                ) {
                                    items(diseaseCatalog, key = { it.code.ifBlank { it.name } }) { info ->
                                        AppCard(
                                            modifier = Modifier.width(240.dp),
                                            onClick = { selectedDisease = info.name },
                                        ) {
                                            Row(verticalAlignment = Alignment.CenterVertically) {
                                                Text(
                                                    info.name,
                                                    style = MaterialTheme.typography.titleSmall,
                                                    fontWeight = FontWeight.Bold,
                                                    maxLines = 1,
                                                    overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
                                                    modifier = Modifier.weight(1f),
                                                )
                                                Spacer(Modifier.width(6.dp))
                                                Pill(info.program.ifBlank { info.category }, Brand.Teal)
                                            }
                                            Spacer(Modifier.height(6.dp))
                                            Text(
                                                "Test: ${info.diagnosticTest}",
                                                style = MaterialTheme.typography.bodySmall,
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                maxLines = 2,
                                                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
                                            )
                                            Spacer(Modifier.height(2.dp))
                                            Text(
                                                "Tx: ${info.primaryTreatment}",
                                                style = MaterialTheme.typography.bodySmall,
                                                maxLines = 2,
                                                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
                                            )
                                        }
                                    }
                                }
                            }
                            activeSuggestions.forEach { s ->
                                SuggestionChip(onClick = { send(s) }, label = { Text(s) }, modifier = Modifier.padding(vertical = 2.dp))
                            }
                        }
                    }
                }
                items(messages) { m -> ChatBubble(m) }
                if (thinking) item {
                    Surface(shape = RoundedCornerShape(18.dp), color = MaterialTheme.colorScheme.surface) {
                        Box(Modifier.padding(horizontal = 16.dp, vertical = 14.dp)) { TypingDots(Brand.Mixed) }
                    }
                }
            }
            Surface(
                color = MaterialTheme.colorScheme.surface.copy(alpha = 0.94f),
                tonalElevation = 4.dp,
                shadowElevation = 8.dp,
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f)),
            ) {
                Column(Modifier.navigationBarsPadding().padding(horizontal = 12.dp, vertical = 8.dp)) {
                    // Quick-prompt chips above the modern glass composer
                    LazyRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        contentPadding = PaddingValues(bottom = 8.dp),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        items(activeQuickPrompts) { prompt ->
                            Surface(
                                shape = RoundedCornerShape(18.dp),
                                color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f),
                                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.22f)),
                                modifier = Modifier.clickable(enabled = !thinking) { send(prompt) },
                            ) {
                                Text(
                                    prompt,
                                    style = MaterialTheme.typography.labelMedium,
                                    color = MaterialTheme.colorScheme.primary,
                                    fontWeight = FontWeight.Medium,
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp),
                                )
                            }
                        }
                    }

                    // Live Voice + Barge-In status strip
                    AnimatedVisibility(visible = voiceState != VoiceState.IDLE || !voiceError.isNullOrBlank()) {
                        Surface(
                            shape = RoundedCornerShape(14.dp),
                            color = when (voiceState) {
                                VoiceState.SPEAKING -> Brand.Teal.copy(alpha = 0.12f)
                                VoiceState.LISTENING -> Brand.Danger.copy(alpha = 0.10f)
                                else -> MaterialTheme.colorScheme.surfaceVariant
                            },
                            modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp),
                        ) {
                            Row(
                                Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                            ) {
                                Icon(
                                    when (voiceState) {
                                        VoiceState.SPEAKING -> Icons.Filled.VolumeUp
                                        VoiceState.LISTENING -> Icons.Filled.GraphicEq
                                        else -> Icons.Filled.Mic
                                    },
                                    null,
                                    tint = if (voiceState == VoiceState.SPEAKING) Brand.Teal else Brand.Danger,
                                    modifier = Modifier.size(18.dp),
                                )
                                Text(
                                    when {
                                        voiceState == VoiceState.LISTENING && partialTranscript.isNotBlank() -> partialTranscript
                                        voiceState == VoiceState.LISTENING -> "Listening in ${LanguageCatalog.find(langCode).nativeName}…"
                                        voiceState == VoiceState.PROCESSING -> "Processing voice query…"
                                        voiceState == VoiceState.SPEAKING -> "Speaking response…"
                                        !voiceError.isNullOrBlank() -> voiceError ?: ""
                                        else -> ""
                                    },
                                    style = MaterialTheme.typography.bodySmall,
                                    modifier = Modifier.weight(1f),
                                    maxLines = 2,
                                )
                                if (voiceState == VoiceState.SPEAKING) {
                                    Button(
                                        onClick = { voiceManager.bargeIn(currentLang) },
                                        colors = ButtonDefaults.buttonColors(containerColor = Brand.Danger),
                                        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 4.dp),
                                    ) {
                                        Icon(Icons.Filled.Mic, null, Modifier.size(15.dp))
                                        Spacer(Modifier.width(4.dp))
                                        Text("Stop & Speak", style = MaterialTheme.typography.labelSmall)
                                    }
                                } else if (voiceState == VoiceState.LISTENING) {
                                    TextButton(onClick = { voiceManager.stopListening() }, contentPadding = PaddingValues(horizontal = 8.dp, vertical = 2.dp)) {
                                        Text("Cancel", style = MaterialTheme.typography.labelSmall)
                                    }
                                }
                            }
                        }
                    }

                    // Typing + Voice Input Bar side by side
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconButton(
                            onClick = ::triggerMicOrBargeIn,
                            modifier = Modifier
                                .size(48.dp)
                                .clip(CircleShape)
                                .background(
                                    when (voiceState) {
                                        VoiceState.LISTENING -> Brand.Danger
                                        VoiceState.SPEAKING -> Brand.Teal
                                        else -> Brand.Royal.copy(alpha = 0.14f)
                                    }
                                ),
                        ) {
                            Icon(
                                when (voiceState) {
                                    VoiceState.LISTENING -> Icons.Filled.Stop
                                    VoiceState.SPEAKING -> Icons.Filled.VolumeUp
                                    else -> Icons.Filled.Mic
                                },
                                contentDescription = if (voiceState == VoiceState.SPEAKING) "Stop & Speak" else "Voice input",
                                tint = if (voiceState == VoiceState.LISTENING || voiceState == VoiceState.SPEAKING) Color.White else Brand.Royal,
                            )
                        }
                        Spacer(Modifier.width(8.dp))
                        OutlinedTextField(
                            value = input,
                            onValueChange = { input = it },
                            placeholder = { Text(LocalStrings.current.askQuestionHint) },
                            shape = RoundedCornerShape(26.dp),
                            maxLines = 4,
                            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
                            keyboardActions = KeyboardActions(onSend = { send(input) }),
                            modifier = Modifier.weight(1f),
                        )
                        Spacer(Modifier.width(8.dp))
                        IconButton(
                            onClick = { send(input) },
                            enabled = input.isNotBlank() && !thinking,
                            modifier = Modifier.size(48.dp).clip(CircleShape).background(if (input.isNotBlank()) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceVariant),
                        ) {
                            Icon(Icons.AutoMirrored.Filled.Send, "Send", tint = if (input.isNotBlank()) Color.White else MaterialTheme.colorScheme.outline)
                        }
                    }
                }
            }
        }
    }
}

/** Renders **bold** segments from the answer. */
private fun richText(text: String) = buildAnnotatedString {
    val parts = text.replace("### ", "").replace("## ", "").split("**")
    parts.forEachIndexed { i, part ->
        if (i % 2 == 1) withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append(part) } else append(part)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ChatBubble(m: ChatMsg) {
    var showSources by remember { mutableStateOf(false) }
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = if (m.fromUser) Arrangement.End else Arrangement.Start,
        verticalAlignment = Alignment.Top,
    ) {
        if (!m.fromUser) {
            IconBadge(Icons.Filled.SmartToy, Brand.Mixed, 28)
            Spacer(Modifier.width(8.dp))
        }
        Surface(
            shape = RoundedCornerShape(
                topStart = if (m.fromUser) 20.dp else 6.dp,
                topEnd = if (m.fromUser) 6.dp else 20.dp,
                bottomStart = 20.dp,
                bottomEnd = 20.dp,
            ),
            color = when {
                m.fromUser -> MaterialTheme.colorScheme.primary
                m.error -> MaterialTheme.colorScheme.errorContainer
                else -> MaterialTheme.colorScheme.surface
            },
            border = if (m.fromUser) null else BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant.copy(alpha = 0.45f)),
            shadowElevation = if (m.fromUser) 0.dp else 2.dp,
            modifier = Modifier.widthIn(max = 310.dp),
        ) {
            Column(Modifier.padding(horizontal = 14.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    if (m.fromUser) buildAnnotatedString { append(m.text) } else richText(TextSanitizer.cleanUserText(m.text)),
                    color = if (m.fromUser) Color.White else MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.bodyMedium.copy(
                        lineHeight = MaterialTheme.typography.bodyMedium.fontSize * 1.45f,
                    ),
                )
                val r = m.response
                if (r != null && !m.fromUser) {
                    val rm = r.riskMetrics
                    if (rm != null && rm.speciesStatus != "Not Applicable") {
                        RiskMetricsBubbleCard(rm)
                    }
                    val rx = r.prescription
                    if (rx != null && rx.applicable) {
                        PrescriptionBubbleCard(rx)
                    }
                    if (r.sources.isNotEmpty()) {
                        val cleanTitles = remember(r.sources) {
                            r.sources
                                .map { TextSanitizer.friendlySourceTitle(it.folder, it.file, it.section) }
                                .filter { it.isNotBlank() }
                                .distinct()
                        }
                        Surface(
                            shape = RoundedCornerShape(14.dp),
                            color = Brand.Teal.copy(alpha = 0.10f),
                            border = BorderStroke(1.dp, Brand.Teal.copy(alpha = 0.25f)),
                            modifier = Modifier.clickable { showSources = !showSources },
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                            ) {
                                Icon(Icons.Filled.VerifiedUser, null, tint = Brand.Teal, modifier = Modifier.size(14.dp))
                                Text(
                                    "Verified by ICMR-NIMR & NCVBDC Guidelines",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = Brand.Teal,
                                    fontWeight = FontWeight.Medium,
                                )
                                Icon(
                                    if (showSources) Icons.Filled.ExpandLess else Icons.Filled.ExpandMore,
                                    null,
                                    tint = Brand.Teal,
                                    modifier = Modifier.size(16.dp),
                                )
                            }
                        }
                        if (showSources && cleanTitles.isNotEmpty()) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(10.dp))
                                    .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f))
                                    .padding(horizontal = 10.dp, vertical = 8.dp),
                                verticalArrangement = Arrangement.spacedBy(4.dp),
                            ) {
                                cleanTitles.forEach { title ->
                                    Text(
                                        "• $title",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun RiskMetricsBubbleCard(rm: RiskMetrics) {
    val color = riskColor(rm.riskLevel)
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = color.copy(alpha = 0.08f),
        border = BorderStroke(1.dp, color.copy(alpha = 0.25f)),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Pill("Risk: ${rm.riskLevel}", color, filled = true)
                if (rm.speciesStatus.isNotBlank()) Pill("Species: ${rm.speciesStatus}", Brand.Navy)
                if (rm.urgency.isNotBlank()) Pill("Next Steps: ${rm.urgency}", Brand.Info)
            }
            if (rm.biomarkers.isNotEmpty()) {
                Text("Biomarkers: ${rm.biomarkers.joinToString(", ")}", style = MaterialTheme.typography.labelSmall)
            }
            if (rm.redFlags.isNotEmpty()) {
                rm.redFlags.forEach { rf ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Filled.Warning, null, tint = Brand.Danger, modifier = Modifier.size(14.dp))
                        Spacer(Modifier.width(4.dp))
                        Text(rf, style = MaterialTheme.typography.labelSmall, color = Brand.Danger)
                    }
                }
            }
        }
    }
}

@Composable
private fun PrescriptionBubbleCard(rx: PrescriptionGuidance) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = Brand.Teal.copy(alpha = 0.10f),
        border = BorderStroke(1.dp, Brand.Teal.copy(alpha = 0.40f)),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Filled.Medication, null, tint = Brand.Teal, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Prescription Guidance", style = MaterialTheme.typography.labelMedium, color = Brand.Teal, fontWeight = FontWeight.Bold)
            }
            if (rx.regimen.isNotBlank()) {
                Text(rx.regimen, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.SemiBold)
            }
            if (rx.dosageSummary.isNotBlank()) {
                Text(rx.dosageSummary, style = MaterialTheme.typography.bodySmall)
            }
            rx.safetyChecks.forEach { chk ->
                Text("• $chk", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
    }
}

// =====================================================================
// Shared sub-screen scaffold
// =====================================================================

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SubScreen(title: String, subtitle: String, onBack: () -> Unit, content: @Composable (Modifier) -> Unit) {
    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(title)
                        Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { pad -> content(Modifier.padding(pad).fillMaxSize().navigationBarsPadding()) }
}
