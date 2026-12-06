import numpy as np
import pandas as pd
import pytest

from enrich_contingency import enrich_snapshots, FEATURES
from contingency_features import ROUTE_FEATURES


START = pd.Timestamp("2026-12-05T12:00:00Z")


def make_snapshots():

    common = {
        "snapshot_at": START,
        "elapsed_min": 20.0,
        "service_in_progress": 1,
        "current_service_elapsed_min": 8.0,
        "gps_missing_ratio_5m": 0.0,
        "gps_last_fix_age_min": 0.0,
        "speed_mean_5m": 0.0,
        "stationary_duration_min": 5.0,
        "delay_at_last_stop_min": 0.0,
        "remaining_due_min": 30.0,
        "planned_remaining_min": 20.0,
        "scenario": "normal",
        "delivery_late": 0,
        "arrival_min": 25.0,
        "completion_min": 35.0,
    }

    a1 = {
        **common,
        "run_id": "A",
        "order_id": "A-1",
        "stops_remaining": 0,
        "target_planned_service_min": 10.0
    }

    a2 = {
        **common,
        "run_id": "A",
        "order_id": "A-2",
        "stops_remaining": 1,
        "target_planned_service_min": 2.0,
        "remaining_due_min": 10.0,
        "planned_remaining_min": 30.0
    }

    b1 = {
        **common,
        "run_id": "B",
        "order_id": "B-1",
        "stops_remaining": 0,
        "target_planned_service_min": 2.0,
        "service_in_progress": 0,
        "current_service_elapsed_min": 0.0
    }

    return pd.DataFrame([a1, a2, b1])


def test_feature_contract():

    df = make_snapshots()
    result = enrich_snapshots(df)

    assert len(FEATURES) == 10
    assert list(result.columns) == (
        list(df.columns) + FEATURES
    )


def test_original_data_preserved():

    df = make_snapshots()
    result = enrich_snapshots(df)

    pd.testing.assert_frame_equal(
        result[df.columns],
        df
    )


def test_current_service_reconstruction():

    result = enrich_snapshots(make_snapshots())

    a = result[result.run_id == "A"]

    assert (a.current_planned_service_min == 10).all()
    assert (a.service_overrun_score == 0).all()


def test_route_isolation():

    result = enrich_snapshots(make_snapshots())

    a = result[result.run_id == "A"]
    b = result[result.run_id == "B"]

    assert a.abnormal_stationary_score.isna().all()
    assert (b.abnormal_stationary_score == 1).all()

    assert (a.operational_anomaly_score == 0).all()
    assert (b.operational_anomaly_score == 1).all()


def test_same_route_context():

    result = enrich_snapshots(make_snapshots())
    a = result[result.run_id == "A"]

    np.testing.assert_allclose(
        a.iloc[0][ROUTE_FEATURES].to_numpy(dtype=float),
        a.iloc[1][ROUTE_FEATURES].to_numpy(dtype=float),
        equal_nan=True
    )


def test_order_specific_pressure():

    result = enrich_snapshots(make_snapshots())

    a1 = result[result.order_id == "A-1"].iloc[0]
    a2 = result[result.order_id == "A-2"].iloc[0]

    assert a1.schedule_slack_min == 10
    assert a2.schedule_slack_min == -20
    assert a1.delay_pressure_score == 0
    assert a2.delay_pressure_score == pytest.approx(0.8)


def test_duplicate_order_rejected():

    df = make_snapshots()

    df = pd.concat(
        [df, df.iloc[[0]]],
        ignore_index=True
    )

    with pytest.raises(ValueError, match="Duplicate"):
        enrich_snapshots(df)


def test_duplicate_current_stop_rejected():

    df = make_snapshots()
    df.loc[1, "stops_remaining"] = 0

    with pytest.raises(ValueError, match="Duplicate"):
        enrich_snapshots(df)


def test_missing_current_stop_rejected():

    df = make_snapshots()
    df.loc[0, "stops_remaining"] = 2

    with pytest.raises(ValueError, match="Missing"):
        enrich_snapshots(df)


def test_inconsistent_route_context_rejected():

    df = make_snapshots()
    df.loc[1, "speed_mean_5m"] = 25.0

    with pytest.raises(ValueError, match="Inconsistent"):
        enrich_snapshots(df)


def test_target_leakage_prevention():

    df = make_snapshots()
    before = enrich_snapshots(df)

    df["scenario"] = "breakdown"
    df["delivery_late"] = 1
    df["arrival_min"] = 500.0
    df["completion_min"] = 600.0

    after = enrich_snapshots(df)

    pd.testing.assert_frame_equal(
        before[FEATURES],
        after[FEATURES]
    )


def test_future_snapshot_invariance():

    df = make_snapshots()

    future = df.copy()

    future["snapshot_at"] = (
        START + pd.Timedelta(minutes=5)
    )

    future["elapsed_min"] = 25.0
    future["speed_mean_5m"] = 30.0
    future["stationary_duration_min"] = 0.0

    before = enrich_snapshots(df)

    combined = pd.concat(
        [df, future],
        ignore_index=True
    )

    after = enrich_snapshots(combined)

    historical = after[
        after.snapshot_at == START
    ].reset_index(drop=True)

    pd.testing.assert_frame_equal(
        before[FEATURES],
        historical[FEATURES]
    )


def test_existing_feature_rejected():

    df = make_snapshots()
    df[FEATURES[0]] = 0.0

    with pytest.raises(ValueError, match="Existing"):
        enrich_snapshots(df)


def test_missing_identifier_rejected():

    df = make_snapshots()
    df.loc[0, "run_id"] = None

    with pytest.raises(ValueError, match="Missing"):
        enrich_snapshots(df)
