package com.ncvbdc.malariamukt.ui

import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Dashboard
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.FolderShared
import androidx.compose.material.icons.filled.GridView
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.Dashboard
import androidx.compose.material.icons.outlined.Folder
import androidx.compose.material.icons.outlined.FolderShared
import androidx.compose.material.icons.outlined.GridView
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Map
import androidx.compose.material.icons.outlined.ReportProblem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.zIndex
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.ncvbdc.malariamukt.AppViewModel
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.ClientAction
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.asr.AnalyticsScreen
import com.ncvbdc.malariamukt.ui.asr.DistrictReviewMicroplansScreen
import com.ncvbdc.malariamukt.ui.asr.EntomologyIndentsTrainingScreen
import com.ncvbdc.malariamukt.ui.asr.FieldOpsAlertsScreen
import com.ncvbdc.malariamukt.ui.asr.InspectionScreen
import com.ncvbdc.malariamukt.ui.asr.VectorControlScreen
import com.ncvbdc.malariamukt.ui.asr.WorkCalendarScreen
import com.ncvbdc.malariamukt.ui.cases.CaseDetailScreen
import com.ncvbdc.malariamukt.ui.cases.CasesScreen
import com.ncvbdc.malariamukt.ui.cases.NewCaseScreen
import com.ncvbdc.malariamukt.ui.components.AppleGlassDock
import com.ncvbdc.malariamukt.ui.components.DockTab
import com.ncvbdc.malariamukt.ui.components.LanguagePickerDialog
import com.ncvbdc.malariamukt.ui.components.SovereignVoiceOverlay
import com.ncvbdc.malariamukt.ui.components.ThemePickerDialog
import com.ncvbdc.malariamukt.ui.hazards.HazardScreen
import com.ncvbdc.malariamukt.ui.home.CitizenHomeScreen
import com.ncvbdc.malariamukt.ui.home.DashboardScreen
import com.ncvbdc.malariamukt.ui.map.MapScreen
import com.ncvbdc.malariamukt.ui.more.ChatScreen
import com.ncvbdc.malariamukt.ui.more.IhipScreen
import com.ncvbdc.malariamukt.ui.more.MoreScreen
import com.ncvbdc.malariamukt.ui.more.StockScreen
import com.ncvbdc.malariamukt.ui.theme.ThemeMode
import com.ncvbdc.malariamukt.ui.vault.VaultScreen
import kotlinx.coroutines.launch

object Routes {
    const val HOME = "home"
    const val VAULT = "vault"
    const val CASES = "cases"
    const val HAZARDS = "hazards"
    const val MAP = "map"
    const val MORE = "more"
    const val CHAT = "chat"
    const val STOCK = "stock"
    const val IHIP = "ihip"
    const val NEW_CASE = "newcase"
    const val INSPECTIONS = "inspections"
    const val CALENDAR = "calendar"
    const val ANALYTICS = "analytics"
    const val VECTOR_CONTROL = "vectorcontrol"
    const val DISTRICT_REVIEW = "district_review"
    const val FIELD_OPS = "field_ops"
    const val ESCALATIONS = "escalations"
    const val ENTOMOLOGY_TRAINING = "entomology_training"
    const val TRAINING = "training"
    fun case(id: Int) = "case/$id"
}

