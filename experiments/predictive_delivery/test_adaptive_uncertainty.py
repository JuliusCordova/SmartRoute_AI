import numpy as np
import pandas as pd
import pytest

from adaptive_uncertainty import (
    FEATURES,
    ROUTE_FEATURES,
    compute_route_uncertainty,
    compute_order_uncertainty,
    combine_uncertainty,
)


def make_snapshot(**changes):

    values = {
        "elapsed_min": 20.0,
        "service_in_progress": 0,
        "telemetry_confidence": 1.0,
        "gps_missing_ratio_5m": 0.0,
        "gps_last_fix_age_min": 0.0,
        "gps_valid_count_5m": 11,
        "mobility_degradation_score": 0.0,
        "abnormal_stationary_score": 0.0,
        "service_overrun_score": np.nan,
        "delay_at_last_stop_min": 0.0,
        "contingency_unknown": 0,
        "remaining_due_min": 30.0,
        "planned_remaining_min": 20.0,
        "distance_remaining_km": 5.0,
        "stops_remaining": 2,
        "schedule_slack_min": 10.0,
        "delay_pressure_score": 0.0,
        "target_planned_service_min": 2.0,
    }

    values.update(changes)

    return pd.DataFrame([values])


def evaluate(**changes):

    df = make_snapshot(**changes)

    route = compute_route_uncertainty(df)

    result = combine_uncertainty(
        pd.concat([df, route], axis=1)
    )

    return result.iloc[0]


def test_route_contract():

    result = compute_route_uncertainty(
        make_snapshot()
    )

    assert list(result.columns) == ROUTE_FEATURES


def test_complete_contract():

    result = evaluate()

    assert list(result.index) == FEATURES
    assert len(FEATURES) == 8


def test_normal_operation():

    r = evaluate()

    assert r.evidence_state == "SUFFICIENT"
    assert r.combined_uncertainty_score == 0
    assert r.evidence_completeness_score == 1
    assert r.prediction_review_required == 0


def test_healthy_warmup():

    r = evaluate(
        elapsed_min=0,
        telemetry_confidence=1/11,
        gps_valid_count_5m=1,
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan,
        contingency_unknown=1
    )

    assert r.observation_warmup == 1
    assert r.telemetry_uncertainty_score == 0
    assert r.evidence_state == "WARMUP"
    assert r.prediction_review_required == 1


def test_warmup_with_gps_loss():

    r = evaluate(
        elapsed_min=0,
        telemetry_confidence=0,
        gps_missing_ratio_5m=1,
        gps_valid_count_5m=0,
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan,
        contingency_unknown=1
    )

    assert r.telemetry_uncertainty_score == 1
    assert r.evidence_state == "INSUFFICIENT"


def test_partial_telemetry():

    r = evaluate(
        telemetry_confidence=0.60
    )

    assert r.telemetry_uncertainty_score == pytest.approx(0.4)
    assert r.evidence_state == "PARTIAL"


def test_complete_gps_loss():

    r = evaluate(
        telemetry_confidence=0,
        gps_missing_ratio_5m=1,
        gps_valid_count_5m=0,
        gps_last_fix_age_min=5.5,
        contingency_unknown=1,
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan
    )

    assert r.combined_uncertainty_score == 1
    assert r.evidence_state == "INSUFFICIENT"


def test_missing_telemetry():

    r = evaluate(
        telemetry_confidence=np.nan
    )

    assert r.telemetry_uncertainty_score == 1
    assert r.prediction_review_required == 1


def test_invalid_telemetry():

    r = evaluate(
        gps_missing_ratio_5m=2
    )

    assert r.telemetry_uncertainty_score == 1


def test_invalid_gps_count():

    r = evaluate(
        gps_valid_count_5m=12
    )

    assert r.telemetry_uncertainty_score == 1


def test_stale_gps():

    r = evaluate(
        gps_last_fix_age_min=5
    )

    assert r.telemetry_uncertainty_score == 1


