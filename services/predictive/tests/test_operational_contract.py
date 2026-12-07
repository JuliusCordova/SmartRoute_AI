from datetime import datetime, timedelta, timezone
import json
import pytest
from pydantic import ValidationError
from app.operational_contract import Evidence, eligibility

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
START = NOW-timedelta(minutes=10)
SCOPE = dict(route_id="r1", assignment_id="a1", plan_version="v1")


def fixture():
    coverage = dict(state="COMPLETE", available_through=NOW)
    slots = []
    for i in range(21):
        at = START+timedelta(seconds=30*i)
        slots.append(dict(**SCOPE, slot_at=at, captured_at=at, available_at=at,
                          state="VALID", location=dict(lat=0., lon=i*.001),
                          accuracy_m=5., source="synthetic"))
    return dict(**SCOPE, schema_version="operational_evidence_v1", evidence_id="e1",
                target_order_id="o1", data_origin="synthetic", as_of=NOW,
                assembled_at=NOW, route_started_at=START, route_state="ACTIVE",
                authorization=dict(**SCOPE, active_assignment=True, consent=True,
                                   checked_at=START, valid_until=NOW+timedelta(minutes=1)),
                plan=dict(**SCOPE, published_at=START, available_at=START,
                          distance_semantics="SIMULATOR_PLANAR", depot=dict(lat=0.,lon=0.),
                          stops=[dict(order_id="o1", sequence=0, location=dict(lat=0.,lon=.03),
                                      planned_travel_min=12., planned_service_min=2.,
                                      planned_leg_km=3.336, distance_method="SIMULATOR_PLANAR",
                                      due_at=NOW+timedelta(minutes=10), due_available_at=START)]),
                events=[dict(**SCOPE, event_id="start", order_id=None, event_type="ROUTE_STARTED",
                             occurred_at=START, available_at=START, source="synthetic", sequence=0)],
                gps=dict(**SCOPE, configuration_revision="cfg1", slots=slots,
                         last_valid_captured_at=NOW, last_valid_available_at=NOW),
                plan_coverage=coverage.copy(), event_coverage=coverage.copy(),
                gps_coverage=coverage.copy(), event_watermark=0)


def parse(data):
    return Evidence.model_validate_json(json.dumps(data, default=lambda v: v.isoformat()))


def test_default_configuration():
    e = parse(fixture())
    assert e.gps.sample_interval_seconds == 30
    assert e.gps.retention_seconds == 900
    assert eligibility(e) == ()


@pytest.mark.parametrize("interval", [10, 15, 60])
def test_configurable_interval_blocks_m3(interval):
    d = fixture()
    d["gps"]["sample_interval_seconds"] = interval
    assert "GPS_SAMPLING_INCOMPATIBLE" in eligibility(parse(d))


@pytest.mark.parametrize("key,value", [("sample_interval_seconds", 0),
                                      ("sample_interval_seconds", True),
                                      ("retention_seconds", 901)])
def test_invalid_configuration(key, value):
    d = fixture()
    d["gps"][key] = value
    with pytest.raises(ValidationError):
        parse(d)


def test_expired_coordinates():
    d = fixture()
    d["assembled_at"] = NOW+timedelta(minutes=5)
    with pytest.raises(ValidationError):
        parse(d)


def test_cross_route():
    d = fixture()
    d["gps"]["slots"][0]["route_id"] = "another"
    with pytest.raises(ValidationError):
        parse(d)


def test_future_event():
    d = fixture()
    d["events"][0]["available_at"] = NOW+timedelta(seconds=1)
    with pytest.raises(ValidationError):
        parse(d)


def test_duplicate_slot():
    d = fixture()
    d["gps"]["slots"].append(d["gps"]["slots"][0])
    with pytest.raises(ValidationError):
        parse(d)


def test_repeated_fix():
    d = fixture()
    d["gps"]["slots"][1]["captured_at"] = START
    with pytest.raises(ValidationError):
        parse(d)


def test_missing_slot_blocks():
    d = fixture()
    d["gps"]["slots"].pop(1)
    assert "GPS_COVERAGE_UNKNOWN" in eligibility(parse(d))


def test_unknown_coverage():
    d = fixture()
    d["event_coverage"]["state"] = "UNKNOWN"
    assert "EVENT_COVERAGE_UNKNOWN" in eligibility(parse(d))


def test_consent_required():
    d = fixture()
    d["authorization"]["consent"] = False
    assert "AUTHORIZATION_INVALID" in eligibility(parse(d))


def test_observed_rejected():
    d = fixture()
    d["data_origin"] = "observed"
    with pytest.raises(ValidationError):
        parse(d)


def test_confirmed_breakdown():
    d = fixture()
    d["events"].append(dict(d["events"][0], event_id="b1", sequence=1,
                            event_type="BREAKDOWN_CONFIRMED", occurred_at=NOW, available_at=NOW))
    d["event_watermark"] = 1
    assert "BREAKDOWN_CONFIRMED" in eligibility(parse(d))


def test_schema_export():
    schema = Evidence.model_json_schema()
    assert schema["additionalProperties"] is False
    assert schema["properties"]["data_origin"]["const"] == "synthetic"
    assert schema["$defs"]["GPS"]["properties"]["retention_seconds"]["const"] == 900
