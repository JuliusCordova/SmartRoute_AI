# Android V2 — Evidencia funcional E2E en emulador (28-11-2026)

**Entorno:** Android Emulator, APK `2.0.0-rc1` compilada por Gradle en Windows, conectada a Gateway de staging.  
**Origen de resultados:** capturas y secuencia de pruebas realizadas y reportadas por el operador durante la sesión.  
**Alcance:** pruebas con datos sintéticos; **no** certificación de entrega física ni producción.

## Resultado observado

| Prueba | Estado |
| --- | --- |
| `testDebugUnitTest` y `assembleDebug` locales | PASS — salida Gradle BUILD SUCCESSFUL |
| Instalación `adb install -r` | PASS — salida Success |
| Rediseño de bienvenida, panel, mapa y detalle de parada | PASS visual |
| Inicio Google Credential Manager / Firebase | PASS — sesión autenticada y dashboard con identidad |
| Consulta Gateway de rutas propias | PASS — 1 ruta asignada visible |
| Apertura ruta `65402d65…` | PASS — 2 paradas, 7.0 km y 14 min **estimados** |
| Inicio de ruta | PASS — cambia de PLANIFICADA a EN CURSO |
| Primera parada | PASS — ENTREGADO; botones de nuevo registro inactivos en la interfaz |
| Segunda parada | PASS — ENTREGADO |
| Progreso | PASS — 2/2, 100 % |
| Cierre de ruta | PASS — estado COMPLETADA, 2 entregadas, 0 fallidas |
| Control GPS | La UI ofrece consentimiento; aparece «Ubicación compartida», «Detener GPS» y un último envío con fecha/hora. La persistencia servidor de cada muestra no se verificó de forma independiente |
| CI del head `fec589e26d4d21da8f4e21821909e978f1a9893e` | 9 checks success, deploy-staging skipped |

## Hallazgos resueltos durante la integración

1. Android V2 tenía la URL equivocada del Gateway staging, corregida a `https://smartroute-gateway-staging-913797829604.us-central1.run.app`.
2. La prueba JVM heredada suponía una whitelist fija de QA. Se actualizó para probar un bloqueo configurado explícitamente; el servidor conserva RBAC y control de propiedad.
3. El inicio de sesión mostraba `NoCredentialException` con `GetGoogleIdOption`. Se reemplazó por `GetSignInWithGoogleOption` para el botón explícito de Google; selector y sesión quedaron validados.

## Reservas

- Capturas originales compartidas en conversación; **no afirmar que se almacenaron como binarios en GitHub**.
- Verificación del operador web tras el cierre Android y recepción/correlación de telemetría GPS en backend: pendientes de evidencia independiente.
- La APK V1 histórica permanece disponible; publicación de Release V2 debe incluir APK identificada y checksum, sin sobrescribir V1.
- No se modificó el código del backend por la integración Android V2.

**Dictamen de aceptación:** Aprobado E2E funcional del flujo principal Android V2 en **staging**; adecuado para integración del PR #89, sujeto a las reservas descritas.
