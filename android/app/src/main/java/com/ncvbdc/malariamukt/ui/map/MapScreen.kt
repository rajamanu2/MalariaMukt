package com.ncvbdc.malariamukt.ui.map

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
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
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CenterFocusStrong
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Directions
import androidx.compose.material.icons.filled.GroupAdd
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material.icons.filled.ShieldMoon
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SmallFloatingActionButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.GisFoci
import com.ncvbdc.malariamukt.data.GisPin
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.RrtAlert
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ResourceContent
import com.ncvbdc.malariamukt.ui.components.SectionTitle
import com.ncvbdc.malariamukt.ui.components.SpeciesBadge
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.speciesShort
import com.ncvbdc.malariamukt.ui.components.statusColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.GoogleMapsHelper
import com.ncvbdc.malariamukt.util.LiveGisWebMapView
import kotlinx.coroutines.launch
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min

fun severityColor(sev: String): Color = when (sev.lowercase()) {
    "critical" -> Brand.Danger
    "high" -> Color(0xFFE65100)
    "medium", "moderate" -> Brand.Warning
    else -> Brand.Info
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MapScreen(session: AuthSession, onOpenCase: (Int) -> Unit) {
    val res = rememberResource(session.scopeDistrict) { Api.gisFoci(session.scopeDistrict) }
    val scope = rememberCoroutineScope()
    var speciesFilter by remember { mutableStateOf<String?>(null) }
    var selected by remember { mutableStateOf<GisPin?>(null) }
    var dispatching by remember { mutableStateOf<RrtAlert?>(null) }
    var message by remember { mutableStateOf<String?>(null) }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text("GIS foci & hotspots")
                        Text(session.scopeDistrict ?: "All India", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { pad ->
        PullToRefreshBox(res.refreshing, res.reload, Modifier.padding(pad).fillMaxSize()) {
            ResourceContent(res) { foci ->
                val pins = foci.pins.filter { speciesFilter == null || it.species == speciesFilter }
                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(speciesFilter == null, { speciesFilter = null }, { Text("All (${foci.pins.size})") }) }
                            items(Options.species) { sp ->
                                FilterChip(
                                    selected = speciesFilter == sp,
                                    onClick = { speciesFilter = if (speciesFilter == sp) null else sp },
                                    label = { Text("${speciesShort(sp)} (${foci.pins.count { it.species == sp }})") },
                                    leadingIcon = { Box(Modifier.size(10.dp).clip(CircleShape).background(speciesColor(sp))) },
                                    colors = FilterChipDefaults.filterChipColors(selectedContainerColor = speciesColor(sp).copy(alpha = 0.18f)),
                                )
                            }
                        }
                    }
                    item {
                        LiveGisWebMapView(
                            mapUrl = GoogleMapsHelper.buildGisMapEmbedUrl(
                                baseUrl = Api.baseUrl,
                                district = session.scopeDistrict,
                                species = speciesFilter,
                            ),
                            modifier = Modifier.padding(16.dp).fillMaxWidth().height(400.dp),
                        )
                    }
                    selected?.let { p ->
                        item {
                            AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth(), onClick = { onOpenCase(p.id) }) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Column(Modifier.weight(1f)) {
                                        Text(p.patientName, style = MaterialTheme.typography.titleMedium)
                                        Text("${p.caseUid} · ${p.village}, ${p.block}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                    IconButton(onClick = { selected = null }) { Icon(Icons.Filled.Close, "Close") }
                                }
                                Spacer(Modifier.height(6.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                                    SpeciesBadge(p.species)
                                    if (p.locationShared) {
                                        Pill("GPS Live", Brand.Teal, filled = true)
                                    }
                                }
                                if (p.regimenName.isNotBlank()) {
                                    Spacer(Modifier.height(6.dp))
                                    Text(p.regimenName, style = MaterialTheme.typography.bodySmall)
                                }
                                Spacer(Modifier.height(8.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    FilledTonalButton(onClick = { onOpenCase(p.id) }) { Text("Open dossier") }
                                    DirectionsButton(p.latitude, p.longitude)
                                }
                            }
                        }
                    }
                    item { Legend(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) }
                    item {
                        val open = foci.rrtAlerts.count { it.status == "Open" }
                        SectionTitle("RRT outbreak alerts", Modifier.padding(horizontal = 16.dp))
                        Text(
                            "$open open · ${foci.rrtAlerts.size} total 1 km clusters",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.padding(horizontal = 16.dp),
                        )
                        message?.let { Text(it, color = Brand.Success, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp)) }
                    }
                    if (foci.rrtAlerts.isEmpty()) item { EmptyView("No active clusters", "No RRT cluster alerts in this area.", icon = Icons.Filled.ShieldMoon) }
                    items(foci.rrtAlerts, key = { it.id }) { a ->
                        AlertCard(a, canDispatch = session.level >= 3) { dispatching = a }
                    }
                }
            }
        }
    }

    dispatching?.let { a ->
        DispatchDialog(a, onDismiss = { dispatching = null }) { team, status ->
            dispatching = null
            scope.launch {
                message = try { Api.dispatchRrt(a.id, team, status); "${a.alertUid} → $status ($team)" } catch (e: Exception) { e.message }
                res.reload()
            }
        }
    }
}

