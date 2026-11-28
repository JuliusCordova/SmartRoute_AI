package pe.edu.upn.smartroute.driver.ui.components

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.animateIntAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Info
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import pe.edu.upn.smartroute.driver.domain.model.DataOrigin
import pe.edu.upn.smartroute.driver.domain.model.DeliveryProgress
import pe.edu.upn.smartroute.driver.domain.model.OrderStatus
import pe.edu.upn.smartroute.driver.domain.model.Route
import pe.edu.upn.smartroute.driver.domain.model.RouteStatus
import pe.edu.upn.smartroute.driver.ui.theme.Bad
import pe.edu.upn.smartroute.driver.ui.theme.Display
import pe.edu.upn.smartroute.driver.ui.theme.Mono
import pe.edu.upn.smartroute.driver.ui.theme.Neutral
import pe.edu.upn.smartroute.driver.ui.theme.Ok
import pe.edu.upn.smartroute.driver.ui.theme.Risk
import pe.edu.upn.smartroute.driver.ui.theme.Sr

/** Los IDs de ruta del backend son UUID: se muestra un prefijo legible. */
fun displayRouteId(id: String): String = if (id.length > 16) id.take(8) + "…" else id

/** Texto y color de cada estado del pedido. El color nunca es la única señal: siempre va con texto. */
fun OrderStatus.label(): String = when (this) {
    OrderStatus.PENDING -> "Pendiente"
    OrderStatus.ASSIGNED -> "Por entregar"
    OrderStatus.IN_TRANSIT -> "En camino"
    OrderStatus.DELIVERED -> "Entregado"
    OrderStatus.FAILED -> "No entregado"
}

fun OrderStatus.color(): Color = when (this) {
    OrderStatus.PENDING, OrderStatus.ASSIGNED -> Neutral
    OrderStatus.IN_TRANSIT -> Risk
    OrderStatus.DELIVERED -> Ok
    OrderStatus.FAILED -> Bad
}

fun RouteStatus.label(): String = when (this) {
    RouteStatus.DRAFT -> "Borrador"
    RouteStatus.PLANNED -> "Planificada"
    RouteStatus.ACTIVE -> "En curso"
    RouteStatus.COMPLETED -> "Completada"
    RouteStatus.CANCELLED -> "Cancelada"
}

fun DataOrigin.label(): String = when (this) {
    DataOrigin.SYNTHETIC -> "Sintético"
    DataOrigin.ESTIMATED -> "Estimado"
    DataOrigin.OBSERVED -> "Observado"
}

/** Primera parada sin resultado en el orden de visita: la que toca ahora. */
fun Route.nextStopId(): String? = orderedStops.firstOrNull { !it.status.isClosed }?.orderId

@Composable
private fun statusColors(status: OrderStatus): Pair<Color, Color> {
    val c = Sr.colors
    return when (status) {
        OrderStatus.PENDING, OrderStatus.ASSIGNED -> c.muted to c.sunk
        OrderStatus.IN_TRANSIT -> c.warn to c.warnSoft
        OrderStatus.DELIVERED -> c.ok to c.okSoft
        OrderStatus.FAILED -> c.bad to c.badSoft
    }
}

@Composable
private fun routeColors(status: RouteStatus): Pair<Color, Color> {
    val c = Sr.colors
    return when (status) {
        RouteStatus.ACTIVE -> c.accentInk to c.accent
        RouteStatus.COMPLETED -> c.ok to c.okSoft
        RouteStatus.PLANNED -> c.info to c.infoSoft
        RouteStatus.DRAFT, RouteStatus.CANCELLED -> c.muted to c.sunk
    }
}

@Composable
fun Pill(text: String, fg: Color, bg: Color, modifier: Modifier = Modifier) {
    Text(
        text = text,
        color = fg,
        style = MaterialTheme.typography.labelMedium,
        fontWeight = FontWeight.Bold,
        maxLines = 1,
        modifier = modifier
            .background(bg, RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 4.dp),
    )
}

@Composable
fun StatusChip(status: OrderStatus, modifier: Modifier = Modifier) {
    val (fg, bg) = statusColors(status)
    Pill(status.label(), fg, bg, modifier)
}

@Composable
fun RouteStatusPill(status: RouteStatus, modifier: Modifier = Modifier) {
    val (fg, bg) = routeColors(status)
    Text(
        text = status.label().uppercase(),
        color = fg,
        fontFamily = Mono,
        fontSize = 11.sp,
        fontWeight = FontWeight.Medium,
        letterSpacing = 0.6.sp,
        modifier = modifier
            .background(bg, RoundedCornerShape(6.dp))
            .padding(horizontal = 8.dp, vertical = 4.dp),
    )
}

