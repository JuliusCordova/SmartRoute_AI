# SmartRoute: integrar UI de Claude sobre rama aislada (no despliega Cloud Run).
# Uso: .\scripts\apply-operator-ui-prototype.ps1
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
$branch = "feat/operator-web-claude-ui-20261128"
$expected = "SmartRoute_operator-web_prototipo_20261128.zip"
$zip = Get-ChildItem (Join-Path $env:USERPROFILE "Downloads") -Filter $expected -File -Recurse | Select-Object -First 1
if (-not $zip) { throw "No encuentro $expected en Descargas. Descarga el archivo original compartido en ChatGPT." }
$dirty = git status --porcelain --untracked-files=no
if ($dirty) { throw "Hay cambios locales sin guardar; no se toca el arbol. Ejecuta git status." }
git fetch origin main $branch
if ($LASTEXITCODE -ne 0) { throw "Fallo git fetch" }
git switch $branch
if ($LASTEXITCODE -ne 0) { throw "No se pudo cambiar a $branch" }
git pull --ff-only origin $branch
if ($LASTEXITCODE -ne 0) { throw "No se pudo actualizar la rama" }
$tmp = Join-Path $env:TEMP "SmartRoute_UI_Claude_20261128"
Expand-Archive -Path $zip.FullName -DestinationPath $tmp -Force
$patch = Get-ChildItem -Path $tmp -Filter "0001-*.patch" -File -Recurse | Select-Object -First 1
if (-not $patch) { throw "El ZIP no contiene el parche 0001-*.patch." }
git apply --check $patch.FullName
if ($LASTEXITCODE -ne 0) { throw "Parche incompatible: no se realizaron cambios." }
git apply $patch.FullName
if ($LASTEXITCODE -ne 0) { throw "Error aplicando parche" }
Push-Location (Join-Path $root "apps/operator-web")
try {
  npm install --no-audit --no-fund
  if ($LASTEXITCODE -ne 0) { throw "Fallo npm install" }
  npm test
  if ($LASTEXITCODE -ne 0) { throw "Fallo npm test" }
  npm run build
  if ($LASTEXITCODE -ne 0) { throw "Fallo npm run build" }
} finally { Pop-Location }
git add -- apps/operator-web/README.md apps/operator-web/package.json apps/operator-web/package-lock.json apps/operator-web/src/main.jsx apps/operator-web/src/style.css
if ($LASTEXITCODE -ne 0) { throw "Error en git add" }
git commit -m "feat(operator-web): integrar interfaz Claude validada sin cambios backend"
if ($LASTEXITCODE -ne 0) { throw "Fallo git commit" }
git push origin $branch
if ($LASTEXITCODE -ne 0) { throw "Error git push" }
Write-Host "OK: rama $branch publicada. No se modifico main ni Cloud Run."
