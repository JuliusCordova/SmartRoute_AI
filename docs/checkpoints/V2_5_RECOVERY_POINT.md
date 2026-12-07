# SmartRoute AI — Punto de recuperación V2.5

Fecha: 6 de diciembre de 2026 (Lima); 7 de diciembre UTC.
Estado: pausa voluntaria tras cierre experimental V2.4.5.5.
Rama: feat/v245-final-retraining.
Último commit funcional de evaluación: 17b6246.
Commit de cierre sincronizado por el operador: 70bb53909a661b50cd12373d6dc8e8546f2e7957.
Documento de referencia: [V2_4_5_5_CLOSURE.md](V2_4_5_5_CLOSURE.md).

## Estado confirmado
- V2.4.5.5: alcance experimental 100% cerrado; 5/8 objetivos predictivos cumplidos.
- Entrenamiento oficial 47746789407; evaluación reservada 47749723949 exitosa.
- 12 modelos congelados, 104595 observaciones reservadas, 12500 pedidos, 2500 rutas simuladas.
- 36 objetos oficiales preservados y verificados mediante SHA256 en GCS.
- Workflow predictive-retraining-v2455.yml desactivado anteriormente.
- Workflow predictive-final-evaluation-v2455.yml desactivado, confirmado por salida de gh workflow disable del operador.
- Cloud Shell: ~/SmartRoute_AI_Predictive, rama feat/v245-final-retraining, HEAD 70bb539 al momento de la pausa. El presente checkpoint añade un commit remoto pendiente de sincronización local.
- No merge a main ni modificación de servicios V2.2. No despliegue productivo.

## Referencias de recuperación
Raíz privada: gs://proyectopersonal-480420-dataops-artifacts/smartroute/ml/baselines/v2.4.5.5/
- models/47746789407/1/ — 26 objetos; SHA256 manifiesto 2f4792229ac508c4be068bb9adf032d04bb8d92f7e1465a106219bf852ed248f
- evaluation/47749723949/ — 10 objetos; SHA256 manifiesto c00d33c1a63070131ed756ef511b06dc2aeabe444eb172ca93404440af2ec1c9
- Contrato congelado: experiments/predictive_delivery/frozen_models_v2455.json, commit c22928d, SHA256 d27c8637de3f09f7beff39b33bf28d048ab666137ac6fb4278f3afe2d198fad6.

## Decisión técnica
GO condicionado exclusivamente para integración Shadow en staging, no producción. XGBoost M3 (37 predictores) como candidato principal de clasificación de retraso, ETA restante y duración de servicio. RF M3 alternativa congelada de clasificación. No selección retrospectiva ni reentrenamiento.
AP ordinario 0.953606; early recall 0.856502; MAE ETA 5.003799 min; MAE servicio 1.825905 min; AP GPS loss 0.549844. Tres fallos ante avería: MAE 12.307251 min, sesgo -7.141220 min, cobertura 59.8474%. Datos sintéticos exclusivamente. GPS degradado requiere revisión y advertencia de incertidumbre; avería confirmada impide presentar ETA como confiable. Sin acciones autónomas.

## Primer paso al retomar
Ejecutar en Cloud Shell, sin iniciar entrenamiento:
```bash
(
  set -euo pipefail
  cd "$HOME/SmartRoute_AI_Predictive"
  test "$(git branch --show-current)" = "feat/v245-final-retraining"
  test -z "$(git status --porcelain)"
  git pull --ff-only origin feat/v245-final-retraining
  git log -3 --oneline
  gh workflow list --all --repo JuliusCordova/SmartRoute_AI
)
```
Revisar arquitectura y contratos actuales del backend y operador antes de proponer rama de integración V2.5. No modificar main ni servicios operativos. Trabajar un paso a la vez.

## Alcance siguiente (propuesto, no iniciado)
1. Contrato de inferencia, paridad causal offline/online, validación de datos y carga privada con hashes.
2. Integración backend en staging en Shadow, sin modificar decisiones operativas.
3. Tablero de validación: riesgo, ETA, duración de servicio, incertidumbre, calidad de evidencia; preservar funcionalidades existentes y considerar indicadores de efectividad de repartidores según alcance del producto.
4. Pruebas de integración, rendimiento, seguridad y no regresión. Aprobación explícita antes de cualquier exposición operativa.
V3.0 posterior: agente consultivo Gemini/ADK, gestión de excepciones y aprobación humana.
No abrir V2.4.5.6 ni nuevos experimentos ML.

## Pendientes administrativos
Revisar y retirar permisos WIF/IAM experimentales que ya no sean necesarios; no se ha ejecutado revocación. Mantener artefactos privados y evidencias. No eliminar archivos locales ni modificar infraestructura durante esta pausa. Cierre experimental no equivale a certificación productiva.
