# SmartRoute AI: publicar capturas originales del rediseño 28/11/2026.
# No modifica codigo ni reejecuta pruebas. No agrega .venv ni otros archivos.
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$zipName = "SmartRoute_Operador_Release_20261128_Evidencias.zip"
$archive = Get-ChildItem (Join-Path $env:USERPROFILE "Downloads") -Recurse -File -Filter $zipName | Select-Object -First 1
if (-not $archive) { throw "No se encontro $zipName en Descargas." }
$folder = Join-Path $env:TEMP "SmartRoute_Evidencia_20261128"
Expand-Archive -Path $archive.FullName -DestinationPath $folder -Force
Set-Location $repo
if ((git branch --show-current) -ne "main") {
  $changed = git status --porcelain --untracked-files=no
  if ($changed) { throw "Hay cambios locales pendientes; no cambio de rama." }
  git switch main
  if ($LASTEXITCODE -ne 0) { throw "Error al cambiar a main." }
}
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw "Error al sincronizar main." }
$target = Join-Path $repo "docs/evidence/operator/2026-11-28"
New-Item -ItemType Directory -Path $target -Force | Out-Null
$sources = @(Get-ChildItem $folder -File -Filter "*.png")
if ($sources.Count -ne 13) { throw "El ZIP debe tener exactamente 13 capturas PNG originales." }
foreach ($f in $sources) { Copy-Item -LiteralPath $f.FullName -Destination $target -Force }
Copy-Item -LiteralPath (Join-Path $folder "README.md") -Destination $target -Force
git add -- "docs/evidence/operator/2026-11-28"
if ($LASTEXITCODE -ne 0) { throw "Error agregando capturas." }
$staged = git diff --cached --name-only
if (-not $staged) { Write-Host "Las evidencias ya estan en GitHub."; exit 0 }
git commit -m "docs(evidence): registrar 13 capturas originales rediseño operador 28nov"
if ($LASTEXITCODE -ne 0) { throw "Error creando commit." }
git push origin main
if ($LASTEXITCODE -ne 0) { throw "Error publicando en GitHub." }
Write-Host "PASS: 13 capturas de staging publicadas en docs/evidence/operator/2026-11-28."
