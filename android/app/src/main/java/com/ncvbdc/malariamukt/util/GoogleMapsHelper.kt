package com.ncvbdc.malariamukt.util

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.net.Uri
import android.view.ViewGroup
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat

/**
 * Ported from Raju Bhai GoogleMapsHelper:
 * - Interactive Satellite/Street GIS outbreak map embed
 * - One-tap Google Maps navigation to patient/cluster coordinates
 * - Best last-known GPS coordinate helper for Patient Live Location Sharing
 */
object GoogleMapsHelper {

    fun buildGisMapEmbedUrl(
        baseUrl: String,
        district: String? = null,
        species: String? = null,
    ): String {
        val root = baseUrl.trimEnd('/')
        val params = buildList {
            if (!district.isNullOrBlank() && !district.equals("All India", ignoreCase = true)) {
                add("district=${Uri.encode(district.trim())}")
            }
            if (!species.isNullOrBlank()) {
                add("species=${Uri.encode(species.trim())}")
            }
        }.joinToString("&")
        return if (params.isEmpty()) "$root/api/gis/map-embed" else "$root/api/gis/map-embed?$params"
    }

    fun navigateInGoogleMaps(
        context: Context,
        label: String,
        latitude: Double,
        longitude: Double,
    ) {
        val dest = "$latitude,$longitude"
        val navIntent = Intent(Intent.ACTION_VIEW, Uri.parse("google.navigation:q=$dest"))
            .setPackage("com.google.android.apps.maps")
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

        runCatching { context.startActivity(navIntent) }.onFailure {
            val webUrl = "https://www.google.com/maps/dir/?api=1&destination=$dest"
            runCatching {
                context.startActivity(
                    Intent(Intent.ACTION_VIEW, Uri.parse(webUrl)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                )
            }
        }
    }

    @SuppressLint("MissingPermission")
    fun getBestLastKnownLocation(context: Context): Location? {
        val fine = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val coarse = ContextCompat.checkSelfPermission(context, Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (!fine && !coarse) return null

        val lm = context.getSystemService(Context.LOCATION_SERVICE) as? LocationManager ?: return null
        val providers = lm.getProviders(true)
        var best: Location? = null
        for (p in providers) {
            val loc = runCatching { lm.getLastKnownLocation(p) }.getOrNull() ?: continue
            if (best == null || loc.accuracy < best.accuracy) {
                best = loc
            }
        }
        return best
    }
}

@SuppressLint("SetJavaScriptEnabled")
@Composable
fun LiveGisWebMapView(
    mapUrl: String,
    modifier: Modifier = Modifier,
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(22.dp),
        border = BorderStroke(1.dp, Color(0xFF1E3A5F).copy(alpha = 0.25f)),
        tonalElevation = 4.dp,
    ) {
        AndroidView(
            modifier = Modifier.fillMaxSize().clip(RoundedCornerShape(22.dp)),
            factory = { ctx ->
                WebView(ctx).apply {
                    layoutParams = ViewGroup.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT,
                        ViewGroup.LayoutParams.MATCH_PARENT,
                    )
                    settings.javaScriptEnabled = true
                    settings.domStorageEnabled = true
                    settings.cacheMode = WebSettings.LOAD_DEFAULT
                    webViewClient = object : WebViewClient() {
                        override fun shouldOverrideUrlLoading(view: WebView?, url: String?): Boolean {
                            val u = url ?: return false
                            if (u.startsWith("https://www.google.com/maps")) {
                                runCatching {
                                    ctx.startActivity(
                                        Intent(Intent.ACTION_VIEW, Uri.parse(u)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                    )
                                }
                                return true
                            }
                            return false
                        }
                    }
                    loadUrl(mapUrl)
                }
            },
            update = { webView ->
                if (webView.url != mapUrl) {
                    webView.loadUrl(mapUrl)
                }
            },
        )
    }
}
