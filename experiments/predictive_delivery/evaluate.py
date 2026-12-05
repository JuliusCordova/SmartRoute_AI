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
from xgboost import XGBClassifier, DMatrix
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
    # Include target service; discount observed elapsed service on active stop.
    target = df.get("target_planned_service_min", 2.)
    elapsed = df.get("current_service_elapsed_min", 0.)
    active = df.get("service_in_progress", 0.)
    eta += target - np.minimum(elapsed, target) * active * (df.stops_remaining == 0)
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


def order_metrics(df, score, threshold):
    a = df[["order_id", "minute", "due_min", "delivery_late"]].copy()
    a["alert"] = np.asarray(score) >= threshold
    a["early"] = a.alert & (a.minute < a.due_min)
    orders = a.groupby("order_id").agg(late=("delivery_late","first"),
                                      alerted=("alert","any"), early=("early","any"))
    late = orders.late.astype(bool)
    early = a[a.early & a.delivery_late.eq(1)]
    lead = (early.due_min - early.minute).groupby(early.order_id).max()
    return dict(order_alert_rate=float(orders.alerted.mean()),
                order_precision=float(late[orders.alerted].mean()) if orders.alerted.any() else 0.,
                early_order_recall=float(orders.early[late].mean()) if late.any() else np.nan,
                false_alert_rate=float(orders.alerted[~late].mean()) if (~late).any() else np.nan,
                early_median_lead_min=float(lead.median()) if len(lead) else np.nan,
                early_mean_lead_all_late=float(lead.sum()/late.sum()) if late.any() else np.nan)


def budget_threshold(df, score, budget):
    # Select using calibration data only. Ties are conservative.
    peaks = pd.DataFrame({"order_id":df.order_id.to_numpy(), "score":np.asarray(score)}).groupby("order_id").score.max()
    if not 0 < budget < 1:
        raise ValueError("budget must be between zero and one")
    allowed = int(np.floor(len(peaks)*budget))
    ranked = np.sort(peaks.to_numpy())[::-1]
    return float(np.nextafter(ranked[allowed], np.inf))


def hybrid_inputs(df, xgb_raw):
    return np.column_stack([logit(xgb_raw).ravel(), logit(baseline(df)).ravel(),
                            df.gps_age_min.to_numpy(), df.recent_speed_kmh.to_numpy()])


def tree_shap_values(model, sample):
    # XGBoost native exact TreeSHAP; final column is the bias contribution.
    booster = model.get_booster()
    matrix = DMatrix(sample)
    contributions = booster.predict(matrix, pred_contribs=True, approx_contribs=False)
    margin = booster.predict(matrix, output_margin=True)
    if contributions.shape != (len(sample), len(sample.columns)+1):
        raise ValueError("Unexpected TreeSHAP shape")
    np.testing.assert_allclose(contributions.sum(axis=1), margin, rtol=1e-4, atol=1e-4)
    return contributions[:, :-1]


def evaluate(df, model_dir=None, report_dir=None):
    if "target_version" not in df or not df.target_version.eq("completion_v1").all():
        raise ValueError("Expected completion_v1 dataset; regenerate legacy arrival labels")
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
    # Fit fusion on calibration groups only; never fit on test or breakdown.
    fusion = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    fusion.fit(hybrid_inputs(cal, models["xgboost"].predict_proba(cal[FEATURES])[:,1]), cal.delivery_late)

    def predict(data):
        scores = {"eta_rule": baseline(data)}
        for name,m in models.items():
            scores[name] = calibrators[name].predict_proba(logit(m.predict_proba(data[FEATURES])[:,1]))[:,1]
        scores["hybrid"] = fusion.predict_proba(hybrid_inputs(
            data, models["xgboost"].predict_proba(data[FEATURES])[:,1]))[:,1]
        return scores

    cal_scores = predict(cal)
    thresholds = {name: {budget: budget_threshold(cal, score, budget)
                         for budget in (.2,.3,.4,.5)}
                  for name,score in cal_scores.items()}
    if model_dir is not None:
        import joblib
        model_dir.mkdir(parents=True, exist_ok=True)
        for name, model in models.items():
            joblib.dump({"model": model, "calibrator": calibrators[name],
                         "features": FEATURES, "synthetic_only": True, "target_version": "completion_v1"},
                        model_dir / (name + ".joblib"))
        joblib.dump({"model": models["xgboost"], "fusion": fusion,
                     "features": FEATURES, "synthetic_only": True, "target_version": "completion_v1",
                     "thresholds": thresholds["hybrid"]}, model_dir/"hybrid.joblib")
    rows, budget_rows = [], []
    for label, part in [("in_distribution",normal),("reserved_breakdown",holdout)]:
        if part.empty:
            continue
        groups = [(label,part)] + [(label+"/"+s,g) for s,g in part.groupby("scenario")]
        for group, data in groups:
            scores = predict(data)
            for name, score in scores.items():
                rows.append(dict(split=group, model=name, **metrics(data, score)))
                for budget, threshold in thresholds[name].items():
                    budget_rows.append(dict(split=group, model=name, target_budget=budget,
                                            threshold=threshold, **order_metrics(data,score,threshold)))
    if report_dir is not None:
        pd.DataFrame(budget_rows).to_csv(report_dir/"alert_budget.csv", index=False)
        sample = normal[FEATURES].sample(n=min(1000,len(normal)), random_state=42)
        values = tree_shap_values(models["xgboost"], sample)
        pd.DataFrame({"feature":FEATURES,"mean_abs_shap":np.abs(values).mean(axis=0)}).sort_values(
            "mean_abs_shap",ascending=False).to_csv(report_dir/"shap_importance.csv",index=False)
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, default=Path("results"))
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results = evaluate(pd.read_parquet(args.data/"snapshots.parquet"), args.out/"models", args.out)
    results.to_csv(args.out/"metrics.csv", index=False)
    print(results.to_string(index=False))
    budgets = pd.read_csv(args.out/"alert_budget.csv")
    print("ORDER ALERT BUDGETS (thresholds learned on calibration)")
    print(budgets[budgets.split.isin(["in_distribution","reserved_breakdown"])].to_string(index=False))
    print("XGBOOST SHAP (raw model margin)")
    print(pd.read_csv(args.out/"shap_importance.csv").to_string(index=False))


if __name__ == "__main__":
    main()
