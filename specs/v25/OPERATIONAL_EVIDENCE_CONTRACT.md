# V25 operational evidence contract — v1.1
Status: PROPOSED — human and privacy review required
Mode: SHADOW; observed data disabled; no deployment or operational writes authorized.
References: V25-RF02–06, V25-NFR04–09, V25-ADR03–06, V25-AC02–06.
Baseline: frozen V2.4.5.5 M3, 37 ordered features, completion_v1.

## 1. Boundary
Trusted backend constructs evidence for one route, one pending target order, one immutable plan version and one UTC as_of. Clients cannot submit derived uncertainty or model features to the future operational endpoint. Existing local synthetic /v1/predictions remains a test harness, not an operational endpoint. This contract is independent of Firestore physical schema. No changes to V2.2, IAM, Android or existing collections at this gate.

## 2. Envelope (logical types)
| Field | Type / rule |
|---|---|
| schema_version | const operational_evidence_v1 |
| evidence_id | opaque unique identifier |
| route_id, target_order_id, assignment_id, plan_version | opaque nonempty identifiers; same authorized route context |
| data_origin | synthetic only in current runtime; observed reserved, rejected |
| as_of, assembled_at | timezone-aware UTC; as_of <= assembled_at |
| route_started_at | UTC, <= as_of; start event available by cutoff |
| route_state | ACTIVE only for eligible inference |
| authorization | trusted server assertion of active assignment and consent state; no client self-attestation |
| plan | immutable ordered stop plan |
| events | causal service and contingency stream |
| gps | bounded explicit observations and optional older last valid fix |
| coverage | trusted source completeness, watermarks and reason codes |

All source records carry occurred/captured_at and available_at (first trusted persistence timestamp); available_at >= occurred_at. Only evidence both occurring and available by as_of is eligible. Versioned plan and deadline must also have been available by cutoff. Reject conflicting duplicates, cross-route data and unknown schema versions. Never use eventual arrival/completion labels or scenario labels as inputs. No personal names, addresses, phone numbers or raw coordinates in logs.

## 3. Plan and order evidence
plan: version, published_at, available_at, distance_semantics, depot coordinate, ordered stops.
Each stop: order_id, sequence (contiguous 0-based), location coordinate, planned_travel_min > 0, planned_service_min > 0, due_at nullable, due_available_at nullable, planned leg distance with declared units and method. Plan bound to route/assignment; no silent replanning. Missing deadline stays unknown. Preserve original per-leg plan; do not divide route totals by stop count or infer service durations. Simulator planar distance semantics must be retained for M3 distance feature; road-network distances may be stored separately but not substituted without validation. Changed plan or out-of-sequence execution => abstain until compatibility demonstrated.

## 4. Service and contingency events
Required fields: event_id, route_id, assignment_id, plan_version, order_id where applicable, event_type, occurred_at, available_at, source, sequence/revision.
Types: ROUTE_STARTED, SERVICE_STARTED, DELIVERED, FAILED, BREAKDOWN_CONFIRMED, BREAKDOWN_CLEARED, ROUTE_COMPLETED, CONSENT_WITHDRAWN.
Exact duplicate event id + payload is idempotent; conflicting duplicates rejected. Service start is explicit, not IN_TRANSIT or GPS proximity. Completion is distinct from arrival. FAILED is not equivalent to successful completion: abstain pending validated semantics. Current replay supports sequential successful delivery only. Missing stream coverage is UNKNOWN, not absence of events. A confirmed breakdown suppresses ETA; initial conservative guard suppresses all predictions. GPS degradation never proves breakdown. Clearing requires explicit authorized event and fresh evidence; no automatic return to eligibility.

## 5. GPS and consent
Only active route + active assignment + valid explicit consent permits collection/read. Project-owner decision (2026-12-07): GPS sampling defaults to 30 seconds and is configurable. Trusted backend configuration key GPS_SAMPLE_INTERVAL_SECONDS (positive integer, default 30); bind effective value and configuration revision to route evidence. Changes take effect on new route sessions, not retroactively. Inclusive 5/10 minute windows at the frozen 30-second cadence contain at most 11/21 slots respectively. The M3 feature contract remains fixed at 30 seconds; alternative acquisition intervals must not change feature denominators, duplicate fixes or interpolate. Until a causal normalization strategy is validated and approved, non-30-second acquisition is ineligible for M3 inference (abstain with GPS_SAMPLING_INCOMPATIBLE). Each slot: slot_at, captured_at (nullable if missing), available_at, state VALID/MISSING/UNKNOWN, lat/lon only when VALID, accuracy_m, source. Do not duplicate latest fix across slots; no fabricated observations. Late fixes unavailable at cutoff are excluded; UNKNOWN coverage cannot be silently counted as MISSING. Slots before route start absent. Exact slot alignment, jitter tolerance, quality threshold and missing-slot closure policy require validation before observed rollout; no invented timestamp or interpolation. Retain actual last valid fix age independently of 10-minute window when authorized; stale fix cannot become fresh by polling.

