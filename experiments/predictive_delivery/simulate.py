"""Offline synthetic trajectory and point-in-time delivery dataset."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

SCENARIOS = ("normal", "moderate_traffic", "severe_traffic", "unavailable_customer",
             "detour", "accumulated_delay", "gps_loss", "breakdown")
STEP = 0.5
FEATURES = ["remaining_due_min", "distance_remaining_km", "recent_speed_kmh",
            "gps_age_min", "stops_remaining", "elapsed_min", "planned_remaining_min",
            "delay_at_last_stop_min", "mean_service_min",
            "service_in_progress", "current_service_elapsed_min", "target_planned_service_min"]


def distance(a, b):
    lat = np.radians((a[0] + b[0]) / 2)
    return float(111.2 * np.hypot(a[0] - b[0], (a[1] - b[1]) * np.cos(lat)))


def point(obj):
    p = float(obj["lat"]), float(obj["lon"])
    if not (-90 <= p[0] <= 90 and -180 <= p[1] <= 180):
        raise ValueError("Invalid coordinates")
    return p


def fixtures():
    rng = np.random.default_rng(2026)
    routes = []
    for i in range(30):
        start = {"lat": -12.05 + float(rng.uniform(-.06, .06)),
                 "lon": -77.04 + float(rng.uniform(-.06, .06))}
        p = point(start)
        stops = []
        for _ in range(5):
            q = (p[0] + rng.uniform(-.018, .018), p[1] + rng.uniform(-.018, .018))
            stops.append({"lat": q[0], "lon": q[1],
                          "planned_minutes": max(3., distance(p, q) / 22 * 60)})
            p = q
        routes.append({"route_id": f"fixture-{i:02}", "start": start, "stops": stops})
    return routes


def validate(routes):
    if len(routes) < 6 or len({r["route_id"] for r in routes}) != len(routes):
        raise ValueError("Need >=6 unique template routes")
    for r in routes:
        point(r["start"])
        if len(r["stops"]) < 2:
            raise ValueError("Need >=2 stops")
        for stop in r["stops"]:
            point(stop)
            if not np.isfinite(float(stop.get("planned_service_minutes", 2))) or float(stop.get("planned_service_minutes", 2)) <= 0:
                raise ValueError("Invalid planned service duration")
            if not np.isfinite(float(stop["planned_minutes"])) or float(stop["planned_minutes"]) <= 0:
                raise ValueError("Invalid planned duration")


def simulate_run(route, run_id, scenario, rng):
    stops = route["stops"]
    points = [point(route["start"])] + [point(s) for s in stops]
    planned = np.array([float(s["planned_minutes"]) for s in stops])
    planned_service = np.array([float(s.get("planned_service_minutes", 2)) for s in stops])
    planned_ends = np.cumsum(planned + planned_service)
    planned_arrivals = planned_ends - planned_service
    due = planned_ends + rng.uniform(3, 25, len(stops))
    legs = np.array([distance(a, b) for a, b in zip(points, points[1:])])
    traffic = {"moderate_traffic": 1.35, "severe_traffic": 1.9,
               "detour": 1.5, "accumulated_delay": 1.25}.get(scenario, 1.)
    durations = planned * traffic * rng.lognormal(0, .28, len(stops))
    service = rng.gamma(2, 1.2, len(stops))
    if scenario == "unavailable_customer":
        service[0] += rng.uniform(8, 22)
    if scenario == "accumulated_delay":
        service += rng.uniform(2, 6, len(stops))
    if scenario == "breakdown":
        durations[1] += rng.uniform(20, 45)
    # Arrivals are future truth; used for trajectory generation and labels, never features.
    arrivals = np.cumsum(durations + service) - service
    departures = arrivals + service
    # Fixed synthetic calendar anchor; route runs are independent counterfactuals.
    # Minute offsets are converted to absolute UTC timestamps in output.
    anchor = pd.Timestamp("2026-12-01T08:00:00", tz="America/Lima").tz_convert("UTC")
    def stamp(minute):
        return anchor + pd.to_timedelta(float(minute), unit="min")
    orders = [dict(run_id=run_id, template_id=route["route_id"], order_id=f"{run_id}-{j}",
                   scenario=scenario, data_origin="synthetic", target_version="completion_v1",
                   route_started_at=anchor, assigned_at=anchor,
                   planned_start_at=stamp(planned_arrivals[j]), planned_end_at=stamp(planned_ends[j]),
                   delivery_started_at=stamp(arrivals[j]), delivery_completed_at=stamp(departures[j]),
                   due_at=stamp(due[j]), delivery_duration_sec=float(service[j]*60),
                   delay_sec=float(max(0, departures[j]-due[j])*60),
                   delivery_status="COMPLETED", delivery_late=int(departures[j]>due[j]))
              for j in range(len(stops))]
    gps, snapshots = [], []
    observed = []
    last = points[0]
    last_t = 0.
    for tick in range(int(np.ceil(departures[-1] / STEP)) + 1):
        t = tick * STEP
        k = int(np.searchsorted(departures, t, side="right"))
        if k >= len(stops):
            break
        start = 0. if k == 0 else departures[k-1]
        progress = float(np.clip((t - start) / durations[k], 0, 1))
        position = tuple(a + progress * (b-a) for a,b in zip(points[k], points[k+1]))
        missing = scenario == "gps_loss" and 5 <= t % 20 < 13
        if not missing:
            last = position
            last_t = t
            observed.append((t, position))
        gps.append(dict(run_id=run_id, template_id=route["route_id"], scenario=scenario,
                        data_origin="synthetic", minute=t, observed_at=stamp(t), lat=None if missing else position[0],
                        lon=None if missing else position[1], gps_missing=missing))
        if tick % 10:
            continue
        recent = [(ts, p) for ts, p in observed if ts >= t-5]
        speed = 0.
        if len(recent) >= 2:
            speed = sum(distance(a[1],b[1]) for a,b in zip(recent,recent[1:])) / (recent[-1][0]-recent[0][0])*60
        for j in range(k, len(stops)):
            # Service start is an observed operational event, independent of GPS.
            # Current delivery remains eligible until completion, not merely arrival.
            in_service = t >= arrivals[k]
            service_elapsed = t-arrivals[k] if in_service else 0.
            remaining = (0. if in_service else distance(last, points[k+1])) + float(legs[k+1:j+1].sum())
            travel_left = 0. if in_service else planned[k]
            current_service_left = max(0., planned_service[k]-service_elapsed)
            plan_left = travel_left + current_service_left + float((planned[k+1:j+1]+planned_service[k+1:j+1]).sum())
            snapshots.append(dict(run_id=run_id, template_id=route["route_id"], scenario=scenario,
                                  data_origin="synthetic", target_version="completion_v1", order_id=f"{run_id}-{j}", minute=t, snapshot_at=stamp(t),
                                  remaining_due_min=float(due[j]-t), distance_remaining_km=remaining,
                                  recent_speed_kmh=speed, gps_age_min=t-last_t,
                                  stops_remaining=j-k, elapsed_min=t,
                                  planned_remaining_min=float(plan_left),
                                  delay_at_last_stop_min=float(departures[k-1]-planned_ends[k-1]) if k else 0.,
                                  mean_service_min=float(service[:k].mean()) if k else 2.,
                                  service_in_progress=int(in_service),
                                  current_service_elapsed_min=float(service_elapsed),
                                  target_planned_service_min=float(planned_service[j]),
                                  due_min=float(due[j]), arrival_min=float(arrivals[j]),
                                  completion_min=float(departures[j]),
                                  delivery_late=int(departures[j]>due[j])))
    return gps, snapshots, orders


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--routes", type=Path)
    p.add_argument("--out", type=Path, default=Path("data"))
    args = p.parse_args()
    routes = json.loads(args.routes.read_text()) if args.routes else fixtures()
    validate(routes)
    if args.runs < len(routes):
        p.error("--runs must be at least the number of route templates")
    rng = np.random.default_rng(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    import pyarrow as pa
    import pyarrow.parquet as pq
    writers = {}
    try:
        for i in range(args.runs):
            route = routes[i % len(routes)]
            scenario = SCENARIOS[int(rng.integers(len(SCENARIOS)))]
            gps, snapshots, orders = simulate_run(route, f"run-{i:06}", scenario, rng)
            for name, rows in (("gps", gps), ("snapshots", snapshots), ("orders", orders)):
                if not rows:
                    continue
                table = pa.Table.from_pandas(pd.DataFrame(rows), preserve_index=False)
                if name not in writers:
                    # Missing GPS columns may be null in a tiny batch; ensure numeric schema.
                    if name == "gps":
                        for col in ("lat", "lon"):
                            idx = table.schema.get_field_index(col)
                            table = table.set_column(idx, col, table[col].cast(pa.float64()))
                    writers[name] = pq.ParquetWriter(args.out / f"{name}.parquet", table.schema)
                table = table.cast(writers[name].schema)
                writers[name].write_table(table)
    finally:
        for writer in writers.values():
            writer.close()
    print(f"Generated {args.runs} synthetic route runs in {args.out}")


if __name__ == "__main__":
    main()
