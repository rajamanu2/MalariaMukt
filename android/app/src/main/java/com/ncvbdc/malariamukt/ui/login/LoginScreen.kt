package com.ncvbdc.malariamukt.ui.login

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountBalance
import androidx.compose.material.icons.filled.AdminPanelSettings
import androidx.compose.material.icons.filled.AssignmentTurnedIn
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material.icons.filled.Biotech
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Engineering
import androidx.compose.material.icons.filled.HealthAndSafety
import androidx.compose.material.icons.filled.Insights
import androidx.compose.material.icons.filled.Leaderboard
import androidx.compose.material.icons.filled.LocalHospital
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.MedicalServices
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Sms
import androidx.compose.material.icons.filled.SupervisorAccount
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.ncvbdc.malariamukt.AppViewModel
import com.ncvbdc.malariamukt.R
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.LoginRequest
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.RoleInfo
import com.ncvbdc.malariamukt.i18n.LocalLangCode
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.components.Banner
import com.ncvbdc.malariamukt.ui.components.LanguageDropdownField
import com.ncvbdc.malariamukt.ui.components.LanguagePickerDialog
import com.ncvbdc.malariamukt.ui.components.LanguagePillButton
import com.ncvbdc.malariamukt.ui.components.Pill
import com.ncvbdc.malariamukt.ui.components.ThemeToggleButton
import com.ncvbdc.malariamukt.ui.components.TricolorStrip
import com.ncvbdc.malariamukt.ui.theme.Brand
import kotlinx.coroutines.launch

fun roleIcon(role: String): ImageVector = when (role) {
    "citizen" -> Icons.Filled.Person
    "asha" -> Icons.Filled.HealthAndSafety
    "anm" -> Icons.Filled.MedicalServices
    "mphw" -> Icons.Filled.Engineering
    "health_supervisor" -> Icons.Filled.AssignmentTurnedIn
    "mts" -> Icons.Filled.Biotech
    "mpheo" -> Icons.Filled.SupervisorAccount
    "phc_mo" -> Icons.Filled.LocalHospital
    "dvbd_consultant" -> Icons.Filled.Insights
    "dmo" -> Icons.Filled.Leaderboard
    "dmho" -> Icons.Filled.AdminPanelSettings
    else -> Icons.Filled.AccountBalance
}

fun roleColor(role: String): Color = when (role) {
    "citizen" -> Brand.Teal
    "asha" -> Color(0xFF00897B)
    "anm" -> Color(0xFFD81B60)
    "mphw" -> Color(0xFF5E35B1)
    "health_supervisor" -> Color(0xFF3949AB)
    "mts" -> Color(0xFF0277BD)
    "mpheo" -> Color(0xFF2E7D32)
    "phc_mo" -> Brand.Info
    "dvbd_consultant" -> Color(0xFF6A1B9A)
    "dmo" -> Color(0xFFB86200)
    "dmho" -> Brand.Navy
    else -> Brand.Navy
}

private enum class LoginTab { CITIZEN, STAFF }