/** Aviso permanente de que los datos no vienen del backend (honestidad del dato, BR-12). */
@Composable
fun DemoDataBanner(modifier: Modifier = Modifier) {
    val c = Sr.colors
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = modifier
            .fillMaxWidth()
            .background(c.warnSoft)
            .padding(horizontal = 16.dp, vertical = 10.dp)
            .testTag("demo-banner"),
    ) {
        Icon(Icons.Filled.Info, contentDescription = null, tint = c.warn, modifier = Modifier.size(18.dp))
        Spacer(Modifier.size(8.dp))
        Text(
            "Datos de demostración (sintéticos). La app aún no está conectada al backend.",
            style = MaterialTheme.typography.bodySmall,
            color = c.warn,
            fontWeight = FontWeight.Bold,
        )
    }
}

/** Barra de avance que se llena con animación cuando cambia el progreso. */
@Composable
fun AnimatedBar(fraction: Float, track: Color, fill: Color, modifier: Modifier = Modifier, height: Int = 8) {
    var shown by remember { mutableStateOf(0f) }
    LaunchedEffect(fraction) { shown = fraction }
    val animated by animateFloatAsState(
        targetValue = shown.coerceIn(0f, 1f),
        animationSpec = tween(durationMillis = 900, easing = FastOutSlowInEasing),
        label = "progress",
    )
    Box(
        modifier
            .fillMaxWidth()
            .height(height.dp)
            .clip(RoundedCornerShape(50))
            .background(track),
    ) {
        Box(
            Modifier
                .fillMaxHeight()
                .fillMaxWidth(animated)
                .clip(RoundedCornerShape(50))
                .background(fill),
        )
    }
}

@Composable
fun ProgressSummary(progress: DeliveryProgress, modifier: Modifier = Modifier) {
    val c = Sr.colors
    Column(modifier = modifier.fillMaxWidth()) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("Progreso de entregas", style = MaterialTheme.typography.titleSmall)
            Text(
                "${progress.closed} de ${progress.total} · ${progress.percent} %",
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.Bold,
            )
        }
        Spacer(Modifier.height(8.dp))
        AnimatedBar(
            fraction = progress.fraction,
            track = c.sunk,
            fill = c.accent,
            modifier = Modifier.semantics { contentDescription = "Progreso ${progress.percent} por ciento" },
        )
        Spacer(Modifier.height(6.dp))
        Text(
            "Entregadas ${progress.delivered} · No entregadas ${progress.failed} · Pendientes ${progress.pending}",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

/** Número que sube desde 0 hasta su valor al aparecer. */
@Composable
fun CountUpText(value: Int, color: Color, modifier: Modifier = Modifier, size: Int = 34) {
    var target by remember { mutableStateOf(0) }
    LaunchedEffect(value) { target = value }
    val shown by animateIntAsState(target, animationSpec = tween(800, easing = FastOutSlowInEasing), label = "count")
    Text(
        "$shown",
        color = color,
        fontFamily = Display,
        fontWeight = FontWeight.Bold,
        fontSize = size.sp,
        lineHeight = size.sp,
        modifier = modifier,
    )
}

/**
 * Cabecera oscura de la ruta, como en el prototipo: estado, avance y cifras estimadas.
 * No muestra hora de fin: la API no entrega una hora estimada de llegada.
 */
@Composable
fun RouteHeroHeader(route: Route, modifier: Modifier = Modifier) {
    val c = Sr.colors
    val p = route.progress
    Column(
        modifier
            .fillMaxWidth()
            .background(c.chrome)
            .padding(horizontal = 18.dp, vertical = 16.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                "Ruta " + displayRouteId(route.id),
                style = MaterialTheme.typography.headlineSmall,
                color = c.chromeInk,
                modifier = Modifier.weight(1f),
            )
            RouteStatusPill(route.status)
        }
        Spacer(Modifier.height(4.dp))
        Text(
            "Sale de ${route.depot.name}",
            style = MaterialTheme.typography.bodySmall,
            color = c.chromeInk.copy(alpha = 0.72f),
        )
        Spacer(Modifier.height(14.dp))
        Row(verticalAlignment = Alignment.Bottom) {
            CountUpText(p.closed, c.accent, size = 40)
            Text(
                " / ${p.total} paradas atendidas",
                style = MaterialTheme.typography.bodyMedium,
                color = c.chromeInk.copy(alpha = 0.8f),
                modifier = Modifier.padding(bottom = 4.dp),
            )
            Spacer(Modifier.weight(1f))
            Text(
                "${p.percent} %",
                fontFamily = Display,
                fontWeight = FontWeight.Bold,
                fontSize = 22.sp,
                color = c.chromeInk,
                modifier = Modifier.padding(bottom = 4.dp),
            )
        }
        Spacer(Modifier.height(8.dp))
        AnimatedBar(p.fraction, track = c.chromeInk.copy(alpha = 0.18f), fill = c.accent, height = 10)
        Spacer(Modifier.height(12.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            HeaderStat("${route.metrics.distanceKm} km", "distancia", Modifier.weight(1f))
            HeaderStat("${route.metrics.durationMinutes} min", "tiempo", Modifier.weight(1f))
            HeaderStat(route.metrics.dataOrigin.label(), "origen del dato", Modifier.weight(1f))
        }
    }
}

@Composable
private fun HeaderStat(value: String, label: String, modifier: Modifier = Modifier) {
    val c = Sr.colors
    Column(
        modifier
            .background(c.chromeInk.copy(alpha = 0.07f), RoundedCornerShape(10.dp))
            .padding(horizontal = 10.dp, vertical = 8.dp),
    ) {
        Text(value, fontFamily = Display, fontWeight = FontWeight.Bold, fontSize = 18.sp, color = c.chromeInk, maxLines = 1)
        Text(label, style = MaterialTheme.typography.labelSmall, color = c.chromeInk.copy(alpha = 0.65f), maxLines = 1)
    }
}

/** Punto que late: indica que algo está en curso (GPS compartiéndose, parada actual). */
@Composable
fun PulseDot(color: Color, modifier: Modifier = Modifier, size: Int = 10) {
    val t = rememberInfiniteTransition(label = "pulse")
    val ring by t.animateFloat(
        initialValue = 1f, targetValue = 2.4f,
        animationSpec = infiniteRepeatable(tween(1400, easing = LinearEasing), RepeatMode.Restart),
        label = "ring",
    )
    val alpha by t.animateFloat(
        initialValue = 0.5f, targetValue = 0f,
        animationSpec = infiniteRepeatable(tween(1400, easing = LinearEasing), RepeatMode.Restart),
        label = "alpha",
    )
    Box(modifier.size((size * 2.4f).dp), contentAlignment = Alignment.Center) {
        Box(
            Modifier
                .size(size.dp)
                .scale(ring)
                .background(color.copy(alpha = alpha), CircleShape),
        )
        Box(Modifier.size(size.dp).background(color, CircleShape))
    }
}

/** Etiqueta de estado en vivo con punto animado (p. ej. «Ubicación compartida»). */
@Composable
fun LiveChip(text: String, fg: Color, bg: Color, live: Boolean, modifier: Modifier = Modifier) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        modifier = modifier
            .background(bg, RoundedCornerShape(50))
            .padding(start = 6.dp, end = 12.dp, top = 2.dp, bottom = 2.dp),
    ) {
        if (live) PulseDot(fg, size = 8) else Box(Modifier.padding(6.dp).size(8.dp).background(fg, CircleShape))
        Spacer(Modifier.width(4.dp))
        Text(text, color = fg, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold)
    }
}

