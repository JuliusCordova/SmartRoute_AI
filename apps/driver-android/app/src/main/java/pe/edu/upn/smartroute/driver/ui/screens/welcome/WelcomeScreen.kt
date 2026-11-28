package pe.edu.upn.smartroute.driver.ui.screens.welcome

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import pe.edu.upn.smartroute.driver.ui.theme.Display
import pe.edu.upn.smartroute.driver.ui.theme.Sr

/**
 * Bienvenida y acceso. Con Firebase configurado, el ingreso es con Google (igual que el panel web)
 * y el backend verifica que la cuenta tenga rol DRIVER. Sin configuración, modo demostración.
 */
@Composable
fun WelcomeScreen(
    backendEnabled: Boolean,
    onSignIn: () -> Unit,
    busy: Boolean = false,
    errorMessage: String? = null,
) {
    val c = Sr.colors
    Column(Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        // Cabecera de rótulo vial: oscura, con una ruta de carril que avanza.
        Box(
            Modifier
                .fillMaxWidth()
                .weight(1.2f)
                .background(c.chrome),
        ) {
            RoadLane(Modifier.fillMaxSize())
            Column(
                Modifier
                    .fillMaxSize()
                    .statusBarsPadding()
                    .padding(horizontal = 28.dp, vertical = 24.dp),
                verticalArrangement = Arrangement.SpaceBetween,
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    BrandMark()
                    Spacer(Modifier.size(12.dp))
                    Text("SmartRoute AI", fontFamily = Display, fontWeight = FontWeight.Bold, fontSize = 24.sp, color = c.chromeInk)
                }
                Column {
                    Text(
                        "Tu ruta del día, en orden",
                        style = MaterialTheme.typography.displayMedium,
                        color = c.chromeInk,
                    )
                    Spacer(Modifier.height(10.dp))
                    Text(
                        "App del repartidor · última milla en Lima",
                        style = MaterialTheme.typography.bodyLarge,
                        color = c.chromeInk.copy(alpha = 0.78f),
                    )
                }
            }
        }
        Column(
            Modifier
                .fillMaxWidth()
                .weight(1f)
                .navigationBarsPadding()
                .padding(horizontal = 24.dp, vertical = 24.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Button(
                onClick = onSignIn,
                enabled = !busy,
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(containerColor = c.accent, contentColor = c.accentInk),
                modifier = Modifier
                    .fillMaxWidth()
                    .height(56.dp)
                    .testTag("sign-in"),
            ) {
                if (busy) {
                    CircularProgressIndicator(strokeWidth = 2.dp, color = c.accentInk, modifier = Modifier.size(22.dp))
                } else {
                    Text(
                        if (backendEnabled) "Ingresar con Google" else "Ingresar en modo demostración",
                        style = MaterialTheme.typography.titleMedium,
                    )
                }
            }
            if (errorMessage != null) {
                Spacer(Modifier.height(12.dp))
                Text(
                    errorMessage,
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodyMedium,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.testTag("sign-in-error"),
                )
            }
            Spacer(Modifier.height(14.dp))
            Text(
                if (backendEnabled) {
                    "Usa la cuenta de Google que el operador registró como repartidor."
                } else {
                    "Firebase no está configurado en esta compilación: la app muestra datos sintéticos."
                },
                style = MaterialTheme.typography.bodySmall,
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

/** Marca: cuadro ámbar con una ruta punteada entre un origen y un destino. */
@Composable
private fun BrandMark() {
    val c = Sr.colors
    Canvas(Modifier.size(44.dp)) {
        val r = size.minDimension
        drawRoundRect(color = c.accent, cornerRadius = androidx.compose.ui.geometry.CornerRadius(r * 0.25f))
        val path = Path().apply {
            moveTo(r * 0.28f, r * 0.72f)
            cubicTo(r * 0.28f, r * 0.42f, r * 0.72f, r * 0.58f, r * 0.72f, r * 0.32f)
        }
        drawPath(path, c.chrome, style = Stroke(width = r * 0.09f, cap = StrokeCap.Round,
            pathEffect = PathEffect.dashPathEffect(floatArrayOf(r * 0.06f, r * 0.14f))))
        drawCircle(c.chrome, radius = r * 0.1f, center = Offset(r * 0.28f, r * 0.72f))
        drawRect(c.chrome, topLeft = Offset(r * 0.62f, r * 0.2f), size = androidx.compose.ui.geometry.Size(r * 0.2f, r * 0.2f))
    }
}

/** Carril ámbar que avanza en bucle: el único movimiento continuo de la pantalla. */
@Composable
private fun RoadLane(modifier: Modifier) {
    val c = Sr.colors
    val t = rememberInfiniteTransition(label = "lane")
    val phase by t.animateFloat(
        initialValue = 0f, targetValue = -100f,
        animationSpec = infiniteRepeatable(tween(2600, easing = LinearEasing), RepeatMode.Restart),
        label = "phase",
    )
    Canvas(modifier) {
        val w = size.width
        val h = size.height
        val path = Path().apply {
            moveTo(-40f, h * 0.30f)
            cubicTo(w * 0.35f, h * 0.05f, w * 0.55f, h * 0.62f, w + 40f, h * 0.40f)
        }
        drawPath(path, c.chromeInk.copy(alpha = 0.06f), style = Stroke(width = 64f))
        drawPath(
            path, c.accent.copy(alpha = 0.9f),
            style = Stroke(width = 8f, cap = StrokeCap.Round, pathEffect = PathEffect.dashPathEffect(floatArrayOf(56f, 44f), phase)),
        )
    }
}
