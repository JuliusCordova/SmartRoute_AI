from datetime import datetime, timedelta, timezone
import pytest

from app.evidence_adapter import build_replay

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
START = NOW-timedelta(minutes=20)


def plan():
    return dict(version="synthetic-v1", started_at=START, available_at=START,
                depot=dict(lat=0., lon=0.),
                stops=[dict(order_id="a",lat=0.,lon=.03,planned_minutes=10.,
                            planned_service_minutes=2.,due_at=NOW+timedelta(minutes=5)),
                       dict(order_id="b",lat=0.,lon=.05,planned_minutes=8.,
                            planned_service_minutes=3.,due_at=NOW+timedelta(minutes=25))])


def gps():
    return [dict(observed_at=NOW-timedelta(seconds=30*(20-i)),
                 available_at=NOW-timedelta(seconds=30*(20-i)),
                 gps_missing=False,lat=0.,lon=i*.0012) for i in range(21)]


def event(kind, order, minutes):
    at=START+timedelta(minutes=minutes)
    return dict(kind=kind,order_id=order,at=at,available_at=at)


def run(events=(), observations=None, target="b", origin="synthetic"):
    return build_replay(plan(),events,gps() if observations is None else observations,
                        target_id=target,as_of=NOW,data_origin=origin)


def test_before_first_stop():
    result=run()
    f=result["features"]
    assert len(f)==37
    assert f["stops_remaining"]==1
    assert f["planned_remaining_min"]==23
    assert f["remaining_due_min"]==25
    assert f["mean_service_min"]==2
    assert result["service_phase"]=="BEFORE_SERVICE"


def test_after_completed_stop():
    result=run([event("SERVICE_STARTED","a",10),event("DELIVERED","a",14)])
    f=result["features"]
    assert f["stops_remaining"]==0
    assert f["delay_at_last_stop_min"]==2
    assert f["mean_service_min"]==4
    assert f["planned_remaining_min"]==11


def test_target_service_phase():
    events=[event("SERVICE_STARTED","a",19)]
    assert run(events,target="a")["service_phase"]=="IN_SERVICE"
    result=run(events)
    assert result["service_phase"]=="BEFORE_SERVICE"
    assert result["features"]["current_service_elapsed_min"]==1


def test_late_event_excluded():
    e=event("SERVICE_STARTED","a",19)
    e["available_at"]=NOW+timedelta(seconds=1)
    assert run([e])==run()


def test_missing_gps_not_fabricated():
    f=run(observations=[])["features"]
    assert f["distance_remaining_km"] is None
    assert f["recent_speed_kmh"] is None
    assert f["gps_age_min"] is None


def test_out_of_sequence_rejected():
    with pytest.raises(ValueError):
        run([event("SERVICE_STARTED","b",19)])


def test_real_rejected():
    with pytest.raises(ValueError):
        run(origin="observed")
