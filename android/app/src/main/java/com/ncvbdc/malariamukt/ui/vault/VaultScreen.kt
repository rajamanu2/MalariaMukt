package com.ncvbdc.malariamukt.ui.vault

import android.Manifest
import android.content.pm.PackageManager
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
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
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.CameraAlt
import androidx.compose.material.icons.filled.CloudDone
import androidx.compose.material.icons.filled.DeleteOutline
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.PhotoLibrary
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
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
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.VaultDocument
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.DropdownField
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.ErrorView
import com.ncvbdc.malariamukt.ui.components.GlassCard
import com.ncvbdc.malariamukt.ui.components.GradientHeader
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.LoadingView
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.UiState
import com.ncvbdc.malariamukt.ui.components.formatDate
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.riskColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import com.ncvbdc.malariamukt.util.NetworkPhoto
import com.ncvbdc.malariamukt.util.TextSanitizer
import com.ncvbdc.malariamukt.util.createCameraUri
import com.ncvbdc.malariamukt.util.readUploadBytes
import com.ncvbdc.malariamukt.util.resolveFileName
import kotlinx.coroutines.launch

private data class PendingDoc(val uri: Uri, val fileName: String, val mimeType: String)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VaultScreen(session: AuthSession, onAskAi: () -> Unit, onBack: (() -> Unit)? = null) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val str = LocalStrings.current
    val snackbar = remember { SnackbarHostState() }
    var selectedFolder by rememberSaveable { mutableStateOf<String?>(null) }
    var pendingDoc by remember { mutableStateOf<PendingDoc?>(null) }
    var optimisticDocs by remember { mutableStateOf<List<VaultDocument>>(emptyList()) }
    var invalidAlertDoc by remember { mutableStateOf<VaultDocument?>(null) }
    var cameraUri by remember { mutableStateOf<Uri?>(null) }
    var busy by remember { mutableStateOf(false) }

    val res = rememberResource(session.identifier) { Api.vaultDocuments(session.identifier) }

    val cameraLauncher = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        val uri = cameraUri
        if (ok && uri != null) {
            pendingDoc = PendingDoc(uri, "scan_${System.currentTimeMillis()}.jpg", "image/jpeg")
        }
    }

    val cameraPermLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) {
            val uri = createCameraUri(context, "vault")
            cameraUri = uri
            cameraLauncher.launch(uri)
        } else {
            scope.launch { snackbar.showSnackbar("Camera permission is needed to scan reports") }
        }
    }

    val galleryLauncher = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            val name = resolveFileName(context, uri, "report_upload")
            val mime = context.contentResolver.getType(uri) ?: "application/octet-stream"
            pendingDoc = PendingDoc(uri, name, mime)
        }
    }

    fun launchCamera() {
        val hasPerm = ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED
        if (hasPerm) {
            val uri = createCameraUri(context, "vault")
            cameraUri = uri
            cameraLauncher.launch(uri)
        } else {
            cameraPermLauncher.launch(Manifest.permission.CAMERA)
        }
    }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        snackbarHost = { SnackbarHost(snackbar) },
    ) { pad ->
        PullToRefreshBox(res.refreshing, res.reload, Modifier.padding(pad).fillMaxSize()) {
            LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 24.dp)) {
                item {
                    GradientHeader(
                        title = str.vaultTitle,
                        subtitle = "${session.firstName} · ABHA ${session.identifier}",
                        onBack = onBack,
                        actions = {
                            IconButton(onClick = res.reload) { Icon(Icons.Filled.Refresh, "Refresh", tint = Color.White) }
                        },
                    ) {
                        Spacer(Modifier.height(14.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                            Surface(
                                shape = RoundedCornerShape(50),
                                color = Brand.IndiaGreen.copy(alpha = 0.85f),
                                border = BorderStroke(1.dp, Color.White.copy(alpha = 0.30f)),
                            ) {
                                Row(Modifier.padding(horizontal = 10.dp, vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Icon(Icons.Filled.CloudDone, null, tint = Color.White, modifier = Modifier.size(15.dp))
                                    Spacer(Modifier.width(5.dp))
                                    Text(str.syncedToRag, color = Color.White, style = MaterialTheme.typography.labelSmall)
                                }
                            }
                            res.data?.let { v ->
                                Surface(
                                    shape = RoundedCornerShape(50),
                                    color = Color.White.copy(alpha = 0.15f),
                                    border = BorderStroke(1.dp, Color.White.copy(alpha = 0.30f)),
                                ) {
                                    Row(Modifier.padding(horizontal = 10.dp, vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
                                        Icon(Icons.Filled.Folder, null, tint = Color.White, modifier = Modifier.size(15.dp))
                                        Spacer(Modifier.width(5.dp))
                                        Text("${v.documents.size} files", color = Color.White, style = MaterialTheme.typography.labelSmall)
                                    }
                                }
                            }
                        }
                    }
                }

                item {
                    GlassCard(Modifier.padding(16.dp).fillMaxWidth(), tint = Brand.Royal) {
                        Text(str.addScanReport, style = MaterialTheme.typography.titleMedium)
                        Text(
                            "Files are saved in your personal ABHA folder and linked to the AI Assistant.",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        Spacer(Modifier.height(12.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            Button(onClick = ::launchCamera, enabled = !busy, modifier = Modifier.weight(1f)) {
                                Icon(Icons.Filled.CameraAlt, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(6.dp))
                                Text(str.camera)
                            }
                            OutlinedButton(onClick = { galleryLauncher.launch("*/*") }, enabled = !busy, modifier = Modifier.weight(1f)) {
                                Icon(Icons.Filled.PhotoLibrary, null, Modifier.size(18.dp))
                                Spacer(Modifier.width(6.dp))
                                Text(str.galleryFile)
                            }
                        }
                        if (busy) {
                            Spacer(Modifier.height(10.dp))
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
                                Spacer(Modifier.width(8.dp))
                                Text("Uploading & analyzing report…", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }

                when (val s = res.state) {
                    is UiState.Loading -> item { LoadingView() }
                    is UiState.Error -> item { ErrorView(s.message, onRetry = res.reload) }
                    is UiState.Success -> {
                        val vault = s.data
                        val merged = (optimisticDocs + vault.documents)
                            .distinctBy { "${it.source}_${it.id}" }
                            .sortedByDescending { it.createdAt }
                        val shown = merged.filter { selectedFolder == null || it.folder == selectedFolder }

                        item {
                            LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                item {
                                    FilterChip(
                                        selected = selectedFolder == null,
                                        onClick = { selectedFolder = null },
                                        label = { Text("All (${merged.size})") },
                                    )
                                }
                                items(vault.folders) { fc ->
                                    FilterChip(
                                        selected = selectedFolder == fc.name,
                                        onClick = { selectedFolder = if (selectedFolder == fc.name) null else fc.name },
                                        label = { Text("${fc.name} (${fc.count})") },
                                    )
                                }
                            }
                            Spacer(Modifier.height(8.dp))
                        }

                        if (shown.isEmpty()) {
                            item {
                                EmptyView(
                                    "Your folder is empty",
                                    "Tap Camera or Gallery / File above to save scan reports and sync them with AI.",
                                    icon = Icons.Filled.Folder,
                                )
                            }
                        }

                        items(shown, key = { "${it.source}_${it.id}" }) { doc ->
                            VaultDocCard(
                                doc = doc,
                                onAskAi = onAskAi,
                                onDelete = if (doc.source == "vault") {
                                    {
                                        busy = true
                                        scope.launch {
                                            try {
                                                Api.deleteVaultDocument(doc.id)
                                                optimisticDocs = optimisticDocs.filterNot { it.source == "vault" && it.id == doc.id }
                                                res.reload()
                                                scope.launch { snackbar.showSnackbar("Removed from folder") }
                                            } catch (e: Exception) {
                                                snackbar.showSnackbar(e.message ?: "Delete failed")
                                            }
                                            busy = false
                                        }
                                    }
                                } else null,
                            )
                        }
                    }
                }
            }
        }
    }

    pendingDoc?.let { pd ->
        VaultUploadDialog(
            fileName = pd.fileName,
            onDismiss = { pendingDoc = null },
            onUpload = { folder, title, notes ->
                pendingDoc = null
                busy = true
                scope.launch {
                    try {
                        val bytes = readUploadBytes(context, pd.uri, pd.mimeType)
                        val mime = if (pd.mimeType.startsWith("image/", true)) "image/jpeg" else pd.mimeType
                        val created = Api.uploadVaultDocument(
                            abhaId = session.identifier,
                            patientName = session.userName,
                            folder = folder,
                            title = title,
                            notes = notes,
                            fileName = pd.fileName,
                            mime = mime,
                            bytes = bytes,
                        )
                        optimisticDocs = listOf(created) + optimisticDocs.filterNot { it.source == created.source && it.id == created.id }
                        selectedFolder = null
                        res.reload()
                        if (created.aiRiskLevel.equals("Invalid", ignoreCase = true)) {
                            invalidAlertDoc = created
                        } else {
                            scope.launch { snackbar.showSnackbar("Saved to '$folder' & analyzed by AI") }
                        }
                    } catch (e: Exception) {
                        snackbar.showSnackbar(e.message ?: "Upload failed")
                    }
                    busy = false
                }
            },
        )
    }

    invalidAlertDoc?.let { badDoc ->
        AlertDialog(
            onDismissRequest = { invalidAlertDoc = null },
            icon = { Icon(Icons.Filled.Warning, null, tint = Brand.Danger) },
            title = { Text("Not a Medical Report") },
            text = { Text(TextSanitizer.cleanUserText(badDoc.aiSummary)) },
            confirmButton = {
                Button(
                    onClick = {
                        val docToDelete = badDoc
                        invalidAlertDoc = null
                        busy = true
                        scope.launch {
                            try {
                                Api.deleteVaultDocument(docToDelete.id)
                                optimisticDocs = optimisticDocs.filterNot { it.source == "vault" && it.id == docToDelete.id }
                                res.reload()
                                scope.launch { snackbar.showSnackbar("Non-medical file removed") }
                            } catch (e: Exception) {
                                snackbar.showSnackbar(e.message ?: "Delete failed")
                            }
                            busy = false
                        }
                    },
                ) { Text("Delete") }
            },
            dismissButton = {
                TextButton(onClick = { invalidAlertDoc = null }) { Text("Keep") }
            },
        )
    }
}

@Composable
private fun VaultDocCard(doc: VaultDocument, onAskAi: () -> Unit, onDelete: (() -> Unit)?) {
    val isImage = doc.contentType.startsWith("image/", ignoreCase = true) ||
        doc.fileName.lowercase().let { it.endsWith(".jpg") || it.endsWith(".jpeg") || it.endsWith(".png") }

    AppCard(Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth()) {
        Row(verticalAlignment = Alignment.Top) {
            if (isImage && doc.fileUrl.isNotBlank()) {
                NetworkPhoto(
                    relativeUrl = doc.fileUrl,
                    contentDescription = doc.title,
                    modifier = Modifier.size(64.dp).clip(RoundedCornerShape(12.dp)),
                )
            } else {
                IconBadge(Icons.Filled.Description, Brand.Info, 48)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(doc.title, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text("${doc.fileName} · ${formatDate(doc.createdAt)}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Pill(doc.folder, Brand.Navy)
                    if (doc.aiRiskLevel.isNotBlank()) {
                        val pillLabel = when (doc.aiRiskLevel.lowercase()) {
                            "invalid" -> "Not a Medical Report"
                            "unknown" -> "Needs Review"
                            else -> "${doc.aiRiskLevel} risk"
                        }
                        Pill(pillLabel, riskColor(doc.aiRiskLevel))
                    }
                    if (doc.syncedToRag) Pill(LocalStrings.current.syncedToRag, Brand.IndiaGreen)
                }
            }
        }
        if (doc.notes.isNotBlank()) {
            Spacer(Modifier.height(8.dp))
            Text(doc.notes, style = MaterialTheme.typography.bodySmall)
        }
        if (doc.aiSummary.isNotBlank()) {
            Spacer(Modifier.height(8.dp))
            Surface(shape = MaterialTheme.shapes.small, color = Brand.Mixed.copy(alpha = 0.08f)) {
                Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Filled.AutoAwesome, null, tint = Brand.Mixed, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(8.dp))
                    Text(TextSanitizer.cleanUserText(doc.aiSummary), style = MaterialTheme.typography.bodySmall)
                }
            }
        }
        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            FilledTonalButton(onClick = onAskAi, contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp)) {
                Icon(Icons.Filled.AutoAwesome, null, Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text(LocalStrings.current.askAiAboutThis)
            }
            Spacer(Modifier.weight(1f))
            if (onDelete != null) {
                IconButton(onClick = onDelete) {
                    Icon(Icons.Filled.DeleteOutline, "Delete", tint = MaterialTheme.colorScheme.error)
                }
            }
        }
    }
}

@Composable
private fun VaultUploadDialog(fileName: String, onDismiss: () -> Unit, onUpload: (String, String, String) -> Unit) {
    var folder by remember { mutableStateOf(Options.vaultFolders.first()) }
    var title by remember { mutableStateOf(fileName.substringBeforeLast('.').ifBlank { "Scan Report" }) }
    var notes by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        icon = { Icon(Icons.Filled.Folder, null) },
        title = { Text("Save to Health Vault") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DropdownField("Folder", Options.vaultFolders, folder, { folder = it }, Modifier.fillMaxWidth())
                OutlinedTextField(title, { title = it }, label = { Text("Document title") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(notes, { notes = it }, label = { Text("Notes / symptoms (optional)") }, minLines = 2, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(onClick = { onUpload(folder, title.trim().ifBlank { fileName }, notes.trim()) }, enabled = title.isNotBlank()) {
                Text("Save & Sync")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}
