# SmartRoute AI — Punto de control versión 2
Fecha: 2026-12-05 (Lima). Línea base de continuidad; diseño propuesto, no autorización de despliegue.
Rama: experiment/v23-predictive-delivery. Referencia: 9e3ffbb2963616be2d734903f6ca9490b4a31ddf.

## Línea base protegida
V2.2 conserva API FastAPI, gateway, operador React, Android repartidor, web cliente, Firestore y optimización OR-Tools/ORS; tablero de eficiencia, ranking y filtros. Operador: https://smartroute-web-v22-913797829604.us-central1.run.app (última revisión registrada 00001-58q; disponibilidad no comprobada hoy). No merge a main, cambios Cloud Run ni escrituras Firestore en este checkpoint.

## Estado del laboratorio
| Versión | Estado |
|---|---|
| V2.3 | Simulador GPS offline, 30 plantillas ficticias, ocho escenarios |
| V2.4 | Clasificación predictiva entrenada |
| V2.4.1 | Híbrido y TreeSHAP evaluados y documentados |
| V2.4.2 | Inicio/fin por pedido, objetivo de retraso al completar, 7 pruebas aprobadas |
| V2.4.3 | Regresión de tiempo restante y duración previa a atención, 8 pruebas aprobadas |
| V2.4.4 | Adaptador sintético publicado, extracción Firestore y verificación pendientes |
| V2.5 | Monitoreo online propuesto |
| V3.0 | Arquitectura agéntica Gemini propuesta |

Evidencias: [V2.4.1](../evidence/predictive-delivery/2026-12-04-v241/README.md), [V2.4.3](../evidence/predictive-delivery/2026-12-04-v243/README.md), [V2.4.4](../evidence/predictive-delivery/V244_PILOT_IMPORT.md).
Runs: [V2.4.2](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47459270218), [V2.4.3](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47459845229).
XGBoost AP 0.921995; presupuesto objetivo 40%: recall temprano 0.909091, falsas alertas entre puntuales 0.126714, anticipación mediana 25.279597 min. Regresión MAE 4.175749 min restante y 1.771729 min atención en escenarios conocidos; averías MAE restante 13.463733 min y sesgo -10.750728 min. Híbrido sin mejora material observada. Resultados exclusivamente sintéticos; no validez real ni comparación directa de objetivos llegada/finalización. Binarios y datasets de Actions tienen retención temporal.

## Arquitectura evolutiva propuesta
Mantener backend operativo como autoridad de transacciones, estados y asignación. Añadir servicios Cloud Run independientes smartroute-predictive-v25 y smartroute-agent-v30; procesamiento de eventos y políticas como módulos internos inicialmente. XGBoost/RF predicen, ETA aporta señal independiente, OR-Tools optimiza, Gemini/ADK interpreta y propone, operador aprueba, backend ejecuta y audita. Sin escritura directa del agente en Firestore. Feature flags, contratos versionados, compatibilidad, regresión.

```mermaid
flowchart TD
  O[Operador React] --> G[Gateway]
  A[Android] --> G
  C[Web cliente] --> G
  G --> B[Backend operativo]
  B --> F[Firestore]
  B --> R[OR-Tools]
  G --> P[Predictive Engine V2.5]
  F --> E[Procesador eventos]
  E --> P
  P --> D[Predicciones y alertas]
  G --> L[Gemini ADK V3.0]
  D --> L
  L --> T[Políticas y herramientas]
  T --> R
  L --> H[Aprobación operador]
  H --> B
```

| Componente | Cambio propuesto |
|---|---|
| Backend | Extensión de contratos y eventos, conservar transacciones |
| Gateway | Endpoints predictivos/agénticos con roles |
| Operador | Módulos Predictivo y AI Copilot, mantener estilo y funcionalidades |
| Android | Verificar eventos existentes; registrar inicio y fin individual si faltan |
| Web cliente | Sin cambios iniciales |
| Firestore | Colecciones independientes, sin migración masiva |
| OR-Tools | Simulación de replanificación, no ejecutar sin aprobación |

Colecciones propuestas: driver_location_history, delivery_events, delivery_predictions, predictive_alerts, agent_recommendations, replanning_proposals, agent_decision_audit. Validar esquema, IAM, retención e idempotencia antes de implementar.
Frontend predictivo: pedidos monitoreados, riesgo por pedido, fin estimado, plazo, alertas y filtros; Copilot: diagnóstico, alternativas, restricciones y aprobación. Datos de prototipos ilustrativos, no producción.
Android: eventos inicio/fin y hora comprometida, preferir reutilizar controles existentes. Web cliente intacta.
GCP: Cloud Run, Vertex AI Gemini, ADK, Firestore, Pub/Sub, BigQuery, Logging/Monitoring; MCP/A2A solo si justificado. Agent contracts, HITL, auditoría.

## Roadmap y gates
| Fase | Alcance |
|---|---|
| V2.4.4 | Exportación autorizada solo lectura de lote sintético, prueba agrupada independiente, geometría estimada inicialmente |
| V2.5.1 | Assessment de código, histórico GPS y eventos temporales Android si faltan |
| V2.5.2 | Servicio predictivo aislado, inferencia y reglas |
| V2.5.3 | Gateway y módulo predictivo operador |
| V3.0.1 | Agente consultivo, diagnóstico, herramientas predictivas |
| V3.0.2 | Simulación de alternativas OR-Tools, comparación en UI |
| V3.0.3 | Aprobación humana, ejecución transaccional, actualización Android y auditoría |

Siguiente acción: cerrar V2.4.4 con exportación en Cloud Shell y validar adaptador. Antes de modificar backend/frontend, inspeccionar código y contratos, definir SDD y pruebas de regresión. No promoción sin validación independiente, evaluación de latencia, incertidumbre, seguridad y compatibilidad. No afirmar cambios exactos sin assessment; no se han implementado extensiones V2.5/V3.0.
