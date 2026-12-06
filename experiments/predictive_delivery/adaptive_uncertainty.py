"""Adaptive evidence uncertainty engine for SmartRoute AI."""

from dataclasses import dataclass

import numpy as np
import pandas as pd


FEATURE_VERSION = "uncertainty_v2454"


@dataclass(frozen=True)
class UncertaintyConfig:

    warmup_min: float = 5.0
    high_uncertainty: float = 0.75
    partial_uncertainty: float = 0.25
    gps_age_scale_min: float = 5.0


ROUTE_INPUTS = [
    "elapsed_min",
    "service_in_progress",
    "telemetry_confidence",
    "gps_missing_ratio_5m",
    "gps_last_fix_age_min",
    "gps_valid_count_5m",
    "mobility_degradation_score",
    "abnormal_stationary_score",
    "service_overrun_score",
    "delay_at_last_stop_min",
    "contingency_unknown",
]


ORDER_INPUTS = [
    "remaining_due_min",
    "planned_remaining_min",
    "distance_remaining_km",
    "stops_remaining",
    "schedule_slack_min",
    "delay_pressure_score",
    "target_planned_service_min",
]


ROUTE_FEATURES = [
    "observation_warmup",
    "telemetry_uncertainty_score",
    "operational_uncertainty_score",
]


FEATURES = ROUTE_FEATURES + [
    "order_uncertainty_score",
    "evidence_completeness_score",
    "combined_uncertainty_score",
    "evidence_state",
    "prediction_review_required",
]


def numeric_frame(frame, columns):

    missing = set(columns) - set(frame.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    return (
        frame[columns]
        .astype(float)
        .replace([np.inf, -np.inf], np.nan)
    )


def valid_score(values):

    return values.between(0, 1)


def compute_route_uncertainty(frame, config=None):

    cfg = config or UncertaintyConfig()

    df = numeric_frame(frame, ROUTE_INPUTS)

    result = pd.DataFrame(index=frame.index)

    elapsed_valid = df.elapsed_min.ge(0)

    warmup = (
        elapsed_valid
        & df.elapsed_min.lt(cfg.warmup_min)
    )

    result["observation_warmup"] = (
        warmup.astype("int8")
    )

    confidence = df.telemetry_confidence.where(
        valid_score(df.telemetry_confidence)
    )

    missing_ratio = df.gps_missing_ratio_5m.where(
        valid_score(df.gps_missing_ratio_5m)
    )

    gps_age = df.gps_last_fix_age_min.where(
        df.gps_last_fix_age_min.ge(0)
    )

    valid_count = df.gps_valid_count_5m.where(
        df.gps_valid_count_5m.between(0, 11)
        & df.gps_valid_count_5m.mod(1).eq(0)
    )

    gps_known = (
        confidence.notna()
        & missing_ratio.notna()
        & gps_age.notna()
        & valid_count.notna()
    )

    observed_degradation = pd.concat([
        missing_ratio,
        (gps_age / cfg.gps_age_scale_min)
            .clip(0, 1),
        valid_count.eq(0).astype(float)
    ], axis=1).max(axis=1, skipna=False)

    telemetry_u = pd.concat([
        1.0 - confidence,
        observed_degradation
    ], axis=1).max(axis=1, skipna=False)

    # During warmup, separate missing history
    # from actual signal degradation.
    telemetry_u = telemetry_u.where(
        ~warmup,
        observed_degradation
    )

    telemetry_u = telemetry_u.where(
        gps_known & elapsed_valid,
        1.0
    )

    result["telemetry_uncertainty_score"] = (
        telemetry_u.clip(0, 1)
    )

    active = df.service_in_progress.eq(1)
    inactive = df.service_in_progress.eq(0)

    delay_known = df.delay_at_last_stop_min.notna()

    mobility_known = valid_score(
        df.mobility_degradation_score
    )

    stationary_known = valid_score(
        df.abnormal_stationary_score
    )

    overrun_known = valid_score(
        df.service_overrun_score
    )

    moving_complete = (
        mobility_known.astype(float)
        + stationary_known.astype(float)
        + delay_known.astype(float)
    ) / 3.0

    service_complete = (
        overrun_known.astype(float)
        + delay_known.astype(float)
    ) / 2.0

    operational_complete = pd.Series(
        0.0,
        index=df.index
    )

    operational_complete.loc[inactive] = (
        moving_complete.loc[inactive]
    )

    operational_complete.loc[active] = (
        service_complete.loc[active]
    )

    operational_u = 1.0 - operational_complete

    # Preserve prior uncertainty signals.
    operational_u = operational_u.where(
        df.contingency_unknown.eq(0),
        operational_u.clip(lower=0.5)
    )

    operational_u = operational_u.where(
        df.contingency_unknown.isin([0, 1])
        & elapsed_valid,
        1.0
    )

    result["operational_uncertainty_score"] = (
        operational_u.clip(0, 1)
    )

    return result[ROUTE_FEATURES]


def compute_order_uncertainty(frame):

    df = numeric_frame(frame, ORDER_INPUTS)

    slack_expected = (
        df.remaining_due_min
        - df.planned_remaining_min
    )

    slack_valid = pd.Series(
        np.isclose(
            df.schedule_slack_min,
            slack_expected,
            rtol=1e-8,
            atol=1e-8
        ),
        index=df.index
    )

    checks = pd.DataFrame({

        "deadline": df.remaining_due_min.notna(),

        "planned": df.planned_remaining_min.ge(0),

        "distance": df.distance_remaining_km.ge(0),

        "stops": (
            df.stops_remaining.ge(0)
            & df.stops_remaining.mod(1).eq(0)
        ),

        "slack": slack_valid,

        "pressure": valid_score(
            df.delay_pressure_score
        ),

        "service": df.target_planned_service_min.gt(0),

    }, index=df.index)

    return (
        1.0 - checks.mean(axis=1)
    ).rename("order_uncertainty_score")


def combine_uncertainty(frame, config=None):

    cfg = config or UncertaintyConfig()

    result = frame[ROUTE_FEATURES].copy()

    result["order_uncertainty_score"] = (
        compute_order_uncertainty(frame)
    )

    dimensions = [
        "telemetry_uncertainty_score",
        "operational_uncertainty_score",
        "order_uncertainty_score",
    ]

    uncertainty = result[dimensions]

    result["evidence_completeness_score"] = (
        1.0 - uncertainty.mean(axis=1)
    ).clip(0, 1)

    result["combined_uncertainty_score"] = (
        uncertainty.max(axis=1)
    ).clip(0, 1)

    combined = result.combined_uncertainty_score

    warmup = result.observation_warmup.eq(1)

    order_incomplete = (
        result.order_uncertainty_score.gt(0)
    )

    insufficient = (
        combined.gt(cfg.high_uncertainty)
        | order_incomplete
    )

    warmup_only = (
        warmup
        & result.telemetry_uncertainty_score.eq(0)
        & ~insufficient
    )

    partial = (
        combined.gt(cfg.partial_uncertainty)
        | warmup
    )

    result["evidence_state"] = np.select(
        [
            insufficient,
            warmup_only,
            partial,
        ],
        [
            "INSUFFICIENT",
            "WARMUP",
            "PARTIAL",
        ],
        default="SUFFICIENT"
    )

    result["prediction_review_required"] = (
        result.evidence_state.ne("SUFFICIENT")
        .astype("int8")
    )

    return result[FEATURES]
