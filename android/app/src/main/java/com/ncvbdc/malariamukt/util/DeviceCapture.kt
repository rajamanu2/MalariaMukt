package com.ncvbdc.malariamukt.util

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.CancellationSignal
import android.os.Looper
import android.provider.OpenableColumns
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.BrokenImage
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.core.content.FileProvider
import com.ncvbdc.malariamukt.data.Api
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.Request
import java.io.ByteArrayOutputStream
import java.io.File
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

data class CapturedUpload(
    val uri: Uri,
    val fileName: String,
    val mimeType: String,
    val bytes: ByteArray,
)

fun createCameraUri(context: Context, prefix: String = "scan"): Uri {
    val dir = File(context.cacheDir, "camera").apply { mkdirs() }
    val file = File(dir, "${prefix}_${System.currentTimeMillis()}.jpg")
    return FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
}

fun resolveFileName(context: Context, uri: Uri, fallback: String = "upload.jpg"): String {
    var name = fallback
    context.contentResolver.query(uri, null, null, null, null)?.use { c ->
        val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
        if (idx >= 0 && c.moveToFirst()) {
            name = c.getString(idx) ?: fallback
        }
    }
    return name
}

/** Reads bytes from a Uri; downscales large images to max 1600px JPEG for fast mobile upload. */
suspend fun readUploadBytes(context: Context, uri: Uri, mime: String): ByteArray = withContext(Dispatchers.IO) {
    val raw = context.contentResolver.openInputStream(uri)?.use { it.readBytes() } ?: ByteArray(0)
    if (!mime.startsWith("image/", ignoreCase = true) || raw.isEmpty()) return@withContext raw

    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    BitmapFactory.decodeByteArray(raw, 0, raw.size, bounds)
    val maxDim = max(bounds.outWidth, bounds.outHeight)
    val sample = if (maxDim > 1600) (maxDim / 1600).coerceAtLeast(1) else 1

    val decoded = BitmapFactory.decodeByteArray(
        raw, 0, raw.size,
        BitmapFactory.Options().apply { inSampleSize = sample }
    ) ?: return@withContext raw

    val scaled = if (max(decoded.width, decoded.height) > 1600) {
        val ratio = 1600f / max(decoded.width, decoded.height)
        Bitmap.createScaledBitmap(decoded, (decoded.width * ratio).toInt(), (decoded.height * ratio).toInt(), true)
    } else decoded

    ByteArrayOutputStream().use { out ->
        scaled.compress(Bitmap.CompressFormat.JPEG, 82, out)
        out.toByteArray()
    }
}

/**
 * Quick client-side photo quality pre-check before upload.
 * Returns a user-facing error message if the photo is unreadable, too small,
 * too dark/bright, or near-blank; otherwise returns null.
 */
fun checkPhotoQuality(bytes: ByteArray): String? {
    if (bytes.isEmpty()) {
        return "Photo is empty — please select or capture a photo and upload again."
    }

    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    BitmapFactory.decodeByteArray(bytes, 0, bytes.size, bounds)
    if (bounds.outWidth <= 0 || bounds.outHeight <= 0) {
        return "Photo could not be read — please upload a valid image file again."
    }
    if (min(bounds.outWidth, bounds.outHeight) < 480) {
        return "Photo resolution is too low — please take a clearer photo and upload again."
    }

    val maxDim = max(bounds.outWidth, bounds.outHeight)
    val sample = (maxDim / 256).coerceAtLeast(1)
    val bmp = BitmapFactory.decodeByteArray(
        bytes,
        0,
        bytes.size,
        BitmapFactory.Options().apply { inSampleSize = sample },
    ) ?: return "Photo could not be read — please upload a valid image file again."

    return try {
        val w = bmp.width
        val h = bmp.height
        val count = w * h
        if (count == 0) {
            return "Photo is empty — please select or capture a photo and upload again."
        }
        val pixels = IntArray(count)
        bmp.getPixels(pixels, 0, w, 0, 0, w, h)

        var sum = 0.0
        var sumSq = 0.0
        for (px in pixels) {
            val r = (px shr 16) and 0xFF
            val g = (px shr 8) and 0xFF
            val b = px and 0xFF
            val luma = 0.299 * r + 0.587 * g + 0.114 * b
            sum += luma
            sumSq += luma * luma
        }
        val mean = sum / count
        val variance = (sumSq / count) - (mean * mean)
        val stddev = sqrt(variance.coerceAtLeast(0.0))

        when {
            mean < 35.0 -> "Photo is too dark — please move to a brighter area and upload again."
            mean > 235.0 -> "Photo is too bright or overexposed — please avoid glare and upload again."
            stddev < 8.0 -> "Photo appears blank or uniform — please capture the actual subject and upload again."
            else -> null
        }
    } finally {
        bmp.recycle()
    }
}

