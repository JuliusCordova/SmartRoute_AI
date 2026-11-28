# Publicación Android V2.0.0 RC1 — 28/11/2026

**Estado:** Publicada y verificada mediante la salida de `gh release view` aportada por el operador.

- **Release:** https://github.com/JuliusCordova/SmartRoute_AI/releases/tag/SmartRoute-Android-v2.0.0-rc1
- **Tag:** `SmartRoute-Android-v2.0.0-rc1`
- **APK debug:** https://github.com/JuliusCordova/SmartRoute_AI/releases/download/SmartRoute-Android-v2.0.0-rc1/SmartRoute-Android-v2.0.0-rc1-debug.apk
- **Nombre de asset:** `SmartRoute-Android-v2.0.0-rc1-debug.apk`
- **Tamaño:** 33 338 456 bytes
- **SHA-256 APK:** `fa40cf8a16828466f1d93ac646b8f638c43046c3853996ccc9c63ef3e7b78d2b`
- **Archivo checksum:** https://github.com/JuliusCordova/SmartRoute_AI/releases/download/SmartRoute-Android-v2.0.0-rc1/SmartRoute-Android-v2.0.0-rc1-debug.apk.sha256
- **Publicada:** 28/11/2026, 23:19 UTC (según metadatos GitHub).
- **Integración código:** PR #89, merge `a22e295f997e5d4949d6e3488ba0790b4c878ac2`.
- **Evidencia funcional:** [Android V2 E2E en emulador](ANDROID_V2_E2E_EMULADOR_2026-11-28.md).

## Validaciones previas

Compilación `:app:testDebugUnitTest :app:assembleDebug` PASS. Instalación emulador `adb install -r` PASS. Pruebas E2E reportadas con dos paradas sintéticas completadas, login Google/Firebase, ruta iniciada y finalizada. CI GitHub: nueve verificaciones exitosas.

## Condiciones

La APK publicada corresponde a una **versión de depuración RC1 para QA académico**, conectada a Gateway staging; no es una app release firmada de distribución pública ni certificación de producción. La versión V1 se conserva como Release independiente.

## Evidencia de publicación

El comando `scripts/publish-android-v2-rc1.ps1` devolvió `PASS: Release RC1 creada sin reemplazar V1`, la URL de Release y dos assets en estado `uploaded`, incluyendo el digest exacto del APK.
