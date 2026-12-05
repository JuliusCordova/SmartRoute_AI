# SmartRoute AI — Predictive Delivery Intelligence (V2.3/V2.4)
Experimental offline workspace. No GCP credentials, Firestore writes, production changes or ORS calls. V2.2 is not replaced.

## Reproduce
Python 3.11 or 3.12, from this directory:
```sh
python -m venv .venv
# activate virtual environment
python -m pip install -r requirements.txt
python simulate.py --runs 1000 --seed 42 --out data
python evaluate.py --data data --out results
python -m pytest -q
```
Notebook: benchmark.ipynb (run with Jupyter from this directory). Start small before 10,000 runs. Default fixtures are invented Lima-area coordinates, NOT exported pilot routes. To use existing synthetic routes, supply a sanitized local JSON file with --routes (see schema below). No online export is implemented yet. Distances follow straight-line segments, not road geometry. Cache verified ORS geometry/durations in a subsequent iteration.

## Input contract
JSON array of route templates, each with unique route_id, stops (array of at least 2 objects: lat, lon, planned_minutes, where planned_minutes is travel duration from previous point), and start (lat, lon). At least 6 distinct templates for grouped evaluation. Example:
```json
[{"route_id":"synthetic-A","start":{"lat":-12.05,"lon":-77.04},"stops":[{"lat":-12.06,"lon":-77.03,"planned_minutes":8},{"lat":-12.07,"lon":-77.02,"planned_minutes":9}]}]
```
Use only synthetic data. Do not commit exports or personal identifiers.

## Method
Eight scenarios: normal, moderate traffic, severe traffic, unavailable customer, detour, accumulated delay, GPS loss, breakdown. Breakdown is reserved exclusively for out-of-distribution testing. Commitments generated before execution from planned arrival + random slack. GPS snapshots every 30 seconds; feature snapshots every 5 minutes for pending deliveries. No scenario identifier, outcome time or future information enters the model. Observed GPS can be missing; features use last observed position, age and past speed. Outcomes computed only after execution; late means arrival after commitment (not a model of permanently failed deliveries). A breakdown is a temporary interruption in this first simulator. Real-world failure/no-delivery needs a separate target and censoring policy.
Grouped split by original template route, not by run or GPS event. Train, calibration and test groups disjoint; breakdown test restricted to held-out templates. Compare rule-based ETA score, logistic regression, random forest, XGBoost; sigmoid calibration on separate groups. PR-AUC reported as average precision, Brier, recall, precision and first-alert lead time for detected late deliveries. Compare on same snapshots and same fixed alert threshold; rule is uncalibrated score. Metrics are synthetic only, no guaranteed ML improvement. SHAP and threshold selection under equal alert budgets are follow-up tasks. Report class prevalence and per-scenario results. No results claimed before execution.

## Roadmap / acceptance
- V2.3: validate route input; reproducible seed; isolated Parquet; eight scenarios; GPS and feature timestamps; tests. Next: adapter for existing synthetic routes and cached street geometry.
- V2.4: grouped comparison, calibration, scenario holdout, lead time, limitations, SHAP. No promotion if ML does not add value over baseline.
- V2.5: historical GPS storage, online inference, operator alert; separate design and acceptance.
- V3.0: Gemini explains, OR-Tools reoptimizes, human approves. No automatic mutations in this experiment.

Academic statement: demonstrates technical feasibility with synthetic data; real predictive validity requires real telemetry and independent validation.


## V2.4.1 — Hybrid experiment
Fusion logistic model combines raw XGBoost logit, ETA score logit, GPS age and recent speed; fitted on the existing calibration groups only. It is a candidate, not assumed superior. Alert thresholds chosen on calibration using maximum score per order for target budgets 20/30/40/50%; realized test budgets can differ. No test-set threshold fitting. Compare early recall, false alerts among on-time orders, precision and lead time (including missed late orders as zero in mean). SHAP explains raw XGBoost margins, not calibrated probability or hybrid causal effects. Fusion calibration and threshold fitting share groups, so another independent validation set is desirable before promotion. Existing test set is reused for exploratory iteration; final confirmation needs new templates. No deployment.

TreeSHAP uses XGBoost native exact `pred_contribs=True`, excluding the bias column and checking additivity against the raw margin. This avoids the SHAP 0.49.1 parser incompatibility with XGBoost 3.2.0 vector-form base scores.
