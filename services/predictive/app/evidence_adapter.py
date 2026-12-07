"""Synthetic replay of causal base features; no operational database access."""
import math
from numbers import Real
from statistics import mean

from experiments.predictive_delivery.simulate import distance
from .feature_builder import build_features, _timestamp


def _positive(value):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or value <= 0:
        raise ValueError("Positive planning duration required")
    return float(value)


def _point(item):
    lat, lon = item["lat"], item["lon"]
    if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in (lat, lon)):
        raise ValueError("Invalid point")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid point")
    return lat, lon


def build_replay(plan, events, observations, *, target_id, as_of, data_origin):
    """Replay only complete, versioned synthetic plans and explicit service events.

    Event stream is assumed complete up to cutoff; missing events cannot be
    inferred from GPS. Real routes, gaps in event coverage, or changed plans
    require a separate approved adapter.
    """
    if data_origin != "synthetic":
        raise ValueError("Synthetic replay only")
    cutoff = _timestamp(as_of)
    started = _timestamp(plan["started_at"])
    if _timestamp(plan["available_at"]) > cutoff or started > cutoff:
        raise ValueError("Future plan or route start")
    stops = plan["stops"]
    ids = [s["order_id"] for s in stops]
    if not plan["version"] or not ids or len(ids) != len(set(ids)) or target_id not in ids:
        raise ValueError("Invalid plan or target")
    points = [_point(plan["depot"])] + [_point(s) for s in stops]
    travel = [_positive(s["planned_minutes"]) for s in stops]
    service = [_positive(s["planned_service_minutes"]) for s in stops]
    legs = [distance(a, b) for a, b in zip(points, points[1:])]
    elapsed = (cutoff-started).total_seconds()/60
    visible = []
    for event in events:
        at, available = _timestamp(event["at"]), _timestamp(event["available_at"])
        if available < at:
            raise ValueError("Event availability precedes occurrence")
        if at <= cutoff and available <= cutoff:
            if at < started:
                raise ValueError("Event predates route")
            visible.append((at, event))
    visible.sort(key=lambda pair: pair[0])
    completed = []
    service_start = None
    k = 0
    for at, event in visible:
        if k >= len(ids) or event["order_id"] != ids[k]:
            raise ValueError("Out-of-sequence event")
        if event["kind"] == "SERVICE_STARTED" and service_start is None:
            service_start = at
        elif event["kind"] == "DELIVERED" and service_start is not None:
            if at < service_start:
                raise ValueError("Invalid service chronology")
            completed.append(((at-service_start).total_seconds()/60,
                              (at-started).total_seconds()/60))
            service_start = None
            k += 1
        else:
            raise ValueError("Unsupported or inconsistent event")
    j = ids.index(target_id)
    if j < k or k >= len(ids):
        raise ValueError("Target already resolved")
    # Simulator-compatible distance and recent-speed definitions, not road ETA.
    valid = []
    for row in observations:
        at, available = _timestamp(row["observed_at"]), _timestamp(row["available_at"])
        if available < at:
            raise ValueError("Observation availability precedes capture")
        if started <= at <= cutoff and available <= cutoff and row["gps_missing"] is False:
            valid.append((at, _point(row)))
    valid.sort(key=lambda pair: pair[0])
    if len({at for at, _ in valid}) != len(valid):
        raise ValueError("Duplicate GPS fix")
    active = service_start is not None
    service_elapsed = (cutoff-service_start).total_seconds()/60 if active else 0.
    last = valid[-1] if valid else None
    recent = [(at,p) for at,p in valid if (cutoff-at).total_seconds() <= 300]
    speed = None
    if len(recent) >= 2:
        speed = sum(distance(a[1],b[1]) for a,b in zip(recent,recent[1:])) / ((recent[-1][0]-recent[0][0]).total_seconds()/3600)
    remaining = (0. if active else distance(last[1], points[k+1]) if last else None)
    if remaining is not None:
        remaining += sum(legs[k+1:j+1])
    due = stops[j].get("due_at")
    base = {
        "remaining_due_min": (_timestamp(due)-cutoff).total_seconds()/60 if due is not None else None,
        "distance_remaining_km": remaining,
        "recent_speed_kmh": speed,
        "gps_age_min": (cutoff-last[0]).total_seconds()/60 if last else None,
        "stops_remaining": j-k,
        "elapsed_min": elapsed,
        "planned_remaining_min": (0. if active else travel[k]) + max(0.,service[k]-service_elapsed) + sum(travel[i]+service[i] for i in range(k+1,j+1)),
        "delay_at_last_stop_min": completed[-1][1]-sum(travel[i]+service[i] for i in range(k)) if k else 0.,
        "mean_service_min": mean(v[0] for v in completed) if completed else 2.,
        "service_in_progress": int(active),
        "current_service_elapsed_min": service_elapsed,
        "target_planned_service_min": service[j],
        "current_planned_service_min": service[k],
    }
    # Only route-lifetime observations participate in the derived windows.
    scoped = [row for row in observations if _timestamp(row["observed_at"]) >= started]
    result = build_features(base, scoped, as_of=cutoff, base_available_at=cutoff,
                            data_origin="synthetic")
    result["service_phase"] = "IN_SERVICE" if active and j == k else "BEFORE_SERVICE"
    return result
