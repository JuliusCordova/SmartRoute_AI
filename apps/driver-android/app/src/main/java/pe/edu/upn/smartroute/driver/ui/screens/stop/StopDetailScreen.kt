package pe.edu.upn.smartroute.driver.ui.screens.stop

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.RadioButton
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.ui.Alignment
import androidx.compose.ui.draw.clip
import pe.edu.upn.smartroute.driver.ui.components.SequenceBadge
import pe.edu.upn.smartroute.driver.ui.components.mark
import pe.edu.upn.smartroute.driver.ui.components.nextStopId
import pe.edu.upn.smartroute.driver.ui.theme.Sr
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.TextButton
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import android.content.Intent
import android.net.Uri
import pe.edu.upn.smartroute.driver.di.AppConfig
import pe.edu.upn.smartroute.driver.domain.model.RouteStatus
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import pe.edu.upn.smartroute.driver.domain.model.DeliveryStop
import pe.edu.upn.smartroute.driver.domain.model.Route
import pe.edu.upn.smartroute.driver.ui.UiState
import pe.edu.upn.smartroute.driver.ui.components.DemoDataBanner
import pe.edu.upn.smartroute.driver.ui.components.LoadingView
import pe.edu.upn.smartroute.driver.ui.components.MessageView
import pe.edu.upn.smartroute.driver.ui.components.RouteMap
import pe.edu.upn.smartroute.driver.ui.components.StatusChip
import pe.edu.upn.smartroute.driver.ui.screens.route.RouteDetailViewModel
import java.util.Locale

/** Detalle de un pedido. Las acciones de entrega se habilitarán cuando el backend publique las transiciones. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun StopDetailScreen(
    orderId: String,
    viewModel: RouteDetailViewModel,
    onBack: () -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val mutating by viewModel.mutating.collectAsStateWithLifecycle()
    val mutationError by viewModel.mutationError.collectAsStateWithLifecycle()
    var confirmDelivery by remember { mutableStateOf(false) }
    var confirmFailure by remember { mutableStateOf(false) }
    var failureReason by remember { mutableStateOf("") }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Pedido $orderId", maxLines = 1, style = MaterialTheme.typography.titleLarge) },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = Sr.colors.chrome,
                    titleContentColor = Sr.colors.chromeInk,
                    navigationIconContentColor = Sr.colors.chromeInk,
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
                    val stop = s.data.stop(orderId)
                    if (stop == null) {
                        MessageView("Este pedido no pertenece a la ruta.", "Volver", onBack)
                    } else {
                        StopContent(s.data, stop, viewModel.isDemoData, viewModel.canMutateRoute(s.data.id), mutating, mutationError,
                            onDelivery = { confirmDelivery = true },
                            onFailure = { confirmFailure = true })
                    }
                }
            }
        }
    }
    if (confirmDelivery) {
        AlertDialog(
            onDismissRequest = { confirmDelivery = false },
            title = { Text("¿Confirmar entrega?") },
            text = { Text("Se registrará la entrega en GCP. Esta acción no se puede deshacer desde Android.") },
            confirmButton = {
                TextButton(onClick = {
                    confirmDelivery = false
                    viewModel.recordStop(orderId, delivered = true, reason = null)
                }) { Text("Confirmar entregado") }
            },
            dismissButton = { TextButton(onClick = { confirmDelivery = false }) { Text("Cancelar") } },
        )
    }
    if (confirmFailure) {
        AlertDialog(
            onDismissRequest = { confirmFailure = false },
            title = { Text("Registrar entrega fallida") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("¿Por qué no se pudo entregar?", style = MaterialTheme.typography.titleMedium)
                    // Motivos rápidos: solo rellenan el texto; se envía el mismo campo de motivo.
                    FAILURE_REASONS.forEach { preset ->
                        val selected = failureReason == preset
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(12.dp))
                                .background(if (selected) Sr.colors.accentSoft else Sr.colors.sunk)
                                .border(if (selected) 2.dp else 1.dp, if (selected) Sr.colors.accent else Sr.colors.line, RoundedCornerShape(12.dp))
                                .clickable { failureReason = preset }
                                .padding(horizontal = 4.dp),
                        ) {
                            RadioButton(selected = selected, onClick = { failureReason = preset })
                            Text(preset, style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                    OutlinedTextField(
                        value = failureReason,
                        onValueChange = { if (it.length <= 250) failureReason = it },
                        label = { Text("Motivo obligatorio") },
                        supportingText = { Text("Máximo 250 caracteres. No escribas datos personales del destinatario.") },
                        minLines = 2,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            },
            confirmButton = {
                TextButton(
                    enabled = failureReason.isNotBlank(),
                    onClick = {
                        confirmFailure = false
                        viewModel.recordStop(orderId, delivered = false, reason = failureReason.trim())
                    },
                ) { Text("Confirmar fallo") }
            },
            dismissButton = { TextButton(onClick = { confirmFailure = false }) { Text("Cancelar") } },
        )
    }
}

/** Motivos frecuentes del prototipo; el repartidor puede editarlos antes de confirmar. */
private val FAILURE_REASONS = listOf(
    "Destinatario ausente",
    "Dirección incorrecta o inexistente",
    "Acceso restringido",
    "Pedido rechazado",
)

