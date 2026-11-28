# Evidencia de promoción visual y cierre de despliegue staging — 28/11/2026

## Identificación
- Proyecto: SmartRoute AI — Capstone UPN.
- Repositorio: `JuliusCordova/SmartRoute_AI`.
- PR: [#88](https://github.com/JuliusCordova/SmartRoute_AI/pull/88), integrado en `main` con SHA `eb92374a62ebc0543680fccdafb0c41bf1897a81`.
- Frontend: `smartroute-web-staging`, región `us-central1`, proyecto GCP `proyectopersonal-480420`.
- Revisión nueva: `smartroute-web-staging-00019-ter` (imagen del commit validado `a3219b98493570e57d1de9d319cd480000725f14`).
- Revisión anterior de rollback: `smartroute-web-staging-00012-ztd`.
- URL principal: https://smartroute-web-staging-mkqutd4koq-uc.a.run.app

## Validaciones aportadas en sesión
1. CI GitHub del PR aprobado: compilación del operador, API, Firestore Emulator, Gateway, Android, cliente y QA summary (un job de despliegue omitido por ser PR).
2. Cloud Build de imagen del frontend: SUCCESS; digest SHA-256 `f865b94d3402e21e75bca011378a5acd352202f8177332f6161e980e0d33f5a9`.
3. Revisión web `00019-ter` desplegada inicialmente con **0 % del tráfico**, y `/health` respondió HTTP 200; `/config.js` pasó las comprobaciones de Firebase y Gateway.
4. Gateway: revisión `smartroute-gateway-staging-00027-bug` autorizó el nuevo origen CORS; preflight `OPTIONS /api/v1/orders?limit=20` devolvió HTTP 204 y `Access-Control-Allow-Origin` exacto. Promovida a 100 %.
5. Firebase: se agregó el dominio etiquetado a los dominios autorizados; acceso Google y recuperación de datos observados en capturas.
6. E2E funcional por interfaz, **según pruebas y capturas compartidas por el operador**: creación y consulta de pedidos sintéticos, mapas, optimización OR-Tools, guardado de rutas, consulta de repartidores, asignación confirmada y visibilidad en Android. También se creó la sede 04 «Sede Lima Sur» y apareció en el catálogo; no hay aquí prueba específica de persistencia tras recargar ni validación exhaustiva de editar/desactivar.
7. API staging: revisión `smartroute-api-staging-00018-vcb` activada a 100 %, sin variables `SMARTROUTE_QA_WRITE_GUARD`, `SMARTROUTE_QA_DRIVER_UID`, `SMARTROUTE_QA_ROUTE_ID`; `/health` HTTP 200. Sin cambios de código del backend.
8. **Promoción final web:** sesión Cloud Shell reporta que `smartroute-web-staging-00019-ter` pasó al **100 % del tráfico**, revisión `00012-ztd` previamente activa y respuesta `/health` HTTP 200 en URL principal.

## Límites del alcance y reservas
- Estado alcanzado: **rediseño integrado y promovido en staging**. No representa certificación de producción con usuarios/datos reales.
- Indicadores de ruta y mapas muestran **estimaciones viales**, no ahorro observado en campo.
- La revisión visual y el flujo E2E fueron realizados manualmente por el usuario; no equivalen a pruebas automatizadas E2E completas en producción.
- No añadir datos personales o tokens a las evidencias de GitHub. La revocación y los controles de autorización permanecen requeridos.
- Cuestiones productivas abiertas: auditoría IAM [#86](https://github.com/JuliusCordova/SmartRoute_AI/issues/86), procedencia GPS [#85](https://github.com/JuliusCordova/SmartRoute_AI/issues/85), ETA [#87](https://github.com/JuliusCordova/SmartRoute_AI/issues/87).

**Resultado documental:** cambio visual cerrado en staging, con revisión previa identificada para rollback.