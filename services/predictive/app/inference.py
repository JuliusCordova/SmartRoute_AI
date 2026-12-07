"""Internal frozen-model inference. Not an exposed API or operational decision."""
import math
from numbers import Real

import numpy as np
import pandas as pd

from .model_loader import FEATURES


class InferenceError(RuntimeError):
    pass


def feature_matrix(features):
    if set(features) != set(FEATURES):
        raise ValueError("Exact M3 feature names required")
    values = []
    for name in FEATURES:
        value = features[name]
        if value is None:
            values.append(np.nan)
        elif isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
            raise ValueError("Invalid feature value")
        else:
            values.append(float(value))
    return pd.DataFrame([values], columns=FEATURES, dtype=float)


def _scalar(values):
    arr = np.asarray(values)
    if arr.shape != (1,) or not np.isfinite(arr).all():
        raise InferenceError("Invalid model output")
    return float(arr[0])


def _probability(values):
    arr = np.asarray(values)
    if arr.shape != (1, 2) or not np.isfinite(arr).all() or (arr < 0).any() or (arr > 1).any():
        raise InferenceError("Invalid probability output")
    return arr[:, 1]


def predict_internal(models, features, *, data_origin, service_phase, contingency_state):
    """Synthetic diagnostic only; eligibility here is not the full evidence guard."""
    if data_origin != "synthetic":
        raise ValueError("Only synthetic contexts allowed")
    if service_phase not in {"BEFORE_SERVICE", "IN_SERVICE", "UNKNOWN"}:
        raise ValueError("Invalid service phase")
    if contingency_state not in {"NONE", "GPS_DEGRADED", "BREAKDOWN", "UNKNOWN"}:
        raise ValueError("Invalid contingency state")
    x = feature_matrix(features)
    result = dict(late_probability=None, late_risk=None,
                  completion_remaining_min=None, completion_interval_radius_min=None,
                  service_duration_min=None, service_interval_radius_min=None)
    # Conservative first slice: suppress all outputs for confirmed breakdown,
    # unknown contingency or degraded GPS until the evidence guard is validated.
    if contingency_state != "NONE":
        return result
    if features["order_uncertainty_score"] != 0 or features["combined_uncertainty_score"] is None:
        return result
    if not 0 <= features["combined_uncertainty_score"] <= 0.25:
        return result
    if features["observation_warmup"] != 0:
        return result
    if any(features[n] is None for n in (
        "remaining_due_min", "planned_remaining_min", "distance_remaining_km",
        "stops_remaining", "target_planned_service_min", "elapsed_min",
        "evidence_completeness_score", "service_in_progress"
    )):
        return result
    # For this first diagnostic slice, unknown phase or inconsistent context
    # is not eligible. Target service phase can differ from route service state.
    if service_phase == "UNKNOWN":
        return result
    if service_phase == "IN_SERVICE" and features["service_in_progress"] != 1:
        return result
    late = models["late"]
    raw = _probability(late["model"].predict_proba(x))
    p = np.clip(raw, 1e-6, 1-1e-6)
    score = _scalar(_probability(late["calibrator"].predict_proba(
        np.log(p/(1-p)).reshape(-1, 1)
    )))
    result["late_probability"] = score
    result["late_risk"] = score >= late["threshold"]
    eta = models["completion"]
    result["completion_remaining_min"] = max(0.0, _scalar(eta["model"].predict(x)))
    result["completion_interval_radius_min"] = float(eta["interval_radius_min"])
    if service_phase == "BEFORE_SERVICE":
        service = models["service"]
        result["service_duration_min"] = max(0.0, _scalar(service["model"].predict(x)))
        result["service_interval_radius_min"] = float(service["interval_radius_min"])
    return result