@Composable
fun LoginScreen(vm: AppViewModel) {
    val scope = rememberCoroutineScope()
    val s = LocalStrings.current
    val langCode = LocalLangCode.current
    var roles by remember { mutableStateOf(Options.fallbackRoles) }
    var offline by remember { mutableStateOf(false) }
    var activeTab by remember { mutableStateOf(LoginTab.CITIZEN) }
    val citizenRole = remember(roles) { roles.firstOrNull { it.role == "citizen" } ?: Options.fallbackRoles.first() }
    val staffRoles = remember(roles) { roles.filter { it.role != "citizen" } }
    var selected by remember { mutableStateOf<RoleInfo?>(null) }
    var identifier by remember { mutableStateOf(Options.fallbackRoles.first().demoId) }
    var otp by remember { mutableStateOf("") }
    var otpSent by remember { mutableStateOf(false) }
    var hint by remember { mutableStateOf<String?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    var retryTick by remember { mutableStateOf(0) }
    var showLangPicker by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        vm.updateGovIdHint(citizenRole.demoId)
    }

    LaunchedEffect(retryTick) {
        offline = try {
            val r = Api.roles()
            if (r.isNotEmpty()) roles = r
            false
        } catch (e: Exception) {
            true
        }
    }

    fun selectTab(tab: LoginTab) {
        if (activeTab == tab) return
        activeTab = tab
        otp = ""
        otpSent = false
        hint = null
        error = null
        if (tab == LoginTab.CITIZEN) {
            selected = null
            identifier = citizenRole.demoId
            vm.updateGovIdHint(citizenRole.demoId)
        } else {
            selected = null
            identifier = ""
        }
    }

    Box(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        // Hero background
        Box(
            Modifier
                .fillMaxWidth()
                .height(320.dp)
                .clip(RoundedCornerShape(bottomStart = 40.dp, bottomEnd = 40.dp))
                .background(Brand.headerGradient)
        ) {
            Box(Modifier.offset(x = 240.dp, y = (-40).dp).size(220.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.06f)))
            Box(Modifier.offset(x = (-60).dp, y = 180.dp).size(160.dp).clip(CircleShape).background(Color.White.copy(alpha = 0.05f)))
        }

        Column(
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .statusBarsPadding()
                .navigationBarsPadding()
                .imePadding()
                .padding(horizontal = 20.dp),
        ) {
            Row(Modifier.fillMaxWidth().padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                TricolorStrip()
                Spacer(Modifier.width(8.dp))
                Text(s.goiBanner, color = Color.White.copy(alpha = 0.85f), style = MaterialTheme.typography.labelMedium, modifier = Modifier.weight(1f))
                LanguagePillButton(langCode = vm.langCode, onClick = { showLangPicker = true })
                ThemeToggleButton(themeMode = vm.themeMode, onClick = { vm.cycleThemeMode() })
            }
            Spacer(Modifier.height(12.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    Modifier.size(64.dp).clip(RoundedCornerShape(16.dp)),
                    contentAlignment = Alignment.Center,
                ) {
                    Image(
                        painter = painterResource(R.drawable.app_logo),
                        contentDescription = "NCVBDC Malaria Mukt - ASR Logo",
                        modifier = Modifier.fillMaxSize(),
                        contentScale = ContentScale.Crop,
                    )
                }
                Spacer(Modifier.width(14.dp))
                Column {
                    Text(s.appTitle, style = MaterialTheme.typography.headlineSmall, color = Color.White)
                    Text(s.appSubtitle, style = MaterialTheme.typography.bodyMedium, color = Color.White.copy(alpha = 0.8f))
                }
            }
            Spacer(Modifier.height(10.dp))
            Text(
                "NCVBDC · ICMR-NIMR · IHIP · ABDM",
                style = MaterialTheme.typography.labelMedium,
                color = Brand.Saffron,
                fontWeight = FontWeight.Bold,
            )
            Spacer(Modifier.height(22.dp))

            Card(
                shape = RoundedCornerShape(28.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                elevation = CardDefaults.cardElevation(6.dp),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text(s.signIn, style = MaterialTheme.typography.titleLarge)
                    Text(
                        s.chooseRole,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        "NCVBDC 26 Sep 2025 Advisory · Fortnightly House-to-House ACD & Friday Dry Day",
                        style = MaterialTheme.typography.labelSmall,
                        color = Brand.Teal,
                        fontWeight = FontWeight.SemiBold,
                    )
                    LanguageDropdownField(
                        langCode = vm.langCode,
                        priorityCode = vm.priorityLangCode,
                        priorityReason = vm.priorityReason,
                        onSelect = { vm.selectLanguage(it) },
                    )
                    if (offline) {
                        Banner(
                            "Unable to connect. Check your internet and tap to retry.",
                            MaterialTheme.colorScheme.error,
                            Icons.Filled.Refresh,
                            onClick = { retryTick++ },
                        )
                    }

                    // 2-Tab Segmented Switcher
                    LoginSegmentedTabs(
                        activeTab = activeTab,
                        onSelect = ::selectTab,
                    )

                    if (activeTab == LoginTab.CITIZEN) {
                        // Tab 1: Citizen (ABHA) ONLY — no L1-L8 staff cards
                        Banner(
                            "ABHA Health Card · Sandbox ID: ${citizenRole.demoId} · OTP: 123456",
                            Brand.Teal,
                            Icons.Filled.Person,
                        )
                        OtpSignInSection(
                            role = citizenRole,
                            identifier = identifier,
                            onIdentifierChange = {
                                identifier = it
                                otpSent = false
                                vm.updateGovIdHint(it)
                            },
                            otp = otp,
                            onOtpChange = { otp = it },
                            otpSent = otpSent,
                            hint = hint,
                            busy = busy,
                            sendOtpLabel = s.sendOtp,
                            sixDigitOtpLabel = s.sixDigitOtp,
                            verifySignInLabel = s.verifySignIn,
                            changeIdLabel = s.changeId,
                            onSendOtp = {
                                busy = true; error = null
                                scope.launch {
                                    try {
                                        val id = identifier.trim().ifBlank { citizenRole.demoId }
                                        identifier = id
                                        val res = Api.sendOtp(citizenRole.role, id)
                                        otpSent = true
                                        hint = "${res.message}. Sandbox OTP: ${res.sandboxOtp}"
                                    } catch (e: Exception) {
                                        error = e.message
                                    }
                                    busy = false
                                }
                            },
                            onVerifySignIn = {
                                busy = true; error = null
                                scope.launch {
                                    try {
                                        val block = if (citizenRole.defaultBlock.startsWith("All")) "All Blocks" else citizenRole.defaultBlock
                                        val sessionObj = Api.login(LoginRequest(citizenRole.role, identifier.trim(), otp, block = block))
                                        vm.onLoggedIn(sessionObj)
                                    } catch (e: Exception) {
                                        error = e.message
                                    }
                                    busy = false
                                }
                            },
                            onChangeId = { otpSent = false; otp = "" },
                        )
                        OutlinedButton(
                            onClick = {
                                busy = true; error = null
                                scope.launch {
                                    try {
                                        val id = identifier.trim().ifBlank { citizenRole.demoId }
                                        identifier = id
                                        vm.updateGovIdHint(id)
                                        Api.sendOtp(citizenRole.role, id)
                                        val block = if (citizenRole.defaultBlock.startsWith("All")) "All Blocks" else citizenRole.defaultBlock
                                        val sessionObj = Api.login(LoginRequest(citizenRole.role, id, "123456", block = block))
                                        vm.onLoggedIn(sessionObj)
                                    } catch (e: Exception) {
                                        error = e.message
                                    }
                                    busy = false
                                }
                            },
                            enabled = !busy,
                            modifier = Modifier.fillMaxWidth().height(48.dp),
                            shape = MaterialTheme.shapes.medium,
                            border = BorderStroke(1.dp, Brand.Teal),
                        ) {
                            Icon(Icons.Filled.CheckCircle, null, tint = Brand.Teal, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Text("1-Tap Citizen Sign In (Sandbox ABHA)", color = Brand.Teal, fontWeight = FontWeight.SemiBold)
                        }
                    } else {
                        // Tab 2: Health Staff (L1-L8) ONLY
                        staffRoles.forEach { role ->
                            RoleCard(role, langCode, selected?.role == role.role) {
                                selected = role
                                identifier = role.demoId
                                vm.updateGovIdHint(role.demoId)
                                otp = ""
                                otpSent = false
                                hint = null
                                error = null
                            }
                        }

                        AnimatedVisibility(visible = selected != null, enter = fadeIn() + expandVertically()) {
                            val role = selected
                            if (role != null) {
                                Column(verticalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.padding(top = 4.dp)) {
                                    if (role.accountabilitySummary.isNotBlank()) {
                                        Banner(
                                            "${role.levelLabel.ifBlank { "L${role.level}" }}: ${role.accountabilitySummary}",
                                            roleColor(role.role),
                                            roleIcon(role.role),
                                        )
                                    }
                                    OtpSignInSection(
                                        role = role,
                                        identifier = identifier,
                                        onIdentifierChange = {
                                            identifier = it
                                            otpSent = false
                                            vm.updateGovIdHint(it)
                                        },
                                        otp = otp,
                                        onOtpChange = { otp = it },
                                        otpSent = otpSent,
                                        hint = hint,
                                        busy = busy,
                                        sendOtpLabel = s.sendOtp,
                                        sixDigitOtpLabel = s.sixDigitOtp,
                                        verifySignInLabel = s.verifySignIn,
                                        changeIdLabel = s.changeId,
                                        onSendOtp = {
                                            busy = true; error = null
                                            scope.launch {
                                                try {
                                                    val res = Api.sendOtp(role.role, identifier.trim())
                                                    otpSent = true
                                                    hint = "${res.message}. Sandbox OTP: ${res.sandboxOtp}"
                                                } catch (e: Exception) {
                                                    error = e.message
                                                }
                                                busy = false
                                            }
                                        },
                                        onVerifySignIn = {
                                            busy = true; error = null
                                            scope.launch {
                                                try {
                                                    val block = if (role.defaultBlock.startsWith("All")) "All Blocks" else role.defaultBlock
                                                    val sessionObj = Api.login(LoginRequest(role.role, identifier.trim(), otp, block = block))
                                                    vm.onLoggedIn(sessionObj)
                                                } catch (e: Exception) {
                                                    error = e.message
                                                }
                                                busy = false
                                            }
                                        },
                                        onChangeId = { otpSent = false; otp = "" },
                                    )
                                }
                            }
                        }
                    }
                    error?.let { Banner(it, MaterialTheme.colorScheme.error) }
                }
            }
            Spacer(Modifier.height(16.dp))
            Text(
                "Protected under DPDP Act 2023 · GIGW 3.0 compliant\nMoHFW · NCVBDC · ICMR-NIMR",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(bottom = 20.dp),
            )
        }
    }

    if (showLangPicker) {
        LanguagePickerDialog(
            selectedCode = vm.langCode,
            priorityCode = vm.priorityLangCode,
            priorityReason = vm.priorityReason,
            onDismiss = { showLangPicker = false },
            onSelect = { code ->
                vm.selectLanguage(code)
                showLangPicker = false
            },
        )
    }
}

