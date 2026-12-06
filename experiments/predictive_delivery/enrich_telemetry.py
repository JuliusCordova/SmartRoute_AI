"""Enrich predictive snapshots with causal GPS features."""

import argparse
from pathlib import Path

import pandas as pd

from telemetry_features import compute_features, FEATURES


def enrich_snapshots(snapshots, gps):

    collisions = set(FEATURES) & set(snapshots.columns)

    if collisions:
        raise ValueError(f"Existing feature columns: {collisions}")

    keys = ["run_id", "snapshot_at"]

    if snapshots[keys].isna().any().any():
        raise ValueError("Missing snapshot keys")

    if gps[["run_id", "observed_at"]].isna().any().any():
        raise ValueError("Missing GPS keys")

    unique = snapshots[keys].drop_duplicates()

    gps_groups = gps.groupby("run_id", sort=False)

    available = set(gps_groups.groups)

    empty = gps.iloc[0:0]

    records = []

    for run_id, group in unique.groupby("run_id", sort=False):

        history = (
            gps_groups.get_group(run_id)
            if run_id in available
            else empty
        )

        history = history.sort_values("observed_at")

        for timestamp in group.snapshot_at:

            values = compute_features(history, timestamp)

            records.append({
                "run_id": run_id,
                "snapshot_at": timestamp,
                **values
            })

    features = pd.DataFrame(
        records,
        columns=keys + FEATURES
    )

    result = snapshots.merge(
        features,
        on=keys,
        how="left",
        validate="many_to_one",
        sort=False
    )

    assert len(result) == len(snapshots)

    return result


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)

    parser.add_argument("--limit-runs", type=int, default=None)

    args = parser.parse_args()

    snapshots = pd.read_parquet(
        args.data / "snapshots.parquet"
    )

    if args.limit_runs is not None:

        selected = (
            snapshots.run_id.drop_duplicates()
            .head(args.limit_runs)
        )

        snapshots = snapshots[
            snapshots.run_id.isin(selected)
        ].copy()

    gps = pd.read_parquet(
        args.data / "gps.parquet",
        columns=[
            "run_id",
            "observed_at",
            "lat",
            "lon",
            "gps_missing"
        ],
        filters=[
            ("run_id", "in", snapshots.run_id.unique().tolist())
        ]
    )

    print("INPUT SNAPSHOTS:", len(snapshots), flush=True)
    print("INPUT GPS:", len(gps), flush=True)
    print("ROUTE RUNS:", snapshots.run_id.nunique(), flush=True)

    result = enrich_snapshots(snapshots, gps)

    args.out.parent.mkdir(parents=True, exist_ok=True)

    result.to_parquet(args.out, index=False)

    print("OUTPUT SNAPSHOTS:", len(result))
    print("OUTPUT COLUMNS:", len(result.columns))
    print("NEW FEATURES:", len(FEATURES))
    print("OUTPUT:", args.out)
    print("PASS: Telemetry enrichment completed")


if __name__ == "__main__":
    main()
