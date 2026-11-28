package pe.edu.upn.smartroute.driver.ui.screens.route

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.delay
import pe.edu.upn.smartroute.driver.di.AppConfig
import pe.edu.upn.smartroute.driver.domain.model.DeliveryStop
import pe.edu.upn.smartroute.driver.domain.model.Route
import pe.edu.upn.smartroute.driver.domain.model.RouteStatus
import pe.edu.upn.smartroute.driver.ui.UiState
import pe.edu.upn.smartroute.driver.ui.components.DemoDataBanner
import pe.edu.upn.smartroute.driver.ui.components.LiveChip
import pe.edu.upn.smartroute.driver.ui.components.LoadingView
import pe.edu.upn.smartroute.driver.ui.components.MessageView
import pe.edu.upn.smartroute.driver.ui.components.RouteHeroHeader
import pe.edu.upn.smartroute.driver.ui.components.RouteMap
import pe.edu.upn.smartroute.driver.ui.components.SequenceBadge
import pe.edu.upn.smartroute.driver.ui.components.StatusChip
import pe.edu.upn.smartroute.driver.ui.components.StopMark
import pe.edu.upn.smartroute.driver.ui.components.displayRouteId
import pe.edu.upn.smartroute.driver.ui.components.mark
import pe.edu.upn.smartroute.driver.ui.components.nextStopId
import pe.edu.upn.smartroute.driver.ui.theme.Sr
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