@Composable
private fun LoginSegmentedTabs(activeTab: LoginTab, onSelect: (LoginTab) -> Unit) {
    val tabs = listOf(
        LoginTab.CITIZEN to "Citizen (ABHA)",
        LoginTab.STAFF to "Health Staff (L1–L8)",
    )
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.65f))
            .padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        tabs.forEach { (tab, label) ->
            val selected = activeTab == tab
            val containerColor by animateColorAsState(
                if (selected) MaterialTheme.colorScheme.surface else Color.Transparent,
                label = "tabBg",
            )
            val contentColor by animateColorAsState(
                if (selected) {
                    if (tab == LoginTab.CITIZEN) Brand.Teal else Brand.Navy
                } else {
                    MaterialTheme.colorScheme.onSurfaceVariant
                },
                label = "tabFg",
            )
            Card(
                onClick = { onSelect(tab) },
                shape = RoundedCornerShape(12.dp),
                colors = CardDefaults.cardColors(containerColor = containerColor),
                elevation = CardDefaults.cardElevation(defaultElevation = if (selected) 2.dp else 0.dp),
                modifier = Modifier.weight(1f),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 10.dp, horizontal = 8.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(
                        if (tab == LoginTab.CITIZEN) Icons.Filled.Person else Icons.Filled.SupervisorAccount,
                        contentDescription = null,
                        tint = contentColor,
                        modifier = Modifier.size(16.dp),
                    )
                    Spacer(Modifier.width(6.dp))
                    Text(
                        label,
                        style = MaterialTheme.typography.labelLarge,
                        fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                        color = contentColor,
                        maxLines = 1,
                    )
                }
            }
        }
    }
}

