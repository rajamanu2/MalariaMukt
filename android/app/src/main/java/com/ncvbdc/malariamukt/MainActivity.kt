package com.ncvbdc.malariamukt

import android.Manifest
import android.app.Activity
import android.app.Application
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.Crossfade
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalView
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.core.view.WindowCompat
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AppUpdateInfo
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.i18n.LanguageCatalog
import com.ncvbdc.malariamukt.i18n.LocalLangCode
import com.ncvbdc.malariamukt.i18n.LocalStrings
import com.ncvbdc.malariamukt.ui.MainShell
import com.ncvbdc.malariamukt.ui.components.UpdatePopupDialog
import com.ncvbdc.malariamukt.ui.login.LoginScreen
import com.ncvbdc.malariamukt.ui.theme.MalariaMuktTheme
import com.ncvbdc.malariamukt.ui.theme.ThemeMode
import com.ncvbdc.malariamukt.util.UpdateNotifier
import kotlinx.coroutines.launch
import java.io.File

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val prefs = app.getSharedPreferences("malaria_mukt", Context.MODE_PRIVATE)

    var session by mutableStateOf<AuthSession?>(null)
        private set
    var langCode by mutableStateOf(prefs.getString(KEY_LANG, null) ?: "te")
        private set
    var langManuallySet by mutableStateOf(prefs.getBoolean(KEY_LANG_MANUAL, false))
        private set
    var priorityLangCode by mutableStateOf("te")
        private set
    var priorityReason by mutableStateOf("Default · Telugu (AP/ASR)")
        private set
    var themeMode by mutableStateOf(ThemeMode.fromKey(prefs.getString(KEY_THEME, null)))
        private set

    // OTA Update state
    var availableUpdate by mutableStateOf<AppUpdateInfo?>(null)
        private set
    var updateProgress by mutableStateOf<Float?>(null)
        private set
    var updateError by mutableStateOf<String?>(null)
        private set
    var checkingUpdate by mutableStateOf(false)
        private set
    var updateStatusMsg by mutableStateOf<String?>(null)
        private set
    private var lastAutoCheckMs = 0L

    init {
        Api.baseUrl = Api.DEFAULT_URL
        prefs.getString(KEY_SESSION, null)?.let { raw ->
            session = runCatching { Api.json.decodeFromString(AuthSession.serializer(), raw) }.getOrNull()
        }
        session?.let { s ->
            val (code, reason) = LanguageCatalog.detectPriorityLanguage(s.identifier, s.district)
            priorityLangCode = code
            priorityReason = reason
        }
    }

    fun updateThemeMode(mode: ThemeMode) {
        themeMode = mode
        prefs.edit().putString(KEY_THEME, mode.key).apply()
    }

    fun cycleThemeMode() {
        val next = when (themeMode) {
            ThemeMode.LIGHT -> ThemeMode.DARK
            ThemeMode.DARK -> ThemeMode.SYSTEM
            ThemeMode.SYSTEM -> ThemeMode.LIGHT
        }
        updateThemeMode(next)
    }

    fun selectLanguage(code: String) {
        langCode = code
        langManuallySet = true
        prefs.edit().putString(KEY_LANG, code).putBoolean(KEY_LANG_MANUAL, true).apply()
    }

    fun updateGovIdHint(govId: String?, district: String? = null, state: String? = null) {
        val (code, reason) = LanguageCatalog.detectPriorityLanguage(govId, district, state)
        priorityLangCode = code
        priorityReason = reason
        if (!langManuallySet) {
            langCode = code
            prefs.edit().putString(KEY_LANG, code).apply()
        }
    }

    fun onLoggedIn(s: AuthSession) {
        session = s
        updateGovIdHint(s.identifier, s.district)
        prefs.edit().putString(KEY_SESSION, Api.json.encodeToString(AuthSession.serializer(), s)).apply()
    }

    fun logout() {
        session = null
        prefs.edit().remove(KEY_SESSION).apply()
    }

    fun checkForUpdates(manual: Boolean = false) {
        if (checkingUpdate) return
        val now = System.currentTimeMillis()
        if (!manual && now - lastAutoCheckMs < 20_000L) return
        checkingUpdate = true
        if (manual) updateStatusMsg = "Checking for updates…"
        viewModelScope.launch {
            try {
                val info = Api.checkAppUpdate()
                lastAutoCheckMs = System.currentTimeMillis()
                if (info.versionCode > BuildConfig.VERSION_CODE && (BuildConfig.IS_PLAY_STORE || info.apkUrl.isNotBlank())) {
                    availableUpdate = info
                    updateError = null
                    updateStatusMsg = "Update available: v${info.versionName} · Tap to install"
                    UpdateNotifier.notifyUpdateAvailable(getApplication(), info, force = manual)
                } else if (manual) {
                    updateStatusMsg = "You are on the latest version (v${BuildConfig.VERSION_NAME})"
                }
            } catch (_: Exception) {
                if (manual) updateStatusMsg = "Could not check for updates. Please check your internet connection."
            }
            checkingUpdate = false
        }
    }

    fun dismissUpdate() {
        availableUpdate = null
        updateProgress = null
        updateError = null
    }

    fun startUpdate(context: Context) {
        val info = availableUpdate ?: return
        if (BuildConfig.IS_PLAY_STORE) {
            val marketIntent = Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=${context.packageName}"))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            val webUrl = info.playStoreUrl.ifBlank {
                "https://play.google.com/store/apps/details?id=${context.packageName}"
            }
            val webIntent = Intent(Intent.ACTION_VIEW, Uri.parse(webUrl))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            runCatching { context.startActivity(marketIntent) }
                .onFailure {
                    runCatching { context.startActivity(webIntent) }
                        .onFailure { updateError = "Unable to open Google Play Store." }
                }
            return
        }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !context.packageManager.canRequestPackageInstalls()) {
            updateError = "Allow 'Install unknown apps' for Malaria Mukt, then tap Update Now again."
            val permIntent = Intent(
                Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:${context.packageName}"),
            ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            runCatching { context.startActivity(permIntent) }
            return
        }

        updateError = null
        updateProgress = 0.02f
        viewModelScope.launch {
            try {
                val apkFile = File(context.cacheDir, "updates/MalariaMukt-v${info.versionName}.apk")
                Api.downloadFile(info.apkUrl, apkFile) { p -> updateProgress = p }
                updateProgress = null
                val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", apkFile)
                val installIntent = Intent(Intent.ACTION_VIEW).apply {
                    setDataAndType(uri, "application/vnd.android.package-archive")
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                context.startActivity(installIntent)
            } catch (e: Exception) {
                updateProgress = null
                updateError = e.message ?: "Download failed"
            }
        }
    }

    private companion object {
        const val KEY_SESSION = "session"
        const val KEY_LANG = "lang_code"
        const val KEY_LANG_MANUAL = "lang_manual"
        const val KEY_THEME = "theme_mode"
    }
}

