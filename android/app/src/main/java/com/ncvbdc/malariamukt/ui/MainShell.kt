package com.ncvbdc.malariamukt.ui

import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CleaningServices
import androidx.compose.material.icons.filled.Dashboard
import androidx.compose.material.icons.filled.Folder
import androidx.compose.material.icons.filled.FolderShared
import androidx.compose.material.icons.filled.GridView
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Map
import androidx.compose.material.icons.filled.ReportProblem
import androidx.compose.material.icons.filled.SmartToy
import androidx.compose.material.icons.outlined.Dashboard
import androidx.compose.material.icons.outlined.Folder
import androidx.compose.material.icons.outlined.FolderShared
import androidx.compose.material.icons.outlined.GridView
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Map
import androidx.compose.material.icons.outlined.ReportProblem
import androidx.compose.material.icons.outlined.SmartToy
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.ncvbdc.malariamukt.AppViewModel
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.cases.CaseDetailScreen
import com.ncvbdc.malariamukt.ui.cases.CasesScreen
import com.ncvbdc.malariamukt.ui.cases.NewCaseScreen
import com.ncvbdc.malariamukt.ui.components.LanguagePickerDialog
import com.ncvbdc.malariamukt.ui.components.ThemePickerDialog
import com.ncvbdc.malariamukt.ui.hazards.HazardScreen
import com.ncvbdc.malariamukt.ui.home.CitizenHomeScreen
import com.ncvbdc.malariamukt.ui.home.DashboardScreen
import com.ncvbdc.malariamukt.ui.map.MapScreen
import com.ncvbdc.malariamukt.ui.more.ChatScreen
import com.ncvbdc.malariamukt.ui.more.IhipScreen
import com.ncvbdc.malariamukt.ui.more.MoreScreen
import com.ncvbdc.malariamukt.ui.more.StockScreen
import com.ncvbdc.malariamukt.ui.vault.VaultScreen

private data class Tab(val route: String, val label: String, val icon: ImageVector, val selectedIcon: ImageVector)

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
    fun case(id: Int) = "case/$id"
}

@Composable
fun MainShell(vm: AppViewModel, session: AuthSession) {
    val nav = rememberNavController()
    val s = LocalStrings.current
    var showLangPicker by remember { mutableStateOf(false) }
    var showThemePicker by remember { mutableStateOf(false) }

    val tabs = if (session.isCitizen) listOf(
        Tab(Routes.HOME, s.tabHome, Icons.Outlined.Home, Icons.Filled.Home),
        Tab(Routes.VAULT, s.tabVault, Icons.Outlined.Folder, Icons.Filled.Folder),
        Tab(Routes.CASES, s.tabRecords, Icons.Outlined.FolderShared, Icons.Filled.FolderShared),
        Tab(Routes.HAZARDS, s.tabReport, Icons.Outlined.ReportProblem, Icons.Filled.ReportProblem),
        Tab(Routes.CHAT, s.tabAi, Icons.Outlined.SmartToy, Icons.Filled.SmartToy),
    ) else listOf(
        Tab(Routes.HOME, s.tabDashboard, Icons.Outlined.Dashboard, Icons.Filled.Dashboard),
        Tab(Routes.CASES, s.tabCases, Icons.Outlined.FolderShared, Icons.Filled.FolderShared),
        Tab(Routes.MAP, s.tabMap, Icons.Outlined.Map, Icons.Filled.Map),
        Tab(Routes.MORE, s.tabMore, Icons.Outlined.GridView, Icons.Filled.GridView),
    )
    val backStack by nav.currentBackStackEntryAsState()
    val route = backStack?.destination?.route
    val showBar = tabs.any { it.route == route }

    val openCase: (Int) -> Unit = { nav.navigate(Routes.case(it)) }
    val go: (String) -> Unit = { nav.navigate(it) }
    val back: () -> Unit = { nav.popBackStack() }

    Scaffold(
        contentWindowInsets = WindowInsets(0, 0, 0, 0),
        containerColor = MaterialTheme.colorScheme.background,
        bottomBar = {
            if (showBar) {
                NavigationBar(containerColor = MaterialTheme.colorScheme.surface, tonalElevation = 3.dp) {
                    tabs.forEach { tab ->
                        val selected = route == tab.route
                        NavigationBarItem(
                            selected = selected,
                            onClick = {
                                nav.navigate(tab.route) {
                                    popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            },
                            icon = { Icon(if (selected) tab.selectedIcon else tab.icon, contentDescription = tab.label) },
                            label = { Text(tab.label, maxLines = 1, overflow = TextOverflow.Ellipsis) },
                        )
                    }
                }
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
                VaultScreen(
                    session = session,
                    onAskAi = { go(Routes.CHAT) },
                    onBack = {
                        if (!nav.popBackStack()) {
                            nav.navigate(Routes.HOME) {
                                popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        }
                    },
                )
            }
            composable(Routes.CASES) { CasesScreen(session, onOpenCase = openCase, onNewCase = { go(Routes.NEW_CASE) }) }
            composable(Routes.HAZARDS) { HazardScreen(session, onBack = if (session.isCitizen) null else back) }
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
            composable(Routes.CHAT) { ChatScreen(session, onBack = if (session.isCitizen) null else back) }
            composable(Routes.STOCK) { StockScreen(session, onBack = back) }
            composable(Routes.IHIP) { IhipScreen(session, onBack = back, onOpenCase = openCase) }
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
