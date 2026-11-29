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
- Las capturas validan **7, 15, 30, 90 días y Personalizado**; todas las modalidades del selector cuentan con evidencia visual manual.
- Los indicadores del menú lateral muestran totales generales y no cambian con el filtro; documentar como distinción de alcance.
- La cobertura de listas recuperadas depende de paginación; las advertencias de consulta parcial se mantienen.

## Dictamen
**Se acepta funcionalmente el escenario E2E de 7 días en QA.** El incremento puede ser evaluado para merge en `main`; promoción de tráfico productivo/staging principal **se mantiene como acción independiente**, sujeta a regresión de las demás opciones y autorización.

## Segunda comprobación visual — Últimos 15 días

El operador compartió captura de la misma revisión QA en la que selecciona **«Últimos 15 días»** y se observa el rango **14/11/2026 00:00 — 28/11/2026 20:33**, zona Lima. La interfaz muestra **37 pedidos, 6 rutas, efectividad 84,2 % y mejora estimada −12,7 %**, con mensaje «Período aplicado: 37 pedidos y 6 rutas de los registros recuperados». **PASS visual y de recálculo aparente** para el período de 15 días. Estos indicadores coinciden con el total recuperado, no demuestran datos adicionales fuera de la ventana consultada. La imagen fue aportada en la conversación; no se declara incorporada como binario al repositorio.

## Tercera comprobación visual — Últimos 30 días

El operador compartió captura en QA con **«Últimos 30 días»** seleccionado y autocompletado del intervalo **30/10/2026 00:00 — 28/11/2026 20:34**, horario de Lima. La aplicación presentó **37 pedidos, 6 rutas, efectividad 84,2 % y mejora estimada −12,7 %**, y la leyenda «Período aplicado: 37 pedidos y 6 rutas de los registros recuperados». **PASS** de selección y actualización visible; los valores coinciden con los obtenidos en 15 días, lo cual no implica error cuando todos los registros consultados están en ese período. Captura aportada en conversación, sin afirmar archivo binario versionado.

## Cuarta comprobación visual — Últimos 90 días

El operador compartió captura de la Web QA con **«Últimos 90 días»** seleccionado y autocompletado del intervalo **31/08/2026 00:00 — 28/11/2026 20:35**, horario de Lima. La interfaz informa **37 pedidos y 6 rutas** en el período, **efectividad 84,2 %** y **mejora estimada −12,7 %**. **PASS visual** para la selección, fechas y actualización del dashboard; los totales corresponden a registros recuperados y no demuestran cobertura histórica externa a la paginación. Captura aportada en conversación, sin afirmar que el binario esté versionado.

## Quinta comprobación visual — Personalizado

El operador compartió una captura de la Web QA con **«Personalizado»** y período **31/08/2026 00:00 — 15/11/2026 20:35** (America/Lima). Se visualizan **6 pedidos, 1 ruta, 0 entregas resueltas**, KPI de efectividad **«—»** (sin denominador, no se inventa porcentaje), y **mejora estimada −19,5 %** (matriz vial no observada). Los valores personalizados difieren del intervalo de ejemplo propuesto y son igualmente válidos para probar el filtro. **PASS visual** de modificación manual y actualización reactiva.

### Conclusión de pruebas visuales

**5/5 modalidades de filtro verificadas en navegador:** 7, 15, 30, 90 días y Personalizado. Se documenta la validación manual de los indicadores sobre datos sintéticos recuperados por Gateway QA. No se declara prueba de cobertura histórica ilimitada, ni ahorro real observado. Se conserva 0 % de tráfico para la Web QA hasta decidir promoción, y no se han modificado contratos API, código de Android ni Firestore.
