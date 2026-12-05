"""Offline completion and service duration regression. No deployment."""
import argparse
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from xgboost import XGBRegressor
from simulate import FEATURES
from evaluate import split


def prepare(df, target):
    if not df.target_version.eq("completion_v1").all():
        raise ValueError("Expected completion_v1")
    if target == "completion_remaining_min":
        return df, df.completion_min - df.minute
    if target == "service_duration_min":
        # Only pre-start snapshots; after-start duration requires a separate residual-service task.
        before = df[df.minute < df.arrival_min]
        return before, before.completion_min - before.arrival_min
    raise ValueError("Unknown target")


def rule(df, target):
    if target == "service_duration_min":
        return df.mean_service_min.to_numpy()
    travel = df.distance_remaining_km / df.recent_speed_kmh.clip(lower=5) * 60
    current = df.service_in_progress * df.current_service_elapsed_min
    service = df.stops_remaining * df.mean_service_min + df.target_planned_service_min
    return (travel + np.maximum(0, service-current)).to_numpy()


def errors(y, pred):
    residual = np.asarray(pred)-np.asarray(y)
    return dict(rows=len(y), mae_min=mean_absolute_error(y,pred),
                rmse_min=float(np.sqrt(mean_squared_error(y,pred))),
                bias_min=float(residual.mean()), within_5min=float((np.abs(residual)<=5).mean()),
                p90_abs_error_min=float(np.quantile(np.abs(residual),.9)))


def weights(df):
    # Equal aggregate weight per delivery rather than per GPS snapshot.
    return 1 / df.groupby("order_id").order_id.transform("size").to_numpy()


def evaluate_regression(df, out):
    train, cal, normal, holdout = split(df)
    rows = []
    out.mkdir(parents=True,exist_ok=True)
    model_dir = out/"models"
    model_dir.mkdir(exist_ok=True)
    for target in ("completion_remaining_min","service_duration_min"):
        tr,ytr = prepare(train,target)
        ca,yca = prepare(cal,target)
        models = {
            "random_forest":RandomForestRegressor(n_estimators=80,max_depth=14,min_samples_leaf=5,n_jobs=2,random_state=42),
            "xgboost":XGBRegressor(n_estimators=140,max_depth=5,learning_rate=.08,n_jobs=2,random_state=42,objective="reg:squarederror"),
        }
        for model in models.values():
            model.fit(tr[FEATURES],ytr,sample_weight=weights(tr))
        for name,model in models.items():
            joblib.dump({"model":model,"features":FEATURES,"target":target,"synthetic_only":True,
                         "target_version":"completion_v1"},model_dir/f"{target}_{name}.joblib")
        predictors={"rule":lambda d:rule(d,target)}
        for name,model in models.items():
            predictors[name]=lambda d,m=model: np.maximum(0,m.predict(d[FEATURES]))
        for name,predict in predictors.items():
            # Empirical interval half-width estimated only on calibration observations;
            # not a formal independent conformal guarantee for correlated snapshots.
            radius=float(np.quantile(np.abs(np.asarray(yca)-predict(ca)),.9))
            for label,part in (("in_distribution",normal),("reserved_breakdown",holdout)):
                for group,data in [(label,part)]+[(label+"/"+s,g) for s,g in part.groupby("scenario")]:
                    ds,y=prepare(data,target)
                    if ds.empty:
                        continue
                    pred=predict(ds)
                    rows.append(dict(target=target,split=group,model=name,**errors(y,pred),
                                     interval_radius_min=radius,
                                     interval_coverage=float((np.abs(np.asarray(y)-pred)<=radius).mean())))
    result=pd.DataFrame(rows)
    result.to_csv(out/"regression_metrics.csv",index=False)
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=Path("data"))
    p.add_argument("--out",type=Path,default=Path("results"))
    a=p.parse_args()
    result=evaluate_regression(pd.read_parquet(a.data/"snapshots.parquet"),a.out)
    print("TEMPORAL REGRESSION METRICS (minutes)")
    print(result[result.split.isin(["in_distribution","reserved_breakdown"])].to_string(index=False))


if __name__=="__main__":
    main()
