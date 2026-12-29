package com.ncvbdc.malariamukt.ui.home

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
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
import androidx.compose.material.icons.filled.Biotech
import androidx.compose.material.icons.filled.CloudSync
import androidx.compose.material.icons.filled.Coronavirus
import androidx.compose.material.icons.filled.Inventory2
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.Medication
import androidx.compose.material.icons.filled.NoteAdd
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.ShieldMoon
import androidx.compose.material.icons.filled.SmartToy
import androidx.compose.material.icons.filled.TaskAlt
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.GisFoci
import com.ncvbdc.malariamukt.data.IhipSummary
import com.ncvbdc.malariamukt.data.MalariaCase
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.StockItem
import com.ncvbdc.malariamukt.i18n.LocalLangCode
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.Routes
import com.ncvbdc.malariamukt.ui.cases.CaseCard
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.ErrorView
import com.ncvbdc.malariamukt.ui.components.GlassCard
import com.ncvbdc.malariamukt.ui.components.GradientHeader
import com.ncvbdc.malariamukt.ui.components.LanguagePillButton
import com.ncvbdc.malariamukt.ui.components.ThemeToggleButton
import com.ncvbdc.malariamukt.ui.theme.ThemeMode
import com.ncvbdc.malariamukt.ui.components.LoadingView
import com.ncvbdc.malariamukt.ui.components.SectionTitle
import com.ncvbdc.malariamukt.ui.components.StatCard
import com.ncvbdc.malariamukt.ui.components.UiState
import com.ncvbdc.malariamukt.ui.components.clean
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.speciesShort
import com.ncvbdc.malariamukt.ui.theme.Brand
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope

private data class DashData(
    val summary: IhipSummary,
    val cases: List<MalariaCase>,
    val foci: GisFoci,
    val stock: List<StockItem>,
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    session: AuthSession,
    onOpenCase: (Int) -> Unit,
    onNavigate: (String) -> Unit,
    onOpenLanguage: () -> Unit = {},
    themeMode: ThemeMode = ThemeMode.LIGHT,
    onToggleTheme: () -> Unit = {},
) {
    val district = session.scopeDistrict
    val str = LocalStrings.current
    val langCode = LocalLangCode.current
    val res = rememberResource(district) {
        coroutineScope {
            val s = async { Api.ihipSummary(district) }
            val c = async { Api.cases(district) }
            val f = async { Api.gisFoci(district) }
            val st = async { Api.stock(district) }
            DashData(s.await(), c.await(), f.await(), st.await())
        }
    }

    PullToRefreshBox(isRefreshing = res.refreshing, onRefresh = res.reload, modifier = Modifier.fillMaxSize()) {
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
            item {
                GradientHeader(
                    title = "${str.greeting}, ${session.firstName}",
                    subtitle = "${session.roleTitle}\n${district ?: "All-India NCVBDC"}",
                    actions = {
                        LanguagePillButton(langCode = langCode, onClick = onOpenLanguage)
                        ThemeToggleButton(themeMode = themeMode, onClick = onToggleTheme)
                        IconButton(onClick = res.reload) { Icon(Icons.Filled.Refresh, "Refresh", tint = Color.White) }
                    },
                ) {
                    val m4 = res.data?.summary?.m4Consolidated
                    Spacer(Modifier.height(18.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        HeroMetric("Test positivity", m4?.let { "${it.testPositivityRatePct.clean()}%" } ?: "—", Modifier.weight(1f))
                        HeroMetric("Positive cases", m4?.totalPositive?.toString() ?: "—", Modifier.weight(1f))
                        HeroMetric("PQ adherence", m4?.let { "${it.avg14dPqAdherencePct.clean()}%" } ?: "—", Modifier.weight(1f))
                    }
                }
            }
            when (val s = res.state) {
                is UiState.Loading -> item { LoadingView() }
                is UiState.Error -> item { ErrorView(s.message, onRetry = res.reload) }
                is UiState.Success -> dashboardBody(s.data, session, onOpenCase, onNavigate)
            }
        }
    }
}

