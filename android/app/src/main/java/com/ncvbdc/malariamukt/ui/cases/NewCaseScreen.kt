package com.ncvbdc.malariamukt.ui.cases

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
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
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Biotech
import androidx.compose.material.icons.filled.CloudUpload
import androidx.compose.material.icons.filled.GppMaybe
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.MonitorHeart
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.CaseCreate
import com.ncvbdc.malariamukt.data.CdssPreviewRequest
import com.ncvbdc.malariamukt.data.CdssRecommendation
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.ui.components.AppCard
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.DropdownField
import com.ncvbdc.malariamukt.ui.components.IconBadge
import com.ncvbdc.malariamukt.ui.components.speciesColor
import com.ncvbdc.malariamukt.ui.theme.Brand
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun NewCaseScreen(session: AuthSession, onBack: () -> Unit, onCreated: (Int) -> Unit) {
    val scope = rememberCoroutineScope()
    var abha by rememberSaveable { mutableStateOf("91-2814-6620-") }
    var name by rememberSaveable { mutableStateOf("") }
    var age by rememberSaveable { mutableStateOf("26") }
    var weight by rememberSaveable { mutableStateOf("55") }
    var sex by rememberSaveable { mutableStateOf("Male") }
    var state by rememberSaveable { mutableStateOf("Andhra Pradesh") }
    var district by rememberSaveable { mutableStateOf(session.district.ifBlank { "Alluri Sitharama Raju" }) }
    var block by rememberSaveable { mutableStateOf(if (session.block.isBlank() || session.block.startsWith("All")) "Paderu" else session.block) }
    var village by rememberSaveable { mutableStateOf("Chintalaveedhi") }
    var lat by rememberSaveable { mutableStateOf("18.084") }
    var lon by rememberSaveable { mutableStateOf("82.663") }
    var diseaseType by rememberSaveable { mutableStateOf("Malaria") }
    var testType by rememberSaveable { mutableStateOf("RDT") }
    var species by rememberSaveable { mutableStateOf("P. falciparum") }
    var classification by rememberSaveable { mutableStateOf("Indigenous") }
    var pregnant by rememberSaveable { mutableStateOf(false) }
    var trimester by rememberSaveable { mutableStateOf(1) }
    var g6pd by rememberSaveable { mutableStateOf(false) }
    var severe by rememberSaveable { mutableStateOf(false) }
    var consent by rememberSaveable { mutableStateOf(true) }

    var cdss by remember { mutableStateOf<CdssRecommendation?>(null) }
    var cdssLoading by remember { mutableStateOf(false) }
    var submitting by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }

    val ageD = age.toDoubleOrNull()
    val weightD = weight.toDoubleOrNull()

    LaunchedEffect(diseaseType, ageD, weightD, pregnant, trimester, g6pd, severe, state, species) {
        if (diseaseType != "Malaria") {
            cdss = null
            cdssLoading = false
            return@LaunchedEffect
        }
        if (ageD == null || weightD == null || weightD < 2) return@LaunchedEffect
        delay(350)
        cdssLoading = true
        cdss = try {
            Api.cdssPreview(CdssPreviewRequest(ageD, weightD, pregnant, if (pregnant) trimester else 0, g6pd, severe, state, species))
        } catch (e: Exception) { null }
        cdssLoading = false
    }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("Log fever case") },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back") } },
                windowInsets = WindowInsets.statusBars,
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { pad ->
        Column(
            Modifier
                .padding(pad)
                .fillMaxSize()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp)
                .navigationBarsPadding(),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            FormSection("Patient", Icons.Filled.Person, Brand.Navy) {
                Field(abha, { abha = it }, "ABHA Health ID (14-digit)")
                Field(name, { name = it }, "Patient full name")
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Field(age, { age = it }, "Age (years)", Modifier.weight(1f), KeyboardType.Decimal)
                    Field(weight, { weight = it }, "Weight (kg)", Modifier.weight(1f), KeyboardType.Decimal)
                }
                Segmented(listOf("Male", "Female", "Other"), sex) { sex = it; if (it != "Female") pregnant = false }
            }

            FormSection("Location", Icons.Filled.LocationOn, Brand.Teal) {
                DropdownField("State (ACT geo-fence)", Options.states, state, { state = it }, Modifier.fillMaxWidth())
                Field(district, { district = it }, "District")
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Field(block, { block = it }, "Block", Modifier.weight(1f))
                    Field(village, { village = it }, "Village", Modifier.weight(1f))
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Field(lat, { lat = it }, "Latitude", Modifier.weight(1f), KeyboardType.Decimal)
                    Field(lon, { lon = it }, "Longitude", Modifier.weight(1f), KeyboardType.Decimal)
                }
            }

            FormSection("Diagnosis", Icons.Filled.Biotech, Brand.Pf) {
                Label("Disease / Syndrome (NCVBDC & IDSP)")
                LazyRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    contentPadding = PaddingValues(vertical = 2.dp),
                ) {
                    items(Options.diseases) { dis ->
                        FilterChip(
                            selected = diseaseType == dis,
                            onClick = {
                                diseaseType = dis
                                testType = Options.testTypesForDisease(dis).first()
                                species = Options.speciesForDisease(dis).first()
                            },
                            label = { Text(dis, maxLines = 1) },
                            colors = FilterChipDefaults.filterChipColors(
                                selectedContainerColor = Brand.Navy.copy(alpha = 0.16f),
                                selectedLabelColor = Brand.Navy,
                            ),
                        )
                    }
                }
                Label("Test modality")
                val testOptions = Options.testTypesForDisease(diseaseType)
                if (testOptions.size <= 2) {
                    Segmented(testOptions, testType) { testType = it }
                } else {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        testOptions.forEach { t ->
                            FilterChip(
                                selected = testType == t,
                                onClick = { testType = t },
                                label = { Text(t) },
                            )
                        }
                    }
                }
                Label(if (diseaseType == "Malaria") "Parasite species" else "Pathogen / Finding")
                val speciesOptions = Options.speciesForDisease(diseaseType)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    speciesOptions.forEach { sp ->
                        val chipColor = if (diseaseType == "Malaria") speciesColor(sp) else Brand.Teal
                        FilterChip(
                            selected = species == sp, onClick = { species = sp }, label = { Text(sp) },
                            colors = FilterChipDefaults.filterChipColors(selectedContainerColor = chipColor.copy(alpha = 0.18f), selectedLabelColor = chipColor),
                        )
                    }
                }
                Label("1-3-7 classification")
                Segmented(listOf("Indigenous", "Imported", "Relapse"), classification) { classification = it }
            }

            FormSection("Clinical flags", Icons.Filled.MonitorHeart, Brand.Warning) {
                SwitchRow("Pregnant", "Changes ACT / Quinine choice", pregnant, enabled = sex == "Female") { pregnant = it }
                AnimatedVisibility(pregnant) {
                    Segmented(listOf("1st trimester", "2nd trimester", "3rd trimester"), listOf("1st trimester", "2nd trimester", "3rd trimester")[trimester - 1]) {
                        trimester = it.first().digitToInt()
                    }
                }
                SwitchRow("G6PD deficient", "Blocks Primaquine radical cure", g6pd) { g6pd = it }
                SwitchRow("Severe danger signs", "Convulsions, altered sensorium, severe anaemia", severe, danger = true) { severe = it }
            }

            if (diseaseType == "Malaria") {
                CdssCard(cdss, cdssLoading)
            } else {
                AppCard(Modifier.fillMaxWidth(), containerColor = Brand.Teal.copy(alpha = 0.08f)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconBadge(Icons.Filled.Verified, Brand.Teal)
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text("NCVBDC / IDSP Protocol", style = MaterialTheme.typography.labelMedium, color = Brand.Teal)
                            Text("$diseaseType · $testType ($species)", style = MaterialTheme.typography.titleSmall)
                        }
                    }
                    Spacer(Modifier.height(6.dp))
                    Text(
                        "Server will auto-populate ICMR/NCVBDC/IDSP clinical management notes and danger-sign guidance for $diseaseType upon save (antimalarials withheld).",
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
            }

            Surface(shape = MaterialTheme.shapes.large, color = MaterialTheme.colorScheme.surface, modifier = Modifier.fillMaxWidth().clickable { consent = !consent }) {
                Row(Modifier.padding(12.dp), verticalAlignment = Alignment.Top) {
                    Checkbox(checked = consent, onCheckedChange = { consent = it })
                    Text(
                        "DPDP Act 2023 consent: patient/guardian informed in regional language about ABHA linking, IHIP-NCVBDC reporting and household GIS surveillance.",
                        style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier.padding(top = 12.dp),
                    )
                }
            }

            error?.let { Banner(it, MaterialTheme.colorScheme.error) }

            Button(
                onClick = {
                    error = null
                    val latD = lat.toDoubleOrNull(); val lonD = lon.toDoubleOrNull()
                    error = when {
                        !consent -> "DPDP Act 2023 patient consent is mandatory."
                        name.trim().length < 2 -> "Enter the patient's full name."
                        abha.trim().length !in 10..20 -> "ABHA ID must be 10–20 characters."
                        ageD == null || ageD !in 0.0..120.0 -> "Enter a valid age."
                        weightD == null || weightD !in 2.0..200.0 -> "Enter a valid weight (2–200 kg)."
                        latD == null || lonD == null -> "Enter valid GPS coordinates."
                        else -> null
                    }
                    if (error != null) return@Button
                    submitting = true
                    scope.launch {
                        try {
                            val created = Api.createCase(
                                CaseCreate(
                                    abhaId = abha.trim(), patientName = name.trim(), ageYears = ageD!!, weightKg = weightD!!, sex = sex,
                                    pregnant = pregnant, pregnancyTrimester = if (pregnant) trimester else 0, g6pdDeficient = g6pd,
                                    severeDangerSigns = severe, state = state, district = district.trim(), block = block.trim(),
                                    village = village.trim(), latitude = latD!!, longitude = lonD!!, dpdpConsentGiven = consent,
                                    diseaseType = diseaseType,
                                    testType = testType, species = species, caseClassification = classification, reportedBy = session.userName,
                                )
                            )
                            onCreated(created.id)
                        } catch (e: Exception) {
                            error = e.message
                        }
                        submitting = false
                    }
                },
                enabled = !submitting,
                modifier = Modifier.fillMaxWidth().height(54.dp),
                shape = MaterialTheme.shapes.medium,
            ) {
                if (submitting) CircularProgressIndicator(Modifier.size(22.dp), color = Color.White, strokeWidth = 2.dp)
                else {
                    Icon(Icons.Filled.CloudUpload, null)
                    Spacer(Modifier.width(8.dp))
                    Text("Save case & sync to IHIP")
                }
            }
            Spacer(Modifier.height(16.dp))
        }
    }
}

