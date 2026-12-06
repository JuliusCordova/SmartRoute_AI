"""Integration and causality tests for adaptive uncertainty."""

import numpy as np
import pandas as pd
import pytest

from adaptive_uncertainty import FEATURES, ROUTE_FEATURES
from enrich_uncertainty import enrich_snapshots
from test_adaptive_uncertainty import make_snapshot


def make_dataset():

    records = []

    for run in ["route-a", "route-b"]:

        for minute in [5, 10, 15]:

            for order in ["order-1", "order-2"]:

                row = make_snapshot(
                    elapsed_min=minute
                ).iloc[0].to_dict()

                row.update({
                    "run_id": run,
                    "snapshot_at": (
                        pd.Timestamp("2026-01-01")
                        + pd.Timedelta(minutes=minute)
                    ),
                    "order_id": order,
                    "scenario": "normal",
                    "delivery_late": 0,
                    "arrival_min": 30,
                    "completion_min": 32,
                })

                records.append(row)

    return pd.DataFrame(records)


def test_output_schema():

    source = make_dataset()

    result = enrich_snapshots(source)

    assert list(result.columns) == (
        list(source.columns) + FEATURES
    )

    assert len(result.columns) == (
        len(source.columns) + 8
    )


def test_preserve_original_data():

    source = make_dataset()

    original = source.copy(deep=True)

    result = enrich_snapshots(source)

    pd.testing.assert_frame_equal(
        result[source.columns],
        original
    )

    pd.testing.assert_frame_equal(
        source,
        original
    )


def test_preserve_row_count():

    source = make_dataset()

    result = enrich_snapshots(source)

    assert len(result) == len(source)


def test_preserve_row_order():

    source = make_dataset().sample(
        frac=1, random_state=42
    ).reset_index(drop=True)

    result = enrich_snapshots(source)

    pd.testing.assert_frame_equal(
        result[source.columns],
        source
    )


def test_route_feature_consistency():

    result = enrich_snapshots(make_dataset())

    consistency = (
        result.groupby(["run_id", "snapshot_at"])[
            ROUTE_FEATURES
        ].nunique(dropna=False)
    )

    assert consistency.eq(1).all().all()


def test_order_context_isolation():

    source = make_dataset()

    source.loc[0, "distance_remaining_km"] = np.nan

    result = enrich_snapshots(source)

    assert result.loc[0, "evidence_state"] == (
        "INSUFFICIENT"
    )

    assert result.loc[1, "evidence_state"] == (
        "SUFFICIENT"
    )

    pd.testing.assert_series_equal(
        result.loc[0, ROUTE_FEATURES],
        result.loc[1, ROUTE_FEATURES],
        check_names=False
    )


def test_cross_route_isolation():

    source = make_dataset()

    before = enrich_snapshots(source)

    source.loc[
        source.run_id.eq("route-b"),
        "telemetry_confidence"
    ] = 0.0

    after = enrich_snapshots(source)

    mask = source.run_id.eq("route-a")

    pd.testing.assert_frame_equal(
        before.loc[mask, FEATURES],
        after.loc[mask, FEATURES]
    )


def test_future_evidence_independence():

    source = make_dataset()

    before = enrich_snapshots(source)

    future = source.elapsed_min.gt(5)

    source.loc[
        future,
        "telemetry_confidence"
    ] = 0.0

    source.loc[
        future,
        "distance_remaining_km"
    ] = np.nan

    after = enrich_snapshots(source)

    pd.testing.assert_frame_equal(
        before.loc[~future, FEATURES],
        after.loc[~future, FEATURES]
    )


def test_target_leakage_independence():

    source = make_dataset()

    before = enrich_snapshots(source)

    source["scenario"] = "breakdown"
    source["delivery_late"] = 1
    source["arrival_min"] = 999
    source["completion_min"] = 1000

    after = enrich_snapshots(source)

    pd.testing.assert_frame_equal(
        before[FEATURES],
        after[FEATURES]
    )


def test_deterministic_output():

    source = make_dataset()

    first = enrich_snapshots(source)

    second = enrich_snapshots(source)

    pd.testing.assert_frame_equal(first, second)


def test_duplicate_order_rejected():

    source = make_dataset()

    source = pd.concat([
        source,
        source.iloc[[0]]
    ], ignore_index=True)

    with pytest.raises(
        ValueError,
        match="Duplicate order snapshots"
    ):
        enrich_snapshots(source)


def test_missing_identifier_rejected():

    source = make_dataset()

    source.loc[0, "run_id"] = None

    with pytest.raises(
        ValueError,
        match="Missing snapshot identifiers"
    ):
        enrich_snapshots(source)


def test_inconsistent_route_context_rejected():

    source = make_dataset()

    source.loc[0, "telemetry_confidence"] = 0.5

    with pytest.raises(
        ValueError,
        match="Inconsistent route-level evidence"
    ):
        enrich_snapshots(source)


def test_feature_collision_rejected():

    source = make_dataset()

    source["evidence_state"] = "UNKNOWN"

    with pytest.raises(
        ValueError,
        match="Existing features"
    ):
        enrich_snapshots(source)


def test_missing_required_column_rejected():

    source = make_dataset().drop(
        columns=["remaining_due_min"]
    )

    with pytest.raises(
        ValueError,
        match="Missing required columns"
    ):
        enrich_snapshots(source)


def test_output_scores_and_states():

    source = make_dataset()

    result = enrich_snapshots(source)

    scores = [
        "telemetry_uncertainty_score",
        "operational_uncertainty_score",
        "order_uncertainty_score",
        "evidence_completeness_score",
        "combined_uncertainty_score"
    ]

    for column in scores:

        assert result[column].notna().all()
        assert result[column].between(0, 1).all()

    assert set(result.evidence_state).issubset({
        "WARMUP",
        "SUFFICIENT",
        "PARTIAL",
        "INSUFFICIENT"
    })

    assert (
        result.prediction_review_required
        == result.evidence_state.ne("SUFFICIENT")
    ).all()
