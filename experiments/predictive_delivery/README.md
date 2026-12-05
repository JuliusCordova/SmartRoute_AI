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
Eight scenarios: normal, moderate traffic, severe traffic, unavailable customer, detour, accumulated delay, GPS loss, breakdown. Breakdown is reserved exclusively for out-of-distribution testing. Commitments generated before execution from planned completion + random slack. GPS snapshots every 30 seconds; feature snapshots every 5 minutes for pending or in-service deliveries. No scenario identifier, outcome time or future information enters the model. Observed GPS can be missing; features use last observed position, age and past speed. Outcomes computed only after execution; late means completion after commitment (V2.4.2; earlier evidence used arrival) (not a model of permanently failed deliveries). A breakdown is a temporary interruption in this first simulator. Real-world failure/no-delivery needs a separate target and censoring policy.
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


## V2.4.2 — Temporal delivery lifecycle (completion_v1)
Each independent synthetic route has a fixed calendar anchor 2026-12-01 08:00 America/Lima, stored UTC. The anchor is an illustrative timestamp, not a real pilot event; route executions are counterfactuals, not simultaneous driver activity. Optional per-stop planned_service_minutes defaults to 2. orders.parquet contains one row per simulated delivery with route_started_at, assigned_at, planned_start_at, planned_end_at, delivery_started_at (arrival/service start), delivery_completed_at (end of service), due_at, delivery_duration_sec, nonnegative delay_sec, delivery_status and delivery_late. All outcomes are completed; permanent failure is out of scope. Service includes waiting at the customer. GPS records observed_at; snapshots include snapshot_at and explicit completion target version. Actual finish time and outcome fields are not predictors. Current service start is assumed observable as an operational event even during GPS outage; this requires instrumentation in real deployment. Three new point-in-time features: service_in_progress, current_service_elapsed_min, target_planned_service_min. ETA baseline includes target service. New metrics are not directly comparable with arrival-based V2.4.1 because the target and eligible snapshots changed. Classification only; completion-time and service-duration regression follow in V2.4.3. Pilot data adapter still pending. No production writes.


## V2.4.3 — Temporal regression
Two separate tasks: minutes until completion (all pending/in-service snapshots), and total service duration (pre-service snapshots only). Random Forest and XGBoost regressors compared with deterministic travel/service and historical mean service baselines. Fit on training templates only with equal total weight per delivery. Calibration-only empirical absolute residual 90th percentile gives an illustrative interval, not a guaranteed conformal interval for correlated observations. Report MAE, RMSE, signed bias, within-five-minute fraction, P90 absolute error and interval coverage; metrics by snapshot, with breakdown held out. Actual start/end timestamps construct labels and eligibility only, never model inputs. Service prediction after service begins requires a separate residual service model. Reused synthetic templates are not independent external validation. No production deployment.
