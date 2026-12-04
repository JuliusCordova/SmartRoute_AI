# Propuesta — SmartRoute AI Operador Web V2.2: desempeño de repartidores

**Fecha:** 2026-12-04  
**Estado:** PROPUESTA de diseño y alcance, pendiente de QA y despliegue.  
**Proyecto:** SmartRoute AI Capstone UPN  
**Base:** Web V2.1, revisión staging `smartroute-web-staging-00024-cez`.

## Objetivo
Incorporar un tablero dinámico que compare resultados por **todos los repartidores actuales y futuros**, sin reemplazar el Dashboard existente. Permitir examinar rutas, pedidos y efectividad de entrega por conductor, con desglose y trazabilidad.

## Integración visual
- Conservar sidebar azul oscuro, ámbar de selección, tarjetas blancas, tipografía, filtros, tablas y experiencia responsive de V2.1.
- Añadir bajo los indicadores generales una tarjeta **Desempeño de repartidores**, con resumen de entregas, efectividad y comparación compacta.
- Añadir al menú lateral la vista **Repartidores** (sin eliminar Indicadores, Pedidos, Planificar ruta, Rutas guardadas o Sedes).
- Compartir el filtro Fecha y hora en zona **America/Lima** con las vistas existentes. Aclarar que el período se aplica actualmente a **fecha de creación de ruta**, no a la fecha de entrega.

## Vista Repartidores
1. Indicadores: repartidores con actividad, pedidos entregados, pedidos fallidos, efectividad agregada, rutas finalizadas.
2. Comparador de barras por repartidor: **efectividad de entrega** con denominadores visibles y **volumen de entregas**. Permitir comparar dos conductores y la diferencia en puntos porcentuales.
3. Ranking y tabla ordenable: nombre, rutas, rutas finalizadas, pedidos vinculados, entregados, fallidos, pendientes, efectividad, entregas por ruta finalizada, mejora estimada de planificación.
4. Selección y búsqueda por conductor, estado, código de pedido, dirección y ruta; apertura de detalle de la ruta desde el listado de pedidos.
5. Incorporación dinámica de nuevos conductores: **no limitar la lista a Oliver y Jorge**. Usar UID Firebase como referencia estable; obtener nombres del catálogo autorizado de conductores y presentar identificador neutral si no existe un nombre confiable.

## Fórmulas y reglas
| Indicador | Fórmula | Aclaración |
| --- | --- | --- |
| Pedidos vinculados | Pedidos únicos asociados a rutas del conductor | Relación `route.driver_id` + `order.route_id` validada |
| Pedidos atendidos/resueltos | DELIVERED + FAILED | No incluir ASSIGNED ni IN_TRANSIT |
| Efectividad | 100 × DELIVERED / (DELIVERED + FAILED) | Mostrar «—» cuando el denominador es cero |
| Cumplimiento | 100 × DELIVERED / pedidos vinculados | Diferenciar pedidos sin resolver |
| Entregas por ruta finalizada | DELIVERED / rutas COMPLETED | No equivale a productividad por hora |
| Optimización estimada | 100 × (Σ baseline_seconds − Σ optimized_seconds) / Σ baseline_seconds | Métrica OR-Tools/ORS, **no eficiencia de conducción** |
| Diferencia entre conductores | Efectividad A − Efectividad B | Expresar en puntos porcentuales |

No calcular velocidad real, puntualidad, ahorro observado ni entregas por hora sin telemetría verificable.

## Datos, contrato y cobertura
- Reusar vistas de solo lectura de `/api/v1/orders` y `/api/v1/optimized-routes`; relacionar rutas por `driver_id` y pedidos por `route_id`.
- Para nombres, preferir catálogo de conductores habilitado por la API o consulta agregada segura; la API actual de candidatos disponibles puede excluir ocupados/históricos: validar cobertura antes de adoptarla como catálogo general.
- Evitar nombres hardcoded como solución de producción; los ejemplos Oliver/Jorge son solo datos del piloto.
- La V2.1 desplegada `00024-cez` recupera hasta **500 pedidos**: con el histórico actual aparece «consulta parcial». El cambio en GitHub para llegar a 1.000 pedidos requiere **build, QA y despliegue**.
- Si faltan páginas, vínculos o datos de un pedido, emitir **cobertura parcial** y no presentar una clasificación concluyente.
- Datos de las 100 rutas importadas: **sintéticos y seleccionados para ahorro de planificación favorable**. No generalizar su 31,06 % ponderado como ahorro real ni atribuirlo al rendimiento individual.

