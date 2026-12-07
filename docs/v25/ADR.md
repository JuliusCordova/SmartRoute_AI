# Architecture Decision Records - V2.5
All decisions proposed, pending human review.

## V25-ADR01 - Isolated prediction service
Preserve existing modular operational FastAPI. Propose private Cloud Run inference as a limited exception: isolate ML dependencies, independent scaling and rollback, preserve V2.2. No infrastructure authorization.

## V25-ADR02 - Frozen model reuse
Verify official model hashes before deserialization. Preserve feature order, calibration and thresholds.

## V25-ADR03 - Temporary operational evidence
Bounded GPS windows only for active consenting routes. Preserve explicit missing-observation semantics. Remove evidence on closure or withdrawal; expiry as additional safeguard. Retention and consent changes require privacy review. No permanent raw GPS history.

## V25-ADR04 - Feature parity
Reuse frozen formulas and units, causal windows and exact semantics. No fabricated missing values or incompatible proxies. Unknown inputs remain unknown.

## V25-ADR05 - Prediction guard
Separate model output from authorization to expose it. Abstain on insufficient or incompatible evidence; suppress trusted ETA on confirmed breakdown.

## V25-ADR06 - Shadow execution
No operational writes, reassignment or real customer alerts. Authorized validation only; promotion requires explicit approval.

## V25-ADR07 - Development environment
Windows PowerShell for development/local tests; GitHub Actions for official CI; GCP for isolated runtime and private artifacts. Cloud Shell auxiliary only.