@Composable
private fun DirectionsButton(lat: Double, lon: Double) {
    val context = LocalContext.current
    OutlinedButton(onClick = {
        GoogleMapsHelper.navigateInGoogleMaps(context, "Malaria Outbreak Pin", lat, lon)
    }) {
        Icon(Icons.Filled.Directions, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Directions")
    }
}

@Composable
private fun AlertCard(a: RrtAlert, canDispatch: Boolean, onDispatch: () -> Unit) {
    val sev = severityColor(a.severity)
    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth(), containerColor = if (a.status == "Open") sev.copy(alpha = 0.06f) else MaterialTheme.colorScheme.surface) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(44.dp).clip(CircleShape).background(sev.copy(alpha = 0.15f)), contentAlignment = Alignment.Center) {
                Text("${a.caseCount1km}", color = sev, style = MaterialTheme.typography.titleMedium)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("${a.alertUid} — ${a.village}", style = MaterialTheme.typography.titleSmall)
                Text("${a.block}, ${a.district}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.height(4.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Pill(a.severity, sev)
                    Pill(a.status, statusColor(a.status), filled = a.status == "Open")
                }
            }
        }
        if (a.assignedTeam.isNotBlank() && a.status != "Open") {
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Filled.CheckCircle, null, tint = Brand.Success, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text(a.assignedTeam, style = MaterialTheme.typography.bodySmall, color = Brand.Success, fontWeight = FontWeight.SemiBold)
            }
        }
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (canDispatch && a.status != "Resolved") {
                Button(onClick = onDispatch) {
                    Icon(Icons.Filled.GroupAdd, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp))
                    Text(if (a.status == "Open") "Dispatch RRT" else "Update")
                }
            }
            DirectionsButton(a.latitude, a.longitude)
        }
    }
}

