# Actualización de evidencia visual — SmartRoute AI Web V2.1

**Fecha del registro:** 29/11/2026 (hora de Lima, según sesión).
**Origen:** captura de la pantalla **Indicadores del piloto** aportada por el operador en conversación.
**Ambiente:** Cloud Run staging, https://smartroute-web-staging-mkqutd4koq-uc.a.run.app
**Estado:** evidencia observacional de visualización y lectura del operador; no es prueba de ahorro real ni de producción.

## Resultado observado en pantalla

| Campo | Evidencia visual |
| --- | --- |
| Sesión | Operador autenticado en la web principal |
| Período seleccionado | **Todas las fechas** |
| Entradas Desde / Hasta | Vacías, coherente con período sin restricciones |
| Mensaje de estado | **«Ruta 65402d65 recuperada con 2 paradas en secuencia.»** |
| Pedidos | **41** |
| Rutas guardadas | **7** |
| Sedes | **3** |
| Pedidos pendientes de planificar | **10** |
| Efectividad de entrega | **84,2 %** (**16 entregados / 19 resueltos**) |
| Mejora estimada | **−16,6 %** sobre **7 rutas**, matriz vial, **no observada** |
| Estados de ruta | **3 planificadas**, **0 en recorrido**, **4 finalizadas**, **0 canceladas** |
| Modo de interfaz | Tema oscuro; barra lateral y tablero sin fallos visibles |

## Diferencia respecto al corte anterior

El cierre del despliegue Web V2.1 registró una captura con **37 pedidos, 6 rutas** y **−12,7 %** de mejora estimada bajo «Últimos 15 días». Esta nueva captura muestra el período **Todas las fechas**, con **41 pedidos y 7 rutas**, y **−16,6 %** de mejora estimada. **Los períodos no son idénticos**: no inferir exclusivamente a partir de esa comparación que todos los cambios sean altas posteriores o beneficios reales.

## Trazabilidad y límites

- [PR #90 — Web V2.1](https://github.com/JuliusCordova/SmartRoute_AI/pull/90), integrado en `main`.
- [Cierre de despliegue Web V2.1](CIERRE_DESPLIEGUE_OPERADOR_WEB_V21_2026-11-28.md), revisión `smartroute-web-staging-00024-cez` y verificación de `/health` HTTP 200.
- [Pruebas de filtros por fecha y hora](OPERADOR_WEB_V21_FILTRO_FECHA_HORA_QA_2026-11-28.md).
- La captura original fue compartida en el chat y **no se certifica su incorporación como archivo PNG en el repositorio**.
- Los resultados de optimización proceden de cálculos **estimados** con matriz vial, no de telemetría real ni comparaciones de campo.
- Se documenta la presentación en pantalla, sin afirmar una nueva prueba E2E de escritura en Firestore.

**Dictamen:** actualización del corte visual del operador registrada; el incremento Web V2.1 continúa cerrado técnicamente en staging.
