# SmartRoute AI — Cierre V2.4.5.5

Fecha de evidencia: 2026-12-07 UTC.
Rama: feat/v245-final-retraining.
Alcance: cierre de experimentación ML, no aprobación productiva.
Plan reducido: docs/checkpoints/V2_4_5_5_SCOPE_DECISION.md.

## Dictamen
GO condicionado para integración V2.5 en modo Shadow; NO-GO para producción, acciones autónomas o ETA confiable ante averías. Cinco de ocho objetivos predictivos alcanzados. Tres incumplidos quedan registrados, no se cambian retrospectivamente los criterios ni se abre V2.4.5.6. Resultados exclusivamente sintéticos. La aprobación de integración es una recomendación técnica pendiente de validación de interfaces, calidad de datos reales y supervisión.

## Evidencias oficiales
- Entrenamiento inicial: https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47745019068
- Entrenamiento definitivo: https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47746789407, commit 888f71474b680a3ba259e741b10f5e09d2fc85e3, intento 1. Duración job 5m10s. 12 modelos (2 variantes, 2 algoritmos, 3 objetivos), 192509 observaciones train, 81056 calibration. M0 12 predictores, M3 37. 93 pruebas SQA de ingeniería de variables, sin fallos reportados; no constituyen cobertura exhaustiva del nuevo código de inferencia.
- Congelación: c22928d, experiments/predictive_delivery/frozen_models_v2455.json, SHA256 d27c8637de3f09f7beff39b33bf28d048ab666137ac6fb4278f3afe2d198fad6.
- Evaluación final: https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47749723949, commit 17b6246. 84016 observaciones ordinarias, 20579 breakdown, 12500 pedidos, 2500 rutas, 25 plantillas reservadas. 12 binarios verificados antes de deserializar. Sin fit, recalibración ni ajuste de umbrales. Fuente SHA256 496e9634d859b534e8f41bd1edb83570e45dbde54959c424c9b72866243b2343; split SHA256 42fe334ade71cfec6a7f5f2e67e872a2bb847cbec1d174c427c0def5b8e188ff. Particiones congeladas V2.4.4; control M0 reproduce métricas de referencia a precisión reportada.

## Resultados finales
| Indicador | M0 XGB | M3 XGB | Objetivo congelado | Resultado |
|---|---:|---:|---:|---|
| AP test | 0.950219957 | 0.953605972 | >=0.950220 | PASS |
| Early recall test | 0.854758346 | 0.856502242 | >=0.854758 | PASS |
| MAE ETA test (min) | 5.225495165 | 5.003799128 | <=5.225495 | PASS |
| MAE servicio test (min) | 1.826375745 | 1.825905425 | <=1.826376 | PASS |
| AP GPS loss | 0.546229767 | 0.549843867 | >0.546230 | PASS |
| MAE ETA breakdown (min) | 13.192173160 | 12.307250790 | <=10 | FAIL |
| Sesgo absoluto ETA breakdown (min) | 9.461752868 | 7.141219750 | <=5 | FAIL |
| Cobertura ETA breakdown | 0.563972982 | 0.598474173 | >=0.85 | FAIL |

Test ordinario M3: precisión por pedido 0.933316807 vs 0.923551171, tasa alertas 0.378424015 vs 0.380393996, falsas alertas 0.040475474 vs 0.046644598, anticipación mediana 24.124364 vs 22.855420 min, Brier 0.099327669 vs 0.102881737. Umbral M3 XGB 0.8622970581054688, presupuesto calibrado 0.4 (no garantía de tasa en otros escenarios). RF M3 early recall ordinario 0.877179870, alternativo congelado, no se cambia selección tras observar test.

GPS loss: MAE ETA 3.718446785 vs 4.282670027 (-13.17%); precisión por pedido 0.885714286 vs 0.674157304, early recall igual 0.621621622, anticipación mediana baja de 15.246990 a 6.723062 min. No presentar como mejora uniforme.
ETA ordinario: reducción MAE 4.24%, cobertura 0.903696915 vs 0.903923062, ancho nominal 24.099756 vs 25.111666 min. Breakdown: sesgo M3 -7.141220 min (subestimación), cobertura insuficiente, tasa alertas 0.793478261. Prevalencia de retraso breakdown 0.936294281; AP alta no implica ETA confiable. Servicio: mejora ordinaria marginal, cobertura 0.889179211 vs 0.891831110; tarea definida solo para snapshots anteriores al inicio del servicio. Intervalos empíricos, no garantía conformal ni cobertura real. No inferir significancia estadística o generalización a partir de métricas agregadas.

