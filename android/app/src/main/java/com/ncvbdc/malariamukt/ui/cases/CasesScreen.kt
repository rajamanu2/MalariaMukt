package com.ncvbdc.malariamukt.ui.cases

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.SearchOff
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.statusBars
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.ui.components.EmptyView
import com.ncvbdc.malariamukt.ui.components.ResourceContent
import com.ncvbdc.malariamukt.ui.components.rememberResource
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.components.speciesShort

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CasesScreen(session: AuthSession, onOpenCase: (Int) -> Unit, onNewCase: () -> Unit) {
    val res = rememberResource(session.identifier) {
        if (session.isCitizen) Api.cases(abhaId = session.identifier) else Api.cases(session.scopeDistrict)
    }
    var query by rememberSaveable { mutableStateOf("") }
    var diseaseFilter by rememberSaveable { mutableStateOf<String?>(null) }
    var species by rememberSaveable { mutableStateOf<String?>(null) }
    var state by rememberSaveable { mutableStateOf<String?>(null) }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(if (session.isCitizen) "My health records" else "Case registry")
                        res.data?.let {
                            Text("${it.size} cases · ${session.scopeDistrict ?: "All India"}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
        floatingActionButton = {
            if (!session.isCitizen) {
                ExtendedFloatingActionButton(
                    onClick = onNewCase,
                    icon = { Icon(Icons.Filled.Add, null) },
                    text = { Text("Log case") },
                    containerColor = MaterialTheme.colorScheme.primary,
                    contentColor = MaterialTheme.colorScheme.onPrimary,
                )
            }
        },
        containerColor = MaterialTheme.colorScheme.background,
    ) { pad ->
        PullToRefreshBox(isRefreshing = res.refreshing, onRefresh = res.reload, modifier = Modifier.padding(pad).fillMaxSize()) {
            ResourceContent(res) { all ->
                val filtered = all.filter { c ->
                    (diseaseFilter == null || c.diseaseType.ifBlank { "Malaria" } == diseaseFilter) &&
                        (species == null || c.species == species) &&
                        (state == null || c.clinicalState == state) &&
                        (query.isBlank() || listOf(c.patientName, c.caseUid, c.village, c.block, c.abhaId, c.diseaseType).any { it.contains(query.trim(), ignoreCase = true) })
                }.sortedByDescending { it.createdAt }

                LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 96.dp)) {
                    item {
                        OutlinedTextField(
                            value = query,
                            onValueChange = { query = it },
                            placeholder = { Text("Search name, case ID, village, ABHA") },
                            leadingIcon = { Icon(Icons.Filled.Search, null) },
                            trailingIcon = { if (query.isNotEmpty()) IconButton(onClick = { query = "" }) { Icon(Icons.Filled.Close, "Clear") } },
                            singleLine = true,
                            shape = RoundedCornerShape(50),
                            colors = OutlinedTextFieldDefaults.colors(
                                unfocusedContainerColor = MaterialTheme.colorScheme.surface,
                                focusedContainerColor = MaterialTheme.colorScheme.surface,
                                unfocusedBorderColor = MaterialTheme.colorScheme.outlineVariant,
                            ),
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp),
                        )
                    }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp, vertical = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(selected = diseaseFilter == null, onClick = { diseaseFilter = null }, label = { Text("All diseases (${all.size})") }) }
                            items(Options.diseases) { dis ->
                                val count = all.count { it.diseaseType.ifBlank { "Malaria" } == dis }
                                FilterChip(
                                    selected = diseaseFilter == dis,
                                    onClick = { diseaseFilter = if (diseaseFilter == dis) null else dis },
                                    label = { Text(if (count > 0) "$dis ($count)" else dis) },
                                )
                            }
                        }
                    }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            item { FilterChip(selected = species == null, onClick = { species = null }, label = { Text("All species") }) }
                            items(Options.species) { sp ->
                                val count = all.count { it.species == sp }
                                FilterChip(
                                    selected = species == sp,
                                    onClick = { species = if (species == sp) null else sp },
                                    label = { Text("${speciesShort(sp)} ($count)") },
                                    colors = FilterChipDefaults.filterChipColors(
                                        selectedContainerColor = speciesColor(sp).copy(alpha = 0.18f),
                                        selectedLabelColor = speciesColor(sp),
                                    ),
                                )
                            }
                        }
                    }
                    item {
                        LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            items(Options.clinicalStates) { st ->
                                FilterChip(selected = state == st, onClick = { state = if (state == st) null else st }, label = { Text(st) })
                            }
                        }
                    }
                    if (filtered.isEmpty()) {
                        item { EmptyView("No cases found", "Try a different search or filter.", icon = Icons.Filled.SearchOff) }
                    }
                    items(filtered, key = { it.id }) { c ->
                        CaseCard(c, Modifier.padding(horizontal = 16.dp, vertical = 6.dp).animateItem()) { onOpenCase(c.id) }
                    }
                }
            }
        }
    }
}
