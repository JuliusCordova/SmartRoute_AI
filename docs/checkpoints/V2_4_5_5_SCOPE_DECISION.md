# SmartRoute AI — Decisión de alcance V2.4.5.5

Fecha: 2026-12-06 (Lima).
Decisión acordada con Julius: priorizar consolidación del producto sobre expansión de investigación. Este plan sustituye la propuesta anterior de 14 actividades para V2.4.5.5; no modifica el cierre V2.4.5.4.

## Plan reducido
1. 18.1 Reentrenamiento: reutilizar Random Forest y XGBoost, código y variables existentes; contrato explícito de predictores sin leakage, particiones congeladas y comparación con control equivalente. No ampliar ingeniería de variables.
2. 18.2 Evaluación comparativa: mismo protocolo y poblaciones que V2.4.4 cuando sea verificable; entrenamiento y selección preliminar con desarrollo; mantener test y breakdown reservados hasta congelar modelos, umbrales y calibración. Comparar AP, early recall con presupuesto de alertas 0.4, MAE, sesgo, cobertura y ancho de intervalos. No ajustar tras observar test reservado.
3. 18.3 Selección y calibración: seleccionar candidatos con desarrollo, calibrar probabilidades e intervalos con método sencillo y congelar antes de evaluación final reservada. El orden de ejecución respeta esta dependencia aunque la evaluación se agrupe en 18.2. Si no hay mejora suficiente, conservar el baseline elegible y documentar las limitaciones; no abrir otra iteración automáticamente.
4. 18.4 Cierre: SQA y evaluación oficial en GitHub Actions, preservar modelos y resultados en GCP privado, documentar decisión GO/NO-GO para integración shadow. No promover modelos no aptos ni ocultar incumplimientos.

## Límites
No nuevos algoritmos, nuevas variables, subdivisiones de versiones ni infraestructura innecesaria. Mantener seguridad de mínimo privilegio, aislamiento de particiones, trazabilidad y controles SQA. No publicar datasets privados ni credenciales. No modificar main ni servicios operativos V2.2 durante experimentación.

## Roadmap de producto
- V2.4.5.4: cerrado (12/12), documento V2_4_5_4_CLOSURE.md.
- V2.4.5.5: cierre acotado del componente predictivo experimental.
- V2.5: integración en modo Shadow y visualización útil para operador: riesgo de retraso, ETA, calidad de evidencia y revisión; mantener tablero de efectividad por repartidor.
- V3.0: agente consultivo Gemini/ADK con herramientas, contexto operacional y aprobación humana para acciones; sujeto a validación de integración.

Criterio de cada desarrollo: funcionalidad concreta, beneficio al operador/repartidor/cliente y evidencia verificable. El avance se mide por entregables funcionales, no cantidad de subpasos. El alcance aprobado no implica autorización para producción.

Próximo paso: sincronizar rama experimental desde árbol limpio y preparar reentrenamiento reutilizando código existente. No repetir controles ya aprobados sin causa. Avance V2.4.5.5: planificación acordada; ejecución pendiente.
