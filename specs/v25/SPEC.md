# SmartRoute AI V2.5 - Predictive Integration
Status: PROPOSED
Baseline: V2.4.5.5
Mode: SHADOW
Production approved: false

## Business objective
Integrate predictive delivery intelligence without modifying operational decisions or retraining models.

## Functional requirements
- V25-RF01: Load three frozen XGBoost M3 models.
- V25-RF02: Build authorized temporary GPS observation windows.
- V25-RF03: Preserve versioned stop-level planning evidence.
- V25-RF04: Record service and contingency events.
- V25-RF05: Reproduce the exact 37-feature contract.
- V25-RF06: Apply uncertainty and abstention controls.
- V25-RF07: Expose predictions in an isolated operator dashboard.
- V25-RF08: Validate integration in staging Shadow mode.

## Non-functional requirements
- V25-NFR01: No production deployment without human approval.
- V25-NFR02: No retraining, recalibration or threshold adjustment.
- V25-NFR03: Private model storage and SHA256 verification.
- V25-NFR04: No future information in predictive features.
- V25-NFR05: Fail closed on invalid or insufficient evidence.
- V25-NFR06: Preserve existing V2.2 functionality.
- V25-NFR07: No permanent raw GPS history.
- V25-NFR08: No sensitive data in logs or test fixtures.
- V25-NFR09: Explicit provenance and prediction timestamps.
- V25-NFR10: Independent rollback of predictive components.

## Model contract
Training run: 47746789407
Reserved evaluation run: 47749723949

Primary models:
- late_M3_xgboost.joblib
- completion_remaining_min_M3_xgboost.joblib
- service_duration_min_M3_xgboost.joblib

Contract: experiments/predictive_delivery/frozen_models_v2455.json

## Known limitations
All predictive validation used synthetic data.
Ordinary completion MAE: 5.003799 minutes.
Breakdown completion MAE: 12.307251 minutes.
Breakdown bias: -7.141220 minutes.
Breakdown interval coverage: 59.8474 percent.
Five of eight predictive objectives achieved.
Confirmed breakdown requires ETA suppression and human review.
GPS degradation does not establish a vehicle breakdown.
Service duration predictions apply only before service starts.

## Exclusions
New training, automated reassignment, autonomous decisions, permanent GPS tracking, new Feature Store and agent orchestration infrastructure.

## Approval gate
Human review of this specification and ADR is required before changing operational contracts or deploying services.
First increment: synthetic-only, isolated inference.
