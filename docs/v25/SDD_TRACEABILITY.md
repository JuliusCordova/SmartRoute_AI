# SmartRoute AI V2.5 - SDD Traceability
Status: PROPOSED. All implementation evidence pending.

| Story | Requirement | Acceptance | Test scope | Status |
|---|---|---|---|---|
| V25-US01 | V25-RF01 | V25-AC01 | Model integrity and inference | Pending |
| V25-US02 | V25-RF02 | V25-AC02 | GPS consent and expiry | Pending |
| V25-US03 | V25-RF03 | V25-AC03 | Stop-level planning | Pending |
| V25-US04 | V25-RF04 | V25-AC04 | Operational events | Pending |
| V25-US05 | V25-RF05 | V25-AC05 | Offline/online feature parity | Pending |
| V25-US06 | V25-RF06 | V25-AC06 | Abstention and contingencies | Pending |
| V25-US07 | V25-RF07 | V25-AC07 | Operator Shadow dashboard | Pending |
| V25-US08 | V25-RF08 | V25-AC08 | Integration and non-regression | Pending |

## Cross-cutting gates
- NFR01/06/10: isolation and rollback.
- NFR02/03: immutable model integrity.
- NFR04/05: causal features and fail closed.
- NFR07/08: privacy.
- NFR09: timestamps and provenance.

Design does not constitute implementation evidence. Official GitHub Actions evidence and human review required before staging. Review historical US/RF/AC/NEC/OE relationships before changing operational backend.