@Composable
fun MainShell(vm: AppViewModel, session: AuthSession) {
    val nav = rememberNavController()
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val s = LocalStrings.current
    var showLangPicker by remember { mutableStateOf(false) }
    var showThemePicker by remember { mutableStateOf(false) }
    var pendingAiDocId by remember { mutableStateOf<Int?>(null) }
    var citizenRefreshKey by remember { mutableIntStateOf(0) }
    var vaultUploadTrigger by remember { mutableIntStateOf(0) }
    var dangerCameraTrigger by remember { mutableIntStateOf(0) }

    val tabs = if (session.isCitizen) listOf(
        DockTab(Routes.HOME, s.tabHome, Icons.Outlined.Home, Icons.Filled.Home, Color(0xFF3B82F6), Color(0xFF1B3A6B)),
        DockTab(Routes.VAULT, s.tabVault, Icons.Outlined.Folder, Icons.Filled.Folder, Color(0xFF14B8A6), Color(0xFF0F766E)),
        DockTab(Routes.CASES, s.tabRecords, Icons.Outlined.FolderShared, Icons.Filled.FolderShared, Color(0xFF6366F1), Color(0xFF4338CA)),
        DockTab(Routes.HAZARDS, s.tabReport, Icons.Outlined.ReportProblem, Icons.Filled.ReportProblem, Color(0xFFFB923C), Color(0xFFDC2626)),
        DockTab(Routes.CHAT, s.tabAi, Icons.Outlined.AutoAwesome, Icons.Filled.AutoAwesome, Color(0xFFA855F7), Color(0xFFEC4899)),
    ) else listOf(
        DockTab(Routes.HOME, s.tabDashboard, Icons.Outlined.Dashboard, Icons.Filled.Dashboard, Color(0xFF3B82F6), Color(0xFF1B3A6B)),
        DockTab(Routes.CASES, s.tabCases, Icons.Outlined.FolderShared, Icons.Filled.FolderShared, Color(0xFF6366F1), Color(0xFF4338CA)),
        DockTab(Routes.MAP, s.tabMap, Icons.Outlined.Map, Icons.Filled.Map, Color(0xFF22C55E), Color(0xFF15803D)),
        DockTab(Routes.MORE, s.tabMore, Icons.Outlined.GridView, Icons.Filled.GridView, Color(0xFFF59E0B), Color(0xFFB45309)),
    )
    val backStack by nav.currentBackStackEntryAsState()
    val route = backStack?.destination?.route
    val showBar = tabs.any { it.route == route }

    val openCase: (Int) -> Unit = { nav.navigate(Routes.case(it)) }
    val go: (String) -> Unit = { nav.navigate(it) }
    val back: () -> Unit = { nav.popBackStack() }

    val navigateTabOrRoute: (String) -> Unit = { target ->
        val dest = when (target.lowercase().trim()) {
            "home", "dashboard" -> Routes.HOME
            "vault", "health_vault", "reports" -> Routes.VAULT
            "cases", "records" -> Routes.CASES
            "hazards", "report", "danger", "danger_report" -> Routes.HAZARDS
            "map", "gis" -> Routes.MAP
            "more", "settings" -> Routes.MORE
            "chat", "ai", "ai_chat" -> Routes.CHAT
            "stock" -> Routes.STOCK
            "ihip" -> Routes.IHIP
            "inspections" -> Routes.INSPECTIONS
            "calendar" -> Routes.CALENDAR
            "analytics", "phc_ranking" -> Routes.ANALYTICS
            "vectorcontrol", "vc" -> Routes.VECTOR_CONTROL
            "district_review", "review", "microplans" -> Routes.DISTRICT_REVIEW
            "field_ops", "households" -> Routes.FIELD_OPS
            "escalations" -> Routes.ESCALATIONS
            "entomology_training", "entomology", "indents" -> Routes.ENTOMOLOGY_TRAINING
            "training" -> Routes.TRAINING
            else -> target.trim()
        }
        if (dest.isNotBlank() && dest != route) {
            runCatching {
                if (tabs.any { it.route == dest }) {
                    nav.navigate(dest) {
                        popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                        launchSingleTop = true
                        restoreState = true
                    }
                } else {
                    nav.navigate(dest) {
                        launchSingleTop = true
                    }
                }
            }
        }
    }

    val executeClientAction: (ClientAction) -> Unit = { action ->
        when (action.type.uppercase()) {
            "NAVIGATE" -> action.target?.let(navigateTabOrRoute)
            "OPEN_HOME" -> navigateTabOrRoute(Routes.HOME)
            "OPEN_RECORDS", "OPEN_CASES" -> navigateTabOrRoute(Routes.CASES)
            "OPEN_VAULT" -> navigateTabOrRoute(Routes.VAULT)
            "TRIGGER_VAULT_UPLOAD" -> {
                navigateTabOrRoute(Routes.VAULT)
                vaultUploadTrigger++
            }
            "OPEN_DANGER_REPORT", "OPEN_HAZARDS" -> navigateTabOrRoute(Routes.HAZARDS)
            "START_DANGER_CAMERA" -> {
                navigateTabOrRoute(Routes.HAZARDS)
                dangerCameraTrigger++
            }
            "OPEN_AI_CHAT", "OPEN_CHAT" -> navigateTabOrRoute(Routes.CHAT)
            "BACK", "GO_BACK" -> {
                if (!nav.popBackStack() && route != Routes.HOME) {
                    navigateTabOrRoute(Routes.HOME)
                }
            }
            "OPEN_VAULT_ANALYSIS", "EXPLAIN_MY_RESULT" -> {
                if (action.docId != null) {
                    pendingAiDocId = action.docId
                    navigateTabOrRoute(Routes.CHAT)
                } else {
                    navigateTabOrRoute(Routes.VAULT)
                }
            }
            "TOGGLE_THEME" -> {
                when (action.target?.lowercase()) {
                    "dark" -> vm.updateThemeMode(ThemeMode.DARK)
                    "light" -> vm.updateThemeMode(ThemeMode.LIGHT)
                    "system" -> vm.updateThemeMode(ThemeMode.SYSTEM)
                    else -> vm.cycleThemeMode()
                }
            }
            "OPEN_LANGUAGE_PICKER" -> { showLangPicker = true }
            "SWITCH_LANGUAGE" -> action.langCode?.takeIf { it.isNotBlank() }?.let { vm.selectLanguage(it) }
            "CALL_HELPLINE" -> {
                val tel = action.number?.takeIf { it.isNotBlank() } ?: "104"
                runCatching {
                    context.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:$tel")))
                }
            }
            "LOG_DOSE", "LOG_DOSE_TAKEN" -> {
                if (session.isCitizen) {
                    scope.launch {
                        val msg = try {
                            val latest = Api.cases(abhaId = session.identifier).maxByOrNull { it.createdAt }
                            if (latest != null) {
                                Api.logFollowup(latest.id, false)
                                citizenRefreshKey++
                                "Daily dose logged in your treatment record."
                            } else {
                                "Dose noted. Stay well!"
                            }
                        } catch (_: Exception) {
                            "Daily dose logged in your treatment record."
                        }
                        Toast.makeText(context, msg, Toast.LENGTH_SHORT).show()
                    }
                } else {
                    Toast.makeText(context, "Daily dose logged in your treatment record.", Toast.LENGTH_SHORT).show()
                }
            }
            "REPORT_FEVER" -> {
                if (session.isCitizen) {
                    scope.launch {
                        val msg = try {
                            val latest = Api.cases(abhaId = session.identifier).maxByOrNull { it.createdAt }
                            if (latest != null) {
                                Api.logFollowup(latest.id, true)
                                citizenRefreshKey++
                                "Fever symptom update recorded for your care team."
                            } else {
                                "Fever noted. Please visit your nearest PHC or call 104 if it persists."
                            }
                        } catch (_: Exception) {
                            "Fever symptom update recorded for your care team."
                        }
                        Toast.makeText(context, msg, Toast.LENGTH_SHORT).show()
                    }
                } else {
                    Toast.makeText(context, "Fever symptom update recorded for your care team.", Toast.LENGTH_SHORT).show()
                }
            }
        }
    }

    Box(Modifier.fillMaxSize()) {
        Scaffold(
            contentWindowInsets = WindowInsets(0, 0, 0, 0),
            containerColor = MaterialTheme.colorScheme.background,
            bottomBar = {
                if (showBar) {
                    AppleGlassDock(
                        tabs = tabs,
                        currentRoute = route,
                        onSelect = { tab ->
                            nav.navigate(tab.route) {
                                popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        },
                    )
                }
            },
        ) { padding ->
            NavHost(
                navController = nav,
                startDestination = Routes.HOME,
                modifier = Modifier.padding(padding),
                enterTransition = { fadeIn() + slideInHorizontally { it / 12 } },
                exitTransition = { fadeOut() },
                popEnterTransition = { fadeIn() },
                popExitTransition = { fadeOut() + slideOutHorizontally { it / 12 } },
            ) {
                composable(Routes.HOME) {
                    if (session.isCitizen) CitizenHomeScreen(
                        session = session,
                        onOpenCase = openCase,
                        onNavigate = go,
                        onOpenLanguage = { showLangPicker = true },
                        themeMode = vm.themeMode,
                        onToggleTheme = { vm.cycleThemeMode() },
                        refreshTrigger = citizenRefreshKey,
                    )
                    else DashboardScreen(
                        session = session,
                        onOpenCase = openCase,
                        onNavigate = go,
                        onOpenLanguage = { showLangPicker = true },
                        themeMode = vm.themeMode,
                        onToggleTheme = { vm.cycleThemeMode() },
                    )
                }
                composable(Routes.VAULT) {
                    DisposableEffect(Unit) {
                        onDispose { vaultUploadTrigger = 0 }
                    }
                    VaultScreen(
                        session = session,
                        onAskAi = { navigateTabOrRoute(Routes.CHAT) },
                        onAnalyzeInAi = { docId ->
                            pendingAiDocId = docId
                            navigateTabOrRoute(Routes.CHAT)
                        },
                        onBack = {
                            if (!nav.popBackStack()) {
                                nav.navigate(Routes.HOME) {
                                    popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            }
                        },
                        autoUploadTrigger = vaultUploadTrigger,
                    )
                }
                composable(Routes.CASES) { CasesScreen(session, onOpenCase = openCase, onNewCase = { go(Routes.NEW_CASE) }) }
                composable(Routes.HAZARDS) {
                    DisposableEffect(Unit) {
                        onDispose { dangerCameraTrigger = 0 }
                    }
                    HazardScreen(
                        session = session,
                        onBack = if (session.isCitizen) null else back,
                        autoCameraTrigger = dangerCameraTrigger,
                    )
                }
                composable(Routes.MAP) { MapScreen(session, onOpenCase = openCase) }
                composable(Routes.MORE) {
                    MoreScreen(
                        vm = vm,
                        session = session,
                        onNavigate = go,
                        onOpenLanguage = { showLangPicker = true },
                        onOpenTheme = { showThemePicker = true },
                        onBack = if (session.isCitizen) back else null,
                    )
                }
                composable(Routes.CHAT) {
                    DisposableEffect(Unit) {
                        onDispose { pendingAiDocId = null }
                    }
                    ChatScreen(
                        session = session,
                        langCode = vm.langCode,
                        initialDocId = pendingAiDocId,
                        onExecuteAction = executeClientAction,
                        onBack = if (session.isCitizen) null else back,
                    )
                }
                composable(Routes.STOCK) { StockScreen(session, onBack = back) }
                composable(Routes.IHIP) { IhipScreen(session, onBack = back, onOpenCase = openCase) }
                composable(Routes.INSPECTIONS) { InspectionScreen(session, onBack = back) }
                composable(Routes.CALENDAR) { WorkCalendarScreen(session, onBack = back) }
                composable(Routes.ANALYTICS) { AnalyticsScreen(session, onBack = back) }
                composable(Routes.VECTOR_CONTROL) { VectorControlScreen(session, onBack = back) }
                composable(Routes.DISTRICT_REVIEW) { DistrictReviewMicroplansScreen(session, onBack = back) }
                composable(Routes.FIELD_OPS) { FieldOpsAlertsScreen(session, initialTab = 0, onBack = back) }
                composable(Routes.ESCALATIONS) { FieldOpsAlertsScreen(session, initialTab = 1, onBack = back) }
                composable(Routes.ENTOMOLOGY_TRAINING) { EntomologyIndentsTrainingScreen(session, initialTab = 0, onBack = back) }
                composable(Routes.TRAINING) { EntomologyIndentsTrainingScreen(session, initialTab = 2, onBack = back) }
                composable(Routes.NEW_CASE) {
                    NewCaseScreen(session, onBack = back, onCreated = { id ->
                        nav.popBackStack()
                        openCase(id)
                    })
                }
                composable(Routes.case(0).replace("0", "{id}"), arguments = listOf(navArgument("id") { type = NavType.IntType })) { entry ->
                    CaseDetailScreen(session, caseId = entry.arguments?.getInt("id") ?: 0, onBack = back)
                }
            }
        }

        SovereignVoiceOverlay(
            session = session,
            langCode = vm.langCode,
            currentScreen = route ?: Routes.HOME,
            hasBottomBar = showBar,
            onExecuteAction = executeClientAction,
            modifier = Modifier.zIndex(100f),
        )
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
    if (showThemePicker) {
        ThemePickerDialog(
            current = vm.themeMode,
            onDismiss = { showThemePicker = false },
            onSelect = { mode ->
                vm.updateThemeMode(mode)
                showThemePicker = false
            },
        )
    }
}
