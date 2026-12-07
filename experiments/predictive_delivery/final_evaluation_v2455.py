"""Frozen model evaluation. Inference only. No retraining."""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from evaluate import logit, metrics, order_metrics
from regress import prepare, errors
from enrich_uncertainty import enrich_snapshots
from retraining_features import FEATURE_SETS


SOURCE_SHA = (
    "496e9634d859b534e8f41bd1edb83570e"
    "45dbde54959c424c9b72866243b2343"
)

SPLIT_SHA = (
    "42fe334ade71cfec6a7f5f2e67e872a2b"
    "b847cbec1d174c427c0def5b8e188ff"
)

EXPECTED = {
    "test": (84016, 10660, 2132, 25),
    "reserved_breakdown": (20579, 1840, 368, 25),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(
            stream, "sha256"
        ).hexdigest()


def matrix(df, features):
    return df[features].astype(float).replace(
        [np.inf, -np.inf], np.nan
    )


def load_partitions(data_path, split_path):

    assert digest(data_path) == SOURCE_SHA
    assert digest(split_path) == SPLIT_SHA

    manifest = json.loads(split_path.read_text())

    assert manifest["baseline_version"] == "2.4.4"

    definitions = manifest["partitions"]

    train_ids = set(
        definitions["train"]["template_ids"]
    )

    cal_ids = set(
        definitions["calibration"]["template_ids"]
    )

    test_ids = set(
        definitions["test"]["template_ids"]
    )

    breakdown_ids = set(
        definitions["reserved_breakdown"]["template_ids"]
    )

    assert train_ids.isdisjoint(cal_ids)
    assert train_ids.isdisjoint(test_ids)
    assert cal_ids.isdisjoint(test_ids)
    assert test_ids == breakdown_ids

    source = pd.read_parquet(data_path)

    assert source.shape == (432616, 44)

    assert source.target_version.eq(
        "completion_v1"
    ).all()

    held = source[
        source.template_id.isin(test_ids)
    ].copy()

    parts = {
        "test": held[
            held.scenario.ne("breakdown")
        ].copy(),
        "reserved_breakdown": held[
            held.scenario.eq("breakdown")
        ].copy(),
    }

    result = {}

    for name, df in parts.items():

        expected = EXPECTED[name]

        actual = (
            len(df),
            df.order_id.nunique(),
            df.run_id.nunique(),
            df.template_id.nunique(),
        )

        assert actual == expected

        definition = definitions[name]

        assert actual == (
            definition["observations"],
            definition["orders"],
            definition["routes"],
            definition["templates"],
        )

        assert set(df.template_id) == set(
            definition["template_ids"]
        )

        assert set(df.template_id).isdisjoint(
            train_ids | cal_ids
        )

        assert not df.duplicated(
            ["run_id", "order_id", "snapshot_at"]
        ).any()

        enriched = enrich_snapshots(df)

        assert enriched.shape == (len(df), 52)

        pd.testing.assert_frame_equal(
            enriched[df.columns].reset_index(drop=True),
            df.reset_index(drop=True),
        )

        result[name] = enriched

        print(
            f"PASS: {name} — {actual}",
            flush=True
        )

    assert set(result["test"].run_id).isdisjoint(
        result["reserved_breakdown"].run_id
    )

    return result


def groups(partitions):

    for name, df in partitions.items():

        yield name, df

        for scenario, subset in df.groupby("scenario"):

            yield f"{name}/{scenario}", subset


def evaluate_classifier(model_id, bundle, partitions):

    rows = []

    features = bundle["features"]
    threshold = float(bundle["threshold"])

    assert bundle["target_budget"] == .4

    for split, df in groups(partitions):

        x = matrix(df, features)

        raw = bundle["model"].predict_proba(x)[:, 1]

        score = bundle["calibrator"].predict_proba(
            logit(raw)
        )[:, 1]

        assert np.isfinite(score).all()
        assert ((score >= 0) & (score <= 1)).all()

        rows.append({
            "model": model_id,
            "split": split,
            "features": len(features),
            "threshold": threshold,
            **metrics(df, score, threshold),
            **order_metrics(df, score, threshold),
        })

    return rows


def evaluate_regressor(model_id, bundle, partitions):

    rows = []

    features = bundle["features"]
    target = bundle["target"]

    radius = float(bundle["interval_radius_min"])

    assert np.isfinite(radius)
    assert radius >= 0

    for split, df in groups(partitions):

        data, y = prepare(df, target)

        if data.empty:
            continue

        pred = np.maximum(
            0,
            bundle["model"].predict(
                matrix(data, features)
            ),
        )

        assert np.isfinite(pred).all()

        residual = np.abs(np.asarray(y) - pred)

        rows.append({
            "model": model_id,
            "target": target,
            "split": split,
            "features": len(features),
            **errors(y, pred),
            "interval_radius_min": radius,
            "interval_width_min": 2 * radius,
            "interval_coverage": float(
                (residual <= radius).mean()
            ),
        })

    return rows


def main():

    parser = argparse.ArgumentParser()

    for arg in ["data", "split", "models", "contract", "out"]:

        parser.add_argument(
            f"--{arg}", type=Path, required=True
        )

    args = parser.parse_args()

    contract = json.loads(args.contract.read_text())

    assert contract["status"] == (
        "FROZEN_BEFORE_RESERVED_EVALUATION"
    )

    assert contract["training_run"] == "47746789407"

    policy = contract["evaluation_policy"]

    assert policy["reserved_data_used"] is False
    assert policy["retraining_allowed"] is False
    assert policy["recalibration_allowed"] is False
    assert policy["threshold_adjustment_allowed"] is False

    hashes = contract["model_hashes"]

    assert len(hashes) == 12

    assert set(hashes) == {
        path.name for path in args.models.glob("*.joblib")
    }

    # Verify every binary before deserialization.

    for filename, expected in hashes.items():

        assert digest(args.models / filename) == expected

    partitions = load_partitions(args.data, args.split)

    classification = []
    regression = []

    for filename in sorted(hashes):

        path = args.models / filename

        model_id = path.stem

        bundle = joblib.load(path)

        variant = "M3" if "_M3_" in model_id else "M0"

        assert bundle["features"] == FEATURE_SETS[variant]
        assert bundle["synthetic_only"] is True
        assert bundle["target_version"] == "completion_v1"

        if model_id.startswith("late_"):

            classification.extend(
                evaluate_classifier(
                    model_id, bundle, partitions
                )
            )

        else:

            regression.extend(
                evaluate_regressor(
                    model_id, bundle, partitions
                )
            )

        print(f"PASS: {model_id}", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)

    cls = pd.DataFrame(classification)
    reg = pd.DataFrame(regression)

    assert cls.model.nunique() == 4
    assert reg.model.nunique() == 8

    cls.to_csv(
        args.out / "classification_metrics.csv",
        index=False,
    )

    reg.to_csv(
        args.out / "regression_metrics.csv",
        index=False,
    )

    report = {
        "version": "2.4.5.5",
        "training_run": contract["training_run"],
        "contract_sha256": digest(args.contract),
        "dataset_sha256": SOURCE_SHA,
        "split_sha256": SPLIT_SHA,
        "models_verified": len(hashes),
        "test_observations": len(partitions["test"]),
        "breakdown_observations": len(
            partitions["reserved_breakdown"]
        ),
        "retraining_performed": False,
        "recalibration_performed": False,
        "threshold_adjustment_performed": False,
        "synthetic_only": True,
        "status": "PASS",
    }

    (args.out / "validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print("\n=== CLASSIFICATION ===")

    print(cls[cls.split.isin([
        "test", "test/gps_loss", "reserved_breakdown"
    ])].to_string(index=False))

    print("\n=== REGRESSION ===")

    print(reg[reg.split.isin([
        "test", "test/gps_loss", "reserved_breakdown"
    ])].to_string(index=False))

    print("\nPASS: Frozen model evaluation completed")


if __name__ == "__main__":
    main()
