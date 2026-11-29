# Cierre de despliegue — SmartRoute AI Operador Web V2.1

**Fecha:** 28 de noviembre de 2026 (hora de Lima).  
**Ambiente:** Cloud Run staging, proyecto `proyectopersonal-480420`, región `us-central1`.  
**Estado:** **Promoción de tráfico confirmada y validación funcional del navegador PASS**; comprobación de `/health` posterior a la promoción pendiente de salida de terminal.

## Control de versión
- **PR:** [#90 — Filtros de fecha y hora](https://github.com/JuliusCordova/SmartRoute_AI/pull/90), **MERGED**.
- **Commit merge en `main`:** `7a54bc50978f69e69f2bbfae7934eebbb9cfe6c5`.
- **CI:** 9 verificaciones SUCCESS sobre el PR (job `deploy-staging` SKIPPED por despliegue manual).
- **Alcance del incremento:** solo operador web React (selector Todas las fechas, Últimos 7, 15, 30, 90 días y Personalizado, rango Desde/Hasta hora Lima). No se modificó código Android, API FastAPI ni esquema Firestore.

## Revisión y promoción a staging
- **Servicio:** `smartroute-web-staging`.
- **Revisión nueva:** `smartroute-web-staging-00024-cez`.
- **Imagen:** `us-central1-docker.pkg.dev/proyectopersonal-480420/smartroute-staging/smartroute-operator-web@sha256:5aaf33f306b73d295f9e7f0f317fef93906c5453df4472db1d09bc035cc506c2`.
- **Gateway principal:** `https://smartroute-gateway-staging-913797829604.us-central1.run.app`.
- **URL principal:** https://smartroute-web-staging-mkqutd4koq-uc.a.run.app
- **Promoción:** operador ejecutó `gcloud run services update-traffic ... --to-revisions=smartroute-web-staging-00024-cez=100`; respuesta Cloud Run mostró **100 %** en `00024-cez` y **0 %** en `00019-ter`.
- **Rollback disponible:** `smartroute-web-staging-00019-ter` (sin promoción automática).
- La revisión QA `00023-rut` permaneció etiquetada y separada, al 0 %.

## Pruebas funcionales
- [Evidencia QA de los cinco tipos de filtro](OPERADOR_WEB_V21_FILTRO_FECHA_HORA_QA_2026-11-28.md): 7, 15, 30, 90 días y Personalizado, capturas de navegador y resultados sobre datos sintéticos.
- Después de la promoción, el operador aportó captura **desde la URL web principal**, con inicio de sesión Google, selector «Últimos 15 días» (14/11/2026 00:00 a 28/11/2026 20:42, hora Lima), 37 pedidos y 6 rutas recuperadas; Dashboard con 84,2 % efectividad y mejora **estimada** −12,7 %; sin errores de conexión visibles. Esta captura fue compartida en conversación, **no se afirma que el PNG esté versionado**.
- Imagen V2.1 y `GATEWAY_URL` principal se habían comprobado con resultado **PASS**; `/health` de la revisión QA devolvió **HTTP 200** antes de promoción.

## Pendientes delimitados
- **Smoke postpromoción de la URL principal:** el operador pegó el comando de `curl` y de inspección de tráfico, **pero no compartió salida**. Por tanto, no se marca `/health` postpromoción como PASS todavía. La captura de uso autenticado sí confirma el servicio funcional desde la URL principal.
- Cobertura histórica supeditada a los límites de paginación de datos retornados por API; si es parcial, se indica en UI. No atribuir métricas sintéticas a ahorro operativo real.
- Revisiones de seguridad para producción y validación con entregas reales quedan fuera de este cierre de staging.

**Dictamen:** Incremento Web V2.1 **fusionado, desplegado con 100 % de tráfico en staging y operativamente funcional según la evidencia visual compartida**. Cierre de smoke técnico final de `/health` condicionado a salida de terminal.
