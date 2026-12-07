"""SmartRoute V2.4.5.5 development-only comparative training."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier, XGBRegressor

from evaluate import (
    logit,
    metrics,
    order_metrics,
    budget_threshold,
)

from regress import prepare, errors, weights
from retraining_features import FEATURE_SETS


EXPECTED = {
    "train": (
        192509,
        4563,
        52,
        "a1bf1e13f31ecf2702279d80bb9fc48367a2171e78a89867d851b4dedf80015f",
    ),
    "calibration": (
        81056,
        1990,
        23,
        "162e7470f36badb5482a8bd59753ca9eb2d82d46540daa3ac569c9c8066e4037",
    ),
}


def load_partition(directory, name):

    source = directory / f"{name}_enriched.parquet"

    rows, routes, templates, expected_hash = EXPECTED[name]

    actual_hash = hashlib.sha256(
        source.read_bytes()
    ).hexdigest()

    assert actual_hash == expected_hash

    df = pd.read_parquet(source)

    assert df.shape == (rows, 52)
    assert df.run_id.nunique() == routes
    assert df.template_id.nunique() == templates
    assert df.target_version.eq("completion_v1").all()
    assert not df.scenario.eq("breakdown").any()
    assert set(df.delivery_late.unique()) == {0, 1}

    assert not df.duplicated(
        ["run_id", "order_id", "snapshot_at"]
    ).any()

    print(f"PASS: {name} verified — {rows} observations")

    return df


def matrix(df, features):

    # Preserve missing observations for native tree handling.
    x = df[features].astype(float)

    return x.replace([np.inf, -np.inf], np.nan)


def classifiers():

    return {
        "random_forest": RandomForestClassifier(
            n_estimators=100,
            max_depth=12,
            random_state=42,
            n_jobs=2,
        ),
        "xgboost": XGBClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=.08,
            random_state=42,
            n_jobs=2,
            eval_metric="logloss",
        ),
    }


def regressors():

    return {
        "random_forest": RandomForestRegressor(
            n_estimators=80,
            max_depth=14,
            min_samples_leaf=5,
            n_jobs=2,
            random_state=42,
        ),
        "xgboost": XGBRegressor(
            n_estimators=140,
            max_depth=5,
            learning_rate=.08,
            n_jobs=2,
            random_state=42,
            objective="reg:squarederror",
        ),
    }


def run_classification(train, cal, models_dir):

    rows = []

    for variant, features in FEATURE_SETS.items():

        xtr = matrix(train, features)
        xca = matrix(cal, features)

        for name, model in classifiers().items():

            start = time.perf_counter()

            model.fit(xtr, train.delivery_late)

            raw = model.predict_proba(xca)[:, 1]

            calibrator = LogisticRegression().fit(
                logit(raw),
                cal.delivery_late
            )

            scores = calibrator.predict_proba(
                logit(raw)
            )[:, 1]

            threshold = budget_threshold(
                cal, scores, .4
            )

            model_id = f"late_{variant}_{name}"

            joblib.dump(
                {
                    "model": model,
                    "calibrator": calibrator,
                    "features": features,
                    "threshold": threshold,
                    "target_budget": .4,
                    "synthetic_only": True,
                    "target_version": "completion_v1",
                },
                models_dir / f"{model_id}.joblib"
            )

            result = {
                "model": model_id,
                "variant": variant,
                "algorithm": name,
                "split": "calibration",
                "features": len(features),
                "threshold": threshold,
                **metrics(cal, scores, threshold),
                **order_metrics(cal, scores, threshold),
                "seconds": time.perf_counter() - start,
            }

            rows.append(result)

            print(
                f"PASS: {model_id}",
                f"AP={result['average_precision']:.6f}"
            )

    return pd.DataFrame(rows)


def run_regression(train, cal, models_dir):

    rows = []

    for target in [
        "completion_remaining_min",
        "service_duration_min",
    ]:

        tr, ytr = prepare(train, target)
        ca, yca = prepare(cal, target)

        for variant, features in FEATURE_SETS.items():

            xtr = matrix(tr, features)
            xca = matrix(ca, features)

            for name, model in regressors().items():

                start = time.perf_counter()

                model.fit(
                    xtr, ytr,
                    sample_weight=weights(tr)
                )

                pred = np.maximum(
                    0, model.predict(xca)
                )

                residual = np.abs(
                    np.asarray(yca) - pred
                )

                radius = float(
                    np.quantile(residual, .9)
                )

                model_id = f"{target}_{variant}_{name}"

                joblib.dump(
                    {
                        "model": model,
                        "features": features,
                        "target": target,
                        "interval_radius_min": radius,
                        "synthetic_only": True,
                        "target_version": "completion_v1",
                    },
                    models_dir / f"{model_id}.joblib"
                )

                result = {
                    "model": model_id,
                    "target": target,
                    "variant": variant,
                    "algorithm": name,
                    "split": "calibration",
                    "features": len(features),
                    **errors(yca, pred),
                    "interval_radius_min": radius,
                    "interval_coverage": float(
                        (residual <= radius).mean()
                    ),
                    "seconds": time.perf_counter() - start,
                }

                rows.append(result)

                print(
                    f"PASS: {model_id}",
                    f"MAE={result['mae_min']:.6f}"
                )

    return pd.DataFrame(rows)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input", type=Path, required=True
    )

    parser.add_argument(
        "--out", type=Path, required=True
    )

    args = parser.parse_args()

    train = load_partition(args.input, "train")
    cal = load_partition(args.input, "calibration")

    assert set(train.template_id).isdisjoint(
        cal.template_id
    )

    assert set(train.run_id).isdisjoint(cal.run_id)

    models_dir = args.out / "models"
    models_dir.mkdir(parents=True, exist_ok=False)

    classification = run_classification(
        train, cal, models_dir
    )

    regression = run_regression(
        train, cal, models_dir
    )

    classification.to_csv(
        args.out / "classification_metrics.csv",
        index=False
    )

    regression.to_csv(
        args.out / "regression_metrics.csv",
        index=False
    )

    assert len(classification) == 4
    assert len(regression) == 8
    assert len(list(models_dir.glob("*.joblib"))) == 12

    report = {
        "version": "2.4.5.5",
        "scope": "development_training_and_calibration",
        "train_observations": len(train),
        "calibration_observations": len(cal),
        "classification_models": 4,
        "regression_models": 8,
        "reserved_data_used": False,
        "feature_sets": FEATURE_SETS,
        "status": "PASS",
    }

    (args.out / "validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print("\n=== CLASSIFICATION ===")
    print(classification.to_string(index=False))

    print("\n=== REGRESSION ===")
    print(regression.to_string(index=False))

    print("\nPASS: Comparative training completed")


if __name__ == "__main__":
    main()
