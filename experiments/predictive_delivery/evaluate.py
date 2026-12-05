"""Grouped offline benchmark; outputs metrics, never deploys a model."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, brier_score_loss, recall_score, precision_score
from xgboost import XGBClassifier
from simulate import FEATURES


def split(df):
    train_cal, test = next(GroupShuffleSplit(n_splits=1, test_size=.25, random_state=42)
                           .split(df, groups=df.template_id))
    pool = df.iloc[train_cal]
    tr, ca = next(GroupShuffleSplit(n_splits=1, test_size=.30, random_state=43)
                  .split(pool, groups=pool.template_id))
    train, cal, held = pool.iloc[tr], pool.iloc[ca], df.iloc[test]
    train = train[train.scenario != "breakdown"]
    cal = cal[cal.scenario != "breakdown"]
    assert not set(train.template_id) & set(held.template_id)
    assert not set(cal.template_id) & set(held.template_id)
    assert not set(train.template_id) & set(cal.template_id)
    return train, cal, held[held.scenario != "breakdown"], held[held.scenario == "breakdown"]


def baseline(df):
    eta = df.distance_remaining_km / df.recent_speed_kmh.clip(lower=5) * 60
    eta += df.stops_remaining * df.mean_service_min
    return 1 / (1 + np.exp(-np.clip((eta-df.remaining_due_min)/8, -50, 50)))


def logit(p):
    p = np.clip(np.asarray(p), 1e-6, 1-1e-6)
    return np.log(p/(1-p)).reshape(-1,1)


def metrics(df, score, threshold=.7):
    y = df.delivery_late
    alert = np.asarray(score) >= threshold
    flagged = df.loc[alert & (y == 1)].copy()
    lead = (flagged.due_min - flagged.minute).groupby(flagged.order_id).max().clip(lower=0)
    late_orders = df.loc[y == 1, "order_id"].nunique()
    return dict(rows=len(df), late_prevalence=float(y.mean()),
                average_precision=average_precision_score(y, score) if y.nunique()==2 else np.nan,
                brier=brier_score_loss(y, score),
                recall=recall_score(y, alert, zero_division=0),
                precision=precision_score(y, alert, zero_division=0),
                late_order_detection=len(lead)/late_orders if late_orders else np.nan,
                median_lead_min=float(lead.median()) if len(lead) else np.nan)


def evaluate(df, model_dir=None):
    train, cal, normal, holdout = split(df)
    for name, part in (("train", train), ("calibration", cal)):
        if part.delivery_late.nunique() < 2:
            raise ValueError(f"{name} requires both classes; increase runs")
    models = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "random_forest": RandomForestClassifier(n_estimators=100, max_depth=12, random_state=42, n_jobs=2),
        "xgboost": XGBClassifier(n_estimators=120, max_depth=4, learning_rate=.08,
                                 random_state=42, n_jobs=2, eval_metric="logloss"),
    }
    for model in models.values():
        model.fit(train[FEATURES], train.delivery_late)
    calibrators = {name: LogisticRegression().fit(logit(m.predict_proba(cal[FEATURES])[:,1]), cal.delivery_late)
                   for name,m in models.items()}
    if model_dir is not None:
        import joblib
        model_dir.mkdir(parents=True, exist_ok=True)
        for name, model in models.items():
            joblib.dump({"model": model, "calibrator": calibrators[name],
                         "features": FEATURES, "synthetic_only": True},
                        model_dir / (name + ".joblib"))
    rows = []
    for label, part in [("in_distribution",normal),("reserved_breakdown",holdout)]:
        if part.empty:
            continue
        groups = [(label,part)] + [(label+"/"+s,g) for s,g in part.groupby("scenario")]
        for group, data in groups:
            scores = {"eta_rule": baseline(data)}
            for name,m in models.items():
                scores[name] = calibrators[name].predict_proba(logit(m.predict_proba(data[FEATURES])[:,1]))[:,1]
            for name, score in scores.items():
                rows.append(dict(split=group, model=name, **metrics(data, score)))
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, default=Path("results"))
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results = evaluate(pd.read_parquet(args.data/"snapshots.parquet"), args.out/"models")
    results.to_csv(args.out/"metrics.csv", index=False)
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