## Arquitectura propuesta
```mermaid
flowchart LR
  W[Operador Web V2.2] --> G[Gateway autenticado]
  G --> A[API privada]
  A --> F[(Firestore smartroute)]
  W --> K[Agregaciones cliente solo lectura]
  K --> C[Comparador, ranking y detalle]
```

Alcance preferido: frontend React `apps/operator-web` y pruebas. No modificar firmware Android, esquema de Firestore ni los procesos de asignación/cierre de rutas. Incorporar un endpoint de agregación solo si la paginación o el catálogo de nombres lo requiere y tras una revisión separada.

## Criterios de aceptación
- AC-01: todos los conductores con rutas en el período aparecen automáticamente, sin IDs precargados en la interfaz.
- AC-02: entregas, fallos, pendientes y efectividad se calculan con la relación conductor→ruta→pedido y dan resultados verificables.
- AC-03: comparación A/B con cifras y denominadores visibles, ordenamiento por efectividad y volumen, y diferencia en puntos porcentuales.
- AC-04: búsqueda y filtrado por conductor, estado, pedido y ruta; el detalle abre una ruta existente.
- AC-05: filtro temporal en hora Lima, coherente con creación de ruta; no presentarlo como fecha de entrega.
- AC-06: alertas claras de cobertura parcial; nunca usar solo los primeros 500 pedidos como total global cuando existen más.
- AC-07: nuevas altas de DRIVER aparecen sin cambios en código; identidades no disponibles no se inventan.
- AC-08: todas las cifras sintéticas llevan identificación; ahorro ORS separado de desempeño del repartidor.
- AC-09: tests unitarios para pedidos faltantes, vínculo cruzado inválido, cero resueltos, rutas sin conductor, fechas y paginación.
- AC-10: compilación, CI y smoke en revisión Cloud Run con **0 % de tráfico**, luego promoción explícita y rollback conservado.

## Plan de implementación
1. Refinar la agregación `summarizeDrivers` existente y eliminar cualquier dependencia de nombres fijados en código.
2. Implementar el tablero comparativo integrado al estilo actual y acceso desde Dashboard.
3. Validar paginación completa y catálogo de conductores, cubrir bordes con tests.
4. Construir imagen y desplegar a revisión QA **sin tráfico**.
5. Verificar datos históricos (100 rutas/500 pedidos) y rutas anteriores en navegador, incluyendo filtros por octubre, noviembre y diciembre.
6. Documentar aceptación y promover tráfico solo después de aprobar QA.

## Estado al registrar esta propuesta
Existe código preliminar en `main` para la vista y métricas por repartidor, **pero no debe darse por terminado**: hay nombres de ejemplo codificados y falta validación visual, CI y despliegue. Esta propuesta es la línea base funcional para completar el incremento Web V2.2.

## Actualización 2026-12-04 — Tablero de flota y cuatro Top 10
A petición del equipo se amplía la comparación inicialmente planteada:
- **Top 10 más efectivos** (mínimo 20 pedidos resueltos; orden por porcentaje y muestra).
- **Top 10 con más entregas**.
- **Top 10 con más entregas por ruta finalizada**.
- **Top 10 con más rutas finalizadas**.
- Tabla de **todos** los conductores con actividad, no solo Oliver/Jorge, y comparador A/B seleccionable.
- Tarjetas globales: repartidores, pedidos entregados, efectividad ponderada y rutas finalizadas.
- Se conserva el diseño visual existente de V2.1, sin añadir marcas de origen en cada fila del tablero. La metodología y el carácter simulado del conjunto histórico siguen documentados y deben permanecer transparentes para evaluación del Capstone.