class MainActivity : ComponentActivity() {
    private var notifTapTrigger by mutableIntStateOf(0)

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (intent.getBooleanExtra(UpdateNotifier.EXTRA_OPEN_UPDATE, false)) {
            notifTapTrigger++
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        UpdateNotifier.ensureChannel(this)
        UpdateNotifier.schedulePeriodicChecks(this)
        setContent {
            val vm: AppViewModel = viewModel()
            val notifPermLauncher = rememberLauncherForActivityResult(
                ActivityResultContracts.RequestPermission(),
            ) { _ -> }
            LaunchedEffect(Unit) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    val granted = ContextCompat.checkSelfPermission(
                        this@MainActivity,
                        Manifest.permission.POST_NOTIFICATIONS,
                    ) == PackageManager.PERMISSION_GRANTED
                    if (!granted) notifPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                }
            }
            val isDark = when (vm.themeMode) {
                ThemeMode.LIGHT -> false
                ThemeMode.DARK -> true
                ThemeMode.SYSTEM -> isSystemInDarkTheme()
            }
            val view = LocalView.current
            if (!view.isInEditMode) {
                SideEffect {
                    val window = (view.context as? Activity)?.window ?: return@SideEffect
                    val ctrl = WindowCompat.getInsetsController(window, view)
                    ctrl.isAppearanceLightStatusBars = false
                    ctrl.isAppearanceLightNavigationBars = !isDark
                }
            }
            val lifecycleOwner = LocalLifecycleOwner.current
            DisposableEffect(lifecycleOwner) {
                val obs = LifecycleEventObserver { _, event ->
                    if (event == Lifecycle.Event.ON_RESUME) {
                        vm.checkForUpdates(manual = false)
                    }
                }
                lifecycleOwner.lifecycle.addObserver(obs)
                onDispose { lifecycleOwner.lifecycle.removeObserver(obs) }
            }
            LaunchedEffect(notifTapTrigger) {
                val fromNotif = intent?.getBooleanExtra(UpdateNotifier.EXTRA_OPEN_UPDATE, false) == true
                vm.checkForUpdates(manual = fromNotif)
            }
            MalariaMuktTheme(themeMode = vm.themeMode) {
                CompositionLocalProvider(
                    LocalStrings provides LanguageCatalog.stringsFor(vm.langCode),
                    LocalLangCode provides vm.langCode,
                ) {
                    Crossfade(targetState = vm.session, label = "auth") { s ->
                        if (s == null) LoginScreen(vm) else MainShell(vm, s)
                    }
                    if (vm.availableUpdate != null) {
                        UpdatePopupDialog(vm)
                    }
                }
            }
        }
    }
}