## Modelos congelados
- late_M3_xgboost.joblib: 8fb2d5862318290a70da0befbbd9747c3ffdea320478676c301025ac86ecc0df
- completion_remaining_min_M3_xgboost.joblib: e132b582e45accd80941680d06f63e7f6fc60f0c3886bed5984efbc3e7f626cc
- service_duration_min_M3_xgboost.joblib: 93630d375f6540552152223886cd134474d1edd2fca214bf6d5c4c1439fe754f
- alternativa late_M3_random_forest.joblib: fca6faa99c6c1a90b3d59eedb539c89bb3b39d776a52bffaf2c2bee5a0356dbc
Todos los hashes restantes en contrato congelado. 7/12 binarios idénticos entre entrenamiento inicial y definitivo; 5 diferentes, métricas agregadas prácticamente iguales, sin demostrar equivalencia por observación ni causa de diferencias. Referencia única oficial: run 47746789407.

## Preservación privada
Bajo gs://proyectopersonal-480420-dataops-artifacts/smartroute/ml/baselines/v2.4.5.5/:
- models/47746789407/1/: 12 binarios, 13 archivos evidencia y manifiesto (26 objetos), 223.03 MiB. SHA256 del manifiesto 2f4792229ac508c4be068bb9adf032d04bb8d92f7e1465a106219bf852ed248f.
- evaluation/47749723949/: 9 archivos evidencia y manifiesto (10 objetos), 43.14 KiB. SHA256 del manifiesto c00d33c1a63070131ed756ef511b06dc2aeabe444eb172ca93404440af2ec1c9.
Verificación por streaming SHA256 e inventarios exactos de ambos conjuntos confirmados mediante salida del operador Cloud Shell. Total 36 objetos oficiales; no afirmación de inventario global de otros intentos. Evaluación final archivada por identidad autorizada de Cloud Shell, no por evaluador CI. Sin binarios ni datasets publicados en GitHub.

## Seguridad y deuda técnica
WIF independiente trainer (lectura exacta de dos parquet de desarrollo y creación restringida de objetos bajo models/) y evaluator (lectura de fuente completa V2.4.5.3, manifiesto y prefijo del run congelado). IAM no filtra filas: separación reservada en código y verificación de plantillas. Restricción de repo/owner/branch/event/workflow en proveedores. Pruebas negativas trainer dos objetos y listado HTTP403; evaluator listado denegado. No auditoría exhaustiva IAM. Workflow de entrenamiento desactivado; run adicional 47748457678 cancelado confirmado. Fallo de copia run 47745983557 corregido mediante API create-only con precondición generación 0; fallo checkout 47749242088 corregido fetch-depth 0 antes de inferencia. Advertencia Node 20 pendiente. Recomendación postcierre: desactivar workflow final y retirar acceso experimental no necesario tras verificar conservación; no ejecutado en este documento. No cambios a main ni servicios V2.2, no despliegue.

## V2.5 — Alcance mínimo propuesto
1. Contrato de inferencia con predictores congelados, validación causal y paridad offline/online; carga privada verificada por hash, dependencias compatibles.
2. Shadow: registrar riesgo, ETA, duración de servicio cuando aplique, intervalo empírico y estado de evidencia, sin cambiar rutas, alertas reales ni decisiones automáticas.
3. Contingencias: GPS degradado mostrar incertidumbre y revisión; avería confirmada suprimir ETA confiable y solicitar revisión. Si no hay señal de avería verificable no afirmar detección automática. No usar etiqueta scenario sintética como predictor disponible en producción.
4. Validar integración en staging, latencia, calidad de datos, manejo de faltantes y no regresión de funcionalidades existentes, antes de visualizar como recomendación operativa. V3.0 futuro: agente consultivo con herramientas y aprobación humana.
No más optimización ML en esta etapa. No aprobación de producción.

## Cierre
18.1 reentrenamiento completo; 18.2 evaluación comparativa completa; 18.3 selección/calibración y congelación completas; 18.4 preservación y documentación completas al publicar este registro. Avance de alcance experimental 4/4 (100%), cumplimiento objetivos 5/8 (62.5%). Siguiente paso: V2.5 integración Shadow, no reentrenamiento.