**Rama de implementación:** `feat/operator-v22-fleet-top10`. La implementación de la vista usa UID + nombres disponibles del catálogo; queda pendiente mejorar el endpoint de directorio para mostrar nombres de conductores ocupados e inactivos, así como la validación de build, integración real y QA. No se ha desplegado Web V2.2.

## Actualización — filtros de Rutas guardadas

La lista existente de **Rutas guardadas** incorpora, sin reemplazar el selector de estado ni el filtro global de fechas:
- **Repartidor:** todos o un UID con rutas recuperadas (incluidos futuros conductores).
- **Asignación:** todas, **asignadas a un conductor** o **sin asignar**.
- **Estado de ruta:** todas, PLANNED, ACTIVE, COMPLETED y CANCELLED.
- **Búsqueda libre:** nombre disponible del conductor, UID, ID de ruta o sede.
- **Limpiar filtros** y contador de resultados `X de Y`, con advertencia de cobertura parcial.

Los filtros se combinan mediante intersección (AND). **Asignada** significa `route.driver_id` informado, y **no equivale** a una reserva activa en `driver_assignments`. Un conductor puede tener rutas históricas finalizadas y estar libre u ocupado en el momento actual. El período temporal sigue correspondiendo a creación de ruta. La lista de nombres depende de un directorio completo aún pendiente; el UID es el identificador de respaldo seguro.

Pruebas añadidas de asignación, ausencia de conductor, estado, nombres, UID y combinación de filtros.

## Implementación en PR #91 — Directorio completo de conductores
- Endpoint nuevo (solo operador): `GET /api/v1/drivers/directory?limit=20&cursor=...`, respuesta `DriverPage`, lectura Firestore de perfiles DRIVER, incluye ocupados e inactivos. No modifica asignaciones.
- El endpoint anterior `GET /api/v1/drivers?available=true` se conserva para la asignación efectiva de rutas (valida disponibilidad y reserva atómica).
- La Web recupera el directorio mediante páginas, emplea UID como identificador seguro y resuelve nombres para rankings y búsquedas; cuando una identidad histórica ya no tiene rol DRIVER, muestra el UID abreviado sin inventar nombres.
- Se avisa cuando el directorio o las páginas de pedidos/rutas estén truncados.
- Filtros de Rutas guardadas: repartidor, asignadas/sin asignar, estado, búsqueda libre y fecha Lima. «Asignada» por `driver_id` no significa «ocupada ahora».
- Pruebas adicionales: permisos, conductor ocupado/inactivo, restricciones de limit, y filtros combinados.

**Bloqueos verificados de CI:** el frontend `operator-web-build` resultó PASS en una ejecución anterior del PR, mientras que la suite global API falló repetidamente por incompatibilidad de instrumentación FastAPI/OpenTelemetry (`get_logger() takes 1 positional argument but 3 ...`); se requiere remediación independiente de la V2.2 y pasar QA completo antes de merge/despliegue. No interpretar «build frontend PASS» como validación integral.

**Despliegue:** no promover la nueva Web apuntando a un backend sin el endpoint `/drivers/directory`. Secuencia segura: backend revision sin tráfico + pruebas autenticadas, nueva Web sin tráfico + smoke E2E, promoción coordinada con rollback verificable.

## Control de dependencias para habilitar QA
El 2026-12-04, la matriz CI resolvió FastAPI `0.165.1` (publicado el 2026-12-03), con un error repetido en la instrumentación de OpenTelemetry `get_logger()` sobre la suite de la API. En esta rama se fijó temporalmente `fastapi==0.115.12` en `services/api/requirements.txt` y `services/gateway/requirements.txt`, a fin de comprobar compatibilidad en CI. **No considerar el ajuste resuelto hasta obtener pruebas completas en verde.** Revisar después actualización segura y coherente de FastAPI/OpenTelemetry como tarea técnica separada.
