# SmartRoute AI V2.5 — recovery checkpoint
2026-12-07, 14:13 Lima. Work paused by project owner.
Branch feat/v25-predictive-integration; last validated code commit 67956ae49b5c60027d14ecf7cd2396361294101c.
No merge to main, no deployment, no IAM or live Firestore changes, no V2.2 changes.

## Verified
- Windows: 57 passed, 1 nonblocking Starlette/AnyIO deprecation warning, 8.54s, commit 67956ae.
- Linux GitHub Actions: run 47898063701, success, same commit. New artifact contents/download not yet verified.
- Prior Linux run 47887959747: 39 tests, zero failures/errors/skips, 2.200s; local XML read confirmed; evidence at D:\SmartRoute_Data\evidence\v25\47887959747.
- 3 frozen XGBoost M3 models V2.4.5.5 verified and loaded locally; E2E synthetic scenarios complete/no GPS/unknown deadline passed. No new training.
- Base replay parity: normal, GPS loss, breakdown, intentional unknown speed on sparse observations. Full 37-feature parity and official-model Linux/Windows prediction equivalence pending.
- Contract logical V1.1: specs/v25/OPERATIONAL_EVIDENCE_CONTRACT.md, commit 97d65c9.
- Pydantic executable: services/predictive/app/operational_contract.py, commit 6ef93ef; tests commit 67956ae.
- Owner decision: GPS retention hard max 900 seconds; sampling default 30 seconds configurable via backend, configuration revision bound to route session. Non-30-second cadence abstains until validated normalization; fixed 5/10 minute M3 windows. Changes apply to new sessions; privacy/security approval pending.
- 57 tests = 39 prior + 18 contract tests. Contract is synthetic-only; structural preflight is not real authentication, storage or deletion.

## Resume exactly at 19.2.23 — export JSON Schema
Not executed or confirmed at pause. Use PowerShell, one step at a time. Repository D:\Proyectos\SmartRoute_AI_Predictive; Python D:\SmartRoute_Data\venvs\v25\Scripts\python.exe. Preserve existing stash; do not touch other clone.
Generate specs/v25/operational_evidence.schema.json from app.operational_contract.Evidence.model_json_schema() with Python writing UTF-8 without BOM (avoid PowerShell 5.1 Set-Content UTF8 BOM). Validate JSON, SHA256, git status; do not commit until verified. Sync checkpoint first with git pull --ff-only. Preserve new official CI artifact separately, outside public Git. Then version schema and add drift check, review contract gaps and map source entities, design isolated Firestore physical model and emulator tests. Do not enable observed data.
## Open risks
Preflight not wired into replay/API; verify last valid fix metadata cannot claim nonexistent recent fix, plan distance semantics and consistency, authorization at actual inference time, event/coverage bounds and retention lifecycle. GPS slots jitter/quality policy unapproved. Full feature parity, operational consent, actual deletion, CI model parity, dashboard and staging remain pending.
## Progress
Prior subjective estimate 47.5% overall (SDD 100% drafted, backend 90% estimate, dashboard 0, Shadow validation 0); not a measured acceptance percentage. Rebaseline remaining backend work rather than claim operational readiness. SDD still proposed.