@Composable
private fun OtpSignInSection(
    role: RoleInfo,
    identifier: String,
    onIdentifierChange: (String) -> Unit,
    otp: String,
    onOtpChange: (String) -> Unit,
    otpSent: Boolean,
    hint: String?,
    busy: Boolean,
    sendOtpLabel: String,
    sixDigitOtpLabel: String,
    verifySignInLabel: String,
    changeIdLabel: String,
    onSendOtp: () -> Unit,
    onVerifySignIn: () -> Unit,
    onChangeId: () -> Unit,
) {
    OutlinedTextField(
        value = identifier,
        onValueChange = onIdentifierChange,
        label = { Text(if (role.role == "citizen") "ABHA ID" else "Official / HPR ID") },
        leadingIcon = { Icon(Icons.Filled.Badge, null) },
        supportingText = { Text(role.authMethod) },
        singleLine = true,
        shape = MaterialTheme.shapes.medium,
        modifier = Modifier.fillMaxWidth(),
    )
    if (!otpSent) {
        Button(
            onClick = onSendOtp,
            enabled = !busy && identifier.isNotBlank(),
            modifier = Modifier.fillMaxWidth().height(52.dp),
            shape = MaterialTheme.shapes.medium,
        ) {
            if (busy) CircularProgressIndicator(Modifier.size(22.dp), color = Color.White, strokeWidth = 2.dp)
            else {
                Icon(Icons.Filled.Sms, null)
                Spacer(Modifier.width(8.dp))
                Text(sendOtpLabel)
            }
        }
    } else {
        hint?.let { Banner(it, Brand.Success, Icons.Filled.CheckCircle) }
        OutlinedTextField(
            value = otp,
            onValueChange = { if (it.length <= 6) onOtpChange(it.filter(Char::isDigit)) },
            label = { Text(sixDigitOtpLabel) },
            leadingIcon = { Icon(Icons.Filled.Lock, null) },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword),
            shape = MaterialTheme.shapes.medium,
            modifier = Modifier.fillMaxWidth(),
        )
        Button(
            onClick = onVerifySignIn,
            enabled = !busy && otp.length == 6,
            modifier = Modifier.fillMaxWidth().height(52.dp),
            shape = MaterialTheme.shapes.medium,
            colors = ButtonDefaults.buttonColors(containerColor = Brand.IndiaGreen),
        ) {
            if (busy) CircularProgressIndicator(Modifier.size(22.dp), color = Color.White, strokeWidth = 2.dp)
            else Text(verifySignInLabel)
        }
        Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
            TextButton(onClick = onChangeId) {
                Text(changeIdLabel)
            }
        }
    }
}

