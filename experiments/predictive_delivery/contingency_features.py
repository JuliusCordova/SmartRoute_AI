"""Causal operational contingency features for SmartRoute AI."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


FEATURE_VERSION = "contingency_v2453"


@dataclass(frozen=True)
class ContingencyConfig:

    reference_speed_kmh: float = 13.2193
    gps_age_scale_min: float = 5.0
    stationary_scale_min: float = 5.0
    service_overrun_scale_min: float = 10.0
    delay_scale_min: float = 25.0
    slack_scale_min: float = 25.0
    warmup_min: float = 5.0
    max_gps_age_min: float = 1.0


ROUTE_INPUTS = [
    "elapsed_min",
    "service_in_progress",
    "current_service_elapsed_min",
    "current_planned_service_min",
    "gps_missing_ratio_5m",
    "gps_last_fix_age_min",
    "speed_mean_5m",
    "stationary_duration_min",
    "delay_at_last_stop_min",
]


ROUTE_FEATURES = [
    "gps_degradation_score",
    "gps_observation_unknown",
    "mobility_degradation_score",
    "abnormal_stationary_score",
    "service_overrun_score",
    "operational_anomaly_score",
    "contingency_unknown",
]


ORDER_INPUTS = [
    "remaining_due_min",
    "planned_remaining_min",
    "delay_at_last_stop_min",
]


ORDER_FEATURES = [
    "schedule_slack_min",
    "delay_pressure_score",
]


def clip_score(values):
    return values.clip(lower=0.0, upper=1.0)


def numeric_frame(frame, columns):

    missing = set(columns) - set(frame.columns)

    if missing:
        raise ValueError(f"Missing input columns: {missing}")

    return (
        frame[columns]
        .astype(float)
        .replace([np.inf, -np.inf], np.nan)
    )


def compute_route_features(frame, config=None):

    cfg = config or ContingencyConfig()

    df = numeric_frame(frame, ROUTE_INPUTS)

    result = pd.DataFrame(index=frame.index)

    warmup = df.elapsed_min < cfg.warmup_min

    active = df.service_in_progress.eq(1)
    inactive = df.service_in_progress.eq(0)

    missing_ratio = df.gps_missing_ratio_5m.where(
        df.gps_missing_ratio_5m.between(0, 1)
    )

    gps_age = df.gps_last_fix_age_min.where(
        df.gps_last_fix_age_min.ge(0)
    )

    speed = df.speed_mean_5m.where(
        df.speed_mean_5m.ge(0)
    )

    stationary = df.stationary_duration_min.where(
        df.stationary_duration_min.ge(0)
    )

    gps_known = (
        missing_ratio.notna()
        & gps_age.notna()
    )

    gps_degradation = pd.concat([
        missing_ratio,
        clip_score(gps_age / cfg.gps_age_scale_min)
    ], axis=1).max(axis=1, skipna=False)

    result["gps_degradation_score"] = (
        gps_degradation.where(gps_known)
    )

    mobility_known = (
        gps_known
        & gps_age.le(cfg.max_gps_age_min)
        & speed.notna()
        & stationary.notna()
        & df.elapsed_min.notna()
        & ~warmup
    )

    result["gps_observation_unknown"] = (
        ~mobility_known
    ).astype("int8")

    mobility = clip_score(
        1.0 - speed / cfg.reference_speed_kmh
    )

    result["mobility_degradation_score"] = (
        mobility.where(inactive & mobility_known)
    )

    abnormal = clip_score(
        stationary / cfg.stationary_scale_min
    )

    result["abnormal_stationary_score"] = (
        abnormal.where(inactive & mobility_known)
    )

    elapsed_service = df.current_service_elapsed_min.where(
        df.current_service_elapsed_min.ge(0)
    )

    planned_service = df.current_planned_service_min.where(
        df.current_planned_service_min.gt(0)
    )

    overrun = clip_score(
        (elapsed_service - planned_service)
        / cfg.service_overrun_scale_min
    )

    result["service_overrun_score"] = (
        overrun.where(active)
    )

    historical_delay = clip_score(
        df.delay_at_last_stop_min
        / cfg.delay_scale_min
    )

    evidence = pd.concat([
        result["mobility_degradation_score"],
        result["abnormal_stationary_score"],
        result["service_overrun_score"],
        historical_delay
    ], axis=1)

    result["operational_anomaly_score"] = (
        evidence.max(axis=1, skipna=True)
    )

    insufficient = (
        (~active & ~inactive)
        | (inactive & ~mobility_known)
        | (active & overrun.isna())
        | historical_delay.isna()
    )

    result["contingency_unknown"] = (
        insufficient.astype("int8")
    )

    return result[ROUTE_FEATURES]


def compute_order_features(frame, config=None):

    cfg = config or ContingencyConfig()

    df = numeric_frame(frame, ORDER_INPUTS)

    result = pd.DataFrame(index=frame.index)

    planned = df.planned_remaining_min.where(
        df.planned_remaining_min.ge(0)
    )

    slack = df.remaining_due_min - planned

    result["schedule_slack_min"] = slack

    slack_pressure = clip_score(
        -slack / cfg.slack_scale_min
    )

    historical_pressure = clip_score(
        df.delay_at_last_stop_min / cfg.delay_scale_min
    )

    result["delay_pressure_score"] = pd.concat([
        slack_pressure,
        historical_pressure
    ], axis=1).max(axis=1, skipna=False)

    return result[ORDER_FEATURES]
