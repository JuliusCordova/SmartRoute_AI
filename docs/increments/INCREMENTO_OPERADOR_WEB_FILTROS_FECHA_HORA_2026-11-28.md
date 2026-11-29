# Incremento independiente — Filtros de fecha y hora (Operador Web V2.1)

**Estado:** Desarrollo aislado en rama, pendiente validación CI y QA visual.  
**Aplicación:** únicamente `apps/operator-web`. **Sin cambios en Android, backend, Gateway, Firestore ni Cloud Run.**

## Objetivo
Filtrar **Dashboard**, **Pedidos** y **Rutas guardadas** por intervalo de **fecha y hora de registro**, con horario de Perú `America/Lima` (UTC-05). El usuario puede fijar «Desde» y «Hasta», inclusive a precisión de minutos, y limpiar el período. Incluye selector de período **Todas las fechas, Últimos 7, 15, 30 y 90 días, Personalizado**: al elegir un período rápido rellena ambos campos en hora Lima, desde las 00:00 del primer día hasta la hora actual del último día. La edición manual cambia a «Personalizado».

## Fuente de datos real
- **Pedidos:** `created_at` devuelto por `GET /api/v1/orders`.
- **Rutas optimizadas:** `created_at` devuelto por `GET /api/v1/optimized-routes`.
- El backend **no** provee en estas vistas una fecha de entrega prometida ni una fecha programada universal; no inventarlas. La fecha de creación de ruta no representa necesariamente su hora de salida.

## Reglas de aceptación
1. **Sin filtro:** mismas pantallas y datos de siempre.
2. Fechas/horas ingresadas como hora de Lima; las marcas ISO UTC se convierten correctamente.
3. «Desde» y «Hasta» inclusive al minuto; límites abiertos aceptados.
4. Intervalo inverso/incorrecto muestra error; no presenta registros ficticios.
5. Registros sin `created_at` válido se excluyen **solo cuando el filtro está activo** y aparece advertencia.
6. Se actualizan lista, contadores e indicadores del dashboard según registros obtenidos y en período.
7. **Si `next_cursor` supera el límite de páginas**, se muestra explícitamente que los datos son parciales. El filtro no se vende como búsqueda histórica completa del lado servidor.
8. Operaciones existentes (alta, optimización, guardado, asignación, navegación) no cambian de contrato ni de ruta API; el filtro **no cambia la selección de pedidos del planificador**.
9. Selector de períodos rápidos y autocompletado del rango sin alterar campos API. Responsive en móvil y teclado (labels, inputs `datetime-local`, botón Limpiar).
10. Unidad de pruebas sobre conversiones Lima/UTC, límites, intervalos abiertos, valores ausentes e inmutabilidad.

## Riesgo controlado
La interfaz actual recupera hasta 10 páginas de 50 registros por colección. Un filtro puramente frontend **no garantiza encontrar registros históricos fuera de las páginas recuperadas**. Se incorpora advertencia visible y no se crean métricas agregadas con aparente precisión cuando hay cobertura parcial. Para búsqueda completa de períodos extensos podría ser necesario otro incremento y aprobación explícita de backend.

## Gates antes de despliegue
- `npm test` y `npm run build`.
- GitHub Actions en PR.
- QA manual contra URL staging **etiquetada sin tráfico principal**, revisión de accesibilidad y regresión visual.
- Promoción al 100 % solo después de la comprobación de flujos existentes.

## QA en Cloud Run

- Build y deploy original V2.1 **PASS**, revisión `smartroute-web-staging-00021-jep` con **0 % del tráfico**; `/health` HTTP 200. El nuevo selector de períodos rápidos se añadió **después** de esa imagen, por lo que requiere construir nueva revisión.
- Login Google en URL etiquetada se habilitó por autorización explícita del dominio en Firebase. Captura del operador muestra `Failed to fetch`, compatible con la autorización CORS aún pendiente de comprobar. **Los contadores 0 no acreditan ausencia de pedidos ni rutas**.
- La web principal permanece en 100 % del tráfico mientras se prueba la versión.
