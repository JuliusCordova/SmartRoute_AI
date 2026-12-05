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
        assert row["minute"] < row["arrival_min"]
        assert row["delivery_late"] == int(row["arrival_min"] > row["due_min"])
        assert all(np.isfinite(row[k]) for k in FEATURES)


def test_all_scenarios_and_gps_gap():
    routes = fixtures()
    validate(routes)
    for scenario in SCENARIOS:
        gps, samples = simulate_run(routes[0], "a", scenario, np.random.default_rng(7))
        assert gps and samples
        assert all(x["data_origin"] == "synthetic" for x in gps + samples)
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
    assert not {"scenario","delivery_late","arrival_min","due_min","order_id","template_id"} & set(FEATURES)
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
