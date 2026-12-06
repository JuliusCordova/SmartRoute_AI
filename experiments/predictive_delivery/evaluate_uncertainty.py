"""Development-only evaluation of adaptive evidence uncertainty."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from adaptive_uncertainty import FEATURES, ROUTE_FEATURES
from enrich_uncertainty import enrich_snapshots


EXPECTED = {
    "train": (192509, 4563, 52),
    "calibration": (81056, 1990, 23),
}

HASHES = {
    "train": "ea7679603bcec15f639524838bb52d3ad9ee3d358a3f93c50c33d444e7a19c53",
    "calibration": "c030b41776b2975cfb86ea357b7c51b05c726d969271005b9a2b883d7c8a1010",
}

STATES = [
    "WARMUP",
    "SUFFICIENT",
    "PARTIAL",
    "INSUFFICIENT",
]

SCORES = [
    "telemetry_uncertainty_score",
    "operational_uncertainty_score",
    "order_uncertainty_score",
    "evidence_completeness_score",
    "combined_uncertainty_score",
]


def evaluate_partition(name, directory, output):

    source = directory / f"{name}.parquet"

    digest = hashlib.sha256(
        source.read_bytes()
    ).hexdigest()

    assert digest == HASHES[name]

    df = pd.read_parquet(source)

    rows, routes, templates = EXPECTED[name]

    assert df.shape == (rows, 44)
    assert df.run_id.nunique() == routes
    assert df.template_id.nunique() == templates
    assert not df.scenario.eq("breakdown").any()

    start = time.perf_counter()

    enriched = enrich_snapshots(df)

    elapsed = time.perf_counter() - start

    assert enriched.shape == (rows, 52)

    pd.testing.assert_frame_equal(
        enriched[df.columns],
        df.reset_index(drop=True)
    )

    assert enriched[SCORES].notna().all().all()

    for col in SCORES:
        assert enriched[col].between(0, 1).all()

    assert set(enriched.evidence_state).issubset(STATES)
    assert enriched.observation_warmup.isin([0, 1]).all()

    assert (
        enriched.prediction_review_required
        == enriched.evidence_state.ne("SUFFICIENT")
    ).all()

    route_consistency = (
        enriched.groupby(["run_id", "snapshot_at"])[
            ROUTE_FEATURES
        ].nunique(dropna=False)
    )

    assert route_consistency.eq(1).all().all()

    dimensions = [
        "telemetry_uncertainty_score",
        "operational_uncertainty_score",
        "order_uncertainty_score",
    ]

    np.testing.assert_allclose(
        enriched.combined_uncertainty_score,
        enriched[dimensions].max(axis=1)
    )

    np.testing.assert_allclose(
        enriched.evidence_completeness_score,
        1 - enriched[dimensions].mean(axis=1)
    )

    route_view = enriched.drop_duplicates(
        ["run_id", "snapshot_at"]
    )

    states = (
        enriched.evidence_state
        .value_counts()
        .reindex(STATES, fill_value=0)
    )

    state_report = pd.DataFrame({
        "state": STATES,
        "count": states.values,
        "percentage": states.values / rows * 100
    })

    state_report.to_csv(
        output / f"{name}_states.csv",
        index=False
    )

    scenario_report = (
        enriched.groupby("scenario")[
            SCORES + ["prediction_review_required"]
        ].mean()
    )

    scenario_report.to_csv(
        output / f"{name}_scenario_quality.csv"
    )

    state_by_scenario = pd.crosstab(
        enriched.scenario,
        enriched.evidence_state,
        normalize="index"
    ).reindex(columns=STATES, fill_value=0)

    state_by_scenario.to_csv(
        output / f"{name}_scenario_states.csv"
    )

    enriched[SCORES].describe().to_csv(
        output / f"{name}_score_quality.csv"
    )

    route_view[ROUTE_FEATURES].describe().to_csv(
        output / f"{name}_route_quality.csv"
    )

    summary = {
        "partition": name,
        "source_sha256": digest,
        "observations": rows,
        "routes": routes,
        "templates": templates,
        "route_snapshots": len(route_view),
        "input_columns": 44,
        "output_columns": 52,
        "new_features": len(FEATURES),
        "processing_seconds": round(elapsed, 4),
        "review_rate": float(
            enriched.prediction_review_required.mean()
        ),
        "warmup_rate": float(
            enriched.observation_warmup.mean()
        ),
        "score_means": enriched[SCORES].mean().to_dict(),
        "state_counts": {
            k: int(v) for k, v in states.items()
        },
        "original_data_preserved": True,
        "route_consistency": True,
        "status": "PASS"
    }

    print(f"\n=== {name.upper()} ===")
    print(json.dumps(summary, indent=2))

    print("\nSTATE DISTRIBUTION")
    print(state_report.to_string(index=False))

    print("\nSCENARIO QUALITY")
    print(scenario_report.round(4).to_string())

    return (
        summary,
        set(df.template_id),
        set(df.run_id)
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input", type=Path, required=True
    )

    parser.add_argument(
        "--out", type=Path, required=True
    )

    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)

    train, train_templates, train_routes = evaluate_partition(
        "train", args.input, args.out
    )

    cal, cal_templates, cal_routes = evaluate_partition(
        "calibration", args.input, args.out
    )

    assert train_templates.isdisjoint(cal_templates)
    assert train_routes.isdisjoint(cal_routes)

    comparison = pd.DataFrame({
        "train": train["score_means"],
        "calibration": cal["score_means"]
    })

    comparison["absolute_difference"] = (
        comparison.train - comparison.calibration
    ).abs()

    comparison.to_csv(
        args.out / "partition_comparison.csv"
    )

    print("\n=== TRAIN VS CALIBRATION ===")
    print(comparison.round(6).to_string())

    report = {
        "version": "2.4.5.4",
        "scope": "development_only",
        "total_observations": 273565,
        "partitions_disjoint": True,
        "reserved_data_used": False,
        "train": train,
        "calibration": cal,
        "status": "PASS"
    }

    (args.out / "validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print("\nPASS: Development uncertainty evaluation")


if __name__ == "__main__":
    main()
