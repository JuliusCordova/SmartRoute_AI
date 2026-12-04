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
