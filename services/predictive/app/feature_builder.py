"""Synthetic feature assembly using the original frozen research formulas.

Requires repository root on PYTHONPATH. Base features are supplied by a
trusted synthetic fixture; operational reconstruction is not implemented.
"""
from numbers import Real
import math

import pandas as pd

from experiments.predictive_delivery import telemetry_features as telemetry
from experiments.predictive_delivery import contingency_features as contingency
from experiments.predictive_delivery import adaptive_uncertainty as uncertainty
from .model_loader import FEATURES

BASE = FEATURES[:12]
AUX = "current_planned_service_min"


def _timestamp(value):
    t = pd.Timestamp(value)
    if pd.isna(t) or t.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")
    return t.tz_convert("UTC")


def build_features(base, observations, *, as_of, base_available_at, data_origin):
    if data_origin != "synthetic":
        raise ValueError("Synthetic evidence only")
    cutoff = _timestamp(as_of)
    if _timestamp(base_available_at) > cutoff:
        raise ValueError("Future base evidence")
    if set(base) != set(BASE + [AUX]):
        raise ValueError("Exact base inputs and auxiliary service plan required")
    for value in base.values():
        if value is not None and (isinstance(value, bool) or
                not isinstance(value, Real) or not math.isfinite(value)):
            raise ValueError("Invalid base value")
    rows = []
    seen = set()
    for observation in observations:
        captured = _timestamp(observation["observed_at"])
        available = _timestamp(observation["available_at"])
        if available < captured:
            raise ValueError("Observation availability precedes capture")
        if captured > cutoff or available > cutoff:
            continue
        if captured in seen:
            raise ValueError("Duplicate observation slot")
        seen.add(captured)
        missing = observation["gps_missing"]
        if type(missing) is not bool:
            raise ValueError("Explicit GPS observation state required")
        lat, lon = observation["lat"], observation["lon"]
        if not missing:
            if any(isinstance(v, bool) or not isinstance(v, Real) or
                   not math.isfinite(v) for v in (lat, lon)):
                raise ValueError("Invalid GPS observation")
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError("Invalid GPS coordinates")
        rows.append(dict(observed_at=captured, gps_missing=missing,
                         lat=None if missing else lat, lon=None if missing else lon))
    history = pd.DataFrame(rows, columns=["observed_at", "gps_missing", "lat", "lon"])
    history["observed_at"] = pd.to_datetime(history["observed_at"], utc=True)
    history["gps_missing"] = history["gps_missing"].astype(bool)
    history[["lat", "lon"]] = history[["lat", "lon"]].astype(float)
    frame = pd.DataFrame([{**base, **telemetry.compute_features(history, cutoff)}])
    frame = pd.concat([frame, contingency.compute_route_features(frame),
                       contingency.compute_order_features(frame)], axis=1)
    frame = pd.concat([frame, uncertainty.compute_route_uncertainty(frame)], axis=1)
    combined = uncertainty.combine_uncertainty(frame)
    for name in combined.columns:
        frame[name] = combined[name]
    row = frame.iloc[0]
    result = {name: None if pd.isna(row[name]) else float(row[name]) for name in FEATURES}
    return {"features": result, "evidence_state": str(row["evidence_state"]),
            "prediction_review_required": bool(row["prediction_review_required"])}
