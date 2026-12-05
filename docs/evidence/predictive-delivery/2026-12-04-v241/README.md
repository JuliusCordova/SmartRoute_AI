# Evidencia experimental — SmartRoute AI V2.4.1 RC2
Fecha: 2026-12-04 (Lima; logs UTC 2026-12-05). Estado: entrenamiento y evaluación offline exitosos; no aprobado para producción.

## Trazabilidad
- Rama: experiment/v23-predictive-delivery
- Commit entrenado: [cdcaa15](https://github.com/JuliusCordova/SmartRoute_AI/commit/cdcaa157185443ca2ddd29eb5a3e6034c90fabe9)
- [GitHub Actions 47456154806](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47456154806), job 145470008520; 6 pruebas aprobadas.
- [Resultados, notebook y modelos](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47456154806/artifacts/15904508747), 5,801,138 bytes, expira 2026-12-19 UTC.
- [Dataset](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47456154806/artifacts/15904647947), 27,592,648 bytes, expira 2026-12-12 UTC.
- CSV adjuntos extraídos de logs, precisión de seis decimales: 50 filas de métricas, 40 de presupuestos agregados y 9 de TreeSHAP. No equivalen a copias de los ZIP ni incluyen modelos binarios.
- Ejecuciones anteriores: [1,000 simulaciones](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47453429300), [10,000](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47454597977), [fallo de compatibilidad SHAP](https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47455563193). RC2 utiliza TreeSHAP nativo y prueba de aditividad.

## Diseño y alcance
10,000 ejecuciones de 30 plantillas ficticias de cinco paradas, semilla 42; 50,000 entregas simuladas por diseño. Separación por plantilla de ruta en entrenamiento, calibración y prueba. Averías excluidas de entrenamiento/calibración. 64,065 observaciones de prueba en escenarios conocidos y 16,334 en averías. Prevalencia tardía por observación 41.31% y 96.00%, respectivamente. No son 80,399 pedidos independientes. No se usaron rutas reales del piloto ni se escribió en Firestore.

## Comparación principal (umbral 0.7)
| Modelo | AP | Brier | Precisión alerta | Recall observación | Anticipación mediana (min) |
|---|---:|---:|---:|---:|---:|
| ETA | .629810 | .247101 | .617840 | .769469 | 32.800437 |
| Logística | .890840 | .113561 | .882693 | .646552 | 25.592200 |
| RF | .920338 | .100202 | .909944 | .681882 | 23.018711 |
| XGBoost | .920930 | .099913 | .902243 | .692953 | 24.217154 |
| Híbrido | .920948 | .099902 | .902075 | .693369 | 24.217154 |

Híbrido frente a XGBoost: +0.0018 puntos porcentuales AP, Brier -0.000011, sin mejora de anticipación. No se ha calculado significancia estadística: no hay evidencia de una mejora material. ETA es un score heurístico no calibrado. La anticipación de la métrica original se calcula entre tardíos detectados, con valores negativos truncados a cero; no debe confundirse con detección antes del vencimiento.

## Presupuesto de alertas
Umbrales ajustados en calibración por máximo score de pedido; presupuestos objetivos 20/30/40/50%, tasas realizadas pueden variar. Comparación al objetivo 30%, escenarios conocidos:
| Modelo | Tasa alertados | Precisión pedido | Recall temprano | Falsas alertas entre puntuales | Mediana anticipación temprana (min) |
|---|---:|---:|---:|---:|---:|
| ETA | 25.74% | 54.90% | 52.00% | 15.88% | 34.76 |
| Logística | 29.06% | 79.30% | 83.13% | 8.23% | 23.58 |
| RF | 29.44% | 88.06% | 94.40% | 4.81% | 16.60 |
| XGBoost | 29.33% | 88.57% | 94.08% | 4.59% | 16.17 |
| Híbrido | 29.38% | 88.47% | 94.14% | 4.63% | 16.21 |

Al 20% XGBoost y el híbrido logran precisión por pedido 100% pero solo 12.68% y 12.17% de recall temprano. El 30% es un candidato para explorar, no una política aprobada. En averías con umbral .7 ETA anticipa 34.46 min frente a 13.05 de XGBoost e híbrido; prevalencia muy alta limita utilidad de AP. Con umbrales aprendidos al presupuesto 30%, la tasa de alertas XGBoost en averías sube a 78.84%; no es un límite operativo garantizado.

## Explicabilidad
TreeSHAP exacto nativo sobre muestra de hasta 1,000 observaciones conocidas de prueba. Mayor contribución absoluta media: tiempo al compromiso 1.903009, tiempo planificado pendiente .823546, distancia .541383, paradas .461207. Explica margen bruto XGBoost, no probabilidad calibrada, causalidad ni motor híbrido.

## Decisión de arquitectura propuesta (no desplegada)
Mantener XGBoost como candidato probabilístico y ETA como señal determinística independiente de contingencias. Evaluar políticas de alerta diferenciadas antes de fusionarlas. RF permanece candidato comparable. Operador aprueba acciones; Gemini podría explicar y recomendar, OR-Tools replanificar en fases futuras. Sin replanificación automática.
```mermaid
flowchart TD
  A[Telemetría y pedidos] --> B[XGBoost: riesgo]
  A --> C[ETA: advertencia temprana]
  B --> D[Política de alertas]
  C --> D
  D --> E[Operador]
  D -. Futuro .-> F[Gemini: explicación]
  E -. Futuro .-> G[OR-Tools: replanificación aprobada]
```

## Limitaciones y próximos criterios
Simulador sintético de geometría recta y compromisos generados, no evidencia de precisión real. Reutilización del conjunto de prueba para exploración; requiere nuevas plantillas independientes y telemetría real. Calibración y selección de umbrales comparten grupos. Revisar pérdida de GPS, incertidumbre, presupuesto real de alertas, evaluación con rutas del piloto y validación temporal antes de promover. No se modifica V2.2 ni se despliega ningún servicio.
