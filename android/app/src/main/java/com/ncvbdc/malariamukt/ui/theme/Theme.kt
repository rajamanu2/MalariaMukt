package com.ncvbdc.malariamukt.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

object Brand {
    val Navy = Color(0xFF1B3A6B)
    val NavyDark = Color(0xFF0F2547)
    val Royal = Color(0xFF2E5AA7)
    val Teal = Color(0xFF00897B)
    val Saffron = Color(0xFFFF9933)
    val IndiaGreen = Color(0xFF138808)
    val Danger = Color(0xFFD32F2F)
    val Warning = Color(0xFFF59E0B)
    val Success = Color(0xFF2E7D32)
    val Info = Color(0xFF1E88E5)

    val Pf = Color(0xFFE53935)
    val Pv = Color(0xFFFB8C00)
    val Mixed = Color(0xFF8E24AA)
    val Negative = Color(0xFF43A047)

    val headerGradient = Brush.linearGradient(listOf(NavyDark, Navy, Royal))
}

enum class ThemeMode(val key: String, val label: String) {
    LIGHT("light", "Light (White)"),
    DARK("dark", "Dark"),
    SYSTEM("system", "System Default");

    companion object {
        fun fromKey(key: String?): ThemeMode = entries.firstOrNull { it.key == key } ?: LIGHT
    }
}

private val LightColors = lightColorScheme(
    primary = Brand.Navy,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFD8E2FF),
    onPrimaryContainer = Color(0xFF001A41),
    secondary = Brand.Teal,
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFC8EFEA),
    onSecondaryContainer = Color(0xFF00201C),
    tertiary = Color(0xFFB86200),
    onTertiary = Color.White,
    tertiaryContainer = Color(0xFFFFDCC0),
    onTertiaryContainer = Color(0xFF2D1600),
    background = Color(0xFFFFFFFF),
    onBackground = Color(0xFF151B26),
    surface = Color(0xFFFFFFFF),
    onSurface = Color(0xFF151B26),
    surfaceVariant = Color(0xFFF1F4FA),
    onSurfaceVariant = Color(0xFF4A5468),
    surfaceContainerLowest = Color.White,
    surfaceContainerLow = Color(0xFFFAFBFD),
    surfaceContainer = Color(0xFFF4F6FB),
    surfaceContainerHigh = Color(0xFFEEF2F8),
    surfaceContainerHighest = Color(0xFFE7ECF4),
    outline = Color(0xFFB9C1CF),
    outlineVariant = Color(0xFFE0E6F0),
    error = Brand.Danger,
    errorContainer = Color(0xFFFFDAD6),
    onErrorContainer = Color(0xFF410002),
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFFADC6FF),
    onPrimary = Color(0xFF002E69),
    primaryContainer = Color(0xFF1B3A6B),
    onPrimaryContainer = Color(0xFFD8E2FF),
    secondary = Color(0xFF80D5CB),
    onSecondary = Color(0xFF003731),
    secondaryContainer = Color(0xFF005048),
    onSecondaryContainer = Color(0xFFC8EFEA),
    tertiary = Color(0xFFFFB877),
    onTertiary = Color(0xFF472100),
    tertiaryContainer = Color(0xFF6B3A00),
    onTertiaryContainer = Color(0xFFFFDCC0),
    background = Color(0xFF0E131C),
    onBackground = Color(0xFFE1E6F0),
    surface = Color(0xFF151B26),
    onSurface = Color(0xFFE1E6F0),
    surfaceVariant = Color(0xFF2A3242),
    onSurfaceVariant = Color(0xFFC1C8D6),
    surfaceContainerLowest = Color(0xFF0B1018),
    surfaceContainerLow = Color(0xFF171E2A),
    surfaceContainer = Color(0xFF1B2230),
    surfaceContainerHigh = Color(0xFF232B3A),
    surfaceContainerHighest = Color(0xFF2C3545),
    outline = Color(0xFF5C6678),
    outlineVariant = Color(0xFF343D4E),
    error = Color(0xFFFFB4AB),
    onError = Color(0xFF690005),
    errorContainer = Color(0xFF93000A),
    onErrorContainer = Color(0xFFFFDAD6),
)

private val AppTypography = Typography().let { t ->
    t.copy(
        headlineLarge = t.headlineLarge.copy(fontWeight = FontWeight.Bold),
        headlineMedium = t.headlineMedium.copy(fontWeight = FontWeight.Bold),
        headlineSmall = t.headlineSmall.copy(fontWeight = FontWeight.Bold),
        titleLarge = t.titleLarge.copy(fontWeight = FontWeight.Bold),
        titleMedium = t.titleMedium.copy(fontWeight = FontWeight.SemiBold),
        titleSmall = t.titleSmall.copy(fontWeight = FontWeight.SemiBold),
        labelLarge = t.labelLarge.copy(fontWeight = FontWeight.SemiBold),
        labelSmall = TextStyle(fontSize = 11.sp, fontWeight = FontWeight.Medium, letterSpacing = 0.3.sp),
    )
}

private val AppShapes = Shapes(
    extraSmall = RoundedCornerShape(8.dp),
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(22.dp),
    extraLarge = RoundedCornerShape(28.dp),
)

@Composable
fun MalariaMuktTheme(
    themeMode: ThemeMode = ThemeMode.LIGHT,
    content: @Composable () -> Unit,
) {
    val darkTheme = when (themeMode) {
        ThemeMode.LIGHT -> false
        ThemeMode.DARK -> true
        ThemeMode.SYSTEM -> isSystemInDarkTheme()
    }
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        typography = AppTypography,
        shapes = AppShapes,
        content = content,
    )
}
