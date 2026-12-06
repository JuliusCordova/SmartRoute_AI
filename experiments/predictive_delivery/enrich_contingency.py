"""Enrich predictive snapshots with operational contingency features."""

import argparse
from pathlib import Path

import pandas as pd

from contingency_features import (
    ROUTE_INPUTS,
    ROUTE_FEATURES,
    ORDER_INPUTS,
    ORDER_FEATURES,
    compute_route_features,
    compute_order_features,
    ContingencyConfig,
)


KEYS = ["run_id", "snapshot_at"]

CONTEXT_FEATURE = "current_planned_service_min"

FEATURES = (
    [CONTEXT_FEATURE]
    + ROUTE_FEATURES
    + ORDER_FEATURES
)


def enrich_snapshots(snapshots, config=None):

    cfg = config or ContingencyConfig()

    collisions = set(FEATURES) & set(snapshots.columns)

    if collisions:
        raise ValueError(f"Existing features: {collisions}")

    route_inputs = [
        col for col in ROUTE_INPUTS
        if col != CONTEXT_FEATURE
    ]

    required = set(
        KEYS
        + ["order_id", "stops_remaining",
           "target_planned_service_min"]
        + route_inputs
        + ORDER_INPUTS
    )

    missing = required - set(snapshots.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    if snapshots[KEYS + ["order_id"]].isna().any().any():
        raise ValueError("Missing snapshot identifiers")

    if snapshots.duplicated(KEYS + ["order_id"]).any():
        raise ValueError("Duplicate order snapshots")

    original = snapshots.reset_index(drop=True).copy()

    groups = original.groupby(KEYS, sort=False)

    current = original[
        original.stops_remaining.eq(0)
    ].copy()

    if current.duplicated(KEYS).any():
        raise ValueError("Duplicate current stop")

    if len(current) != groups.ngroups:
        raise ValueError("Missing current stop")

    consistency = (
        groups[route_inputs]
        .nunique(dropna=False)
        .gt(1)
    )

    if consistency.any().any():
        raise ValueError("Inconsistent route-level context")

    route_context = current[
        KEYS + route_inputs
        + ["target_planned_service_min"]
    ].rename(columns={
        "target_planned_service_min": CONTEXT_FEATURE
    }).reset_index(drop=True)

    route_features = compute_route_features(
        route_context, cfg
    )

    route_output = pd.concat([
        route_context[KEYS + [CONTEXT_FEATURE]],
        route_features
    ], axis=1)

    result = original.merge(
        route_output,
        on=KEYS,
        how="left",
        validate="many_to_one",
        sort=False
    )

    order_features = compute_order_features(result, cfg)

    result = pd.concat(
        [result, order_features],
        axis=1
    )

    assert len(result) == len(original)

    pd.testing.assert_frame_equal(
        result[original.columns],
        original
    )

    return result


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)

    args = parser.parse_args()

    snapshots = pd.read_parquet(args.input)

    print("INPUT SNAPSHOTS:", len(snapshots), flush=True)
    print("INPUT COLUMNS:", len(snapshots.columns))
    print("ROUTES:", snapshots.run_id.nunique())

    result = enrich_snapshots(snapshots)

    args.out.parent.mkdir(parents=True, exist_ok=True)

    result.to_parquet(args.out, index=False)

    print("OUTPUT SNAPSHOTS:", len(result))
    print("OUTPUT COLUMNS:", len(result.columns))
    print("NEW FEATURES:", len(FEATURES))
    print("OUTPUT:", args.out)
    print("PASS: Contingency enrichment completed")


if __name__ == "__main__":
    main()
