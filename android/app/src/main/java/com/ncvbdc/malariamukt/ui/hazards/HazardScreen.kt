package com.ncvbdc.malariamukt.ui.hazards

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.CleaningServices
import androidx.compose.material.icons.filled.Directions
import androidx.compose.material.icons.filled.GpsFixed
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.PhotoLibrary
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.HazardReport
import com.ncvbdc.malariamukt.data.HazardStatusUpdate
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.DropdownField
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.GlassCard
import com.ncvbdc.malariamukt.ui.components.GradientHeader
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ResourceContent
import com.ncvbdc.malariamukt.ui.components.formatDateTime
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.map.severityColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.NetworkPhoto
import com.ncvbdc.malariamukt.util.checkPhotoQuality
import com.ncvbdc.malariamukt.util.createCameraUri
import com.ncvbdc.malariamukt.util.fetchLiveLocation
import com.ncvbdc.malariamukt.util.readUploadBytes
import com.ncvbdc.malariamukt.util.resolveFileName
import kotlinx.coroutines.launch

private fun hazardStatusColor(status: String): Color = when (status) {
    "Cleaned" -> Brand.Success
    "In Progress" -> Brand.Teal
    "Assigned" -> Brand.Info
    else -> Brand.Danger
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun HazardScreen(
    session: AuthSession,
    onBack: (() -> Unit)?,
    autoCameraTrigger: Int = 0,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val str = LocalStrings.current
    val snackbar = remember { SnackbarHostState() }

    val res = rememberResource(session.identifier, session.scopeDistrict) {
        if (session.isCitizen) Api.hazards(abhaId = session.identifier) else Api.hazards(district = session.scopeDistrict)
    }

    var mode by rememberSaveable { mutableStateOf(0) } // 0 = Report Danger (citizen), 1 = My Reports
    var statusFilter by rememberSaveable { mutableStateOf<String?>(null) }
    var editing by remember { mutableStateOf<HazardReport?>(null) }

    // Form state
    var hazardType by rememberSaveable { mutableStateOf(Options.hazardTypes.first()) }
    var severity by rememberSaveable { mutableStateOf("High") }
    var village by rememberSaveable { mutableStateOf("Chintalaveedhi") }
    var landmark by rememberSaveable { mutableStateOf("") }
    var description by rememberSaveable { mutableStateOf("") }
    var lat by rememberSaveable { mutableStateOf<Double?>(null) }
    var lon by rememberSaveable { mutableStateOf<Double?>(null) }
    var locStatus by rememberSaveable { mutableStateOf("Tap 'Use Live GPS' to attach exact spot") }
    var photoUri by remember { mutableStateOf<Uri?>(null) }
    var photoName by remember { mutableStateOf<String?>(null) }
    var cameraTempUri by remember { mutableStateOf<Uri?>(null) }
    var submitting by remember { mutableStateOf(false) }

    val cameraLauncher = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val uri = cameraTempUri
        if (ok && uri != null) {
            photoUri = uri
            photoName = "danger_${System.currentTimeMillis()}.jpg"
        }
    }

    val cameraPermLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            val uri = createCameraUri(context, "hazard")
            cameraTempUri = uri
            cameraLauncher.launch(uri)
        } else {
            scope.launch { snackbar.showSnackbar("Camera permission needed to take a live photo") }
        }
    }

    LaunchedEffect(autoCameraTrigger) {
        if (autoCameraTrigger > 0) {
            mode = 0
            val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
            if (granted) {
                val uri = createCameraUri(context, "hazard")
                cameraTempUri = uri
                cameraLauncher.launch(uri)
            } else {
                cameraPermLauncher.launch(Manifest.permission.CAMERA)
            }
        }
    }

    val galleryLauncher = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            photoUri = uri
            photoName = resolveFileName(context, uri, "hazard.jpg")
        }
    }

    fun requestGps() {
        locStatus = "Getting live GPS coordinates…"
        fetchLiveLocation(
            context = context,
            onResult = { la, lo, label ->
                lat = la
                lon = lo
                locStatus = "$label: ${"%.5f".format(la)}, ${"%.5f".format(lo)}"
            },
            onError = { msg -> locStatus = msg },
        )
    }

    val locPermLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { perms ->
        val ok = perms[Manifest.permission.ACCESS_FINE_LOCATION] == true ||
            perms[Manifest.permission.ACCESS_COARSE_LOCATION] == true
        if (ok) requestGps() else locStatus = "Location permission denied"
    }

    fun triggerLiveGps() {
        val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (fine || coarse) {
            requestGps()
        } else {
            locPermLauncher.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION))
        }
    }

    fun triggerLiveCamera() {
        val hasPerm = ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
        if (hasPerm) {
            val uri = createCameraUri(context, "hazard")
            cameraTempUri = uri
            cameraLauncher.launch(uri)
        } else {
            cameraPermLauncher.launch(Manifest.permission.CAMERA)
        }
    }

    LaunchedEffect(Unit) {
        if (session.isCitizen && lat == null) {
            val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
            val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
            if (fine || coarse) requestGps()
        }
    }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = { SnackbarHost(snackbar) },
        topBar = if (!session.isCitizen) {
            {
                TopAppBar(
                    title = {
                        Column {
                            Text("Danger & cleanup reports")
                            Text(session.scopeDistrict ?: "All India", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    },
                    navigationIcon = { if (onBack != null) IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
                    actions = { IconButton(onClick = res.reload) { Icon(Icons.Filled.Refresh, "Refresh") } },
                    windowInsets = WindowInsets.statusBars,
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
                )
            }
        } else ({}),
    ) { pad ->
        PullToRefreshBox(res.refreshing, res.reload, Modifier.padding(pad).fillMaxSize()) {
            LazyColumn(Modifier.fillMaxSize().imePadding(), contentPadding = PaddingValues(bottom = 28.dp)) {
                if (session.isCitizen) {
                    item {
                        GradientHeader(
                            title = str.hazardTitle,
                            subtitle = str.hazardSubtitle,
                            actions = {
                                IconButton(onClick = res.reload) { Icon(Icons.Filled.Refresh, "Refresh", tint = Color.White) }
                            },
                        ) {
                            Spacer(Modifier.height(14.dp))
                            SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                                listOf(str.reportDanger, "${str.myReports} (${res.data?.size ?: 0})").forEachIndexed { idx, label ->
                                    SegmentedButton(
                                        selected = mode == idx,
                                        onClick = { mode = idx },
                                        shape = SegmentedButtonDefaults.itemShape(idx, 2),
                                        label = { Text(label) },
                                    )
                                }
                            }
                        }
                    }
                }

                if (session.isCitizen && mode == 0) {
                    item {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                            // 1. Live Camera
                            GlassCard(Modifier.fillMaxWidth(), tint = Brand.Danger) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    IconBadge(Icons.Filled.CameraAlt, Brand.Danger)
                                    Spacer(Modifier.width(12.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text("1. Live photo of spot", style = MaterialTheme.typography.titleSmall)
                                        Text(photoName ?: "Capture stagnant water, drain or garbage", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                    if (photoUri != null) Pill("Attached", Brand.IndiaGreen, filled = true)
                                }
                                Spacer(Modifier.height(12.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                    Button(onClick = ::triggerLiveCamera, modifier = Modifier.weight(1f)) {
                                        Icon(Icons.Filled.CameraAlt, null, Modifier.size(18.dp))
                                        Spacer(Modifier.width(6.dp))
                                        Text(str.liveCamera)
                                    }
                                    OutlinedButton(onClick = { galleryLauncher.launch("image/*") }, modifier = Modifier.weight(1f)) {
                                        Icon(Icons.Filled.PhotoLibrary, null, Modifier.size(18.dp))
                                        Spacer(Modifier.width(6.dp))
                                        Text("Gallery")
                                    }
                                }
                            }

                            // 2. Live GPS Location
                            GlassCard(Modifier.fillMaxWidth(), tint = Brand.Teal) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    IconBadge(Icons.Filled.GpsFixed, Brand.Teal)
                                    Spacer(Modifier.width(12.dp))
                                    Column(Modifier.weight(1f)) {
                                        Text("2. Live GPS location", style = MaterialTheme.typography.titleSmall)
                                        Text(locStatus, style = MaterialTheme.typography.bodySmall, color = if (lat != null) Brand.IndiaGreen else MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                }
                                Spacer(Modifier.height(10.dp))
                                OutlinedButton(onClick = ::triggerLiveGps, modifier = Modifier.fillMaxWidth()) {
                                    Icon(Icons.Filled.LocationOn, null, Modifier.size(18.dp))
                                    Spacer(Modifier.width(6.dp))
                                    Text(if (lat == null) str.useLiveGps else "Refresh GPS")
                                }
                                Spacer(Modifier.height(10.dp))
                                OutlinedTextField(village, { village = it }, label = { Text("Village / Colony") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                                Spacer(Modifier.height(8.dp))
                                OutlinedTextField(landmark, { landmark = it }, label = { Text("Nearby landmark (e.g. near handpump / school)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                            }

                            // 3. Danger Details
                            GlassCard(Modifier.fillMaxWidth(), tint = Brand.Royal) {
                                Text("3. What is the problem?", style = MaterialTheme.typography.titleSmall)
                                Spacer(Modifier.height(8.dp))
                                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Options.hazardTypes.forEach { t ->
                                        FilterChip(selected = hazardType == t, onClick = { hazardType = t }, label = { Text(t) })
                                    }
                                }
                                Spacer(Modifier.height(10.dp))
                                Text("Urgency", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                Spacer(Modifier.height(6.dp))
                                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Options.hazardSeverities.forEach { sv ->
                                        FilterChip(
                                            selected = severity == sv,
                                            onClick = { severity = sv },
                                            label = { Text(sv) },
                                            colors = FilterChipDefaults.filterChipColors(
                                                selectedContainerColor = severityColor(sv).copy(alpha = 0.18f),
                                                selectedLabelColor = severityColor(sv),
                                            ),
                                        )
                                    }
                                }
                                Spacer(Modifier.height(10.dp))
                                OutlinedTextField(description, { description = it }, label = { Text("Details for cleanup team") }, minLines = 3, modifier = Modifier.fillMaxWidth())
                            }

                            Button(
                                onClick = {
                                    val useLat = lat ?: 18.084
                                    val useLon = lon ?: 82.663
                                    submitting = true
                                    scope.launch {
                                        try {
                                            val uri = photoUri
                                            val bytes = if (uri != null) readUploadBytes(context, uri, "image/jpeg") else null
                                            val qcError = if (bytes != null) checkPhotoQuality(bytes) else null
                                            if (qcError != null) {
                                                snackbar.showSnackbar(qcError)
                                            } else {
                                                val created = Api.createHazard(
                                                    reporterAbha = session.identifier,
                                                    reporterName = session.userName,
                                                    reporterRole = session.role,
                                                    hazardType = hazardType,
                                                    severity = severity,
                                                    description = description.trim(),
                                                    district = session.district.ifBlank { "Alluri Sitharama Raju" },
                                                    block = session.block.ifBlank { "Paderu" },
                                                    village = village.trim(),
                                                    addressHint = landmark.trim(),
                                                    latitude = useLat,
                                                    longitude = useLon,
                                                    photoName = photoName,
                                                    photoMime = "image/jpeg",
                                                    photoBytes = bytes,
                                                )
                                                photoUri = null; photoName = null; description = ""; landmark = ""
                                                snackbar.showSnackbar("Reported ${created.reportUid}! Cleanup team notified.")
                                                res.reload()
                                                mode = 1
                                            }
                                        } catch (e: Exception) {
                                            snackbar.showSnackbar(e.message ?: "Submit failed")
                                        }
                                        submitting = false
                                    }
                                },
                                enabled = !submitting && village.isNotBlank(),
                                colors = ButtonDefaults.buttonColors(containerColor = Brand.Danger),
                                modifier = Modifier.fillMaxWidth().height(54.dp),
                                shape = MaterialTheme.shapes.medium,
                            ) {
                                if (submitting) CircularProgressIndicator(Modifier.size(22.dp), color = Color.White, strokeWidth = 2.dp)
                                else {
                                    Icon(Icons.Filled.ReportProblem, null)
                                    Spacer(Modifier.width(8.dp))
                                    Text(str.submitCleanup)
                                }
                            }
                        }
                    }
                } else {
                    if (!session.isCitizen) {
                        item {
                            LazyRow(contentPadding = PaddingValues(horizontal = 16.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                item { FilterChip(statusFilter == null, { statusFilter = null }, { Text("All") }) }
                                items(Options.hazardStatuses) { st ->
                                    FilterChip(statusFilter == st, { statusFilter = if (statusFilter == st) null else st }, { Text(st) })
                                }
                            }
                        }
                    }
                    item {
                        ResourceContent(res) { all ->
                            val list = all.filter { statusFilter == null || it.status == statusFilter }
                            if (list.isEmpty()) {
                                EmptyView("No danger reports yet", "Stagnant water and mosquito breeding cleanup requests will appear here.", icon = Icons.Filled.CleaningServices)
                            } else {
                                Column(verticalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.padding(top = 8.dp)) {
                                    list.forEach { h ->
                                        HazardCard(h, canManage = session.canManage) { editing = h }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    editing?.let { h ->
        HazardActionDialog(h, onDismiss = { editing = null }) { st, team, notes ->
            editing = null
            scope.launch {
                try {
                    Api.updateHazard(h.id, HazardStatusUpdate(st, team, notes))
                    snackbar.showSnackbar("${h.reportUid} updated to $st")
                    res.reload()
                } catch (e: Exception) {
                    snackbar.showSnackbar(e.message ?: "Update failed")
                }
            }
        }
    }
}

@Composable
private fun HazardCard(h: HazardReport, canManage: Boolean, onManage: () -> Unit) {
    val context = LocalContext.current
    val sevCol = severityColor(h.severity)
    val stCol = hazardStatusColor(h.status)
    AppCard(Modifier.padding(horizontal = 16.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(if (h.status == "Cleaned") Icons.Filled.CheckCircle else Icons.Filled.ReportProblem, stCol)
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("${h.reportUid} · ${h.hazardType}", style = MaterialTheme.typography.titleSmall)
                Text("${h.village}, ${h.block} · ${formatDateTime(h.createdAt)}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Pill(h.status, stCol, filled = h.status == "Reported")
        }
        if (h.photoUrl.isNotBlank()) {
            Spacer(Modifier.height(10.dp))
            NetworkPhoto(
                relativeUrl = h.photoUrl,
                contentDescription = h.hazardType,
                modifier = Modifier.fillMaxWidth().height(160.dp).clip(RoundedCornerShape(14.dp)),
            )
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Pill("${h.severity} urgency", sevCol)
            Pill("Team: ${h.assignedTeam}", Brand.Navy)
        }
        if (h.addressHint.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text("Spot: ${h.addressHint}", style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.SemiBold)
        }
        if (h.description.isNotBlank()) {
            Spacer(Modifier.height(4.dp))
            Text(h.description, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        if (h.resolutionNotes.isNotBlank()) {
            Spacer(Modifier.height(6.dp))
            Text("Cleanup note: ${h.resolutionNotes}", style = MaterialTheme.typography.bodySmall, color = Brand.Success)
        }
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = {
                val uri = Uri.parse("https://www.google.com/maps/dir/?api=1&destination=${h.latitude},${h.longitude}")
                runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, uri)) }
            }) {
                Icon(Icons.Filled.Directions, null, Modifier.size(18.dp))
                Spacer(Modifier.width(6.dp))
                Text("Map (${"%.4f".format(h.latitude)}, ${"%.4f".format(h.longitude)})")
            }
            if (canManage) {
                Button(onClick = onManage) { Text("Assign / Clean") }
            }
        }
    }
}

@Composable
private fun HazardActionDialog(h: HazardReport, onDismiss: () -> Unit, onSave: (String, String, String) -> Unit) {
    var status by remember { mutableStateOf(if (h.status == "Reported") "Assigned" else h.status) }
    var team by remember { mutableStateOf(if (h.assignedTeam == "Pending Assignment") "${h.block} Sanitation & Larvicide Team" else h.assignedTeam) }
    var notes by remember { mutableStateOf(h.resolutionNotes) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Update ${h.reportUid}") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Status", Options.hazardStatuses, status, { status = it }, Modifier.fillMaxWidth())
                OutlinedTextField(team, { team = it }, label = { Text("Assigned cleanup team") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(notes, { notes = it }, label = { Text("Cleanup / larvicide notes") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = { Button(onClick = { onSave(status, team.trim(), notes.trim()) }) { Text("Save") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
