# V2.5 synthetic CI checkpoint — 2026-12-07

Status: synthetic runtime CI PASS; operational integration and production approval pending.

- Branch: feat/v25-predictive-integration
- Validated CI commit: 0b69dd91ee6b5f4d1bc77903f79b4ddc9e92a1cc
- Run: https://github.com/JuliusCordova/SmartRoute_AI/actions/runs/47887959747
- Job: synthetic-regression (146870086363), success.
- Verified GitHub steps: immutable contract, dependency installation, frozen metadata, regression, artifact upload.
- Artifact: v25-synthetic-ci-evidence (16091086858), 1635 bytes.
- Archive digest reported by GitHub: sha256:74031446d2e5779741d5e0ed9c81a70ed7430bd66bb8a921c686847babe1d4be
- Artifact expires 2026-12-21T18:13:39Z. Download and preserve externally before expiry; archive contents not independently inspected in this checkpoint.
- Local Windows evidence reported by operator: 39 tests passed, 1 non-blocking Starlette deprecation warning, commit dbd493d. Three official model hashes and loading verified locally. Five direct smoke scenarios, seven REST checks and three feature-builder E2E scenarios passed on earlier incremental commits.

## Boundaries
CI uses no official model binaries, no GCS, no credentials and no operational data. Base replay parity covers selected synthetic scenarios and intentional sparse-speed divergence; full 37-feature operational parity and Linux/Windows official-model prediction equivalence remain unverified. No training, IAM changes, deployment, or merge to main. Existing V2.2 untouched.

## Next gate
Preserve CI evidence locally outside Git. Review operational evidence contract, GPS consent and retention, stop-level plan and service event completeness before implementing or authorizing observed-data adapter. Keep synthetic-only runtime until explicit approval.
