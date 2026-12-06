import numpy as np
import pandas as pd
import pytest

from enrich_telemetry import enrich_snapshots
from telemetry_features import FEATURES

START = pd.Timestamp("2026-12-05T12:00:00Z")


def make_gps(run_id, moving=False):

    count = 11

    return pd.DataFrame({
        "run_id": [run_id] * count,
        "observed_at": pd.date_range(
            START, periods=count, freq="30s"
        ),
        "lat": [-12.05] * count,
        "lon": (
            -77.04 + np.arange(count) * 0.001
            if moving else [-77.04] * count
        ),
        "gps_missing": [False] * count
    })


def make_snapshots():

    return pd.DataFrame({
        "run_id": ["A", "A", "B"],
        "template_id": ["T1", "T1", "T2"],
        "order_id": ["A-1", "A-2", "B-1"],
        "snapshot_at": [
            START + pd.Timedelta(minutes=5)
        ] * 3,
        "delivery_late": [0, 1, 0]
    })


def test_route_isolation():

    gps = pd.concat([
        make_gps("A"),
        make_gps("B", moving=True)
    ], ignore_index=True)

    result = enrich_snapshots(make_snapshots(), gps)

    a = result[result.run_id == "A"]
    b = result[result.run_id == "B"]

    assert (a.speed_mean_5m == 0).all()
    assert (b.speed_mean_5m > 0).all()


def test_original_data_preserved():

    snapshots = make_snapshots()

    gps = pd.concat([
        make_gps("A"),
        make_gps("B")
    ], ignore_index=True)

    result = enrich_snapshots(snapshots, gps)

    pd.testing.assert_frame_equal(
        result[snapshots.columns],
        snapshots.reset_index(drop=True)
    )

    assert len(result.columns) == (
        len(snapshots.columns) + len(FEATURES)
    )


def test_same_route_timestamp_same_features():

    result = enrich_snapshots(
        make_snapshots(),
        make_gps("A")
    )

    a = result[result.run_id == "A"]

    np.testing.assert_allclose(
        a.iloc[0][FEATURES].to_numpy(dtype=float),
        a.iloc[1][FEATURES].to_numpy(dtype=float),
        equal_nan=True
    )


def test_missing_route_history():

    result = enrich_snapshots(
        make_snapshots(),
        make_gps("A")
    )

    b = result[result.run_id == "B"].iloc[0]

    assert b.gps_valid_count_5m == 0
    assert b.telemetry_confidence == 0
    assert np.isnan(b.speed_mean_5m)


def test_future_data_invariance():

    snapshots = make_snapshots()
    gps = make_gps("A")

    future = gps.iloc[[-1]].copy()

    future["observed_at"] = (
        START + pd.Timedelta(minutes=6)
    )

    future["lat"] = -15.0
    future["lon"] = -70.0

    before = enrich_snapshots(snapshots, gps)

    after = enrich_snapshots(
        snapshots,
        pd.concat([gps, future], ignore_index=True)
    )

    pd.testing.assert_frame_equal(before, after)


def test_feature_collision_rejected():

    snapshots = make_snapshots()
    snapshots[FEATURES[0]] = 0.0

    with pytest.raises(ValueError):
        enrich_snapshots(snapshots, make_gps("A"))


def test_invalid_snapshot_keys():

    snapshots = make_snapshots()
    snapshots.loc[0, "run_id"] = None

    with pytest.raises(ValueError):
        enrich_snapshots(snapshots, make_gps("A"))
