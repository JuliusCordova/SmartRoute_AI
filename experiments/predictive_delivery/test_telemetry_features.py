import numpy as np
import pandas as pd

from telemetry_features import compute_features, FEATURES

START = pd.Timestamp("2026-12-05T12:00:00Z")


def make_history(count=11):
    return pd.DataFrame({
        "run_id": ["route-001"] * count,
        "observed_at": pd.date_range(
            START, periods=count, freq="30s"
        ),
        "lat": [-12.05] * count,
        "lon": [-77.04] * count,
        "gps_missing": [False] * count,
    })


def test_feature_contract():
    data = make_history()
    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )
    assert set(result) == set(FEATURES)


def test_complete_gps_signal():
    data = make_history()
    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert result["gps_missing_ratio_5m"] == 0
    assert result["gps_valid_count_5m"] == 11
    assert result["telemetry_confidence"] == 1


def test_missing_gps():
    data = make_history()
    data["gps_missing"] = True
    data["lat"] = np.nan
    data["lon"] = np.nan

    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert result["gps_missing_ratio_5m"] == 1
    assert result["gps_valid_count_5m"] == 0
    assert result["telemetry_confidence"] == 0
    assert np.isnan(result["speed_mean_5m"])


def test_stationary_vehicle():
    data = make_history()

    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert result["speed_mean_5m"] == 0
    assert result["stationary_duration_min"] == 5


def test_moving_vehicle():
    data = make_history()
    data["lon"] = -77.04 + np.arange(len(data)) * 0.001

    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert result["speed_mean_5m"] > 0
    assert result["distance_traveled_5m"] > 0
    assert result["stationary_duration_min"] == 0


def test_future_data_leakage():
    data = make_history(21)
    timestamp = START + pd.Timedelta(minutes=5)

    before = compute_features(data, timestamp)

    future = data.observed_at > timestamp

    data.loc[future, "lat"] = -15.0
    data.loc[future, "lon"] = -70.0
    data.loc[future, "gps_missing"] = True

    after = compute_features(data, timestamp)

    np.testing.assert_allclose(
        [before[key] for key in FEATURES],
        [after[key] for key in FEATURES],
        equal_nan=True
    )


def test_duplicate_timestamp():
    data = make_history()
    data = pd.concat([data, data.iloc[[-1]]])

    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert result["gps_valid_count_5m"] == 11


def test_empty_history():
    data = make_history().iloc[0:0]

    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert result["gps_valid_count_5m"] == 0
    assert result["telemetry_confidence"] == 0
    assert np.isnan(result["gps_last_fix_age_min"])


def test_stale_gps():
    data = make_history()

    result = compute_features(
        data, START + pd.Timedelta(minutes=15)
    )

    assert result["gps_last_fix_age_min"] == 10
    assert result["telemetry_confidence"] == 0
    assert np.isnan(result["stationary_duration_min"])


def test_gps_gap_not_continuous_movement():
    data = make_history()
    data.loc[1:9, "gps_missing"] = True
    data.loc[1:9, ["lat", "lon"]] = np.nan

    result = compute_features(
        data, START + pd.Timedelta(minutes=5)
    )

    assert np.isnan(result["speed_mean_5m"])
    assert np.isnan(result["stationary_duration_min"])
