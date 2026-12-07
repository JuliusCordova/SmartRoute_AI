"""Load only the three immutable V2.4.5.5 artifacts from trusted storage."""
import hashlib
import io
import math
from pathlib import Path

import joblib

FEATURES = [
    "remaining_due_min",
    "distance_remaining_km",
    "recent_speed_kmh",
    "gps_age_min",
    "stops_remaining",
    "elapsed_min",
    "planned_remaining_min",
    "delay_at_last_stop_min",
    "mean_service_min",
    "service_in_progress",
    "current_service_elapsed_min",
    "target_planned_service_min",
    "gps_missing_ratio_5m",
    "gps_missing_ratio_10m",
    "gps_valid_count_5m",
    "gps_valid_count_10m",
    "gps_last_fix_age_min",
    "speed_mean_5m",
    "speed_std_5m",
    "distance_traveled_5m",
    "stationary_duration_min",
    "telemetry_confidence",
    "gps_degradation_score",
    "gps_observation_unknown",
    "mobility_degradation_score",
    "abnormal_stationary_score",
    "service_overrun_score",
    "operational_anomaly_score",
    "contingency_unknown",
    "schedule_slack_min",
    "delay_pressure_score",
    "observation_warmup",
    "telemetry_uncertainty_score",
    "operational_uncertainty_score",
    "order_uncertainty_score",
    "evidence_completeness_score",
    "combined_uncertainty_score"
]
ARTIFACTS = {
    "late": ("late_M3_xgboost.joblib", "8fb2d5862318290a70da0befbbd9747c3ffdea320478676c301025ac86ecc0df"),
    "completion": ("completion_remaining_min_M3_xgboost.joblib", "e132b582e45accd80941680d06f63e7f6fc60f0c3886bed5984efbc3e7f626cc"),
    "service": ("service_duration_min_M3_xgboost.joblib", "93630d375f6540552152223886cd134474d1edd2fca214bf6d5c4c1439fe754f"),
}
TARGETS = {"completion": "completion_remaining_min", "service": "service_duration_min"}


class ModelIntegrityError(RuntimeError):
    pass


def _validate_bundle(key, bundle):
    if not isinstance(bundle, dict):
        raise ModelIntegrityError("Invalid model bundle")
    if bundle.get("features") != FEATURES:
        raise ModelIntegrityError("Feature contract mismatch")
    if bundle.get("synthetic_only") is not True or bundle.get("target_version") != "completion_v1":
        raise ModelIntegrityError("Model provenance mismatch")
    model = bundle.get("model")
    if key == "late":
        if not callable(getattr(model, "predict_proba", None)) or not callable(
            getattr(bundle.get("calibrator"), "predict_proba", None)
        ):
            raise ModelIntegrityError("Classifier contract mismatch")
        threshold = bundle.get("threshold")
        if not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ModelIntegrityError("Invalid frozen threshold")
        if bundle.get("target_budget") != 0.4:
            raise ModelIntegrityError("Budget mismatch")
    else:
        radius = bundle.get("interval_radius_min")
        if bundle.get("target") != TARGETS[key] or not callable(getattr(model, "predict", None)):
            raise ModelIntegrityError("Regressor contract mismatch")
        if not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius < 0:
            raise ModelIntegrityError("Invalid interval radius")


def load_models(directory: Path):
    """Verify every artifact before deserializing any; never load user uploads."""
    directory = Path(directory)
    verified = {}
    for key, (name, expected) in ARTIFACTS.items():
        try:
            data = (directory / name).read_bytes()
        except OSError as exc:
            raise ModelIntegrityError("Frozen artifact unavailable") from exc
        if hashlib.sha256(data).hexdigest() != expected:
            raise ModelIntegrityError("Frozen artifact hash mismatch")
        verified[key] = data
    bundles = {}
    for key, data in verified.items():
        try:
            bundle = joblib.load(io.BytesIO(data))
            _validate_bundle(key, bundle)
        except Exception as exc:
            raise ModelIntegrityError("Frozen bundle validation failed") from exc
        bundles[key] = bundle
    return bundles
