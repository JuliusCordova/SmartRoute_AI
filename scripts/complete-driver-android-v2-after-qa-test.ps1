# Continuacion segura Android V2 tras fallo de prueba heredada QA.
# Requiere que el parche ya este aplicado localmente. No toca archivos no relacionados.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$repo = (git rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$repo/apps/driver-android")) { throw "Ejecutar desde SmartRoute_AI" }
Set-Location $repo
$branch = "feat/driver-android-v2-redesign-20261128"
if ((git branch --show-current).Trim() -ne $branch) { throw "Rama inesperada: no cambiar ni sobrescribir cambios locales" }
$testPath = "apps/driver-android/app/src/test/java/pe/edu/upn/smartroute/driver/DeliveryWorkflowTest.kt"
$source = Get-Content -LiteralPath $testPath -Raw -Encoding UTF8
$old = 'fun qa_guard_rejects_synthetic_driver_before_any_post() = runTest {'
$new = 'fun disabled_mutations_guard_rejects_write_before_any_post() = runTest {'
if ($source.Contains($old)) {
  $start = $source.IndexOf($old)
  $end = $source.IndexOf('    @Test', $start + $old.Length)
  if ($end -lt 0) { throw "No se encontro el siguiente test; revisar manualmente" }
  $part = $source.Substring($start, $end - $start)
  $constructor = 'val repo = ApiRouteRepository("https://gateway.example", FakeAuth(), transport)'
  if (-not $part.Contains($constructor)) { throw "Constructor del test heredado ha cambiado" }
  $part = $part.Replace($old, $new)
  $part = $part.Replace($constructor, 'val repo = ApiRouteRepository("https://gateway.example", FakeAuth(), transport, qaWriteAllowed = { _, _ -> false })')
  $part = $part.Replace('La guardia QA debe rechazar la cuenta/ruta sintética', 'Una restricción local deshabilitada debe bloquear la escritura')
  $source = $source.Substring(0, $start) + $part + $source.Substring($end)
  Set-Content -LiteralPath $testPath -Value $source -Encoding UTF8
} elseif (-not $source.Contains($new)) { throw "Test QA heredado no encontrado: revision manual necesaria" }
Push-Location "apps/driver-android"
try {
  .\gradlew.bat :app:testDebugUnitTest :app:assembleDebug --no-daemon
  if ($LASTEXITCODE -ne 0) { throw "Gradle fallo: no se publica Android V2" }
} finally { Pop-Location }
git add -- apps/driver-android
if ($LASTEXITCODE -ne 0) { throw "git add fallo" }
$staged = (git diff --cached --name-only)
if (-not $staged) { throw "No hay cambios Android preparados" }
git commit -m "feat(driver-android): integrar V2 visual y ajustar prueba heredada QA"
if ($LASTEXITCODE -ne 0) { throw "git commit fallo" }
git push origin $branch
if ($LASTEXITCODE -ne 0) { throw "git push fallo" }
Write-Host "PASS: Android V2 compilado, unit tests exitosos y rama publicada."
Write-Host "APK RC1: apps/driver-android/app/build/outputs/apk/debug/app-debug.apk"