Project-owner decision (2026-12-07): GPS retention is 15 minutes maximum from capture, with rolling 15-minute temporary storage and 5/10-minute feature windows. GPS_RETENTION_SECONDS = 900, hard upper bound; no increase without explicit review. Expired coordinates are excluded from reads immediately and purged; actual last-fix age may remain as non-coordinate metadata only during active consent. Project-level decision does not replace privacy/security review before observed rollout. On route completion, assignment revocation or consent withdrawal: immediately deny reads and predictions, purge temporary evidence and invalidate derived cache; retry and verify deletion, TTL only backstop, not immediate deletion guarantee. No permanent GPS history, no raw GPS in Git, artifacts, logs or dashboards. Isolated storage and least-privilege identity require approval; existing last-only V2.2 projection remains unchanged.

## 6. Coverage and fail-closed behavior
Coverage per source: COMPLETE / PARTIAL / UNKNOWN, available_through UTC, missing reasons, plan version, event watermark. COMPLETE must be established by trusted producer, not inferred from empty arrays. Require verified authorization at inference time as well as cutoff. Reject invalid structure or identity; abstain on missing critical evidence, expired authorization, unsupported plan/event semantics or incomplete coverage. Distinguish synthetically supplied facts from observed facts. Never map absent speed to zero; sparse-speed divergence from simulator is intentional. Derive 37 features with original formulas; current_planned_service_min is auxiliary, not feature 38. Keep intentional conditional nulls. Preserve frozen calibration, threshold and interval radii. No operational alerts, reassignment, customer notifications or autonomous action.

## 7. Output
route_id, target_order_id, plan_version, evidence_id, as_of, model_version, feature_version, mode=SHADOW, data_origin, prediction_status, review_required, reason_codes, evidence completeness and uncertainty, nullable predictions. No raw coordinates. Prediction cache invalidated on consent withdrawal or route completion. Proposed reason codes: AUTHORIZATION_INVALID, PLAN_UNAVAILABLE, PLAN_VERSION_MISMATCH, EVENT_COVERAGE_UNKNOWN, OUT_OF_SEQUENCE, FAILED_DELIVERY_UNSUPPORTED, GPS_STALE_OR_UNKNOWN, DEADLINE_UNKNOWN, BREAKDOWN_CONFIRMED, FEATURE_PARITY_UNVERIFIED. Runtime must remain synthetic-only until gate approval.

## 8. Acceptance and traceability
| Proposed acceptance | Requirement | Verification |
|---|---|---|
| V25-OE-AC01 | RF02/NFR07 | inactive or nonconsenting route denied; withdrawal revokes reads and purges temporary evidence |
| V25-OE-AC02 | RF02/NFR04 | 5/10 minute causal windows, duplicate/late/unknown slots, no repeated last fix; verify default/configured cadence, configuration revision, incompatible cadence abstention and 900-second expiration |
| V25-OE-AC03 | RF03 | immutable stop plan, target-relative stops, missing deadlines and version mismatch |
| V25-OE-AC04 | RF04 | explicit start/completion, idempotence, out-of-sequence and failed-delivery abstention |
| V25-OE-AC05 | RF05 | exact 37-feature parity including conditional nulls, synthetic reference comparisons |
| V25-OE-AC06 | RF06/NFR05 | confirmed breakdown and insufficient evidence suppress predictions with reason |
| V25-OE-AC07 | NFR06/NFR08/NFR09 | isolated storage, redacted logs, provenance and V2.2 non-regression |
| V25-OE-AC08 | RF08/NFR01 | approved privacy/security review, official CI, independent rollback before staging |

These identifiers are new proposed acceptance IDs, not historical Capstone OE mappings. All acceptance tests in this contract are pending. Existing 39-test synthetic CI is not evidence of observed-data readiness.

## 9. Implementation gates
G1: review this logical contract and approved project-level retention/cadence configuration; map to actual repository source entities.
G2: implement executable schema and synthetic adapter tests, including provenance and coverage rejection.
G3: emulator-only evidence store, consent lifecycle and deletion tests; no live Firestore writes.
G4: full feature parity and official model inference parity across platforms; validate security and privacy.
G5: explicit human approval of isolated staging, identity and storage; observed data remains disabled until authorization. No production approval implied.
