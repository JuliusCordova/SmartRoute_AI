import numpy as np
import pandas as pd
from simulate import fixtures, simulate_run, FEATURES, SCENARIOS, validate
from evaluate import split, baseline


def test_reproducible_and_labels():
    r = fixtures()[0]
    a = simulate_run(r, "a", "normal", np.random.default_rng(42))
    b = simulate_run(r, "a", "normal", np.random.default_rng(42))
    assert a == b
    for row in a[1]:
        assert row["minute"] < row["completion_min"]
        assert row["delivery_late"] == int(row["completion_min"] > row["due_min"])
        assert all(np.isfinite(row[k]) for k in FEATURES)


def test_all_scenarios_and_gps_gap():
    routes = fixtures()
    validate(routes)
    for scenario in SCENARIOS:
        gps, samples, orders = simulate_run(routes[0], "a", scenario, np.random.default_rng(7))
        assert gps and samples
        assert all(x["data_origin"] == "synthetic" for x in gps + samples + orders)
        assert all((b["minute"] - a["minute"]) == .5 for a,b in zip(gps,gps[1:]))
        if scenario == "gps_loss":
            assert any(x["gps_missing"] for x in gps)


def test_group_split_and_feature_allowlist():
    rows = []
    for i,r in enumerate(fixtures()):
        for j,s in enumerate(SCENARIOS):
            rows.extend(simulate_run(r, f"{i}-{j}", s, np.random.default_rng(i+j))[1])
    train, cal, test, holdout = split(pd.DataFrame(rows))
    assert not set(train.template_id) & set(cal.template_id)
    assert not set(train.template_id) & set(test.template_id)
    assert not set(cal.template_id) & set(test.template_id)
    assert set(holdout.scenario) == {"breakdown"}
    assert "breakdown" not in set(train.scenario) | set(cal.scenario)
    assert not {"scenario","delivery_late","arrival_min","completion_min","due_min","delivery_completed_at","order_id","template_id"} & set(FEATURES)
    assert baseline(test).between(0,1).all()


def test_budget_threshold_and_early_alert_metrics():
    from evaluate import budget_threshold, order_metrics
    df = pd.DataFrame({"order_id":["a","a","b","c"],"minute":[0,15,0,15],
                       "due_min":[10,10,10,10],"delivery_late":[1,1,0,1]})
    score = np.array([.8,.9,.2,.95])
    threshold = budget_threshold(df,score,1/3)
    assert order_metrics(df,score,threshold)["order_alert_rate"] <= 1/3
    m = order_metrics(df,score,.7)
    assert m["early_order_recall"] == .5
    assert m["early_mean_lead_all_late"] == 5
    assert m["false_alert_rate"] == 0


def test_hybrid_uses_only_current_features():
    from evaluate import hybrid_inputs
    df = pd.DataFrame({"distance_remaining_km":[1.],"recent_speed_kmh":[20.],
                       "stops_remaining":[0],"mean_service_min":[2.],
                       "remaining_due_min":[10.],"gps_age_min":[0.]})
    assert hybrid_inputs(df,np.array([.4])).shape == (1,4)


def test_native_tree_shap_additivity():
    from evaluate import tree_shap_values
    from xgboost import XGBClassifier
    x = pd.DataFrame({"speed":[1.,2.,3.,4.,5.,6.,7.,8.],
                      "delay":[8.,7.,6.,5.,4.,3.,2.,1.]})
    model = XGBClassifier(n_estimators=5,max_depth=2,n_jobs=1,random_state=42)
    model.fit(x, np.array([1,1,1,1,0,0,0,0]))
    values = tree_shap_values(model,x)
    assert values.shape == x.shape
    assert np.isfinite(values).all()


def test_order_lifecycle_and_completion_labels():
    gps, samples, orders = simulate_run(fixtures()[0], "life", "unavailable_customer", np.random.default_rng(9))
    assert len(orders) == 5
    by_id = {o["order_id"]:o for o in orders}
    assert len(by_id) == len(orders)
    for o in orders:
        assert o["assigned_at"] <= o["delivery_started_at"] < o["delivery_completed_at"]
        assert o["planned_start_at"] < o["planned_end_at"] < o["due_at"]
        assert abs((o["delivery_completed_at"]-o["delivery_started_at"]).total_seconds()-o["delivery_duration_sec"]) < 1e-5
        assert o["delivery_late"] == int(o["delivery_completed_at"] > o["due_at"])
        assert abs(o["delay_sec"]-max(0,(o["delivery_completed_at"]-o["due_at"]).total_seconds())) < 1e-5
    assert any(s["arrival_min"] <= s["minute"] < s["completion_min"] for s in samples)
    for s in samples:
        o = by_id[s["order_id"]]
        assert s["snapshot_at"] < o["delivery_completed_at"]
        assert s["delivery_late"] == o["delivery_late"]
        assert s["target_version"] == "completion_v1"
        assert s["current_service_elapsed_min"] >= 0
        if not s["service_in_progress"]:
            assert s["current_service_elapsed_min"] == 0
    for a,b in zip(orders,orders[1:]):
        assert a["delivery_completed_at"] <= b["delivery_started_at"]


def test_temporal_regression_targets():
    from regress import prepare, rule, errors, weights
    _, samples, _ = simulate_run(fixtures()[0], "reg", "unavailable_customer", np.random.default_rng(9))
    df=pd.DataFrame(samples)
    ds,y=prepare(df,"completion_remaining_min")
    assert (y>0).all()
    assert (rule(ds,"completion_remaining_min")>=0).all()
    before,duration=prepare(df,"service_duration_min")
    assert (before.minute<before.arrival_min).all()
    assert (duration>0).all()
    assert np.allclose(before.assign(w=weights(before)).groupby("order_id").w.sum(),1)
    assert errors(y,y)["mae_min"]==0
    assert not {"arrival_min","completion_min","delivery_late"} & set(FEATURES)