@SuppressLint("MissingPermission")
fun fetchLiveLocation(
    context: Context,
    onResult: (Double, Double, String) -> Unit,
    onError: (String) -> Unit,
) {
    val lm = context.getSystemService(Context.LOCATION_SERVICE) as? LocationManager
    if (lm == null) {
        onError("Location service unavailable")
        return
    }
    val provider = when {
        lm.isProviderEnabled(LocationManager.GPS_PROVIDER) -> LocationManager.GPS_PROVIDER
        lm.isProviderEnabled(LocationManager.NETWORK_PROVIDER) -> LocationManager.NETWORK_PROVIDER
        else -> null
    }
    val last = listOfNotNull(
        runCatching { lm.getLastKnownLocation(LocationManager.GPS_PROVIDER) }.getOrNull(),
        runCatching { lm.getLastKnownLocation(LocationManager.NETWORK_PROVIDER) }.getOrNull(),
    ).maxByOrNull { it.time }

    if (provider == null) {
        if (last != null) {
            onResult(last.latitude, last.longitude, "Last known GPS")
        } else {
            onError("Turn on GPS / Location services on your phone")
        }
        return
    }

    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        val signal = CancellationSignal()
        lm.getCurrentLocation(provider, signal, context.mainExecutor) { loc: Location? ->
            when {
                loc != null -> onResult(loc.latitude, loc.longitude, "Live ${provider.uppercase()} fix")
                last != null -> onResult(last.latitude, last.longitude, "Recent ${last.provider ?: "GPS"} fix")
                else -> onError("Could not acquire GPS fix. Move outdoors or enter coordinates manually.")
            }
        }
    } else {
        @Suppress("DEPRECATION")
        lm.requestSingleUpdate(
            provider,
            object : LocationListener {
                override fun onLocationChanged(loc: Location) {
                    onResult(loc.latitude, loc.longitude, "Live ${provider.uppercase()} fix")
                }
                override fun onStatusChanged(p: String?, status: Int, extras: Bundle?) {}
                override fun onProviderEnabled(p: String) {}
                override fun onProviderDisabled(p: String) {}
            },
            Looper.getMainLooper(),
        )
        if (last != null) {
            onResult(last.latitude, last.longitude, "Recent ${last.provider ?: "GPS"} fix")
        }
    }
}

@Composable
fun NetworkPhoto(
    relativeUrl: String,
    contentDescription: String?,
    modifier: Modifier = Modifier,
    contentScale: ContentScale = ContentScale.Crop,
) {
    var bmp by remember(relativeUrl) { mutableStateOf<ImageBitmap?>(null) }
    var failed by remember(relativeUrl) { mutableStateOf(false) }

    LaunchedEffect(relativeUrl) {
        failed = false
        bmp = withContext(Dispatchers.IO) {
            runCatching {
                val req = Request.Builder().url(Api.url(relativeUrl)).get().build()
                Api.client.newCall(req).execute().use { resp ->
                    if (!resp.isSuccessful) return@use null
                    val bytes = resp.body?.bytes() ?: return@use null
                    BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.asImageBitmap()
                }
            }.getOrNull()
        }
        if (bmp == null) failed = true
    }

    Box(
        modifier.background(MaterialTheme.colorScheme.surfaceVariant),
        contentAlignment = Alignment.Center,
    ) {
        val loaded = bmp
        when {
            loaded != null -> Image(loaded, contentDescription, modifier = Modifier.fillMaxSize(), contentScale = contentScale)
            failed -> Icon(Icons.Filled.BrokenImage, contentDescription, tint = MaterialTheme.colorScheme.outline)
            else -> CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
        }
    }
}
