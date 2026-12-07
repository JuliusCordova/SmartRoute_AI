from datetime import datetime, timedelta, timezone

import pytest

from app.feature_builder import build_features, BASE, AUX
from app.model_loader import FEATURES

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


def base():
    values = dict.fromkeys(BASE, 0.)
    values.update(remaining_due_min=25., distance_remaining_km=3.,
                  recent_speed_kmh=15., stops_remaining=2., elapsed_min=20.,
                  planned_remaining_min=22., mean_service_min=2.,
                  target_planned_service_min=2.)
    values[AUX] = 2.
    return values


def history():
    return [dict(observed_at=NOW-timedelta(seconds=30*(20-i)),
                 available_at=NOW-timedelta(seconds=30*(20-i)),
                 gps_missing=False, lat=0., lon=i*.0012) for i in range(21)]


def build(rows, inputs=None, **kwargs):
    args = dict(as_of=NOW, base_available_at=NOW, data_origin="synthetic")
    args.update(kwargs)
    return build_features(base() if inputs is None else inputs, rows, **args)


def test_complete_window():
    result = build(history())
    f = result["features"]
    assert list(f) == FEATURES
    assert f["gps_valid_count_5m"] == 11
    assert f["gps_valid_count_10m"] == 21
    assert f["telemetry_confidence"] == 1
    assert f["schedule_slack_min"] == 3
    assert f["service_overrun_score"] is None
    assert f["combined_uncertainty_score"] == 0
    assert result["evidence_state"] == "SUFFICIENT"


def test_late_and_future_observations_excluded():
    rows = history()
    late = dict(rows[-1], available_at=NOW+timedelta(seconds=1))
    future = dict(rows[-1], observed_at=NOW+timedelta(seconds=30),
                  available_at=NOW+timedelta(seconds=30))
    assert build(rows[:-1]+[late, future]) == build(rows[:-1])


def test_no_observations_remain_unknown():
    f = build([])["features"]
    assert f["gps_missing_ratio_5m"] is None
    assert f["gps_valid_count_5m"] == 0
    assert f["gps_last_fix_age_min"] is None
    assert f["combined_uncertainty_score"] == 1


def test_duplicate_rejected():
    rows = history()
    with pytest.raises(ValueError):
        build(rows+[rows[-1]])


def test_future_base_rejected():
    with pytest.raises(ValueError):
        build(history(), base_available_at=NOW+timedelta(seconds=1))


def test_observed_rejected():
    with pytest.raises(ValueError):
        build(history(), data_origin="observed")


def test_unknown_deadline():
    values = base()
    values["remaining_due_min"] = None
    result = build(history(), values)
    assert result["features"]["schedule_slack_min"] is None
    assert result["evidence_state"] == "INSUFFICIENT"
