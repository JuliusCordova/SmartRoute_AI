from unittest.mock import Mock
import numpy as np
import pytest

from app.inference import feature_matrix, predict_internal, InferenceError
from app.model_loader import FEATURES


def fixture():
    # Artificial unit-test vector; not a representative operational snapshot.
    f = dict.fromkeys(FEATURES, 1.0)
    f.update(order_uncertainty_score=0., combined_uncertainty_score=0.1,
             observation_warmup=0., service_in_progress=0.)
    return f


def bundles():
    classifier = Mock()
    classifier.predict_proba.return_value = np.array([[.2, .8]])
    calibrator = Mock()
    calibrator.predict_proba.return_value = np.array([[.1, .9]])
    eta = Mock()
    eta.predict.return_value = np.array([12.])
    service = Mock()
    service.predict.return_value = np.array([-2.])
    return dict(late=dict(model=classifier, calibrator=calibrator, threshold=.8622970581054688),
                completion=dict(model=eta, interval_radius_min=12.049878),
                service=dict(model=service, interval_radius_min=3.530278))


def run(m, f, phase="BEFORE_SERVICE", contingency="NONE", origin="synthetic"):
    return predict_internal(m, f, data_origin=origin, service_phase=phase,
                            contingency_state=contingency)


def test_matrix_order_and_null():
    f = fixture()
    f["speed_std_5m"] = None
    x = feature_matrix(dict(reversed(list(f.items()))))
    assert list(x.columns) == FEATURES
    assert np.isnan(x.iloc[0]["speed_std_5m"])


@pytest.mark.parametrize("value", [True, float("inf"), float("nan"), "2"])
def test_invalid_feature(value):
    f = fixture()
    f["elapsed_min"] = value
    with pytest.raises(ValueError):
        feature_matrix(f)


def test_wrong_names():
    f = fixture()
    f["future"] = f.pop("elapsed_min")
    with pytest.raises(ValueError):
        feature_matrix(f)


def test_calibration_threshold_and_regression():
    m = bundles()
    out = run(m, fixture())
    assert out["late_probability"] == .9
    assert out["late_risk"] is True
    np.testing.assert_allclose(m["late"]["calibrator"].predict_proba.call_args.args[0],
                               [[np.log(.8/.2)]])
    assert out["completion_remaining_min"] == 12.
    assert out["service_duration_min"] == 0.
    assert out["completion_interval_radius_min"] == 12.049878


@pytest.mark.parametrize("state", ["BREAKDOWN", "GPS_DEGRADED", "UNKNOWN"])
def test_contingency_abstention(state):
    m = bundles()
    assert all(v is None for v in run(m, fixture(), contingency=state).values())
    m["late"]["model"].predict_proba.assert_not_called()


def test_in_service_no_service_prediction():
    m = bundles()
    f = fixture()
    f["service_in_progress"] = 1.
    out = run(m, f, phase="IN_SERVICE")
    assert out["completion_remaining_min"] == 12.
    assert out["service_duration_min"] is None
    m["service"]["model"].predict.assert_not_called()


def test_non_synthetic_rejected():
    with pytest.raises(ValueError):
        run(bundles(), fixture(), origin="observed")


def test_insufficient_evidence():
    m = bundles()
    f = fixture()
    f["combined_uncertainty_score"] = .8
    assert all(v is None for v in run(m, f).values())
    m["late"]["model"].predict_proba.assert_not_called()


def test_nonfinite_model_output():
    m = bundles()
    m["completion"]["model"].predict.return_value = np.array([np.nan])
    with pytest.raises(InferenceError):
        run(m, fixture())
