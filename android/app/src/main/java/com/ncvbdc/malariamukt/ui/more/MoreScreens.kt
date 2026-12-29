package com.ncvbdc.malariamukt.ui.more

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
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
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.CloudSync
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Inventory2
import androidx.compose.material.icons.filled.LightMode
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.Biotech
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.Science
import androidx.compose.material.icons.filled.SmartToy
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material.icons.filled.Translate
import androidx.compose.material.icons.filled.Vaccines
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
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
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.AppViewModel
import com.ncvbdc.malariamukt.BuildConfig
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.ChatResponse
import com.ncvbdc.malariamukt.data.IhipSummary
import com.ncvbdc.malariamukt.data.IntegrationLog
import com.ncvbdc.malariamukt.data.MalariaCase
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
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.statusColor
import com.ncvbdc.malariamukt.ui.login.roleColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.TextSanitizer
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
    "Summarize my uploaded reports",
    "What is my current treatment?",
    "Status of my cleanup reports",
    "How to prevent mosquito breeding?",
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ChatScreen(session: AuthSession, onBack: (() -> Unit)?) {
    val messages = remember { mutableStateListOf<ChatMsg>() }
    var input by remember { mutableStateOf("") }
    var thinking by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    val listState = rememberLazyListState()
    val activeSuggestions = if (session.isCitizen) citizenSuggestions else suggestions

    fun send(text: String) {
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
                )
                messages.add(ChatMsg(false, r.answer, r))
            } catch (e: Exception) {
                messages.add(ChatMsg(false, e.message ?: "Something went wrong", error = true))
            }
            thinking = false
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
                            Spacer(Modifier.height(16.dp))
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
            Surface(color = MaterialTheme.colorScheme.surface, tonalElevation = 2.dp, shadowElevation = 6.dp) {
                Row(Modifier.navigationBarsPadding().padding(horizontal = 12.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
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
                        modifier = Modifier.size(52.dp).clip(CircleShape).background(if (input.isNotBlank()) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.surfaceVariant),
                    ) {
                        Icon(Icons.AutoMirrored.Filled.Send, "Send", tint = if (input.isNotBlank()) Color.White else MaterialTheme.colorScheme.outline)
                    }
                }
            }
        }
    }
}

/** Renders **bold** segments from the RAG answer. */
private fun richText(text: String) = buildAnnotatedString {
    val parts = text.replace("### ", "").replace("## ", "").split("**")
    parts.forEachIndexed { i, part ->
        if (i % 2 == 1) withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append(part) } else append(part)
    }
}

@Composable
private fun ChatBubble(m: ChatMsg) {
    var showSources by remember { mutableStateOf(false) }
    Row(Modifier.fillMaxWidth(), horizontalArrangement = if (m.fromUser) Arrangement.End else Arrangement.Start) {
        Surface(
            shape = RoundedCornerShape(topStart = 20.dp, topEnd = 20.dp, bottomStart = if (m.fromUser) 20.dp else 6.dp, bottomEnd = if (m.fromUser) 6.dp else 20.dp),
            color = when {
                m.fromUser -> MaterialTheme.colorScheme.primary
                m.error -> MaterialTheme.colorScheme.errorContainer
                else -> MaterialTheme.colorScheme.surface
            },
            shadowElevation = if (m.fromUser) 0.dp else 1.dp,
            modifier = Modifier.widthIn(max = 320.dp),
        ) {
            Column(Modifier.padding(horizontal = 14.dp, vertical = 10.dp)) {
                Text(
                    if (m.fromUser) buildAnnotatedString { append(m.text) } else richText(TextSanitizer.cleanUserText(m.text)),
                    color = if (m.fromUser) Color.White else MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.bodyMedium,
                )
                val r = m.response
                if (r != null && r.sources.isNotEmpty()) {
                    Spacer(Modifier.height(6.dp))
                    TextButton(onClick = { showSources = !showSources }, contentPadding = PaddingValues(0.dp)) {
                        Text("${r.sources.size} sources", style = MaterialTheme.typography.labelMedium)
                        Icon(if (showSources) Icons.Filled.ExpandLess else Icons.Filled.ExpandMore, null, Modifier.size(18.dp))
                    }
                    if (showSources) {
                        r.sources.forEach { s ->
                            Surface(shape = MaterialTheme.shapes.small, color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.padding(vertical = 3.dp)) {
                                Column(Modifier.padding(8.dp)) {
                                    Text(TextSanitizer.friendlySourceTitle(s.folder, s.file, s.section), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                                    if (s.section.isNotBlank() && !s.folder.startsWith("patient/")) Text(s.section, style = MaterialTheme.typography.labelSmall)
                                    Text(s.snippet, style = MaterialTheme.typography.bodySmall, maxLines = 3, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                            }
                        }
                    }
                }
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