enum class StopMark { DEFAULT, NEXT, DONE, FAILED, DEPOT }

fun OrderStatus.mark(isNext: Boolean): StopMark = when {
    this == OrderStatus.DELIVERED -> StopMark.DONE
    this == OrderStatus.FAILED -> StopMark.FAILED
    isNext -> StopMark.NEXT
    else -> StopMark.DEFAULT
}

@Composable
fun SequenceBadge(number: String, modifier: Modifier = Modifier, mark: StopMark = StopMark.NEXT) {
    val c = Sr.colors
    val shape = if (mark == StopMark.DEPOT) RoundedCornerShape(8.dp) else CircleShape
    val (bg, fg, edge) = when (mark) {
        StopMark.NEXT -> Triple(c.accent, c.accentInk, c.accent)
        StopMark.DONE -> Triple(c.ok, Color.White, c.ok)
        StopMark.FAILED -> Triple(c.bad, Color.White, c.bad)
        StopMark.DEPOT -> Triple(MaterialTheme.colorScheme.onSurface, MaterialTheme.colorScheme.surface, MaterialTheme.colorScheme.onSurface)
        StopMark.DEFAULT -> Triple(c.sunk, MaterialTheme.colorScheme.onSurface, c.line)
    }
    Box(
        contentAlignment = Alignment.Center,
        modifier = modifier
            .size(34.dp)
            .background(bg, shape)
            .border(2.dp, edge, shape),
    ) {
        when (mark) {
            StopMark.DONE -> Icon(Icons.Filled.Check, contentDescription = "Entregado", tint = fg, modifier = Modifier.size(18.dp))
            StopMark.FAILED -> Icon(Icons.Filled.Close, contentDescription = "No entregado", tint = fg, modifier = Modifier.size(18.dp))
            else -> Text(number, color = fg, fontFamily = Display, fontWeight = FontWeight.Bold, fontSize = 17.sp)
        }
    }
}

@Composable
fun LoadingView() {
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        CircularProgressIndicator(color = Sr.colors.accent)
    }
}

@Composable
fun MessageView(message: String, actionLabel: String? = null, onAction: () -> Unit = {}) {
    Column(
        Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(message, style = MaterialTheme.typography.bodyLarge)
        if (actionLabel != null) {
            Spacer(Modifier.height(16.dp))
            Button(onClick = onAction) { Text(actionLabel) }
        }
    }
}