@Composable
private fun DispatchDialog(a: RrtAlert, onDismiss: () -> Unit, onConfirm: (String, String) -> Unit) {
    var team by remember { mutableStateOf(a.assignedTeam.ifBlank { "${a.block} RRT-1" }) }
    var status by remember { mutableStateOf(if (a.status == "Open") "Dispatched" else "Resolved") }
    AlertDialog(
        onDismissRequest = onDismiss,
        icon = { Icon(Icons.Filled.GroupAdd, null) },
        title = { Text("Rapid Response Team") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("${a.alertUid} · ${a.village} — ${a.caseCount1km} cases within 1 km (${a.severity})", style = MaterialTheme.typography.bodyMedium)
                OutlinedTextField(team, { team = it }, label = { Text("Assigned team") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("Dispatched", "Resolved").forEach { s ->
                        FilterChip(status == s, { status = s }, { Text(s) })
                    }
                }
            }
        },
        confirmButton = { Button(onClick = { onConfirm(team.trim(), status) }, enabled = team.trim().length >= 2) { Text("Confirm") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun Legend(modifier: Modifier = Modifier) {
    Surface(modifier.fillMaxWidth(), shape = MaterialTheme.shapes.medium, color = MaterialTheme.colorScheme.surface) {
        Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Options.species.forEach { sp ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(10.dp).clip(CircleShape).background(speciesColor(sp)))
                    Spacer(Modifier.width(4.dp))
                    Text(speciesShort(sp), style = MaterialTheme.typography.labelSmall)
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(12.dp).clip(CircleShape).background(Brand.Danger.copy(alpha = 0.3f)))
                Spacer(Modifier.width(4.dp))
                Text("RRT 1 km", style = MaterialTheme.typography.labelSmall)
            }
        }
    }
}

/** Offline vector foci map: projects GPS points into the canvas with pinch-zoom and pan. */
@Composable
private fun FociMap(
    pins: List<GisPin>,
    alerts: List<RrtAlert>,
    selected: GisPin?,
    onSelect: (GisPin?) -> Unit,
    modifier: Modifier = Modifier,
) {
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }
    val measurer = rememberTextMeasurer()
    val density = LocalDensity.current
    val pulse by rememberInfiniteTransition(label = "pulse").animateFloat(
        0f, 1f, infiniteRepeatable(tween(1800, easing = LinearEasing), RepeatMode.Restart), label = "p",
    )
    val gridColor = MaterialTheme.colorScheme.outlineVariant
    val labelColor = MaterialTheme.colorScheme.onSurface
    val bgTop = MaterialTheme.colorScheme.surface
    val bgBottom = MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.35f)

    // Geographic bounds
    val lats = pins.map { it.latitude } + alerts.map { it.latitude }
    val lons = pins.map { it.longitude } + alerts.map { it.longitude }
    val minLat = lats.minOrNull() ?: 17.5; val maxLat = lats.maxOrNull() ?: 18.5
    val minLon = lons.minOrNull() ?: 82.0; val maxLon = lons.maxOrNull() ?: 83.0
    val latSpan = max(maxLat - minLat, 0.05); val lonSpan = max(maxLon - minLon, 0.05)
    val cLat = (minLat + maxLat) / 2; val cLon = (minLon + maxLon) / 2

    fun project(lat: Double, lon: Double, w: Float, h: Float): Offset {
        val pad = 0.82f
        val s = min(w / lonSpan, h / latSpan).toFloat() * pad
        val x = w / 2 + ((lon - cLon) * s).toFloat()
        val y = h / 2 - ((lat - cLat) * s).toFloat()
        return Offset(x * scale + offset.x, y * scale + offset.y)
    }

    Box(modifier.clip(RoundedCornerShape(24.dp)).background(Brush.verticalGradient(listOf(bgTop, bgBottom)))) {
        Canvas(
            Modifier
                .fillMaxSize()
                .pointerInput(Unit) {
                    detectTransformGestures { centroid, pan, zoom, _ ->
                        val newScale = (scale * zoom).coerceIn(1f, 10f)
                        val factor = newScale / scale
                        offset = (offset - centroid) * factor + centroid + pan
                        scale = newScale
                        if (scale == 1f) offset = Offset.Zero
                    }
                }
                .pointerInput(pins, scale, offset) {
                    detectTapGestures { tap ->
                        val w = size.width.toFloat(); val h = size.height.toFloat()
                        val hit = pins.minByOrNull { p -> project(p.latitude, p.longitude, w, h).let { hypot(it.x - tap.x, it.y - tap.y) } }
                        val dist = hit?.let { p -> project(p.latitude, p.longitude, w, h).let { hypot(it.x - tap.x, it.y - tap.y) } }
                        onSelect(if (dist != null && dist < with(density) { 28.dp.toPx() }) hit else null)
                    }
                }
        ) {
            val w = size.width; val h = size.height
            // Grid
            val step = 48.dp.toPx() * scale
            if (step > 8f) {
                var gx = offset.x % step
                while (gx < w) { drawLine(gridColor, Offset(gx, 0f), Offset(gx, h), 1f); gx += step }
                var gy = offset.y % step
                while (gy < h) { drawLine(gridColor, Offset(0f, gy), Offset(w, gy), 1f); gy += step }
            }
            // RRT alert zones
            alerts.forEach { a ->
                val c = project(a.latitude, a.longitude, w, h)
                val col = if (a.status == "Open") severityColor(a.severity) else Brand.Navy
                val base = (22.dp.toPx() + a.caseCount1km * 3.dp.toPx()) * min(scale, 3f)
                drawCircle(col.copy(alpha = 0.12f), base, c)
                drawCircle(col.copy(alpha = 0.6f), base, c, style = Stroke(1.5.dp.toPx()))
                if (a.status == "Open") {
                    drawCircle(col.copy(alpha = (1f - pulse) * 0.5f), base * (1f + pulse * 0.6f), c, style = Stroke(2.dp.toPx()))
                }
                val layout = measurer.measure(a.village, TextStyle(fontSize = 10.sp, fontWeight = FontWeight.Bold, color = labelColor))
                drawText(layout, topLeft = Offset(c.x - layout.size.width / 2f, c.y + base + 2.dp.toPx()))
            }
            // Case pins
            pins.forEach { p ->
                val c = project(p.latitude, p.longitude, w, h)
                val isSel = selected?.id == p.id
                val r = (if (p.severeDangerSigns) 8.dp else 6.dp).toPx() * (if (isSel) 1.5f else 1f)
                drawCircle(Color.Black.copy(alpha = 0.15f), r + 1.5.dp.toPx(), c + Offset(0f, 1.5.dp.toPx()))
                drawCircle(Color.White, r + 2.dp.toPx(), c)
                drawCircle(speciesColor(p.species), r, c)
                if (p.severeDangerSigns) drawCircle(Brand.Danger, r + 5.dp.toPx(), c, style = Stroke(1.5.dp.toPx()))
            }
        }

        // Zoom controls
        Column(Modifier.align(Alignment.TopEnd).padding(10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            SmallFloatingActionButton(onClick = { scale = (scale * 1.5f).coerceAtMost(10f) }, containerColor = MaterialTheme.colorScheme.surface) { Icon(Icons.Filled.Add, "Zoom in") }
            SmallFloatingActionButton(onClick = { scale = (scale / 1.5f).coerceAtLeast(1f); if (scale == 1f) offset = Offset.Zero }, containerColor = MaterialTheme.colorScheme.surface) { Icon(Icons.Filled.Remove, "Zoom out") }
            SmallFloatingActionButton(onClick = { scale = 1f; offset = Offset.Zero }, containerColor = MaterialTheme.colorScheme.surface) { Icon(Icons.Filled.CenterFocusStrong, "Reset") }
        }
        Surface(Modifier.align(Alignment.BottomStart).padding(10.dp), shape = RoundedCornerShape(50), color = MaterialTheme.colorScheme.surface.copy(alpha = 0.9f)) {
            Text("${pins.size} cases · ${alerts.size} clusters · pinch to zoom", style = MaterialTheme.typography.labelSmall, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
        }
        if (pins.isEmpty() && alerts.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { IconBadge(Icons.Filled.ShieldMoon, Brand.Teal, 56) }
        }
    }
}
