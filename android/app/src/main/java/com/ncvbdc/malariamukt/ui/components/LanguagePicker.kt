package com.ncvbdc.malariamukt.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Translate
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.i18n.LanguageCatalog
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.theme.Brand

@Composable
fun LanguagePillButton(
    langCode: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    onDark: Boolean = true,
) {
    val lang = LanguageCatalog.find(langCode)
    Surface(
        onClick = onClick,
        modifier = modifier,
        shape = RoundedCornerShape(50),
        color = if (onDark) Color.White.copy(alpha = 0.16f) else MaterialTheme.colorScheme.primaryContainer,
        contentColor = if (onDark) Color.White else MaterialTheme.colorScheme.onPrimaryContainer,
    ) {
        Row(
            Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(Icons.Filled.Translate, contentDescription = "Switch language", modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(5.dp))
            Text(lang.nativeName, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold, maxLines = 1)
            Icon(Icons.Filled.ArrowDropDown, contentDescription = null, modifier = Modifier.size(18.dp))
        }
    }
}

@Composable
fun LanguageDropdownField(
    langCode: String,
    priorityCode: String,
    priorityReason: String,
    onSelect: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val s = LocalStrings.current
    val current = LanguageCatalog.find(langCode)
    var showPicker by remember { mutableStateOf(false) }

    Card(
        onClick = { showPicker = true },
        modifier = modifier.fillMaxWidth(),
        shape = MaterialTheme.shapes.medium,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow),
    ) {
        Row(Modifier.padding(horizontal = 12.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Filled.Translate, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(20.dp))
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(s.languageLabel, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text("${current.nativeName} (${current.englishName})", style = MaterialTheme.typography.titleSmall, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            if (current.code == priorityCode) {
                Pill("1st · $priorityReason".take(22), Brand.IndiaGreen)
                Spacer(Modifier.width(4.dp))
            }
            Icon(Icons.Filled.ArrowDropDown, null, tint = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }

    if (showPicker) {
        LanguagePickerDialog(
            selectedCode = langCode,
            priorityCode = priorityCode,
            priorityReason = priorityReason,
            onDismiss = { showPicker = false },
            onSelect = { code ->
                showPicker = false
                onSelect(code)
            },
        )
    }
}

@Composable
fun LanguagePickerDialog(
    selectedCode: String,
    priorityCode: String,
    priorityReason: String,
    onDismiss: () -> Unit,
    onSelect: (String) -> Unit,
) {
    val s = LocalStrings.current
    var query by remember { mutableStateOf("") }
    val ordered = remember(priorityCode) { LanguageCatalog.orderedLanguages(priorityCode) }
    val filtered = remember(ordered, query) {
        val q = query.trim().lowercase()
        if (q.isEmpty()) ordered
        else ordered.filter {
            it.nativeName.lowercase().contains(q) ||
                it.englishName.lowercase().contains(q) ||
                it.regions.lowercase().contains(q) ||
                it.code.lowercase().contains(q)
        }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        icon = { Icon(Icons.Filled.Translate, null, tint = MaterialTheme.colorScheme.primary) },
        title = { Text("${s.languageLabel} (23)") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = { Text("Search Indian languages…") },
                    leadingIcon = { Icon(Icons.Filled.Search, null) },
                    singleLine = true,
                    shape = RoundedCornerShape(50),
                    modifier = Modifier.fillMaxWidth(),
                )
                LazyColumn(
                    Modifier.fillMaxWidth().heightIn(max = 360.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    itemsIndexed(filtered, key = { _, item -> item.code }) { idx, lang ->
                        val isPriority = lang.code == priorityCode
                        val isSelected = lang.code == selectedCode
                        Card(
                            onClick = { onSelect(lang.code) },
                            shape = MaterialTheme.shapes.medium,
                            border = BorderStroke(
                                if (isSelected) 2.dp else 1.dp,
                                when {
                                    isSelected -> MaterialTheme.colorScheme.primary
                                    isPriority -> Brand.IndiaGreen.copy(alpha = 0.6f)
                                    else -> MaterialTheme.colorScheme.outlineVariant
                                },
                            ),
                            colors = CardDefaults.cardColors(
                                containerColor = when {
                                    isSelected -> MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.35f)
                                    isPriority -> Brand.IndiaGreen.copy(alpha = 0.06f)
                                    else -> MaterialTheme.colorScheme.surface
                                },
                            ),
                        ) {
                            Row(Modifier.fillMaxWidth().padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        Text("${lang.nativeName} · ${lang.englishName}", style = MaterialTheme.typography.titleSmall)
                                        if (isPriority && idx == 0) {
                                            Spacer(Modifier.width(6.dp))
                                            Icon(Icons.Filled.Star, null, tint = Brand.Saffron, modifier = Modifier.size(14.dp))
                                        }
                                    }
                                    Text(
                                        if (isPriority) "$priorityReason · ${lang.regions}" else lang.regions,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = if (isPriority) Brand.IndiaGreen else MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                                if (isPriority) {
                                    Pill(s.firstPriorityTag, Brand.IndiaGreen, filled = true)
                                    Spacer(Modifier.width(6.dp))
                                }
                                if (isSelected) {
                                    Icon(Icons.Filled.CheckCircle, null, tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(20.dp))
                                }
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } },
    )
}
