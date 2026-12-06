"""Enrich delivery snapshots with adaptive evidence uncertainty."""

import argparse
from pathlib import Path

import pandas as pd

from adaptive_uncertainty import (
    ROUTE_INPUTS,
    ORDER_INPUTS,
    ROUTE_FEATURES,
    FEATURES,
    UncertaintyConfig,
    compute_route_uncertainty,
    combine_uncertainty,
)


KEYS = ["run_id", "snapshot_at"]


def enrich_snapshots(snapshots, config=None):

    cfg = config or UncertaintyConfig()

    collisions = set(FEATURES) & set(snapshots.columns)

    if collisions:
        raise ValueError(
            f"Existing features: {collisions}"
        )

    required = set(
        KEYS + ["order_id"]
        + ROUTE_INPUTS
        + ORDER_INPUTS
    )

    missing = required - set(snapshots.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    identifiers = KEYS + ["order_id"]

    if snapshots[identifiers].isna().any().any():
        raise ValueError("Missing snapshot identifiers")

    if snapshots.duplicated(identifiers).any():
        raise ValueError("Duplicate order snapshots")

    original = snapshots.reset_index(
        drop=True
    ).copy()

    groups = original.groupby(KEYS, sort=False)

    consistency = (
        groups[ROUTE_INPUTS]
        .nunique(dropna=False)
        .gt(1)
    )

    if consistency.any().any():
        raise ValueError(
            "Inconsistent route-level evidence"
        )

    route_context = (
        original[KEYS + ROUTE_INPUTS]
        .drop_duplicates(KEYS)
        .reset_index(drop=True)
    )

    route_features = compute_route_uncertainty(
        route_context,
        cfg
    )

    route_output = pd.concat([
        route_context[KEYS],
        route_features
    ], axis=1)

    result = original.merge(
        route_output,
        on=KEYS,
        how="left",
        validate="many_to_one",
        sort=False
    )

    uncertainty = combine_uncertainty(
        result,
        cfg
    )

    output = pd.concat([
        original,
        uncertainty[FEATURES]
    ], axis=1)

    assert len(output) == len(original)

    pd.testing.assert_frame_equal(
        result[original.columns],
        original
    )

    pd.testing.assert_frame_equal(
        output[original.columns],
        original
    )

    assert list(output.columns) == (
        list(original.columns) + FEATURES
    )

    return output


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input", type=Path, required=True
    )

    parser.add_argument(
        "--out", type=Path, required=True
    )

    args = parser.parse_args()

    snapshots = pd.read_parquet(args.input)

    print("INPUT SNAPSHOTS:", len(snapshots))
    print("INPUT COLUMNS:", len(snapshots.columns))
    print("ROUTES:", snapshots.run_id.nunique())

    result = enrich_snapshots(snapshots)

    args.out.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    result.to_parquet(args.out, index=False)

    print("OUTPUT SNAPSHOTS:", len(result))
    print("OUTPUT COLUMNS:", len(result.columns))
    print("NEW FEATURES:", len(FEATURES))
    print("OUTPUT:", args.out)

    print("PASS: Adaptive uncertainty enrichment")


if __name__ == "__main__":
    main()
