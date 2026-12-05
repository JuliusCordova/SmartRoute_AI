# V2.4.4 closure / V2.4.5 robustness plan
Date: 2026-12-05. Decision: conditional GO for offline/shadow experimentation only; no production approval.
## Evidence
- Dataset commit aeedbaf; workflow commit 2c40bdfee069017365330d4c59283a8d455dd454.
- Run https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47584655079 succeeded; 10 tests passed.
- Dataset SHA256 716204f5a6b22b4aacc96b6ef36d883e19e0579a11f16b8e3f777cbae0ea5a97; 100 synthetic Firestore templates, 500 stops, 10000 simulated runs, 50000 orders expected by construction; seed 42. Group split by template; breakdown excluded from fit/calibration.
- Results artifact 15959789390; dataset artifact 15960215614 (temporary retention; preserve metrics and manifests before expiry). Metrics below verified in job logs, not archive contents.
## Benchmark
| Metric | V2.4.3 | V2.4.4 XGBoost |
|---|---:|---:|
| Average precision | .921995 | .950220 |
| Completion MAE min | 4.175749 | 5.225495 |
| Service MAE min | 1.771729 | 1.826376 |
| Breakdown completion MAE min | 13.463733 | 13.192173 |
| Breakdown bias min | -10.750728 | -9.461753 |
At calibration target alert budget .4: actual order alert rate .380394; order precision .923551; early recall .854758; median lead 22.855420 min; threshold .859763. Prior reported early recall .9091 requires same-model verification before direct comparison. Hybrid AP .950289; RF completion MAE 5.175284. GPS loss AP .546230. Breakdown AP .991692 at snapshot prevalence .936294; breakdown interval coverage .563973 versus ordinary .903923. Distinct template populations prevent causal attribution of metric changes. All evidence synthetic; no real-world validation.
## V2.4.5 implementation sequence
1. Freeze V2.4.4 dataset and deterministic group split; record template IDs, hashes, environment and metrics. Compare candidates on identical held-out rows; use train/calibration only for tuning. Keep novel breakdown test untouched; if adding known breakdown training scenarios, reserve distinct severity/mechanism families and report separately.
2. Add point-in-time telemetry quality features (GPS age, missing fraction, recent observed motion, stationary duration, observation counts); no scenario labels, future arrivals/completions, or future GPS in inputs. Distinguish stopped for service from unexplained immobility; unavailable GPS is not proof of breakdown.
3. Add contingency detector with observable signals and explicit unknown state. Evaluate false alerts, detection lead, and per-scenario performance; compare with simple rule and baseline.
4. Evaluate regression and calibration by telemetry quality; uncertainty widening or abstention on stale GPS and out-of-distribution cases. Fit interval calibration on calibration groups only. Report coverage and width together; no nominal guarantee under distribution shift.
5. Provisional gates on same frozen test: AP >= .950220, early recall >= .854758 at same calibration budget .4 with actual alert rate and precision reported; normal completion MAE <= 5.225495; service MAE <= 1.826376; improve GPS loss AP above .546230; breakdown MAE target <=10 min, absolute bias <=5 min, coverage target >=.85 with interval width reported. Targets are proposed, not achieved. Report failures and uncertainty; no production promotion.
6. Publish tests for causal features, grouping, missing GPS, service stop vs immobilization, calibration isolation and reproducibility. Document model/feature version contracts; no changes to V2.2, Firestore or Cloud Run.
## Exit
Offline benchmark and artifact manifest reviewed; candidate selection and V2.5 shadow mode require separate approval. V3.0 advisory Gemini/ADK remains later scope.
