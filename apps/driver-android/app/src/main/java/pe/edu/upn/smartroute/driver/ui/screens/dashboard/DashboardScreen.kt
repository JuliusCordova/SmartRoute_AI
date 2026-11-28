package pe.edu.upn.smartroute.driver.ui.screens.dashboard

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.MutableTransitionState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.slideInVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ExitToApp
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import pe.edu.upn.smartroute.driver.domain.model.Route
import pe.edu.upn.smartroute.driver.domain.model.RouteStatus
import pe.edu.upn.smartroute.driver.ui.UiState
import pe.edu.upn.smartroute.driver.ui.components.DemoDataBanner
import pe.edu.upn.smartroute.driver.ui.components.LiveChip
import pe.edu.upn.smartroute.driver.ui.components.LoadingView
import pe.edu.upn.smartroute.driver.ui.components.MessageView
import pe.edu.upn.smartroute.driver.ui.components.ProgressSummary
import pe.edu.upn.smartroute.driver.ui.components.RouteStatusPill
import pe.edu.upn.smartroute.driver.ui.components.displayRouteId
import pe.edu.upn.smartroute.driver.ui.components.label
import pe.edu.upn.smartroute.driver.ui.theme.Sr

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    driverName: String,
    viewModel: DashboardViewModel,
    onOpenRoute: (String) -> Unit,
    onSignOut: () -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val c = Sr.colors
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Mis rutas", style = MaterialTheme.typography.titleLarge) },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = c.chrome,
                    titleContentColor = c.chromeInk,
                    actionIconContentColor = c.chromeInk,
                ),
                actions = {
                    IconButton(onClick = viewModel::load) {
                        Icon(Icons.Filled.Refresh, contentDescription = "Actualizar rutas")
                    }
                    IconButton(onClick = onSignOut) {
                        Icon(Icons.AutoMirrored.Filled.ExitToApp, contentDescription = "Cerrar sesión")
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
            Column(
                Modifier
                    .fillMaxWidth()
                    .background(c.chrome)
                    .padding(start = 18.dp, end = 18.dp, bottom = 18.dp, top = 4.dp),
            ) {
                Text("Hola, $driverName", style = MaterialTheme.typography.headlineMedium, color = c.chromeInk)
                val routes = (state as? UiState.Success)?.data.orEmpty()
                val active = routes.count { it.status == RouteStatus.ACTIVE }
                Text(
                    when {
                        routes.isEmpty() -> "Aquí aparecen las rutas que te asigne el operador."
                        active > 0 -> "Tienes $active ruta en curso y ${routes.size} asignadas."
                        else -> "Tienes ${routes.size} rutas asignadas."
                    },
                    style = MaterialTheme.typography.bodyMedium,
                    color = c.chromeInk.copy(alpha = 0.75f),
                )
            }
            when (val s = state) {
                UiState.Loading -> LoadingView()
                is UiState.Error -> MessageView(s.message, "Reintentar", viewModel::load)
                is UiState.NotFound -> MessageView(s.message)
                is UiState.Success ->
                    if (s.data.isEmpty()) {
                        MessageView("No tienes rutas asignadas por ahora.")
                    } else {
                        LazyColumn(
                            contentPadding = PaddingValues(16.dp),
                            verticalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            itemsIndexed(s.data, key = { _, r -> r.id }) { index, route ->
                                // Las tarjetas entran escalonadas una sola vez al cargar.
                                val visible = remember(route.id) { MutableTransitionState(false).apply { targetState = true } }
                                AnimatedVisibility(
                                    visibleState = visible,
                                    enter = fadeIn(tween(350, delayMillis = 70 * index)) +
                                        slideInVertically(tween(420, delayMillis = 70 * index)) { it / 4 },
                                ) {
                                    RouteCard(route = route, onClick = { onOpenRoute(route.id) })
                                }
                            }
                        }
                    }
            }
        }
    }
}

@Composable
fun RouteCard(route: Route, onClick: () -> Unit) {
    val c = Sr.colors
    val active = route.status == RouteStatus.ACTIVE
    val shape = RoundedCornerShape(16.dp)
    Column(
        Modifier
            .fillMaxWidth()
            .background(MaterialTheme.colorScheme.surface, shape)
            .border(if (active) 2.dp else 1.dp, if (active) c.accent else c.line, shape)
            .clip(shape)
            .clickable(onClick = onClick)
            .testTag("route-card-${route.id}")
            .padding(16.dp),
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(
                "Ruta " + displayRouteId(route.id),
                style = MaterialTheme.typography.titleLarge,
                modifier = Modifier.weight(1f),
            )
            RouteStatusPill(route.status)
        }
        Spacer(Modifier.height(4.dp))
        Text("Sale de: ${route.depot.name}", style = MaterialTheme.typography.bodyMedium)
        Text(
            "${route.stops.size} paradas · ${route.metrics.distanceKm} km · ${route.metrics.durationMinutes} min " +
                "(${route.metrics.dataOrigin.label().lowercase()})",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        if (active) {
            Spacer(Modifier.height(10.dp))
            LiveChip("Recorrido en curso", fg = c.warn, bg = c.warnSoft, live = true)
        }
        Spacer(Modifier.height(12.dp))
        ProgressSummary(route.progress)
    }
}
