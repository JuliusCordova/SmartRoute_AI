# SmartRoute AI Android V2 — aplica el parche visual y retira un bloqueo QA del cliente.
# Solo Android. No modifica API, Gateway, Firestore, la APK actual ni Cloud Run.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$repo = (git rev-parse --show-toplevel).Trim()
if (-not (Test-Path (Join-Path $repo "apps/driver-android"))) { throw "Ejecuta desde la carpeta raiz de SmartRoute_AI." }
Set-Location $repo
$branch = "feat/driver-android-v2-redesign-20261128"
$archiveName = "SmartRoute_driver-android_prototipo_20261128.zip"
$archive = Get-ChildItem (Join-Path $env:USERPROFILE "Downloads") -Filter $archiveName -File -Recurse | Select-Object -First 1
if (-not $archive) { throw "Descarga $archiveName en Descargas antes de ejecutar." }
if (git status --porcelain --untracked-files=no) { throw "Hay cambios locales versionados. No se aplicara el parche." }
git fetch origin main $branch
if ($LASTEXITCODE -ne 0) { throw "Fallo git fetch." }
git switch $branch
if ($LASTEXITCODE -ne 0) { throw "Fallo git switch." }
git pull --ff-only origin $branch
if ($LASTEXITCODE -ne 0) { throw "Fallo git pull." }

$work = Join-Path $env:TEMP "SmartRoute_Android_V2_20261128"
Expand-Archive -LiteralPath $archive.FullName -DestinationPath $work -Force
$patch = Get-ChildItem -Path $work -File -Filter "0001-*.patch" -Recurse | Select-Object -First 1
if (-not $patch) { throw "ZIP sin parche Git 0001-*.patch" }
git apply --check --binary -- $patch.FullName
if ($LASTEXITCODE -ne 0) { throw "Parche no compatible con la rama. No se realizaron cambios." }
git apply --binary -- $patch.FullName
if ($LASTEXITCODE -ne 0) { throw "Fallo al aplicar el parche visual." }

# Alcance V2: retirar SOLO la whitelist fija de cliente que impide a cualquier otro DRIVER
# iniciar/completar rutas. Se mantienen Firebase, roles, versionado, ownership e idempotencia backend.
$di = Join-Path $repo "apps/driver-android/app/src/main/java/pe/edu/upn/smartroute/driver/di/AppContainer.kt"
$source = Get-Content -LiteralPath $di -Raw -Encoding UTF8
$pattern = '(?s)object AppConfig \{.*?\r?\n\}\r?\n\r?\n/\*\*'
if ([regex]::Matches($source, $pattern).Count -ne 1) { throw "Estructura AppConfig distinta; no se aplicara cambio automatizado." }
$replacement = @'
object AppConfig {
    // Gateway principal autenticado: conserva Firebase y la autorización de roles en el servidor.
    const val GATEWAY_BASE_URL = "https://smartroute-gateway-staging-mkqutd4koq-uc.a.run.app"

    const val FORCE_DEMO = false
    const val ENABLE_DELIVERY_MUTATIONS = true

    // Nombre de compatibilidad; la validación de propiedad y estado ocurre en el backend.
    fun qaWriteBlockReason(uid: String?, routeId: String): String? = when {
        !ENABLE_DELIVERY_MUTATIONS -> "Operaciones deshabilitadas en esta compilación."
        FORCE_DEMO -> "La aplicación está en modo demostración."
        uid.isNullOrBlank() -> "Inicia sesión con Firebase para operar una ruta."
        routeId.isBlank() -> "No hay una ruta seleccionada."
        else -> null
    }

    fun canMutateQaRoute(uid: String?, routeId: String): Boolean =
        qaWriteBlockReason(uid, routeId) == null
}

/**
'@
$source = [regex]::Replace($source, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $replacement }, 1)
Set-Content -LiteralPath $di -Value $source -Encoding UTF8

$test = Join-Path $repo "apps/driver-android/app/src/test/java/pe/edu/upn/smartroute/driver/AppConfigQaTest.kt"
$testContent = @'
package pe.edu.upn.smartroute.driver

import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assert.assertEquals
import org.junit.Test
import pe.edu.upn.smartroute.driver.di.AppConfig

/** La identidad local solo confirma sesión; el servidor impone roles, ownership y versión. */
class AppConfigQaTest {
    @Test fun any_authenticated_driver_can_request_his_own_route_action() {
        assertTrue(AppConfig.canMutateQaRoute("DhsVx6tf5ybk4Vfy3LxAQLjfZFr1", "route-1"))
        assertTrue(AppConfig.canMutateQaRoute("another-active-driver", "route-2"))
        assertNull(AppConfig.qaWriteBlockReason("another-active-driver", "route-2"))
    }

    @Test fun missing_identity_or_route_is_rejected_without_leaking_uid() {
        assertFalse(AppConfig.canMutateQaRoute(null, "route-1"))
        assertFalse(AppConfig.canMutateQaRoute(" ", "route-1"))
        assertFalse(AppConfig.canMutateQaRoute("driver-1", ""))
        val reason = AppConfig.qaWriteBlockReason(null, "route-1")
        assertNotNull(reason)
        assertFalse(reason!!.contains("driver-1"))
    }

    @Test fun gateway_uses_public_authenticated_staging_url_not_old_qa_tag() {
        assertEquals(
            "https://smartroute-gateway-staging-mkqutd4koq-uc.a.run.app",
            AppConfig.GATEWAY_BASE_URL
        )
    }
}
'@
Set-Content -LiteralPath $test -Value $testContent -Encoding UTF8

# Identidad del instalable V2. Se publica solo como Release Candidate, no reemplaza la Release anterior.
$gradle = Join-Path $repo "apps/driver-android/app/build.gradle.kts"
$build = Get-Content -LiteralPath $gradle -Raw -Encoding UTF8
if ($build -notmatch 'versionCode = 1' -or $build -notmatch 'versionName = "0.1.0"') { throw "Versionado Android distinto. Revision manual requerida." }
$build = $build.Replace('versionCode = 1','versionCode = 2').Replace('versionName = "0.1.0"','versionName = "2.0.0-rc1"')
Set-Content -LiteralPath $gradle -Value $build -Encoding UTF8

$android = Join-Path $repo "apps/driver-android"
Push-Location $android
try {
    .\gradlew.bat :app:testDebugUnitTest :app:assembleDebug --no-daemon
    if ($LASTEXITCODE -ne 0) { throw "Fallo Gradle: no se publica esta revision." }
} finally { Pop-Location }
git add -- apps/driver-android
if ($LASTEXITCODE -ne 0) { throw "Fallo git add." }
git commit -m "feat(driver-android): V2 visual con sesion DRIVER sin whitelist QA local"
if ($LASTEXITCODE -ne 0) { throw "Fallo git commit." }
git push origin $branch
if ($LASTEXITCODE -ne 0) { throw "Fallo git push." }
Write-Host "PASS: Android V2 (RC1) compilado y probado; cambios publicados en $branch."
Write-Host "APK local: apps\driver-android\app\build\outputs\apk\debug\app-debug.apk"
Write-Host "Pendiente: CI Android + emulador y prueba con conductor real autorizado antes de Release V2."
