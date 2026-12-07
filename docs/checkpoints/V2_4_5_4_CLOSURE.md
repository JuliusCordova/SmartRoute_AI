# SmartRoute AI — Cierre V2.4.5.4
Fecha: 2026-12-06 (Lima; 2026-12-07 UTC).
Rama: feat/v245-adaptive-uncertainty.
Commit experimental: 14bd88c. Checkpoint anterior: af28fe08.
Dictamen: GO para reentrenamiento experimental V2.4.5.5; NO-GO para producción. No merge a main ni despliegue.

## Resultados y evidencias
- Motor: adaptive_uncertainty.py, enrich_uncertainty.py, evaluate_uncertainty.py en experiments/predictive_delivery. Ocho nuevas columnas; 44 → 52. Puntuaciones heurísticas, no probabilidades calibradas.
- SQA inicial [47712701756](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47712701756); regresión final [47715953293](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47715953293): 93 pruebas, 0 fallos, 0 errores, 0 omitidas en cada suite; evidencias y hashes de cuatro archivos fuente verificados. No sumar como 186 pruebas distintas.
- Seguridad [47715163999](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47715163999): WIF dedicado y lectura condicionada a tres objetos, sin claves persistentes. Lecturas autorizadas y hashes OK; tres accesos prohibidos denegados; listado HTTP 403; cinco permisos adicionales consultados y ninguno concedido. No constituye auditoría exhaustiva IAM.
- Evaluación oficial [47715953278](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47715953278): PASS, 17 archivos de evidencia verificados por SHA256 más manifiesto; tres archivos fuente verificados. Particiones disjuntas por run y plantilla; test reservado y breakdown no utilizados en esta etapa.

| Métrica | Train | Calibration |
|---|---:|---:|
| Observaciones | 192509 | 81056 |
| Rutas simuladas | 4563 | 1990 |
| Plantillas | 52 | 23 |
| Instantes de ruta | 59029 | 25694 |
| WARMUP | 22815 | 9950 |
| SUFFICIENT | 156038 | 65773 |
| PARTIAL | 5369 | 2117 |
| INSUFFICIENT | 8287 | 3216 |
| Review rate | 0.18945088281586836 | 0.1885486577181208 |
| Telemetry uncertainty | 0.04600488101067179 | 0.042533997371247814 |
| Operational uncertainty | 0.09110569722281384 | 0.09289873667587842 |
| Order uncertainty | 0 | 0 |
| Evidence completeness | 0.9542964739221714 | 0.9548557553176248 |
| Combined uncertainty | 0.125014174082684 | 0.1243704232167538 |
| Enrichment seconds (CI) | 0.495 | 0.1949 |

Total: 273565 observaciones, 6553 rutas, 75 plantillas, 84723 instantes. Originales preservados; consistencia de variables de ruta validada. En gps_loss, combined uncertainty 0.5496608141 / 0.5502856018 y review rate 0.8431215206 / 0.8460654062. Diferencia de medias combined global 0.0006437509. Son indicadores descriptivos ponderados por observación, no prueba de generalización. El riesgo de retraso y la incertidumbre de evidencia son conceptos distintos.

## Preservación en GCP
Ruta privada de trabajo: gs://proyectopersonal-480420-dataops-artifacts/smartroute/ml/baselines/v2.4.5.4/
Inventario final: 49 objetos, 32.82 MiB.
- development/: 3 objetos
- ci/47712701756/: 4 objetos
- ci/47715953293/: 4 objetos
- security/47715163999/: 7 objetos
- evaluation/47715953278/: 18 objetos
- enriched/: 12 objetos
- SHA256SUMS: 1 manifiesto maestro

SHA256 maestro: 077be388186c7bbf85f418a1cccc034495103200fa22bee569a6170342e0c048
Verificación final independiente desde GCP: manifiesto OK, 48/48 objetos listados en manifiesto OK, inventario exacto de 49 objetos OK. Evidencia terminal local: baseline_final_verification.log. Resultado comunicado por el operador de Cloud Shell; no auditoría independiente de permisos efectivos.
Hashes de datos:
- development/train.parquet: ea7679603bcec15f639524838bb52d3ad9ee3d358a3f93c50c33d444e7a19c53
- development/calibration.parquet: c030b41776b2975cfb86ea357b7c51b05c726d969271005b9a2b883d7c8a1010
- enriched/train_enriched.parquet: a1bf1e13f31ecf2702279d80bb9fc48367a2171e78a89867d851b4dedf80015f
- enriched/calibration_enriched.parquet: 162e7470f36badb5482a8bd59753ca9eb2d82d46540daa3ac569c9c8066e4037

Los Parquet enriquecidos fueron reproducidos localmente para preservación, no como nueva evaluación oficial. CI Python 3.12.16; reproducción 3.12.3; seis dependencias alineadas (numpy 2.4.6, pandas 2.3.3, pyarrow 23.0.1, python-dateutil 4.0.0, pytz 2026.6, tzdata 2026.6). Originales iguales exactamente, conteos de estados iguales, medias y métricas de escenario dentro de tolerancia absoluta 1e-12, consistencia de ruta y tasas review/warmup OK. No identidad binaria demostrada con Parquet temporales de CI, que no se conservaron. No se publicaron estos datasets en GitHub. No ampliación de IAM para preservar: se utilizó identidad autorizada de Cloud Shell.

## Cierre de actividades
17.1–17.10 completas según evidencias previas; 17.11 completa con verificación final; 17.12 documentada con este cierre. Alcance de ingeniería V2.4.5.4: 12/12 (100%), condicionado a registro exitoso de este documento. No equivale a madurez productiva ni a mejora predictiva demostrada.

## Limitaciones y siguiente etapa
- Order uncertainty cero en desarrollo: probar entradas degradadas y faltantes sin usar test reservado para ajuste.
- WARMUP puede ocultar insuficiencia operativa parcial; revisar política antes de congelar estrategia.
- Escenarios sintéticos; falta validación real. La tasa de revisión por observación no equivale a carga humana por ruta.
- Comparación train/calibration descriptiva; no establecer criterios retrospectivos de estabilidad.
- V2.4.5.5: congelar protocolo comparativo, variables permitidas y prevención de leakage; comparar baseline y enriquecimientos con mismas poblaciones y métricas; entrenar y calibrar exclusivamente con desarrollo; mantener test y breakdown reservados hasta congelar estrategia; evaluar AP, alert budget, early recall, lead time, MAE, sesgo, cobertura y ancho de intervalos. Referencia V2.4.4: XGB AP 0.950220, early recall 0.854758 con budget 0.4, MAE completion 5.225495, service 1.826376; GPS loss AP 0.546230; breakdown MAE 13.192173, bias -9.461753, coverage 0.563973. Comparación válida solo bajo poblaciones y protocolo equivalentes.
- Definir acceso CI de mínimo privilegio a los nuevos objetos requeridos; no reutilizar permisos amplios ni publicar datos/modelos privados.
- Evaluaciones oficiales exclusivamente GitHub Actions; Cloud Shell para orquestación, reproducción y preservación.
- V2.5 shadow y V3.0 arquitectura agéntica permanecen futuras.
- Limpieza opcional del entorno virtual temporal de 315 MB después de sincronizar y verificar cierre; no realizada en este registro.

## Reanudación
Sincronizar rama experimental con git pull --ff-only origin feat/v245-adaptive-uncertainty desde árbol limpio. Comenzar paso 18.1: diseño y congelación del protocolo de reentrenamiento comparativo. No repetir pruebas ni preservación ya aprobadas sin causa.