@Composable
private fun StopContent(
    route: Route, stop: DeliveryStop, isDemoData: Boolean, canMutate: Boolean, mutating: Boolean, mutationError: String?,
    onDelivery: () -> Unit, onFailure: () -> Unit,
) {
    val c = Sr.colors
    val isNext = route.nextStopId() == stop.orderId
    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState()),
    ) {
        RouteMap(
            route = route,
            highlightOrderId = stop.orderId,
            modifier = Modifier
                .fillMaxWidth()
                .height(220.dp),
        )
        // Rótulo de la parada sobre fondo oscuro, como la cabecera de ruta.
        Column(
            Modifier
                .fillMaxWidth()
                .background(c.chrome)
                .padding(horizontal = 18.dp, vertical = 16.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                SequenceBadge("${stop.sequence}", mark = stop.status.mark(isNext))
                Spacer(Modifier.width(10.dp))
                Text(
                    "Parada ${stop.sequence} de ${route.stops.size}",
                    style = MaterialTheme.typography.labelLarge,
                    color = c.chromeInk.copy(alpha = 0.8f),
                    modifier = Modifier.weight(1f),
                )
                StatusChip(stop.status, Modifier.testTag("stop-status"))
            }
            Spacer(Modifier.height(10.dp))
            Text(stop.address, style = MaterialTheme.typography.headlineMedium, color = c.chromeInk)
            stop.district?.let { Text(it, style = MaterialTheme.typography.bodyLarge, color = c.chromeInk.copy(alpha = 0.78f)) }
        }
        Column(Modifier.padding(16.dp)) {
            Column(
                Modifier
                    .fillMaxWidth()
                    .background(MaterialTheme.colorScheme.surface, RoundedCornerShape(14.dp))
                    .border(1.dp, c.line, RoundedCornerShape(14.dp))
                    .padding(horizontal = 14.dp, vertical = 8.dp),
            ) {
                stop.timeWindow?.let { Field("Ventana de entrega", it) }
                Field("Pedido", stop.orderId)
                Field("Coordenadas", String.format(Locale.US, "%.5f, %.5f", stop.location.latitude, stop.location.longitude))
                stop.notes?.let { Field("Indicaciones", it) }
            }
            Spacer(Modifier.height(16.dp))
            val context = LocalContext.current
            OutlinedButton(
                onClick = {
                    val point = "${stop.location.latitude},${stop.location.longitude}"
                    val uri = Uri.parse("https://www.google.com/maps/dir/?api=1&destination=" + Uri.encode(point))
                    context.startActivity(Intent(Intent.ACTION_VIEW, uri))
                },
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) { Text("Navegar a esta parada") }
            Spacer(Modifier.height(12.dp))
            val enabled = !mutating && (isDemoData || canMutate) &&
                route.status == RouteStatus.ACTIVE && !stop.status.isClosed && route.version != null
            Button(
                onClick = onDelivery, enabled = enabled,
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(containerColor = c.ok, contentColor = MaterialTheme.colorScheme.surface),
                modifier = Modifier.fillMaxWidth().height(60.dp),
            ) {
                Text(if (mutating) "Registrando..." else "Marcar como entregado", style = MaterialTheme.typography.titleMedium)
            }
            Spacer(Modifier.height(8.dp))
            OutlinedButton(
                onClick = onFailure, enabled = enabled,
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = c.bad),
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) {
                Text("No se pudo entregar", style = MaterialTheme.typography.titleSmall)
            }
            Spacer(Modifier.height(8.dp))
            if (mutationError != null) {
                Text(mutationError, color = MaterialTheme.colorScheme.error)
            }
            if (!isDemoData && !canMutate) {
                Text("Entregas habilitadas solo para la cuenta y ruta QA autorizadas.",
                    style = MaterialTheme.typography.bodySmall)
            } else if (route.status != RouteStatus.ACTIVE) {
                Text("Inicia el recorrido para registrar entregas.", style = MaterialTheme.typography.bodySmall)
            } else if (stop.status.isClosed) {
                Text("Esta parada ya tiene resultado registrado.", style = MaterialTheme.typography.bodySmall)
            }
        }
    }
}

@Composable
private fun Field(label: String, value: String) {
    Column(Modifier.padding(vertical = 4.dp)) {
        Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(value, style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.Bold)
    }
}