/** Hora local legible del último envío GPS; si no se puede leer, se muestra tal cual. */
private fun clock(iso: String): String = runCatching {
    DateTimeFormatter.ofPattern("HH:mm:ss").withZone(ZoneId.systemDefault()).format(Instant.parse(iso))
}.getOrDefault(iso)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun RouteDetailScreen(
    routeId: String,
    viewModel: RouteDetailViewModel,
    onBack: () -> Unit,
    onOpenStop: (String) -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val starting by viewModel.starting.collectAsStateWithLifecycle()
    val startError by viewModel.startError.collectAsStateWithLifecycle()
    val mutating by viewModel.mutating.collectAsStateWithLifecycle()
    val mutationError by viewModel.mutationError.collectAsStateWithLifecycle()
    val gpsError by viewModel.gpsError.collectAsStateWithLifecycle()
    val gpsLastSent by viewModel.gpsLastSent.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val c = Sr.colors
    var consentGps by remember(routeId) { mutableStateOf(false) }
    var gpsMessage by remember(routeId) { mutableStateOf<String?>(null) }
    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        consentGps = permissions.values.any { it }
        gpsMessage = if (consentGps) "GPS autorizado para esta ruta." else "GPS denegado; no se transmitirá ubicación."
    }
    val activeRoute = (state as? UiState.Success)?.data
    val gpsActive = activeRoute?.status == RouteStatus.ACTIVE && viewModel.canMutateRoute(routeId)
    // Foreground-only: leaving the route screen or completing cancels this coroutine.
    LaunchedEffect(gpsActive, consentGps, routeId) {
        while (gpsActive && consentGps) {
            val fix = RouteGps.freshFix(context)
            if (fix == null) {
                gpsMessage = "No hay posición GPS reciente; verifica permisos y ubicación."
            } else {
                viewModel.sendGps(fix.latitude, fix.longitude, fix.accuracy,
                    Instant.ofEpochMilli(fix.time).toString())
                gpsMessage = "GPS capturado; precisión: " + fix.accuracy.toInt() + " m."
            }
            delay(30_000L)
        }
    }
    var confirmStart by remember { mutableStateOf(false) }
    var confirmComplete by remember { mutableStateOf(false) }
    // Al regresar desde una parada, consultar el estado definitivo del servidor.
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) { viewModel.load() }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Ruta " + displayRouteId(routeId), style = MaterialTheme.typography.titleLarge) },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = c.chrome,
                    titleContentColor = c.chromeInk,
                    navigationIconContentColor = c.chromeInk,
                ),
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Volver")
                    }
                },
            )
        },
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding),
        ) {
            if (viewModel.isDemoData) DemoDataBanner()
            when (val s = state) {
                UiState.Loading -> LoadingView()
                is UiState.Error -> MessageView(s.message, "Reintentar", viewModel::load)
                is UiState.NotFound -> MessageView(s.message, "Volver", onBack)
                is UiState.Success -> {
                    val actions: @Composable () -> Unit = {
                        Column(
                            Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            // Mostrar el estado de preparación, sin relajar ni una validación de escritura.
                            // El botón permanece protegido también en RouteDetailViewModel y ApiRouteRepository.
                            if (s.data.status == RouteStatus.PLANNED) {
                                val writeAllowed = viewModel.canMutateRoute(s.data.id)
                                val reason = when {
                                    viewModel.isDemoData ->
                                        "Modo demostración: no se pueden iniciar rutas reales."
                                    !writeAllowed ->
                                        AppConfig.qaWriteBlockReason(
                                            FirebaseAuth.getInstance().currentUser?.uid, s.data.id
                                        ) ?: "La sesión Android no coincide con la autorización del repositorio."
                                    s.data.version == null ->
                                        "El Gateway no entregó la versión de la ruta; inicio bloqueado."
                                    else -> null
                                }
                                if (reason == null) {
                                    Button(
                                        onClick = { confirmStart = true },
                                        enabled = !starting,
                                        shape = RoundedCornerShape(14.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = c.accent, contentColor = c.accentInk),
                                        modifier = Modifier.fillMaxWidth().height(56.dp),
                                    ) { Text(if (starting) "Iniciando recorrido..." else "Iniciar recorrido", style = MaterialTheme.typography.titleMedium) }
                                } else {
                                    Notice("Inicio bloqueado: $reason", c.bad, c.badSoft)
                                }
                            }
                            if (s.data.status == RouteStatus.ACTIVE && !viewModel.isDemoData && viewModel.canMutateRoute(s.data.id)) {
                                Column(
                                    Modifier
                                        .fillMaxWidth()
                                        .background(MaterialTheme.colorScheme.surface, RoundedCornerShape(14.dp))
                                        .border(1.dp, c.line, RoundedCornerShape(14.dp))
                                        .padding(14.dp),
                                    verticalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    if (consentGps) {
                                        LiveChip(
                                            gpsLastSent?.let { "Ubicación compartida · " + clock(it) } ?: "Ubicación compartida",
                                            fg = c.ok, bg = c.okSoft, live = true,
                                        )
                                    } else {
                                        LiveChip("Ubicación en pausa", fg = c.warn, bg = c.warnSoft, live = false)
                                    }
                                    Text(
                                        "Solo durante esta ruta activa y con la app abierta. Se envía la última posición; no se guarda tu recorrido completo.",
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                    if (!consentGps) {
                                        OutlinedButton(
                                            modifier = Modifier.fillMaxWidth(),
                                            onClick = {
                                                if (RouteGps.permitted(context)) {
                                                    consentGps = true
                                                    gpsMessage = "GPS consentido solo durante esta ruta activa."
                                                } else {
                                                    permissionLauncher.launch(arrayOf(
                                                        Manifest.permission.ACCESS_FINE_LOCATION,
                                                        Manifest.permission.ACCESS_COARSE_LOCATION,
                                                    ))
                                                }
                                            }
                                        ) { Text("Autorizar GPS durante ruta activa") }
                                    } else {
                                        OutlinedButton(
                                            modifier = Modifier.fillMaxWidth(),
                                            onClick = { consentGps = false; gpsMessage = "GPS detenido." }
                                        ) { Text("Detener GPS") }
                                    }
                                    gpsMessage?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                                    gpsLastSent?.let { Text("Último envío: $it", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                                    gpsError?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
                                }
                            }
                            if (viewModel.canMutateRoute(s.data.id) &&
                                s.data.status == RouteStatus.ACTIVE &&
                                s.data.progress.pending == 0 && s.data.stops.isNotEmpty() &&
                                s.data.version != null) {
                                Button(
                                    onClick = { confirmComplete = true }, enabled = !mutating,
                                    shape = RoundedCornerShape(14.dp),
                                    colors = ButtonDefaults.buttonColors(containerColor = c.ok, contentColor = MaterialTheme.colorScheme.surface),
                                    modifier = Modifier.fillMaxWidth().height(56.dp),
                                ) { Text(if (mutating) "Finalizando..." else "Finalizar recorrido", style = MaterialTheme.typography.titleMedium) }
                            }
                            if (s.data.status == RouteStatus.COMPLETED) {
                                Notice(
                                    "Recorrido completado: ${s.data.progress.delivered} entregadas y ${s.data.progress.failed} fallidas.",
                                    c.ok, c.okSoft,
                                )
                            }
                            if (mutationError != null) {
                                Notice(mutationError.orEmpty(), c.bad, c.badSoft)
                                OutlinedButton(onClick = viewModel::load, enabled = !mutating) { Text("Actualizar estado") }
                            }
                            if (startError != null) {
                                Notice(startError.orEmpty(), c.bad, c.badSoft)
                            }
                        }
                    }
                    RouteContent(s.data, onOpenStop, actions)
                }
            }
        }
    }
    if (confirmComplete) {
        AlertDialog(
            onDismissRequest = { confirmComplete = false },
            title = { Text("¿Finalizar recorrido?") },
            text = { Text("Las entregas deben estar resueltas. GCP confirmará el cierre y liberará la reserva del conductor.") },
            confirmButton = {
                TextButton(onClick = {
                    confirmComplete = false
                    viewModel.completeRoute()
                }) { Text("Confirmar finalización") }
            },
            dismissButton = {
                TextButton(onClick = { confirmComplete = false }) { Text("Cancelar") }
            },
        )
    }
    if (confirmStart) {
        AlertDialog(
            onDismissRequest = { confirmStart = false },
            title = { Text("¿Iniciar este recorrido?") },
            text = { Text("La ruta pasará de PLANNED a ACTIVE y quedará registrada en GCP. Esta acción no confirma entregas.") },
            confirmButton = {
                TextButton(onClick = {
                    confirmStart = false
                    viewModel.startRoute()
                }) { Text("Confirmar inicio") }
            },
            dismissButton = {
                TextButton(onClick = { confirmStart = false }) { Text("Cancelar") }
            },
        )
    }
}

@Composable
private fun Notice(text: String, fg: androidx.compose.ui.graphics.Color, bg: androidx.compose.ui.graphics.Color) {
    Text(
        text,
        color = fg,
        style = MaterialTheme.typography.bodyMedium,
        fontWeight = FontWeight.Bold,
        modifier = Modifier
            .fillMaxWidth()
            .background(bg, RoundedCornerShape(12.dp))
            .padding(12.dp),
    )
}

@Composable
private fun RouteContent(route: Route, onOpenStop: (String) -> Unit, actions: @Composable () -> Unit) {
    val next = route.nextStopId()
    LazyColumn(Modifier.fillMaxSize()) {
        item { RouteHeroHeader(route) }
        item { actions() }
        item {
            RouteMap(
                route = route,
                modifier = Modifier
                    .padding(horizontal = 16.dp)
                    .fillMaxWidth()
                    .height(260.dp)
                    .clip(RoundedCornerShape(16.dp))
                    .testTag("route-map"),
            )
            Text(
                "La línea une las paradas en el orden de visita; no es el trazado por las calles.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
            )
            Text(
                "Orden optimizado",
                style = MaterialTheme.typography.titleLarge,
                modifier = Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 8.dp),
            )
            DepotRow(route, "Salida")
        }
        items(route.orderedStops, key = { it.orderId }) { stop ->
            StopRow(stop, isNext = stop.orderId == next, onClick = { onOpenStop(stop.orderId) })
        }
        item {
            DepotRow(route, "Retorno")
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun DepotRow(route: Route, label: String) {
    val c = Sr.colors
    Row(
        Modifier
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .fillMaxWidth()
            .background(MaterialTheme.colorScheme.surface, RoundedCornerShape(14.dp))
            .border(1.dp, c.line, RoundedCornerShape(14.dp))
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        SequenceBadge("D", mark = StopMark.DEPOT)
        Spacer(Modifier.width(12.dp))
        Column {
            Text("$label: ${route.depot.name}", style = MaterialTheme.typography.titleSmall)
            Text(
                route.depot.address ?: String.format(
                    Locale.US, "%.5f, %.5f", route.depot.location.latitude, route.depot.location.longitude,
                ),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun StopRow(stop: DeliveryStop, isNext: Boolean, onClick: () -> Unit) {
    val c = Sr.colors
    val shape = RoundedCornerShape(14.dp)
    // La parada que toca ahora se resalta con borde ámbar; el cambio se anima al entregar.
    val borderColor by animateColorAsState(if (isNext) c.accent else c.line, label = "stop-border")
    val borderWidth by animateDpAsState(if (isNext) 2.dp else 1.dp, label = "stop-border-width")
    Row(
        Modifier
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .fillMaxWidth()
            .background(if (isNext) c.accentSoft else MaterialTheme.colorScheme.surface, shape)
            .border(borderWidth, borderColor, shape)
            .clip(shape)
            .clickable(onClick = onClick)
            .padding(12.dp)
            .testTag("stop-row-${stop.orderId}"),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        SequenceBadge("${stop.sequence}", mark = stop.status.mark(isNext))
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            if (isNext) {
                Text("Siguiente parada", style = MaterialTheme.typography.labelMedium, color = c.warn)
            }
            Text(stop.address, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
            val details = listOfNotNull(stop.district, stop.timeWindow?.let { "ventana $it" })
            if (details.isNotEmpty()) {
                Text(details.joinToString(" · "), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Text("Pedido ${stop.orderId}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Spacer(Modifier.width(8.dp))
        StatusChip(stop.status)
    }
}