def test_service_context():

    r = evaluate(
        service_in_progress=1,
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan,
        service_overrun_score=0
    )

    assert r.operational_uncertainty_score == 0
    assert r.evidence_state == "SUFFICIENT"


def test_service_overrun_is_not_uncertainty():

    r = evaluate(
        service_in_progress=1,
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan,
        service_overrun_score=1
    )

    assert r.operational_uncertainty_score == 0
    assert r.evidence_state == "SUFFICIENT"


def test_missing_service_evidence():

    r = evaluate(
        service_in_progress=1,
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan,
        service_overrun_score=np.nan
    )

    assert r.operational_uncertainty_score == 0.5
    assert r.evidence_state == "PARTIAL"


def test_missing_mobility_evidence():

    r = evaluate(
        mobility_degradation_score=np.nan,
        abnormal_stationary_score=np.nan,
        contingency_unknown=1
    )

    assert r.operational_uncertainty_score == pytest.approx(2/3)
    assert r.evidence_state == "PARTIAL"


def test_unknown_operational_context():

    r = evaluate(
        service_in_progress=np.nan
    )

    assert r.operational_uncertainty_score == 1
    assert r.evidence_state == "INSUFFICIENT"


def test_prior_contingency_unknown():

    r = evaluate(
        contingency_unknown=1
    )

    assert r.operational_uncertainty_score == 0.5
    assert r.evidence_state == "PARTIAL"


def test_missing_order_context():

    r = evaluate(
        distance_remaining_km=np.nan
    )

    assert r.order_uncertainty_score > 0
    assert r.evidence_state == "INSUFFICIENT"


def test_inconsistent_schedule_slack():

    r = evaluate(
        schedule_slack_min=999
    )

    assert r.order_uncertainty_score > 0
    assert r.prediction_review_required == 1


def test_overdue_order_is_not_uncertainty():

    r = evaluate(
        remaining_due_min=-10,
        planned_remaining_min=20,
        schedule_slack_min=-30,
        delay_pressure_score=1,
        delay_at_last_stop_min=30
    )

    assert r.order_uncertainty_score == 0
    assert r.combined_uncertainty_score == 0
    assert r.evidence_state == "SUFFICIENT"


@pytest.mark.parametrize(
    "confidence,expected",
    [
        (0.75, "SUFFICIENT"),
        (0.74, "PARTIAL"),
        (0.25, "PARTIAL"),
        (0.24, "INSUFFICIENT"),
    ]
)
def test_threshold_boundaries(confidence, expected):

    r = evaluate(
        telemetry_confidence=confidence
    )

    assert r.evidence_state == expected


def test_invalid_elapsed_time():

    r = evaluate(
        elapsed_min=-1
    )

    assert r.telemetry_uncertainty_score == 1
    assert r.operational_uncertainty_score == 1


def test_score_ranges():

    r = evaluate(
        telemetry_confidence=0.3,
        distance_remaining_km=np.nan,
        contingency_unknown=1
    )

    scores = [
        "telemetry_uncertainty_score",
        "operational_uncertainty_score",
        "order_uncertainty_score",
        "combined_uncertainty_score",
        "evidence_completeness_score"
    ]

    assert r[scores].between(0, 1).all()


def test_missing_required_column():

    df = make_snapshot().drop(
        columns=["elapsed_min"]
    )

    with pytest.raises(ValueError):
        compute_route_uncertainty(df)


def test_target_leakage_prevention():

    df = make_snapshot()

    before = compute_route_uncertainty(df)

    df["scenario"] = "breakdown"
    df["delivery_late"] = 1
    df["arrival_min"] = 300
    df["completion_min"] = 400

    after = compute_route_uncertainty(df)

    pd.testing.assert_frame_equal(before, after)

    pd.testing.assert_series_equal(
        compute_order_uncertainty(make_snapshot()),
        compute_order_uncertainty(df)
    )
