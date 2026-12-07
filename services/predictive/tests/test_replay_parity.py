"""Fresh synthetic replay parity, without accessing reserved datasets."""
import numpy as np
import pandas as pd
import pytest

from experiments.predictive_delivery.simulate import simulate_run, FEATURES as BASE
from app.evidence_adapter import build_replay


@pytest.mark.parametrize("scenario", ["normal", "gps_loss", "breakdown"])
def test_base_replay_parity(scenario):
    route = dict(route_id="new-parity-fixture", start=dict(lat=0., lon=0.),
                 stops=[dict(lat=0., lon=.01*(i+1), planned_minutes=6.+i,
                             planned_service_minutes=2.+i*.5) for i in range(3)])
    gps, snapshots, orders = simulate_run(route, "parity", scenario,
                                          np.random.default_rng(8127))
    start = orders[0]["route_started_at"]
    plan = dict(version="parity-v1", started_at=start, available_at=start,
                depot=route["start"], stops=[
                    dict(stop, order_id=order["order_id"], due_at=order["due_at"])
                    for stop, order in zip(route["stops"], orders)])
    events = []
    for order in orders:
        for kind, field in [("SERVICE_STARTED", "delivery_started_at"),
                            ("DELIVERED", "delivery_completed_at")]:
            at = order[field]
            events.append(dict(kind=kind, order_id=order["order_id"], at=at, available_at=at))
    observations = [dict(row, available_at=row["observed_at"]) for row in gps]
    compared = 0
    for snapshot in snapshots:
        cutoff = snapshot["snapshot_at"]
        # Exclude initial and sparse recent windows: simulator encodes speed
        # as zero with fewer than two fixes; runtime intentionally uses unknown.
        recent = [row for row in observations if not row["gps_missing"]
                  and cutoff-pd.Timedelta(minutes=5) <= row["observed_at"] <= cutoff]
        if len(recent) < 2:
            continue
        replay = build_replay(plan, events, observations,
                              target_id=snapshot["order_id"], as_of=cutoff,
                              data_origin="synthetic")
        for name in BASE:
            assert replay["features"][name] == pytest.approx(
                snapshot[name], abs=1e-6, rel=1e-8), (scenario, cutoff, name)
        compared += 1
    assert compared > 0


def test_sparse_speed_intentional_divergence():
    route = dict(route_id="sparse", start=dict(lat=0., lon=0.),
                 stops=[dict(lat=0., lon=.01, planned_minutes=6.,
                             planned_service_minutes=2.)])
    gps, snapshots, orders = simulate_run(route, "sparse", "normal",
                                          np.random.default_rng(8128))
    order = orders[0]
    start = order["route_started_at"]
    plan = dict(version="sparse-v1", started_at=start, available_at=start,
                depot=route["start"], stops=[dict(route["stops"][0],
                order_id=order["order_id"], due_at=order["due_at"])])
    assert snapshots[0]["recent_speed_kmh"] == 0
    result = build_replay(plan, [], [dict(gps[0], available_at=start)],
                          target_id=order["order_id"], as_of=start,
                          data_origin="synthetic")
    assert result["features"]["recent_speed_kmh"] is None
    assert result["prediction_review_required"]
