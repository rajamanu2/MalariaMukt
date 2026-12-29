package com.ncvbdc.malariamukt.util

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.job.JobInfo
import android.app.job.JobParameters
import android.app.job.JobScheduler
import android.app.job.JobService
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat
import com.ncvbdc.malariamukt.BuildConfig
import com.ncvbdc.malariamukt.MainActivity
import com.ncvbdc.malariamukt.R
import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AppUpdateInfo
import okhttp3.Request
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

object UpdateNotifier {
    const val CHANNEL_ID = "malaria_mukt_updates"
    private const val JOB_ID = 4109
    private const val NOTIFICATION_ID = 4108
    const val EXTRA_OPEN_UPDATE = "open_update_dialog"
    private const val PREFS = "malaria_mukt"
    private const val KEY_LAST_NOTIFIED = "last_notified_version"

    fun ensureChannel(context: Context) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return
        val existing = nm.getNotificationChannel(CHANNEL_ID)
        if (existing == null) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "App Updates",
                NotificationManager.IMPORTANCE_HIGH,
            ).apply {
                description = "Alerts when a new version of Malaria Mukt Bharat is ready to install."
            }
            nm.createNotificationChannel(channel)
        }
    }

    fun schedulePeriodicChecks(context: Context) {
        val scheduler = context.getSystemService(Context.JOB_SCHEDULER_SERVICE) as? JobScheduler ?: return
        if (scheduler.getPendingJob(JOB_ID) != null) return
        val component = ComponentName(context, UpdateCheckJobService::class.java)
        val info = JobInfo.Builder(JOB_ID, component)
            .setPeriodic(TimeUnit.MINUTES.toMillis(15))
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
            .setPersisted(true)
            .build()
        runCatching { scheduler.schedule(info) }
    }

    fun notifyUpdateAvailable(context: Context, info: AppUpdateInfo, force: Boolean = false) {
        ensureChannel(context)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS,
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) return
        }

        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val lastNotified = prefs.getInt(KEY_LAST_NOTIFIED, 0)
        if (!force && lastNotified >= info.versionCode) return

        val launchIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
            putExtra(EXTRA_OPEN_UPDATE, true)
        }
        val pi = PendingIntent.getActivity(
            context,
            NOTIFICATION_ID,
            launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val body = info.releaseNotes.ifBlank {
            "A new version (v${info.versionName}) is available. Tap to update."
        }
        val notification = Notification.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_stat_update)
            .setContentTitle("Update Available · Malaria Mukt v${info.versionName}")
            .setContentText(body)
            .setStyle(Notification.BigTextStyle().bigText(body))
            .setAutoCancel(true)
            .setContentIntent(pi)
            .build()

        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return
        nm.notify(NOTIFICATION_ID, notification)
        prefs.edit().putInt(KEY_LAST_NOTIFIED, info.versionCode).apply()
    }
}

class UpdateCheckJobService : JobService() {
    private val executor = Executors.newSingleThreadExecutor()

    override fun onStartJob(params: JobParameters?): Boolean {
        executor.execute {
            try {
                val req = Request.Builder()
                    .url("${Api.DEFAULT_URL.trimEnd('/')}/api/app-update")
                    .get()
                    .build()
                Api.client.newCall(req).execute().use { resp ->
                    if (resp.isSuccessful) {
                        val raw = resp.body?.string().orEmpty()
                        if (raw.isNotBlank()) {
                            val info = Api.json.decodeFromString(AppUpdateInfo.serializer(), raw)
                            if (info.versionCode > BuildConfig.VERSION_CODE &&
                                (BuildConfig.IS_PLAY_STORE || info.apkUrl.isNotBlank())
                            ) {
                                UpdateNotifier.notifyUpdateAvailable(applicationContext, info)
                            }
                        }
                    }
                }
            } catch (_: Exception) {
                // Background check retries automatically on next periodic window
            } finally {
                jobFinished(params, false)
            }
        }
        return true
    }

    override fun onStopJob(params: JobParameters?): Boolean = true
}
