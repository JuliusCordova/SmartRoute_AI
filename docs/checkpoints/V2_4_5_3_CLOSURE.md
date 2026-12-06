# SmartRoute AI — Cierre V2.4.5.3
Fecha: 5 diciembre 2026 (Lima; CI 6 diciembre UTC).
GO de ingeniería experimental, NO GO productivo.

## Arquitectura y contrato
Motor causal heurístico separado de V2.2. Reconstruye servicio actual con stops_remaining=0 por run_id y snapshot_at, exige parada única y contexto consistente, rechaza duplicados. Conserva datos originales.
Variables de ruta: current_planned_service_min (auxiliar), gps_degradation_score, gps_observation_unknown, mobility_degradation_score, abnormal_stationary_score, service_overrun_score, operational_anomaly_score, contingency_unknown. Variables de pedido: schedule_slack_min, delay_pressure_score.
Configuración congelada: reference_speed_kmh=13.2193; gps_age_scale_min=5; stationary_scale_min=5; service_overrun_scale_min=10; delay_scale_min=25; slack_scale_min=25; warmup_min=5; max_gps_age_min=1.
Scores heurísticos [0,1], no probabilidades. GPS separado de anomalía operativa; NaN condicional no equivale a cero.

## Evidencias reportadas
- Motor commit 50a5d42; workflow commit 3973fb0; rama feat/v245-operational-contingency.
- 49 pruebas aprobadas localmente (1.50 s) y CI (0.89 s); 17 GPS, 18 núcleo, 14 integración. Invariancia ante etiquetas y snapshots futuros, aislamiento, preservación, contratos y contexto.
- Train: 192509 observaciones, 4563 rutas, 52 plantillas, 59029 instantes, 2.128 s.
- Calibración: 81056 observaciones, 1990 rutas, 23 plantillas, 25694 instantes, 1.333 s. Plantillas y rutas disjuntas; sin breakdown.
- Anomalía promedio train/cal: normal .1226/.1291; tráfico severo .5098/.5067; cliente no disponible .5342/.5527; retraso acumulado .4927/.5138; desvío .3516/.3712; moderado .2778/.2828; GPS loss .1129/.1257. Contexto insuficiente 9.6088%/9.473%. Diferencias descriptivas, no prueba estadística ni métrica predictiva.
- CI: https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47600759573 (28 s), artefacto 15966487511, 22642497 bytes. 432616 observaciones, 10000 rutas, 34→44 columnas, 10 nuevas, sin pérdida. 32 candidatas incluyendo auxiliar constante. Todos los controles PASS.
- Origen CI 47596174312; SHA256 origen 0451bce1f66fcbe64941a0e2858c476d82bfe29652f566384822624022af1196.
- SHA256 salida 496e9634d859b534e8f41bd1edb83570e45dbde54959c424c9b72866243b2343.
- Respaldo gs://proyectopersonal-480420-dataops-artifacts/smartroute/ml/baselines/v2.4.5.3/ : 25.16 MiB, 8 archivos y manifiesto SHA256SUMS idéntico local/remoto; 8/8 hashes remotos verificados.
- Archivos: contingency-tests.xml y results_v2453/{code_SHA256SUMS,enriched_SHA256SUMS,environment.txt,git_commit.txt,snapshots_contingency.parquet,source_SHA256SUMS,validation.json} bajo predictive-contingency-v2453/.
- Local: ~/SmartRoute_ML_Baselines/v2.4.5.3/ (incluye remote_verification.log).

## Limitaciones
Sin mejora predictiva demostrada ni detección de averías validada. Scores no calibrados, medias descriptivas sin umbrales previos. Holgura usa plan, no ETA; servicio actual requiere contexto completo de pedidos. Referencia planificada constante en dataset sintético. Desconocimiento y no aplicabilidad deben distinguirse al interpretar. Advertencias de obsolescencia Node en Actions; dependencias directas fijadas, transitivas no completamente bloqueadas. No se inspeccionaron nuevas estadísticas reservadas para ajuste; procesamiento completo fue determinista con configuración congelada. No afirmar reserva completamente ciega dado análisis agregado previo de telemetría. Pruebas de causalidad no sustituyen auditoría integral ni validación de disponibilidad real de eventos.

## Reanudación después de clase
1. Sincronizar en Cloud Shell: cd ~/SmartRoute_AI_Predictive; git pull --ff-only origin feat/v245-operational-contingency; git status --short; git log -1 --oneline.
2. Crear rama independiente para V2.4.5.4 desde cierre sincronizado; verificar manifiesto congelado de V2.4.4 y SHA256 del nuevo parquet; aislar físicamente train/cal antes de diseñar incertidumbre adaptativa. No usar test ni breakdown reservado para ajustar. No modificar original ~/SmartRoute_AI ni V2.2, Firestore o main.
3. Diseñar incertidumbre adaptativa separando calidad GPS, evidencia operativa insuficiente, estados no aplicables e incertidumbre predictiva; pruebas causales y evaluación en desarrollo. No confundir heurística con intervalo calibrado.
4. V2.4.5.5: reentrenamiento comparativo y evaluación final congelada; V2.5 microservicio shadow; V3.0 agente consultivo con aprobación humana.

Cierre de las 12 actividades de ingeniería de V2.4.5.3 sujeto a publicación de este documento. No implica aprobación de precisión ni producción.
