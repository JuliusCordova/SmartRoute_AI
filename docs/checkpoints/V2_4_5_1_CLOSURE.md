# V2.4.5.1 — Baseline preservation closure

Evidence: user-provided Cloud Shell terminal output. Baseline tag v2.4.4-ml-baseline; training commit 2c40bdfee069017365330d4c59283a8d455dd454; run 47584655079. Prior checkpoint aa1f51a.

## Accepted controls
- GCS prefix gs://proyectopersonal-480420-dataops-artifacts/smartroute/ml/baselines/v2.4.4/ : 20 uploaded files, 259.8 MiB. Remote SHA256SUMS identical to local; 19/19 payload files SHA256 verified, zero errors. Local evidence remote_verification.log.
- split_manifest.json SHA256 42fe334ade71cfec6a7f5f2e67e872a2bb847cbec1d174c427c0def5b8e188ff. Snapshot SHA matched manifest. Reconstruction by frozen template membership and scenario filter reproduced counts exactly: train 52 templates/4563 routes/22815 orders/192509 rows; calibration 23/1990/9950/81056; test 25/2132/10660/84016; reserved breakdown same 25 held templates/368/1840/20579. Total 378160 rows, 54456 excluded. Row overlap assertion passed; prior group isolation checks passed.
- Preservation and partition reproducibility accepted. Full model replay, exact Python runtime, and object generation inventory remain outstanding; no production approval. GCS versioning is not immutable retention.

## V2.4.5.2 implementation scope
Develop causal telemetry feature module on the experimental branch. Use run_id and observation timestamps <= snapshot timestamp, not scenario labels or future outcome fields. Candidate features: observed GPS missing fraction and valid sample count over trailing 5 and 10 minutes; elapsed time since last valid fix; recent observed movement/velocity and stationary duration; explicit unknown state when history is insufficient. Service state must distinguish expected service stops from unexplained stationary behavior. Test future-data invariance, route isolation, missing coordinates, duplicate timestamps, empty history, and service stops. Preserve existing baseline and frozen groups. Do not tune on held-out test. No changes to V2.2, Firestore, Cloud Run or IAM. No new model metrics claimed.