@Composable
private fun HeroMetric(label: String, value: String, modifier: Modifier = Modifier) {
    Surface(
        modifier,
        shape = RoundedCornerShape(16.dp),
        color = Color.White.copy(alpha = 0.15f),
        border = BorderStroke(1.dp, Color.White.copy(alpha = 0.30f)),
    ) {
        Column(Modifier.padding(12.dp)) {
            Text(value, style = MaterialTheme.typography.titleLarge, color = Color.White)
            Text(label, style = MaterialTheme.typography.labelSmall, color = Color.White.copy(alpha = 0.75f), maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

private fun androidx.compose.foundation.lazy.LazyListScope.dashboardBody(
    d: DashData,
    session: AuthSession,
    onOpenCase: (Int) -> Unit,
    onNavigate: (String) -> Unit,
) {
    val m4 = d.summary.m4Consolidated
    val openAlerts = d.foci.rrtAlerts.count { it.status == "Open" }
    val lowStock = d.stock.count { it.lowStock || it.quantityAvailable < it.reorderThreshold }

    item {
        Column(Modifier.padding(horizontal = 16.dp, vertical = 16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            if (openAlerts > 0) Banner("$openAlerts active RRT foci alert${if (openAlerts > 1) "s" else ""} need dispatch", Brand.Danger, Icons.Filled.ReportProblem) { onNavigate(Routes.MAP) }
            if (lowStock > 0) Banner("$lowStock commodity item${if (lowStock > 1) "s" else ""} below reorder level", Brand.Warning, Icons.Filled.Warning) { onNavigate(Routes.STOCK) }
        }
    }
    item {
        Column(Modifier.padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                StatCard("Suspects tested", m4.totalSuspectsTested.toString(), Icons.Filled.Biotech, Brand.Navy, Modifier.weight(1f), caption = "IHIP M1 + M2")
                StatCard("P. falciparum", m4.pfCases.toString(), Icons.Filled.Coronavirus, Brand.Pf, Modifier.weight(1f), caption = "ACT-AL + PQ")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                StatCard("P. vivax", m4.pvCases.toString(), Icons.Filled.Coronavirus, Brand.Pv, Modifier.weight(1f), caption = "CQ + 14d PQ")
                StatCard("72h failures", m4.treatmentFailures72h.toString(), Icons.Filled.Medication, Brand.Danger, Modifier.weight(1f), caption = "Treatment failure")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                StatCard("Indigenous", m4.indigenousCases.toString(), Icons.Filled.ShieldMoon, Brand.Teal, Modifier.weight(1f), caption = "Target 2027: 0")
                StatCard("Imported", m4.importedCases.toString(), Icons.Filled.TaskAlt, Color(0xFFB86200), Modifier.weight(1f), caption = "Interstate / border")
            }
        }
    }
    item {
        SectionTitle("Quick actions", Modifier.padding(start = 16.dp, end = 8.dp, top = 20.dp))
        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            val actions = buildList {
                add(Triple("Log case", Icons.Filled.NoteAdd, Routes.NEW_CASE))
                add(Triple("Foci map", Icons.Filled.Map, Routes.MAP))
                add(Triple("Cleanups", Icons.Filled.ReportProblem, Routes.HAZARDS))
                add(Triple("IHIP sync", Icons.Filled.CloudSync, Routes.IHIP))
                add(Triple("Stock", Icons.Filled.Inventory2, Routes.STOCK))
                add(Triple("Assistant", Icons.Filled.SmartToy, Routes.CHAT))
            }
            items(actions) { (label, icon, route) -> QuickAction(label, icon) { onNavigate(route) } }
        }
    }
    item {
        AppCard(Modifier.padding(horizontal = 16.dp, vertical = 16.dp).fillMaxWidth()) {
            Text("Species distribution", style = MaterialTheme.typography.titleMedium)
            Text("All tested cases in scope", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.height(16.dp))
            SpeciesDonut(d.cases)
        }
    }
    item {
        val byBlock = d.cases.filter { it.species != "Negative" }.groupBy { it.block }.mapValues { it.value.size }
            .entries.sortedByDescending { it.value }.take(6)
        if (byBlock.isNotEmpty()) {
            AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
                Text("Positive cases by block", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(12.dp))
                val max = byBlock.maxOf { it.value }.coerceAtLeast(1)
                byBlock.forEach { (block, count) ->
                    Row(Modifier.padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(block, style = MaterialTheme.typography.bodySmall, modifier = Modifier.width(96.dp), maxLines = 1, overflow = TextOverflow.Ellipsis)
                        Box(Modifier.weight(1f).height(14.dp)) {
                            Box(
                                Modifier.fillMaxWidth(count.toFloat() / max).height(14.dp)
                                    .clip(RoundedCornerShape(50))
                                    .background(androidx.compose.ui.graphics.Brush.horizontalGradient(listOf(Brand.Royal, Brand.Teal)))
                            )
                        }
                        Text(count.toString(), style = MaterialTheme.typography.labelLarge, modifier = Modifier.padding(start = 8.dp).width(28.dp))
                    }
                }
            }
        }
    }
    item {
        SectionTitle("Recent cases", Modifier.padding(start = 16.dp, end = 8.dp, top = 16.dp), action = "See all") { onNavigate(Routes.CASES) }
    }
    items(d.cases.sortedByDescending { it.createdAt }.take(5), key = { it.id }) { c ->
        CaseCard(c, Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) { onOpenCase(c.id) }
    }
}

@Composable
private fun QuickAction(label: String, icon: ImageVector, onClick: () -> Unit) {
    GlassCard(
        modifier = Modifier.width(96.dp),
        onClick = onClick,
        tint = Brand.Royal,
        contentPadding = PaddingValues(vertical = 14.dp, horizontal = 8.dp),
    ) {
        Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
            Box(
                Modifier
                    .size(44.dp)
                    .clip(CircleShape)
                    .background(MaterialTheme.colorScheme.primary.copy(alpha = 0.14f))
                    .border(1.dp, Color.White.copy(alpha = 0.45f), CircleShape),
                contentAlignment = Alignment.Center,
            ) {
                Icon(icon, null, tint = MaterialTheme.colorScheme.primary)
            }
            Spacer(Modifier.height(8.dp))
            Text(label, style = MaterialTheme.typography.labelMedium, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
fun SpeciesDonut(cases: List<MalariaCase>) {
    val counts = Options.species.associateWith { sp -> cases.count { it.species == sp } }
    val total = counts.values.sum().coerceAtLeast(1)
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(130.dp), contentAlignment = Alignment.Center) {
            Canvas(Modifier.size(130.dp)) {
                val stroke = 22.dp.toPx()
                val arcSize = Size(size.width - stroke, size.height - stroke)
                val topLeft = Offset(stroke / 2, stroke / 2)
                drawArc(Color.LightGray.copy(alpha = 0.25f), 0f, 360f, false, topLeft, arcSize, style = Stroke(stroke))
                var start = -90f
                counts.forEach { (sp, n) ->
                    if (n > 0) {
                        val sweep = 360f * n / total
                        drawArc(speciesColor(sp), start + 1.5f, (sweep - 3f).coerceAtLeast(1f), false, topLeft, arcSize, style = Stroke(stroke, cap = StrokeCap.Butt))
                        start += sweep
                    }
                }
            }
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(cases.size.toString(), style = MaterialTheme.typography.headlineSmall)
                Text("cases", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        Spacer(Modifier.width(20.dp))
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            counts.forEach { (sp, n) ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(12.dp).clip(CircleShape).background(speciesColor(sp)))
                    Spacer(Modifier.width(8.dp))
                    Text(speciesShort(sp), style = MaterialTheme.typography.bodyMedium, modifier = Modifier.width(40.dp))
                    Text("$n", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold, modifier = Modifier.width(32.dp))
                    Text("${(n * 100f / total).toInt()}%", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
        }
    }
}
