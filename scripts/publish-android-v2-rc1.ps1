# SmartRoute AI Android V2 - publicacion RC1 independiente de V1
# Requiere gh CLI autenticado y APK debug local previamente construida.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$repo = (git rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $repo "apps/driver-android"))) { throw "Ejecuta desde el repositorio SmartRoute_AI" }
Set-Location $repo
$tag = "SmartRoute-Android-v2.0.0-rc1"
$target = "a22e295f997e5d4949d6e3488ba0790b4c878ac2"
$exe = Get-Command gh -ErrorAction SilentlyContinue
if (-not $exe) { throw "GitHub CLI (gh) no esta instalado. Instala gh y ejecuta gh auth login." }
gh auth status
if ($LASTEXITCODE -ne 0) { throw "GitHub CLI no autenticado." }
git fetch origin main
if ($LASTEXITCODE -ne 0) { throw "No se pudo consultar main." }
$contains = (git branch -r --contains $target)
if ($contains -notmatch "origin/main") { throw "El merge de Android V2 no esta presente en origin/main." }
$releases = @(gh release list --repo JuliusCordova/SmartRoute_AI --limit 100 --json tagName | ConvertFrom-Json)
if ($LASTEXITCODE -ne 0) { throw "No se pudo consultar las Releases existentes." }
if (@($releases | Where-Object { $_.tagName -eq $tag }).Count -gt 0) { throw "La Release $tag ya existe; no se sobrescribe." }
$apk = Join-Path $repo "apps/driver-android/app/build/outputs/apk/debug/app-debug.apk"
if (-not (Test-Path $apk)) { throw "No se encontro APK debug compilada en $apk" }
$apk = (Resolve-Path $apk).Path
# No copiar codigo ni credenciales: solo el APK compilado para esta RC.
$out = Join-Path $repo "apps/driver-android/app/build/outputs/apk/debug/SmartRoute-Android-v2.0.0-rc1-debug.apk"
Copy-Item $apk $out -Force
$sha = (Get-FileHash $out -Algorithm SHA256).Hash.ToLowerInvariant()
$checksum = "$out.sha256"
"$sha  $(Split-Path $out -Leaf)" | Set-Content -LiteralPath $checksum -Encoding ascii
$notes = @'
Android V2.0.0 RC1 — candidata académica de pruebas (APK DEBUG).

Incluye rediseño Compose, Google Sign-In con selector explícito, consulta de rutas, inicio, entregas, finalización y consentimiento GPS. Pruebas locales Gradle y CI aprobadas; flujo E2E de 2 entregas sintéticas validado en emulador. La app usa Gateway staging. No es un build release firmado para distribución pública ni una certificación de producción.

Merge del PR #89: a22e295f997e5d4949d6e3488ba0790b4c878ac2.
Evidencia: docs/evidence/ANDROID_V2_E2E_EMULADOR_2026-11-28.md
Se mantiene intacta la Release V1.
'@
gh release create $tag "$out" "$checksum" --repo JuliusCordova/SmartRoute_AI --target $target --title "SmartRoute AI Android V2.0.0 RC1 (debug QA)" --notes $notes --prerelease
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear la Release; verifica permisos y autenticacion." }
Write-Host "PASS: Release RC1 creada sin reemplazar V1."
Write-Host "SHA256: $sha"
gh release view $tag --repo JuliusCordova/SmartRoute_AI --json url,assets
