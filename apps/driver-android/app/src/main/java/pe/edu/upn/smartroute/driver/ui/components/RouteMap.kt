package pe.edu.upn.smartroute.driver.ui.components

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.drawable.BitmapDrawable
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.res.ResourcesCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.BoundingBox
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.Marker
import org.osmdroid.views.overlay.Polyline
import org.osmdroid.views.overlay.TilesOverlay
import pe.edu.upn.smartroute.driver.R
import pe.edu.upn.smartroute.driver.domain.model.GeoPoint
import pe.edu.upn.smartroute.driver.domain.model.OrderStatus
import pe.edu.upn.smartroute.driver.domain.model.Route
import pe.edu.upn.smartroute.driver.ui.theme.Sr
import pe.edu.upn.smartroute.driver.ui.theme.SrColors
import org.osmdroid.util.GeoPoint as OsmPoint

/**
 * Mapa OpenStreetMap con el depósito (D), las paradas numeradas y una línea recta que une
 * el orden de visita. La línea NO es el trazado vial: solo muestra la secuencia.
 * Entregadas en verde con ✓, no entregadas en rojo con ✕ y la parada que toca ahora en ámbar.
 * Las teselas exigen atribución visible (licencia ODbL).
 */
@Composable
fun RouteMap(
    route: Route,
    modifier: Modifier = Modifier,
    highlightOrderId: String? = null,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val mapView = remember { createMapView(context) }
    val colors = Sr.colors

    DisposableEffect(lifecycleOwner) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_RESUME -> mapView.onResume()
                Lifecycle.Event.ON_PAUSE -> mapView.onPause()
                else -> Unit
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose {
            lifecycleOwner.lifecycle.removeObserver(observer)
            mapView.onDetach()
        }
    }

    Box(modifier) {
        AndroidView(
            factory = { mapView },
            update = { view -> renderRoute(view, route, highlightOrderId, colors) },
        )
        Text(
            "© OpenStreetMap contributors",
            style = MaterialTheme.typography.labelSmall,
            color = Color(0xFF17212B),
            modifier = Modifier
                .align(Alignment.BottomEnd)
                .padding(6.dp)
                .background(Color.White.copy(alpha = 0.85f), RoundedCornerShape(6.dp))
                .padding(horizontal = 6.dp, vertical = 2.dp),
        )
    }
}

private fun createMapView(context: Context): MapView {
    val config = Configuration.getInstance()
    config.load(context, context.getSharedPreferences("osmdroid", Context.MODE_PRIVATE))
    // La política de teselas de OSM exige identificar la aplicación.
    config.userAgentValue = context.packageName
    return MapView(context).apply {
        setTileSource(TileSourceFactory.MAPNIK)
        setMultiTouchControls(true)
        minZoomLevel = 10.0
        maxZoomLevel = 19.0
    }
}

private fun GeoPoint.toOsm() = OsmPoint(latitude, longitude)

private const val INK = 0xFF17212B.toInt()
private const val WHITE = 0xFFFFFFFF.toInt()

