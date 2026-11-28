# Corte integral de entrega y despliegue — SmartRoute AI (28/11/2026)

**Documento de trazabilidad** basado en salida de Cloud Shell, pruebas aportadas y capturas compartidas por el operador durante la sesión del 28/11. **Estado:** frontend nuevo integrado en `main` y promovido a **staging**, sin declarar certificación productiva.

## 1. Código y despliegues

| Componente | Versión / referencia | Evidencia reportada |
| --- | --- | --- |
| Repositorio GitHub | [PR #88](https://github.com/JuliusCordova/SmartRoute_AI/pull/88) fusionado en `main`, merge `eb92374a62ebc0543680fccdafb0c41bf1897a81` | Rediseño operador integrado; código API y Gateway no fueron cambiados por el PR |
| Imagen frontend | Commit de código `a3219b98493570e57d1de9d319cd480000725f14`; digest `sha256:f865b94d3402e21e75bca011378a5acd352202f8177332f6161e980e0d33f5a9` | Cloud Build `c640a626-4ea9-4225-9cd1-7522b2cb16eb`, SUCCESS |
| Web operador | Cloud Run `smartroute-web-staging-00019-ter` | **100 % del tráfico**, `/health` HTTP 200; revisión de rollback `00012-ztd` |
| Gateway | Cloud Run `smartroute-gateway-staging-00027-bug` | **100 %**; añadido el origen nuevo a `SMARTROUTE_ALLOWED_ORIGINS`; OPTIONS HTTP 204 con `Access-Control-Allow-Origin` exacto |
| API | Cloud Run `smartroute-api-staging-00018-vcb` | **100 %**; eliminadas las variables de whitelist QA; `/health` HTTP 200. El código de backend no cambió |

### URLs
- Operador principal (staging): https://smartroute-web-staging-mkqutd4koq-uc.a.run.app
- Versión etiquetada del rediseño: https://ui-claude-1128---smartroute-web-staging-mkqutd4koq-uc.a.run.app
- APK académica Android: https://github.com/JuliusCordova/SmartRoute_AI/releases/tag/Smart_route
- Web cliente: servicio `smartroute-customer-staging`; uso mediante enlace temporal emitido desde el operador.

## 2. Pruebas verificadas

### Automatizadas
- [Github Actions — CI](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/46159314854): compilación operador, API, emulador Firestore, pruebas de cliente; `deploy-staging` omitido en PR de acuerdo con política. 
- [Github Actions — QA](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/46159314807): React, backend, Android y gateway; resumen QA PASS.
- La construcción local Vite del frontend concluyó correctamente (47 módulos; 4,35 s); warning no bloqueante sobre `/config.js` (script externo) y chunk JS mayor de 500 kB.

### Pruebas funcionales observadas/documentadas por usuario
1. Login Google en URL etiquetada, luego de agregar dominio a Firebase Authentication. El error inicial `auth/unauthorized-domain` fue solucionado.
2. Dashboard con datos recuperados de Firestore y KPIs **estimados**, filtros, selección de estado y tema claro/oscuro.
3. Alta de pedidos sintéticos y consulta en Firestore, mapa con direcciones geolocalizadas y selección de pedidos.
4. Optimización OR-Tools (matriz vial estimada), comparación de recorrido base esquemático contra recorrido vial optimizado; caso de 2 paradas con **824 s vs 824 s** y **0,00 % de ahorro estimado**, valor plausible y no adulterado.
5. Persistencia de nueva ruta de 2 paradas: ID visible `65402d65…` (prefijo), estado `PLANNED` y órdenes `65dfe514`, `1ed73502`.
6. Consulta de conductores disponibles, confirmación de asignación a conductor; según usuario la ruta asignada **aparece en aplicación Android**. No consta aquí captura posterior de ese evento Android ni UID del receptor en esa última prueba; evitar atribuirla inequívocamente a César sin evidencia adicional.
7. Alta de sede **04 — Sede Lima Sur**, dirección «Morro Solar 567, Chorrillos», geolocalización y creación confirmada en catálogo; opciones de edición y desactivación visibles, **no** verificadas como acciones ejecutadas.

## 3. Identidad DRIVER adicional y QA guard
- Firebase Authentication: `cesarfgi9820@gmail.com`, UID `DhsVx6tf5ybk4Vfy3LxAQLjfZFr1`, existente y habilitado.
- Firestore `smartroute/users/{uid}`: `role=DRIVER`, `active=true`.
- Firestore `smartroute/drivers/{uid}`: creado con `display_name` «César García - Repartidor», `active=true`, `available=true`.
- Cuenta apareció en lista de conductores disponibles en el operador antiguo (captura previa de sesión).
- API staging inicial tenía `SMARTROUTE_QA_WRITE_GUARD=true`, `SMARTROUTE_QA_DRIVER_UID=zMuwbYHLfST2QNdNkfosoCbUZ003`, `SMARTROUTE_QA_ROUTE_ID=fb413b71-c963-570f-be61-500e9eadfb7b`.
- Nueva revisión `00018-vcb` quitó las tres variables **solo del entorno staging**, conservando Firebase Auth, roles DRIVER/OPERATOR, aislamiento de datos Firestore, reglas de pertenencia y transacciones. No representa exposición segura para producción.

## 4. Reservas y control
- La promoción web y la aceptación E2E **corresponden a staging y datos sintéticos**; no al despliegue en un entorno nuevo de producción.
- La métrica de mejora OR-Tools es `estimated`, no observada. No usar semáforo de puntualidad ni ahorro real sin piloto.
- No se ejecutó prueba automatizada de navegador para los flujos completos tras promoción (se validaron manualmente en URL etiquetada).
- Backlog productivo: [#85 GPS-ORIGIN-01](https://github.com/JuliusCordova/SmartRoute_AI/issues/85), [#86 auditoría IAM](https://github.com/JuliusCordova/SmartRoute_AI/issues/86), [#87 ETA fiable](https://github.com/JuliusCordova/SmartRoute_AI/issues/87).
- La entrega académica mantiene acta **pendiente de firmas digitales reales**: [acta](../final/ACTA_CIERRE_FASE1_GRUPO2_PENDIENTE_FIRMAS_2026-11-25.md); no simular conformidad.
- El ZIP de capturas nuevas de 28/11 y las capturas adicionales de esta conversación **no están todavía versionados como binarios** en el repositorio a la fecha de este corte. Las capturas previas de operador, cliente y Android del 25/11 **sí** están en `docs/evidence/`. No afirmar lo contrario.

## 5. Pendientes estrictamente de evidencia y cierre
- Adjuntar las capturas finales del rediseño para trazabilidad visual si se requieren como anexos.
- Corroborar si el conductor receptor de la última ruta fue César u otro; opcional: capturar `driver_id` y estado desde el flujo autorizado.
- Registrar las firmas digitales reales de los cuatro integrantes y adjuntar el PDF final firmado cuando exista.

**Conclusión:** rediseño integrado, aprobado por CI y promovido con `/health` HTTP 200; operación de extremo a extremo demostrada por usuario en staging, sin cambios de código backend.