@Composable
private fun CdssCard(cdss: CdssRecommendation?, loading: Boolean) {
    val alert = cdss != null && (cdss.isEmergencyReferral || cdss.primaquineBlocked)
    val color = if (alert) Brand.Danger else Brand.Success
    AppCard(Modifier.fillMaxWidth().animateContentSize(), containerColor = color.copy(alpha = 0.07f)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(if (alert) Icons.Filled.GppMaybe else Icons.Filled.Verified, color)
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("ICMR-NCVBDC CDSS", style = MaterialTheme.typography.labelMedium, color = color)
                Text(cdss?.regimenName ?: if (loading) "Calculating regimen…" else "Live recommendation unavailable", style = MaterialTheme.typography.titleSmall)
            }
            if (loading) CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
        }
        if (cdss != null) {
            Spacer(Modifier.height(8.dp))
            Text(cdss.regimenNotes, style = MaterialTheme.typography.bodySmall)
            if (cdss.primaquineBlocked) {
                Spacer(Modifier.height(6.dp))
                Text("Guardrail: ${cdss.primaquineBlockReason}", style = MaterialTheme.typography.bodySmall, color = Brand.Danger, fontWeight = FontWeight.Bold)
            }
            if (cdss.isEmergencyReferral) {
                Spacer(Modifier.height(6.dp))
                Text("Emergency referral to CHC/DH required", style = MaterialTheme.typography.bodySmall, color = Brand.Danger, fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
private fun FormSection(title: String, icon: ImageVector, color: Color, content: @Composable ColumnScope.() -> Unit) {
    AppCard(Modifier.fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            IconBadge(icon, color, 34)
            Spacer(Modifier.width(10.dp))
            Text(title, style = MaterialTheme.typography.titleMedium)
        }
        Spacer(Modifier.height(12.dp))
        Column(verticalArrangement = Arrangement.spacedBy(10.dp), content = content)
    }
}

@Composable
private fun Label(text: String) = Text(text, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)

@Composable
private fun Field(value: String, onChange: (String) -> Unit, label: String, modifier: Modifier = Modifier.fillMaxWidth(), type: KeyboardType = KeyboardType.Text) {
    OutlinedTextField(
        value = value, onValueChange = onChange, label = { Text(label) }, singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = type), shape = MaterialTheme.shapes.medium, modifier = modifier,
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Segmented(options: List<String>, selected: String, modifier: Modifier = Modifier, onSelect: (String) -> Unit) {
    SingleChoiceSegmentedButtonRow(modifier.fillMaxWidth()) {
        options.forEachIndexed { i, opt ->
            SegmentedButton(
                selected = selected == opt,
                onClick = { onSelect(opt) },
                shape = SegmentedButtonDefaults.itemShape(i, options.size),
                label = { Text(opt, maxLines = 1) },
            )
        }
    }
}

@Composable
private fun SwitchRow(title: String, subtitle: String, checked: Boolean, enabled: Boolean = true, danger: Boolean = false, onChange: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.bodyLarge, color = if (danger) Brand.Danger else if (enabled) MaterialTheme.colorScheme.onSurface else MaterialTheme.colorScheme.outline)
            Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(checked = checked, onCheckedChange = onChange, enabled = enabled)
    }
}
