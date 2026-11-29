# Evidencia Android V2 — dispositivo físico (28/11/2026)

**Estado:** CAPTURAS RECIBIDAS Y PREPARADAS PARA INGESTA; archivo JPG binario **pendiente de incorporación a GitHub**.  
**Procedencia:** diez JPG aportados por el operador en conversación, correspondientes a pruebas de SmartRoute AI Android V2 en teléfono físico.  
**Ámbito:** staging y pedidos/rutas sintéticos; no representa una ejecución de entregas comerciales.

## Evidencia visible

| Aspecto | Observación de capturas | Nivel |
| --- | --- | --- |
| Comienzo de ruta | Diálogo de confirmación de transición PLANIFICADA → EN CURSO de ruta `16925a97…`, dos paradas | Visible |
| Ruta activa | Estado EN CURSO y progreso inicial 0/2; distancia **12,5 km** y tiempo **21 min**, indicados expresamente como **estimados** | Visible |
| Consentimiento GPS | Diálogo Android de ubicación precisa/aproximada; acceso mientras app en uso | Visible |
| Estado GPS | Pantallas «Ubicación en pausa» y posteriormente «Ubicación compartida», con botón «Detener GPS» | Visible en UI, persistencia remota no verificada |
| Mapa de ruta | OpenStreetMap, dos paradas y depósito; línea entre puntos sin afirmar trazado vial exacto | Visible |
| Entrega #1 | Pedido de primera parada mostrado como «Entregado»; ruta al 50 %, **1/2 paradas atendidas** | Visible |
| Entrega #2 | Segunda parada aparece «En camino» con acción «Marcar como entregado» | Visible, resultado aún no acreditado |
| Navegación externa | Google Maps muestra una navegación independiente **36 min / 17 km** en la captura | Visible, no comparable sin alinear origen/destino/hora |
| Finalización de ruta | Ninguna captura adjunta acredita 2/2 y estado COMPLETED de esta nueva ruta | **Pendiente** |

## Registro de archivos

Los diez archivos JPG originales han sido agrupados en el paquete de traspaso `SmartRoute_Android_V2_evidencia_movil_20261128.zip`, con un `README.md` de inventario, nombres normalizados y hashes SHA-256 individuales.

**Directorio de destino propuesto:** `docs/evidence/android/device_2026-11-28/`.

La preparación del paquete **no equivale a un push de imágenes binarias**. Solo cuando se incorporen en una confirmación Git se actualizará esta sección como «binarios versionados».

## Seguridad y límites

- Los JPG pueden contener ubicaciones precisas y códigos/identificadores de pedidos. Antes de exponerlos en repositorios públicos, confirmar que son datos sintéticos o sanitizarlos.
- La pantalla de «Ubicación compartida» indica un estado de cliente, no prueba por sí sola la recepción de coordenadas por la API ni su persistencia en Firestore.
- Los **12,5 km / 21 min** de SmartRoute y **17 km / 36 min** de Google Maps aparecen en contextos diferentes. No inferir superioridad ni ahorro.
- No declarar la nueva ruta completada sin evidencia final del backend y/o una captura concluyente.
- Las capturas constituyen evidencia visual de funcionamiento, no certificación de producción.

## Referencias

- [Cierre técnico Fase 1](../final/CIERRE_TECNICO_FASE1_STAGING_2026-11-28.md)
- [Release Android V2 RC1](ANDROID_V2_RELEASE_RC1_2026-11-28.md)
- [E2E anterior en emulador](ANDROID_V2_E2E_EMULADOR_2026-11-28.md)
