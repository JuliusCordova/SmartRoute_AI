# SmartRoute AI V2.5 - Architecture
Status: PROPOSED

## Components
```mermaid
flowchart TD
 Android[Driver Android] --> Gateway
 Operator[Operator Web] --> Gateway
 Gateway --> API[Modular Operational FastAPI]
 API --> DB[(Firestore)]
 API --> Evidence[Operational Evidence Module]
 Evidence --> DB
 Evidence --> Builder[Feature Builder]
 Builder --> Predictive[Private Predictive Service]
 Predictive --> Guard[Prediction Guard]
 Guard --> Engine[Frozen XGBoost M3]
 GCS[(Private Cloud Storage)] --> Engine
 Engine --> Shadow[Guarded Shadow Results]
 Guard --> Shadow
 Shadow --> API
```

## Sequence
```mermaid
sequenceDiagram
 participant O as Operator
 participant A as Operational API
 participant B as Feature Builder
 participant P as Predictive Service
 participant G as Prediction Guard
 participant M as Frozen Models
 O->>A: Request authorized Shadow result
 A->>B: Supply causal evidence
 B->>P: Frozen M3 feature vector
 P->>G: Validate eligibility
 alt Insufficient evidence
 G-->>P: Abstain
 else Eligible context
 G-->>P: Authorize eligible inference
 P->>M: Predict
 M-->>P: Model outputs
 end
 P-->>A: Guarded Shadow result
 A-->>O: Result and uncertainty
```

## Boundaries
V2.2 unchanged. First increment synthetic fixtures only. Private models with verified hashes. No operational decisions. Explicit approval before staging and privacy changes.

## Evidence caveats
37 feature mapping is preliminary: 5 sources identified, 16 gaps, 16 derived formulas. current_planned_service_min is an additional intermediate required by contingency formulas. GPS last-only storage is not a window; the 30-second Android loop is not proof of sampling parity. Distances and service durations must preserve training semantics; stops_remaining is relative to target, not total pending. IN_TRANSIT does not establish individual service start. Unknowns remain unknown. No observed route inference until parity and privacy gates pass.
