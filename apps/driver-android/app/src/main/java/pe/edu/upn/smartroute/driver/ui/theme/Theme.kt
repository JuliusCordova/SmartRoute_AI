package pe.edu.upn.smartroute.driver.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import pe.edu.upn.smartroute.driver.R

/*
 * Sistema visual del prototipo (docs/prototype): señalética vial sobre asfalto.
 * Ámbar de señal para la acción y la ruta, neutros fríos de calzada,
 * rótulos en Barlow Condensed y cuerpo en Atkinson Hyperlegible (lectura en movimiento).
 */

// Colores de marca en tema claro (se mantienen los nombres usados en el resto de la app).
val Amber = Color(0xFFC98500)
val Ink = Color(0xFF17212B)
val Ok = Color(0xFF1D7448)
val Risk = Color(0xFF9A5B00)
val Bad = Color(0xFFAE2A21)
val Neutral = Color(0xFF56616E)
val Chrome = Color(0xFF17212B)
val ChromeInk = Color(0xFFECEFF2)

/** Colores semánticos que cambian con el tema. El color nunca es la única señal: siempre va con texto. */
@Immutable
data class SrColors(
    val accent: Color,
    val accentInk: Color,
    val accentSoft: Color,
    val ok: Color,
    val okSoft: Color,
    val warn: Color,
    val warnSoft: Color,
    val bad: Color,
    val badSoft: Color,
    val info: Color,
    val infoSoft: Color,
    val muted: Color,
    val line: Color,
    val sunk: Color,
    val chrome: Color,
    val chromeInk: Color,
    val isDark: Boolean,
)

private val LightSr = SrColors(
    accent = Amber, accentInk = Color(0xFF1A1300), accentSoft = Color(0xFFFFF1D1),
    ok = Ok, okSoft = Color(0xFFE1F2E8), warn = Risk, warnSoft = Color(0xFFFDEBD0),
    bad = Bad, badSoft = Color(0xFFFBE4E1), info = Color(0xFF24529C), infoSoft = Color(0xFFE2EAF7),
    muted = Neutral, line = Color(0xFFD3DAE1), sunk = Color(0xFFF5F7F9),
    chrome = Chrome, chromeInk = ChromeInk, isDark = false,
)

private val DarkSr = SrColors(
    accent = Color(0xFFF0A71C), accentInk = Color(0xFF1A1300), accentSoft = Color(0xFF3A2C0C),
    ok = Color(0xFF5CC48C), okSoft = Color(0xFF15301F), warn = Color(0xFFF2B451), warnSoft = Color(0xFF3A2A10),
    bad = Color(0xFFF2847A), badSoft = Color(0xFF3D1A17), info = Color(0xFF86A9E8), infoSoft = Color(0xFF1A2741),
    muted = Color(0xFF9AA6B3), line = Color(0xFF2B3743), sunk = Color(0xFF121A21),
    chrome = Color(0xFF0A0F13), chromeInk = Color(0xFFE4EAF0), isDark = true,
)

val LocalSrColors = staticCompositionLocalOf { LightSr }

/** Acceso corto: `Sr.colors.accent`. */
object Sr {
    val colors: SrColors
        @Composable @ReadOnlyComposable get() = LocalSrColors.current
}

val Display = FontFamily(
    Font(R.font.barlow_condensed_semibold, FontWeight.SemiBold),
    Font(R.font.barlow_condensed_bold, FontWeight.Bold),
)
val Body = FontFamily(
    Font(R.font.atkinson_regular, FontWeight.Normal),
    Font(R.font.atkinson_bold, FontWeight.Bold),
)
val Mono = FontFamily(Font(R.font.plex_mono_medium, FontWeight.Medium))

private val base = Typography()
private fun TextStyle.body() = copy(fontFamily = Body)
private fun TextStyle.display(size: Int, line: Int) =
    copy(fontFamily = Display, fontWeight = FontWeight.Bold, fontSize = size.sp, lineHeight = line.sp, letterSpacing = 0.sp)

private val SrTypography = Typography(
    displayLarge = base.displayLarge.display(54, 54),
    displayMedium = base.displayMedium.display(44, 44),
    displaySmall = base.displaySmall.display(36, 38),
    headlineLarge = base.headlineLarge.display(32, 34),
    headlineMedium = base.headlineMedium.display(28, 30),
    headlineSmall = base.headlineSmall.display(24, 26),
    titleLarge = base.titleLarge.display(22, 26),
    titleMedium = base.titleMedium.body().copy(fontWeight = FontWeight.Bold),
    titleSmall = base.titleSmall.body().copy(fontWeight = FontWeight.Bold),
    bodyLarge = base.bodyLarge.body(),
    bodyMedium = base.bodyMedium.body(),
    bodySmall = base.bodySmall.body(),
    labelLarge = base.labelLarge.body().copy(fontWeight = FontWeight.Bold),
    labelMedium = base.labelMedium.body().copy(fontWeight = FontWeight.Bold),
    labelSmall = base.labelSmall.body(),
)

private val LightColors = lightColorScheme(
    primary = Amber,
    onPrimary = LightSr.accentInk,
    primaryContainer = LightSr.accentSoft,
    onPrimaryContainer = Ink,
    secondary = Ink,
    onSecondary = Color.White,
    tertiary = Ok,
    background = Color(0xFFECEFF2),
    onBackground = Ink,
    surface = Color.White,
    onSurface = Ink,
    surfaceVariant = LightSr.sunk,
    onSurfaceVariant = Neutral,
    outline = LightSr.line,
    outlineVariant = LightSr.line,
    error = Bad,
)

private val DarkColors = darkColorScheme(
    primary = DarkSr.accent,
    onPrimary = DarkSr.accentInk,
    primaryContainer = DarkSr.accentSoft,
    onPrimaryContainer = Color(0xFFE4EAF0),
    secondary = Color(0xFFE4EAF0),
    onSecondary = Color(0xFF0E1419),
    tertiary = DarkSr.ok,
    background = Color(0xFF0E1419),
    onBackground = Color(0xFFE4EAF0),
    surface = Color(0xFF172029),
    onSurface = Color(0xFFE4EAF0),
    surfaceVariant = DarkSr.sunk,
    onSurfaceVariant = DarkSr.muted,
    outline = DarkSr.line,
    outlineVariant = DarkSr.line,
    error = DarkSr.bad,
)

/** Colores fijos de marca (sin color dinámico) para que el estado se lea igual en todos los equipos. */
@Composable
fun SmartRouteTheme(darkTheme: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalSrColors provides if (darkTheme) DarkSr else LightSr) {
        MaterialTheme(
            colorScheme = if (darkTheme) DarkColors else LightColors,
            typography = SrTypography,
            content = content,
        )
    }
}
