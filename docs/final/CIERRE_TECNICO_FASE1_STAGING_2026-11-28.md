# Acta de cierre técnico de la Fase 1 — SmartRoute AI

**Fecha:** 28 de noviembre de 2026  
**Ámbito:** prototipo académico SmartRoute AI, entorno GCP **staging** y datos sintéticos.  
**Estado:** **CIERRE TÉCNICO FUNCIONAL VERIFICADO**; no equivale a aceptación de producción ni a cierre de los trámites académicos pendientes de firmas.

## Componentes concluidos

| Alcance | Evidencia | Dictamen |
| --- | --- | --- |
| Operador web rediseñado | [PR #88](https://github.com/JuliusCordova/SmartRoute_AI/pull/88), merge `eb92374a62ebc0543680fccdafb0c41bf1897a81`; Cloud Run `smartroute-web-staging-00019-ter` con 100 % del tráfico y `/health` HTTP 200 | PASS en staging |
| Pedidos, sedes y optimización | Alta de pedidos sintéticos, mapa, creación de sede 04, optimización OR-Tools y guardado de ruta de dos paradas; formularios de asignación | PASS según pruebas/capturas realizadas por el usuario |
| Asignación y lectura Android | Conductor asignado desde web y ruta visible en la aplicación móvil | PASS según prueba manual |
| Android Kotlin/Compose V2 | [PR #89](https://github.com/JuliusCordova/SmartRoute_AI/pull/89) fusionado con merge `a22e295f997e5d4949d6e3488ba0790b4c878ac2`; 9 checks CI exitosos; instalación en emulador y flujo E2E | PASS |
| Login Android | Google Credential Manager con `GetSignInWithGoogleOption`, Firebase y Gateway de staging; errores de URL y selector corregidos en rama V2 antes del merge | PASS |
| Ejecución de ruta | Ruta `65402d65…` iniciada, dos paradas entregadas y ruta finalizada en `COMPLETADA`, 2/2, sin fallidas | PASS en emulador, datos sintéticos |
| Release Android | [`SmartRoute-Android-v2.0.0-rc1`](https://github.com/JuliusCordova/SmartRoute_AI/releases/tag/SmartRoute-Android-v2.0.0-rc1), APK debug y checksum publicados | PASS; **prerelease**, no app de producción |
| Servicios backend | API Cloud Run staging `smartroute-api-staging-00018-vcb` y Gateway `smartroute-gateway-staging-00027-bug`; CORS confirmado HTTP 204 | PASS en contexto de las pruebas |
| Revisión de calidad | Pruebas Gradle, GitHub Actions, automatizadas backend/gateway y E2E manual | PASS para alcance probado |

## Publicación móvil verificable

- **APK V2 RC1:** https://github.com/JuliusCordova/SmartRoute_AI/releases/download/SmartRoute-Android-v2.0.0-rc1/SmartRoute-Android-v2.0.0-rc1-debug.apk
- **Tamaño:** 33 338 456 bytes.
- **SHA-256:** `fa40cf8a16828466f1d93ac646b8f638c43046c3853996ccc9c63ef3e7b78d2b`.
- **V1:** permanece como versión independiente; no reemplazada.
- **Tipo:** APK de depuración QA; no se declara firma de release comercial ni distribución productiva.

## Referencias de pruebas

1. [Cierre de rediseño web staging](../evidence/CIERRE_REDISENO_WEB_STAGING_2026-11-28.md).
2. [Cierre integral de operación staging](../evidence/CIERRE_INTEGRAL_OPERACION_STAGING_2026-11-28.md).
3. [Android V2 — E2E en emulador](../evidence/ANDROID_V2_E2E_EMULADOR_2026-11-28.md).
4. [Android V2 — Release y checksum](../evidence/ANDROID_V2_RELEASE_RC1_2026-11-28.md).
5. [Informe de entrega MVP](INFORME_ENTREGA_FASE1_MVP_2026-11-25.md).

## Límites y pendientes no cerrados

- **Meta de reducción del 20 %:** sigue siendo una hipótesis de negocio; no hay piloto comparable de última milla real que la valide.
- **Métricas:** distancia y duración mostradas en las rutas son estimaciones; los resultados E2E son sintéticos.
- **GPS:** el cliente mostró consentimiento y último envío; falta una verificación independiente de persistencia, integridad y procedencia de telemetría del servidor.
- **Datos personales y permisos:** revisión IAM/seguridad productiva pendiente.
- **ETA:** mejoras predictivas y evidencia de precisión fuera de alcance de Fase 1.
- **Firma académica:** el [acta de grupo](ACTA_CIERRE_FASE1_GRUPO2_PENDIENTE_FIRMAS_2026-11-25.md) sigue pendiente de firmas reales.
- **Driver Intelligence:** solo idea de mejora para [Fase 2](../roadmap/FASE_2_MEJORA_DRIVER_INTELLIGENCE.md); no se implementó un modelo ML.
- **Capturas originales nuevas:** pueden estar compartidas en conversación, pero su presencia como archivos binarios versionados en GitHub no queda certificada por este documento.

## Dictamen

**Cerramos la implementación técnica y las pruebas funcionales principales de Fase 1 en staging**, con frontend web renovado y Android V2 integrado y publicado como RC1. El piloto de campo, liberación comercial, validación de impacto y firmas académicas son obligaciones separadas y **no se declaran cumplidas**.