@Composable
private fun RoleCard(role: RoleInfo, langCode: String, selected: Boolean, onClick: () -> Unit) {
    val color = roleColor(role.role)
    val border by animateColorAsState(if (selected) color else MaterialTheme.colorScheme.outlineVariant, label = "border")
    val displayTitle = when (langCode) {
        "te" -> role.titleTe.ifBlank { role.title }
        "hi" -> role.titleHi.ifBlank { role.title }
        else -> role.title
    }
    Card(
        onClick = onClick,
        shape = MaterialTheme.shapes.medium,
        border = BorderStroke(if (selected) 2.dp else 1.dp, border),
        colors = CardDefaults.cardColors(containerColor = if (selected) color.copy(alpha = 0.07f) else MaterialTheme.colorScheme.surface),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(42.dp).clip(RoundedCornerShape(12.dp)).background(color.copy(alpha = 0.14f)), contentAlignment = Alignment.Center) {
                Icon(roleIcon(role.role), null, tint = color)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(displayTitle, style = MaterialTheme.typography.titleSmall)
                if (role.levelLabel.isNotBlank()) {
                    Text(role.levelLabel, style = MaterialTheme.typography.labelSmall, color = color, fontWeight = FontWeight.SemiBold, maxLines = 1)
                }
                Text(role.jurisdiction, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
            }
            Pill(if (role.level == 0) "ABHA" else "L${role.level}", color)
        }
    }
}
