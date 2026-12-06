import numpy as np
import pandas as pd
import pytest

from contingency_features import (
    compute_route_features,
    compute_order_features,
    ROUTE_FEATURES,
    ORDER_FEATURES,
)


def make_route(**changes):

    values = {
        "elapsed_min": 20.0,
        "service_in_progress": 0,
        "current_service_elapsed_min": 0.0,
        "current_planned_service_min": 2.0,
        "gps_missing_ratio_5m": 0.0,
        "gps_last_fix_age_min": 0.0,
        "speed_mean_5m": 20.0,
        "stationary_duration_min": 0.0,
        "delay_at_last_stop_min": 0.0,
    }

    values.update(changes)

    return pd.DataFrame([values])


def route_result(**changes):
    return compute_route_features(
        make_route(**changes)
    ).iloc[0]


def test_route_feature_contract():

    result = compute_route_features(make_route())

    assert list(result.columns) == ROUTE_FEATURES


def test_normal_operation():

    r = route_result()

    assert r.gps_degradation_score == 0
    assert r.mobility_degradation_score == 0
    assert r.abnormal_stationary_score == 0
    assert r.operational_anomaly_score == 0
    assert r.contingency_unknown == 0


def test_gps_loss():

    r = route_result(
        gps_missing_ratio_5m=1.0,
        gps_last_fix_age_min=5.5,
        speed_mean_5m=np.nan,
        stationary_duration_min=np.nan
    )

    assert r.gps_degradation_score == 1
    assert r.gps_observation_unknown == 1
    assert np.isnan(r.mobility_degradation_score)
    assert np.isnan(r.abnormal_stationary_score)
    assert r.contingency_unknown == 1


def test_route_warmup():

    r = route_result(
        elapsed_min=0,
        speed_mean_5m=np.nan,
        stationary_duration_min=np.nan
    )

    assert r.gps_degradation_score == 0
    assert r.gps_observation_unknown == 1
    assert r.contingency_unknown == 1
    assert np.isnan(r.abnormal_stationary_score)


def test_low_mobility():

    r = route_result(speed_mean_5m=4.0)

    assert r.mobility_degradation_score > 0.6
    assert r.abnormal_stationary_score == 0


def test_unexpected_stationary():

    r = route_result(
        speed_mean_5m=0,
        stationary_duration_min=5
    )

    assert r.mobility_degradation_score == 1
    assert r.abnormal_stationary_score == 1
    assert r.operational_anomaly_score == 1


def test_normal_service_not_breakdown():

    r = route_result(
        service_in_progress=1,
        current_service_elapsed_min=2,
        speed_mean_5m=0,
        stationary_duration_min=5
    )

    assert np.isnan(r.abnormal_stationary_score)
    assert np.isnan(r.mobility_degradation_score)
    assert r.service_overrun_score == 0
    assert r.operational_anomaly_score == 0


def test_service_overrun():

    r = route_result(
        service_in_progress=1,
        current_service_elapsed_min=12,
        current_planned_service_min=2
    )

    assert r.service_overrun_score == 1
    assert r.operational_anomaly_score == 1


def test_custom_service_duration():

    r = route_result(
        service_in_progress=1,
        current_service_elapsed_min=8,
        current_planned_service_min=10
    )

    assert r.service_overrun_score == 0


def test_historical_delay():

    r = route_result(delay_at_last_stop_min=25)

    assert r.operational_anomaly_score == 1


def test_unknown_service_context():

    r = route_result(service_in_progress=np.nan)

    assert r.contingency_unknown == 1
    assert np.isnan(r.abnormal_stationary_score)
    assert np.isnan(r.service_overrun_score)


def test_missing_planned_service():

    r = route_result(
        service_in_progress=1,
        current_planned_service_min=np.nan
    )

    assert np.isnan(r.service_overrun_score)
    assert r.contingency_unknown == 1


def test_order_feature_contract():

    df = pd.DataFrame({
        "remaining_due_min": [30.0],
        "planned_remaining_min": [20.0],
        "delay_at_last_stop_min": [0.0]
    })

    result = compute_order_features(df)

    assert list(result.columns) == ORDER_FEATURES
    assert result.schedule_slack_min.iloc[0] == 10
    assert result.delay_pressure_score.iloc[0] == 0


def test_negative_schedule_slack():

    df = pd.DataFrame({
        "remaining_due_min": [5.0],
        "planned_remaining_min": [30.0],
        "delay_at_last_stop_min": [0.0]
    })

    r = compute_order_features(df).iloc[0]

    assert r.schedule_slack_min == -25
    assert r.delay_pressure_score == 1


def test_missing_order_context():

    df = pd.DataFrame({
        "remaining_due_min": [10.0],
        "planned_remaining_min": [np.nan],
        "delay_at_last_stop_min": [0.0]
    })

    r = compute_order_features(df).iloc[0]

    assert np.isnan(r.schedule_slack_min)
    assert np.isnan(r.delay_pressure_score)


def test_invalid_gps_values():

    r = route_result(
        gps_missing_ratio_5m=2,
        gps_last_fix_age_min=-1
    )

    assert np.isnan(r.gps_degradation_score)
    assert r.gps_observation_unknown == 1


def test_missing_required_column():

    df = make_route().drop(columns=["elapsed_min"])

    with pytest.raises(ValueError):
        compute_route_features(df)


def test_target_information_not_used():

    df = make_route()

    before = compute_route_features(df)

    df["scenario"] = "breakdown"
    df["delivery_late"] = 1
    df["completion_min"] = 200.0
    df["arrival_min"] = 150.0

    after = compute_route_features(df)

    pd.testing.assert_frame_equal(before, after)
