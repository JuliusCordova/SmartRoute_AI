package pe.edu.upn.smartroute.driver.di

import android.content.Context
import com.google.firebase.FirebaseApp
import pe.edu.upn.smartroute.driver.BuildConfig
import pe.edu.upn.smartroute.driver.data.auth.FirebaseAuthRepository
import pe.edu.upn.smartroute.driver.data.mock.MockAuthRepository
import pe.edu.upn.smartroute.driver.data.mock.MockRouteRepository
import pe.edu.upn.smartroute.driver.data.remote.ApiRouteRepository
import pe.edu.upn.smartroute.driver.domain.repository.AuthRepository
import pe.edu.upn.smartroute.driver.domain.repository.RouteRepository
import pe.edu.upn.smartroute.driver.ui.auth.CredentialManagerSource

/** Configuración pública (no secreta). Las claves de mapas y del backend nunca van en la app. */
object AppConfig {
    // Gateway principal autenticado: conserva Firebase y la autorizaci├│n de roles en el servidor.
    const val GATEWAY_BASE_URL = "https://smartroute-gateway-staging-913797829604.us-central1.run.app"

    const val FORCE_DEMO = false
    const val ENABLE_DELIVERY_MUTATIONS = true

    // Nombre de compatibilidad; la validaci├│n de propiedad y estado ocurre en el backend.
    fun qaWriteBlockReason(uid: String?, routeId: String): String? = when {
        !ENABLE_DELIVERY_MUTATIONS -> "Operaciones deshabilitadas en esta compilaci├│n."
        FORCE_DEMO -> "La aplicaci├│n est├í en modo demostraci├│n."
        uid.isNullOrBlank() -> "Inicia sesi├│n con Firebase para operar una ruta."
        routeId.isBlank() -> "No hay una ruta seleccionada."
        else -> null
    }

    fun canMutateQaRoute(uid: String?, routeId: String): Boolean =
        qaWriteBlockReason(uid, routeId) == null
}

/**
 * Inyección manual. Usa el backend real solo si Firebase quedó configurado
 * (app/google-services.json presente). Si no, la app arranca en modo demostración.
 */
class AppContainer(context: Context) {

    val backendEnabled: Boolean =
        !AppConfig.FORCE_DEMO &&
            FirebaseApp.getApps(context).isNotEmpty() &&
            CredentialManagerSource.webClientId(context) != null

    val authRepository: AuthRepository =
        if (backendEnabled) FirebaseAuthRepository() else MockAuthRepository()

    val routeRepository: RouteRepository =
        if (backendEnabled) ApiRouteRepository(AppConfig.GATEWAY_BASE_URL, authRepository) else MockRouteRepository()
}

