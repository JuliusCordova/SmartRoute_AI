# Evidencia de validación funcional — SmartRoute AI Web V2.1

**Fecha de prueba:** 28/11/2026, 20:32 (America/Lima).  
**Resultado:** PASS de la prueba manual del selector «Últimos 7 días» en QA.  
**Ámbito:** frontend operador web, únicamente staging; no producción.

## Versiones y endpoints
- **Web QA:** `smartroute-web-staging-00023-rut`, etiqueta `filters-v21-gateway`, 0 % del tráfico principal.
- **Imagen validada para deploy:** `sha256:5aaf33f306b73d295f9e7f0f317fef93906c5453df4472db1d09bc035cc506c2`.
- **URL:** https://filters-v21-gateway---smartroute-web-staging-mkqutd4koq-uc.a.run.app
- **Gateway QA:** `smartroute-gateway-staging-00022-rw2`, etiqueta `filters-gateway-qa`, 0 % tráfico principal.
- **CORS:** OPTIONS a `/api/v1/orders` desde dominio web QA devolvió HTTP 204 y los encabezados `access-control-allow-origin`, `access-control-allow-methods: GET` y `access-control-allow-headers: Authorization, Content-Type`.
- **Autenticación:** login Google/Firebase exitoso y carga de pedidos/rutas; error anterior `Failed to fetch` resuelto en QA.

## Prueba visual y funcional aportada por operador
El usuario verificó en navegador el combo **«Últimos 7 días»**, con autocompletado de:
- Desde: **22/11/2026 00:00**.
- Hasta: **28/11/2026 20:32** (hora local Perú).

| Indicador | Sin período (carga previa) | Con «Últimos 7 días» |
| --- | ---: | ---: |
| Pedidos | 37 | 19 |
| Rutas | 6 | 3 |
| Efectividad de entrega | 84,2 % | 85,7 % |
| Mejora estimada | −12,7 % | −9,9 % |

La interfaz informó **«Período aplicado: 19 pedidos y 3 rutas de los registros recuperados»**. Los datos son sintéticos de staging. La mejora se calcula sobre tiempos **estimados de matriz vial**, nunca duración observada.

**Evidencia visual:** captura aportada por el operador en la conversación del 28/11/2026. Este registro describe la captura; no afirma que los bytes de la imagen estén versionados en GitHub.

## Gates
- GitHub Actions del PR #90: **9 comprobaciones SUCCESS**; `deploy-staging` aparece **SKIPPED** conforme a despliegue manual aislado.
- Web QA conservó **0 % de tráfico**; web principal 100 %.
- El screenshot valida **7 días**; **15/30/90 días y Personalizado** tienen tests unitarios de fechas, pero no evidencia visual manual independiente.
- Los indicadores del menú lateral muestran totales generales y no cambian con el filtro; documentar como distinción de alcance.
- La cobertura de listas recuperadas depende de paginación; las advertencias de consulta parcial se mantienen.

## Dictamen
**Se acepta funcionalmente el escenario E2E de 7 días en QA.** El incremento puede ser evaluado para merge en `main`; promoción de tráfico productivo/staging principal **se mantiene como acción independiente**, sujeta a regresión de las demás opciones y autorización.
