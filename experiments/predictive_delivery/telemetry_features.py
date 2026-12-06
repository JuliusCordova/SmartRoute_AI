"""Causal GPS telemetry features for SmartRoute AI V2.4.5."""

import numpy as np
import pandas as pd

FEATURE_VERSION = "telemetry_v245"

FEATURES = [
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
]


def haversine(lat1, lon1, lat2, lon2):
    """Distance in kilometers."""

    lat1, lon1, lat2, lon2 = map(
        np.radians, [lat1, lon1, lat2, lon2]
    )

    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1)
        * np.cos(lat2)
        * np.sin((lon2 - lon1) / 2) ** 2
    )

    return 6371.0 * 2 * np.arcsin(
        np.sqrt(np.clip(a, 0, 1))
    )


def compute_features(history, timestamp):
    """Use only GPS observations available at timestamp."""

    history = history[
        history.observed_at <= timestamp
    ].sort_values("observed_at")

    history = history.drop_duplicates(
        "observed_at", keep="last"
    )

    valid = (
        ~history.gps_missing.fillna(True)
        & history.lat.between(-90, 90)
        & history.lon.between(-180, 180)
    )

    fixes = history.loc[valid]

    result = {}

    for minutes in (5, 10):

        start = timestamp - pd.Timedelta(minutes=minutes)

        mask = history.observed_at >= start

        count = int(mask.sum())
        valid_count = int((mask & valid).sum())

        result[f"gps_valid_count_{minutes}m"] = valid_count

        result[f"gps_missing_ratio_{minutes}m"] = (
            1 - valid_count / count
            if count else np.nan
        )

    result.update({
        "gps_last_fix_age_min": np.nan,
        "speed_mean_5m": np.nan,
        "speed_std_5m": np.nan,
        "distance_traveled_5m": np.nan,
        "stationary_duration_min": np.nan,
        "telemetry_confidence": 0.0,
    })

    if fixes.empty:
        return result

    age = (
        timestamp - fixes.observed_at.iloc[-1]
    ).total_seconds() / 60

    result["gps_last_fix_age_min"] = age

    recent = fixes[
        fixes.observed_at >=
        timestamp - pd.Timedelta(minutes=5)
    ]

    if len(recent) >= 2:

        lat = recent.lat.to_numpy()
        lon = recent.lon.to_numpy()

        distance = haversine(
            lat[:-1], lon[:-1],
            lat[1:], lon[1:]
        )

        elapsed = (
            recent.observed_at.diff()
            .dt.total_seconds()
            .to_numpy()[1:] / 60
        )

        # Do not infer continuous movement across GPS gaps.
        usable = (elapsed > 0) & (elapsed <= 1)

        if usable.any():

            speed = distance[usable] / elapsed[usable] * 60

            result["speed_mean_5m"] = float(speed.mean())
            result["speed_std_5m"] = float(speed.std())

            result["distance_traveled_5m"] = float(
                distance[usable].sum()
            )

            stationary = 0.0

            for i in range(len(elapsed) - 1, -1, -1):

                if not usable[i]:
                    break

                if distance[i] > 0.02:
                    break

                stationary += elapsed[i]

            if age <= 1:
                result["stationary_duration_min"] = stationary

    missing = result["gps_missing_ratio_5m"]

    if np.isfinite(missing):

        freshness = np.exp(-age / 5)

        coverage = min(
            result["gps_valid_count_5m"] / 11,
            1.0
        )

        result["telemetry_confidence"] = float(
            (1 - missing) * freshness * coverage
        )

    return result
