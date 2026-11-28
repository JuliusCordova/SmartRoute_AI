# Fase 2 — Mejora propuesta: Driver Intelligence

**Estado:** Backlog / propuesta futura. No implementada ni validada.  
**Proyecto:** SmartRoute AI — UPN Capstone  
**Fecha de registro:** 2026-11-28

## Objetivo

Aplicar Machine Learning sobre el historial de entregas para identificar **competencias operativas de los repartidores** y recomendar al operador quién tiene mejores condiciones para ejecutar cada tipo de ruta. Es una herramienta de apoyo a la asignación y desarrollo de competencias, no un mecanismo de sanción ni de decisiones laborales automáticas.

## Indicadores a evaluar

- Efectividad de entregas completadas.
- Puntualidad frente a un compromiso verificable.
- Productividad: entregas por hora efectiva.
- Eficiencia: duración real frente a la prevista.
- Incidencias, diferenciando causas externas y atribuibles.
- Experiencia territorial y por tipo de ruta.

Los indicadores deberán ajustarse por distancia, congestión, dificultad, densidad de paradas, zona, horario y volumen de observaciones para evitar comparaciones injustas.

## Modelos candidatos

1. **Clustering** (K-Means o HDBSCAN): perfiles operativos y fortalezas por tipo de ruta, si existe historial suficiente.
2. **Predicción supervisada** (p. ej., XGBoost): probabilidad contextual de completar una ruta dentro del plazo, según datos históricos representativos.
3. **Recomendación con OR-Tools**: combinar predicciones con disponibilidad y restricciones de asignación, con explicaciones y decisión final del operador.

## Arquitectura conceptual

Firestore (rutas, entregas, tiempos e incidencias) → dataset analítico (BigQuery, sujeto a evaluación) → ingeniería de variables y ML → servicio de recomendaciones → panel de operador → asignación supervisada compatible con OR-Tools.

## Prerrequisitos y validación futura

- Auditar si Firestore almacena tiempos **reales**, incidencias y resultados suficientes. Las estimaciones de rutas no son etiquetas reales.
- Establecer controles de privacidad, minimización, acceso y retención de información de repartidores.
- Comparar ML con reglas simples y hacer validación temporal, evaluación por zonas y revisión de sesgos.
- No usar perfiles o rankings para despidos, sanciones ni evaluaciones automáticas de personal.
- No incorporar esta mejora a los compromisos ni al porcentaje de avance de la Fase 1.

**Decisión de alcance:** registrar exclusivamente como **mejora de Fase 2**; no desarrollar en el MVP actual.
