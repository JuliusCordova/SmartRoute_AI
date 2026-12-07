Feature: SmartRoute V2.5 Shadow predictive integration

  Scenario: V25-AC01 Frozen model integrity
    Given the three official XGBoost M3 artifacts
    When the service initializes
    Then all hashes are verified before deserialization
    And readiness fails if any artifact is invalid

  Scenario: V25-AC02 GPS privacy
    Given an authorized consenting active route
    When temporary GPS evidence is collected
    Then retention is bounded
    And evidence is removed on closure or consent withdrawal

  Scenario: V25-AC03 Stop planning
    Given a versioned optimized route
    When operational context is constructed
    Then stop distances and durations preserve their semantics

  Scenario: V25-AC04 Execution events
    Given an active assigned route
    When service starts or an order is resolved
    Then timestamps and event identities are preserved
    And retries do not duplicate events

  Scenario: V25-AC05 Feature parity
    Given a synthetic causal context
    When the feature vector is constructed
    Then the exact 37 M3 features match frozen formulas
    And no future information is used

  Scenario: V25-AC06 Insufficient evidence
    Given insufficient or incompatible evidence
    When prediction is requested
    Then unsupported predictions are suppressed
    And human review is required

  Scenario: V25-AC06-B Breakdown
    Given a confirmed vehicle breakdown
    When prediction is requested
    Then completion ETA is suppressed
    And human review is required

  Scenario: V25-AC06-C Service eligibility
    Given service has started or its phase is unknown
    When prediction is requested
    Then service duration prediction is suppressed

  Scenario: V25-AC07 Shadow dashboard
    Given an authorized validation operator
    When predictions are displayed
    Then model version and evidence quality are visible
    And no operational action is triggered

  Scenario: V25-AC08 Operational stability
    Given predictive inference is unavailable
    When existing SmartRoute functions are used
    Then existing operational workflows remain unaffected