/** Marcador dibujado: círculo numerado (o cuadrado para el depósito) con borde y sombra suave. */
private fun markerIcon(
    context: Context, text: String, fill: Int, stroke: Int, textColor: Int,
    sizeDp: Float = 34f, square: Boolean = false,
): BitmapDrawable {
    val d = context.resources.displayMetrics.density
    val px = (sizeDp * d).toInt()
    val pad = (4 * d)
    val bmp = Bitmap.createBitmap(px + (pad * 2).toInt(), px + (pad * 2).toInt(), Bitmap.Config.ARGB_8888)
    val canvas = Canvas(bmp)
    val rect = RectF(pad, pad, pad + px, pad + px)
    val shadow = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = 0x40000000; style = Paint.Style.FILL }
    val body = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = fill; style = Paint.Style.FILL }
    val border = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = stroke; style = Paint.Style.STROKE; strokeWidth = 3 * d }
    val shadowRect = RectF(rect.left, rect.top + 2 * d, rect.right, rect.bottom + 2 * d)
    if (square) {
        val r = 8 * d
        canvas.drawRoundRect(shadowRect, r, r, shadow)
        canvas.drawRoundRect(rect, r, r, body)
        canvas.drawRoundRect(rect, r, r, border)
    } else {
        canvas.drawOval(shadowRect, shadow)
        canvas.drawOval(rect, body)
        canvas.drawOval(rect, border)
    }
    val face = runCatching { ResourcesCompat.getFont(context, R.font.barlow_condensed_bold) }.getOrNull() ?: Typeface.DEFAULT_BOLD
    val label = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = textColor
        typeface = face
        textSize = px * 0.52f
        textAlign = Paint.Align.CENTER
    }
    val y = rect.centerY() - (label.descent() + label.ascent()) / 2
    canvas.drawText(text, rect.centerX(), y, label)
    return BitmapDrawable(context.resources, bmp)
}

private fun renderRoute(map: MapView, route: Route, highlightOrderId: String?, c: SrColors) {
    val context = map.context
    map.overlays.clear()
    // En tema oscuro se invierten las teselas para no deslumbrar de noche.
    map.overlayManager.tilesOverlay.setColorFilter(if (c.isDark) TilesOverlay.INVERT_COLORS else null)

    val path = listOf(route.depot.location.toOsm()) + route.orderedStops.map { it.location.toOsm() }
    // Carcasa clara bajo la línea ámbar para que se lea sobre cualquier fondo.
    map.overlays.add(
        Polyline(map).apply {
            setPoints(path)
            outlinePaint.color = (if (c.isDark) INK else WHITE)
            outlinePaint.strokeWidth = 16f
            outlinePaint.strokeCap = Paint.Cap.ROUND
            outlinePaint.strokeJoin = Paint.Join.ROUND
        }
    )
    map.overlays.add(
        Polyline(map).apply {
            setPoints(path)
            outlinePaint.color = c.accent.toArgb()
            outlinePaint.strokeWidth = 9f
            outlinePaint.strokeCap = Paint.Cap.ROUND
            outlinePaint.strokeJoin = Paint.Join.ROUND
        }
    )

    map.overlays.add(
        Marker(map).apply {
            position = route.depot.location.toOsm()
            title = "Depósito: ${route.depot.name}"
            icon = markerIcon(context, "D", INK, INK, WHITE, square = true)
            setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_CENTER)
        }
    )
    val next = route.nextStopId()
    route.orderedStops.forEach { stop ->
        val focused = stop.orderId == highlightOrderId
        val isNext = stop.orderId == next
        val (fill, stroke, ink, text) = when {
            stop.status == OrderStatus.DELIVERED -> Quad(c.ok.toArgb(), c.ok.toArgb(), WHITE, "✓")
            stop.status == OrderStatus.FAILED -> Quad(c.bad.toArgb(), c.bad.toArgb(), WHITE, "✕")
            isNext || focused -> Quad(c.accent.toArgb(), INK, INK, "${stop.sequence}")
            else -> Quad(WHITE, INK, INK, "${stop.sequence}")
        }
        map.overlays.add(
            Marker(map).apply {
                position = stop.location.toOsm()
                title = "${stop.sequence}. ${stop.address}"
                snippet = stop.status.label()
                icon = markerIcon(context, text, fill, stroke, ink, sizeDp = if (focused) 44f else 34f)
                setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_CENTER)
            }
        )
    }

    val box = BoundingBox.fromGeoPointsSafe(path)
    map.post {
        if (highlightOrderId != null) {
            route.stop(highlightOrderId)?.let {
                map.controller.setZoom(16.0)
                map.controller.setCenter(it.location.toOsm())
            }
        } else {
            map.zoomToBoundingBox(box.increaseByScale(1.3f), false)
        }
    }
    map.invalidate()
}

private data class Quad(val fill: Int, val stroke: Int, val ink: Int, val text: String)
