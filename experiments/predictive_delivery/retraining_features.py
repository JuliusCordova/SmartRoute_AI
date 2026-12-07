"""Frozen predictor contract for SmartRoute ML V2.4.5.5."""

from simulate import FEATURES as BASELINE
from telemetry_features import FEATURES as TELEMETRY

from contingency_features import (
    ROUTE_FEATURES as CONTINGENCY_ROUTE,
    ORDER_FEATURES as CONTINGENCY_ORDER,
)

from adaptive_uncertainty import FEATURES as UNCERTAINTY

EXCLUDED = {
    "current_planned_service_min",
    "evidence_state",
    "prediction_review_required",
}

FORBIDDEN = {
    "run_id",
    "template_id",
    "order_id",
    "scenario",
    "data_origin",
    "target_version",
    "snapshot_at",
    "minute",
    "due_min",
    "arrival_min",
    "completion_min",
    "delivery_late",
    "completion_remaining_min",
    "service_duration_min",
}

M0 = list(BASELINE)

M3 = [
    feature
    for feature in (
        list(BASELINE)
        + list(TELEMETRY)
        + list(CONTINGENCY_ROUTE)
        + list(CONTINGENCY_ORDER)
        + list(UNCERTAINTY)
    )
    if feature not in EXCLUDED
]

FEATURE_SETS = {
    "M0": M0,
    "M3": M3,
}

assert len(M0) == 12
assert len(M3) == 37

for name, features in FEATURE_SETS.items():

    assert len(features) == len(set(features))

    assert not set(features) & FORBIDDEN

    assert not set(features) & EXCLUDED

assert set(M0).issubset(M3)
