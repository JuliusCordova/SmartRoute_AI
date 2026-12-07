"""Operational evidence v1.1: synthetic-only structural contract and eligibility.

Not an authentication boundary or storage implementation. Trusted producer and
live authorization must be implemented before observed data is enabled.
"""
from datetime import timedelta
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime, model_validator

ID = Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
RETENTION_SECONDS = 900
MODEL_INTERVAL_SECONDS = 30


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, hide_input_in_errors=True)


class Point(Record):
    lat: Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
    lon: Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]


class Scope(Record):
    route_id: ID
    assignment_id: ID
    plan_version: ID


class Authorization(Scope):
    active_assignment: bool
    consent: bool
    checked_at: AwareDatetime
    valid_until: AwareDatetime

    @model_validator(mode="after")
    def chronology(self):
        if self.valid_until < self.checked_at:
            raise ValueError("Invalid authorization interval")
        return self


class Stop(Record):
    order_id: ID
    sequence: Annotated[int, Field(ge=0)]
    location: Point
    planned_travel_min: Positive
    planned_service_min: Positive
    planned_leg_km: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    distance_method: Literal["SIMULATOR_PLANAR", "ROAD_NETWORK"]
    due_at: AwareDatetime | None
    due_available_at: AwareDatetime | None

    @model_validator(mode="after")
    def deadline(self):
        if (self.due_at is None) != (self.due_available_at is None):
            raise ValueError("Deadline provenance required")
        return self


class Plan(Scope):
    published_at: AwareDatetime
    available_at: AwareDatetime
    distance_semantics: Literal["SIMULATOR_PLANAR", "ROAD_NETWORK"]
    depot: Point
    stops: Annotated[tuple[Stop, ...], Field(min_length=1, max_length=500)]

    @model_validator(mode="after")
    def sequence(self):
        if self.available_at < self.published_at:
            raise ValueError("Invalid plan chronology")
        if [s.sequence for s in self.stops] != list(range(len(self.stops))):
            raise ValueError("Noncontiguous stop sequence")
        if len({s.order_id for s in self.stops}) != len(self.stops):
            raise ValueError("Duplicate order")
        return self


class Event(Scope):
    event_id: ID
    order_id: ID | None
    event_type: Literal["ROUTE_STARTED", "SERVICE_STARTED", "DELIVERED", "FAILED",
                        "BREAKDOWN_CONFIRMED", "BREAKDOWN_CLEARED", "ROUTE_COMPLETED",
                        "CONSENT_WITHDRAWN"]
    occurred_at: AwareDatetime
    available_at: AwareDatetime
    source: ID
    sequence: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def chronology(self):
        if self.available_at < self.occurred_at:
            raise ValueError("Invalid event chronology")
        if (self.event_type in {"SERVICE_STARTED", "DELIVERED", "FAILED"}) != (self.order_id is not None):
            raise ValueError("Invalid event order scope")
        return self


class Slot(Scope):
    slot_at: AwareDatetime
    captured_at: AwareDatetime | None
    available_at: AwareDatetime
    state: Literal["VALID", "MISSING", "UNKNOWN"]
    location: Point | None
    accuracy_m: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None
    source: ID

    @model_validator(mode="after")
    def observation(self):
        if self.available_at < self.slot_at:
            raise ValueError("Invalid slot chronology")
        if self.state == "VALID":
            if self.captured_at is None or self.location is None or self.accuracy_m is None:
                raise ValueError("Valid fix requires capture, position and accuracy")
            if self.available_at < self.captured_at:
                raise ValueError("Invalid capture chronology")
        elif any(v is not None for v in (self.captured_at, self.location, self.accuracy_m)):
            raise ValueError("Nonvalid slot cannot contain a fix")
        return self


class GPS(Scope):
    configuration_revision: ID
    sample_interval_seconds: Annotated[int, Field(gt=0)] = MODEL_INTERVAL_SECONDS
    retention_seconds: Literal[900] = RETENTION_SECONDS
    slots: Annotated[tuple[Slot, ...], Field(max_length=901)]
    last_valid_captured_at: AwareDatetime | None = None
    last_valid_available_at: AwareDatetime | None = None


class Coverage(Record):
    state: Literal["COMPLETE", "PARTIAL", "UNKNOWN"]
    available_through: AwareDatetime
    reasons: tuple[ID, ...] = ()


class Evidence(Scope):
    schema_version: Literal["operational_evidence_v1"]
    evidence_id: ID
    target_order_id: ID
    data_origin: Literal["synthetic"]
    as_of: AwareDatetime
    assembled_at: AwareDatetime
    route_started_at: AwareDatetime
    route_state: Literal["ACTIVE", "COMPLETED", "CANCELLED"]
    authorization: Authorization
    plan: Plan
    events: tuple[Event, ...]
    gps: GPS
    plan_coverage: Coverage
    event_coverage: Coverage
    gps_coverage: Coverage
    event_watermark: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def integrity(self):
        if not self.route_started_at <= self.as_of <= self.assembled_at:
            raise ValueError("Invalid evidence chronology")
        scope = (self.route_id, self.assignment_id, self.plan_version)
        for obj in (self.authorization, self.plan, self.gps, *self.events, *self.gps.slots):
            if (obj.route_id, obj.assignment_id, obj.plan_version) != scope:
                raise ValueError("Cross-scope evidence")
        ids = {s.order_id for s in self.plan.stops}
        if self.target_order_id not in ids:
            raise ValueError("Target outside plan")
        if self.plan.available_at > self.as_of:
            raise ValueError("Future plan")
        if any(s.due_available_at is not None and s.due_available_at > self.as_of for s in self.plan.stops):
            raise ValueError("Future deadline")
        seen = {}
        sequences = {}
        for e in self.events:
            if not self.route_started_at <= e.occurred_at <= e.available_at <= self.as_of:
                raise ValueError("Noncausal event")
            if e.order_id is not None and e.order_id not in ids:
                raise ValueError("Event order outside plan")
            if e.event_id in seen and seen[e.event_id] != e:
                raise ValueError("Conflicting duplicate event")
            if e.sequence in sequences and sequences[e.sequence] != e.event_id:
                raise ValueError("Conflicting event sequence")
            seen[e.event_id] = e
            sequences[e.sequence] = e.event_id
        if any(seq > self.event_watermark for seq in sequences):
            raise ValueError("Event exceeds watermark")
        slots, captures = set(), set()
        for s in self.gps.slots:
            if not self.route_started_at <= s.slot_at <= s.available_at <= self.as_of:
                raise ValueError("Noncausal slot")
            if s.slot_at in slots:
                raise ValueError("Duplicate slot")
            slots.add(s.slot_at)
            if s.captured_at is not None:
                if not self.route_started_at <= s.captured_at <= self.as_of:
                    raise ValueError("Noncausal fix")
                if self.assembled_at-s.captured_at >= timedelta(seconds=RETENTION_SECONDS):
                    raise ValueError("Expired coordinates")
                if s.captured_at in captures:
                    raise ValueError("Repeated fix")
                captures.add(s.captured_at)
        last, available = self.gps.last_valid_captured_at, self.gps.last_valid_available_at
        if (last is None) != (available is None):
            raise ValueError("Last fix provenance required")
        if last is not None and not self.route_started_at <= last <= available <= self.as_of:
            raise ValueError("Noncausal last fix metadata")
        if captures and (last is None or last < max(captures)):
            raise ValueError("Last fix metadata inconsistent")
        for c in (self.plan_coverage, self.event_coverage, self.gps_coverage):
            if c.available_through > self.as_of:
                raise ValueError("Future coverage")
        return self


def eligibility(evidence: Evidence) -> tuple[str, ...]:
    """Conservative synthetic preflight, not authorization to invoke a model."""
    e = evidence
    reasons = set()
    a = e.authorization
    if (e.route_state != "ACTIVE" or not a.active_assignment or not a.consent
            or not a.checked_at <= e.as_of <= e.assembled_at <= a.valid_until):
        reasons.add("AUTHORIZATION_INVALID")
    if e.gps.sample_interval_seconds != MODEL_INTERVAL_SECONDS:
        reasons.add("GPS_SAMPLING_INCOMPATIBLE")
    for name, c in (("PLAN", e.plan_coverage), ("EVENT", e.event_coverage), ("GPS", e.gps_coverage)):
        if c.state != "COMPLETE" or c.available_through < e.as_of:
            reasons.add(name+"_COVERAGE_UNKNOWN")
    target = next(s for s in e.plan.stops if s.order_id == e.target_order_id)
    if target.due_at is None:
        reasons.add("DEADLINE_UNKNOWN")
    events = {v.event_id: v for v in e.events}
    ordered = sorted(events.values(), key=lambda v: v.sequence)
    if not ordered or ordered[0].event_type != "ROUTE_STARTED" or ordered[0].occurred_at != e.route_started_at:
        reasons.add("EVENT_COVERAGE_UNKNOWN")
    if [v.sequence for v in ordered] != list(range(e.event_watermark+1)):
        reasons.add("EVENT_COVERAGE_UNKNOWN")
    if any(a.occurred_at > b.occurred_at for a,b in zip(ordered, ordered[1:])):
        reasons.add("OUT_OF_SEQUENCE")
    k, active = 0, False
    for v in ordered:
        if v.event_type in {"CONSENT_WITHDRAWN", "ROUTE_COMPLETED"}:
            reasons.add("AUTHORIZATION_INVALID")
        elif v.event_type == "BREAKDOWN_CONFIRMED":
            reasons.add("BREAKDOWN_CONFIRMED")
        elif v.event_type == "BREAKDOWN_CLEARED":
            reasons.add("CONTINGENCY_REVIEW_REQUIRED")
        elif v.event_type == "FAILED":
            reasons.add("FAILED_DELIVERY_UNSUPPORTED")
        elif v.event_type in {"SERVICE_STARTED", "DELIVERED"}:
            if k >= len(e.plan.stops) or e.plan.stops[k].order_id != v.order_id:
                reasons.add("OUT_OF_SEQUENCE")
            elif v.event_type == "SERVICE_STARTED" and not active:
                active = True
            elif v.event_type == "DELIVERED" and active:
                active = False
                k += 1
                if v.order_id == e.target_order_id:
                    reasons.add("TARGET_RESOLVED")
            else:
                reasons.add("OUT_OF_SEQUENCE")
    if any(s.state == "UNKNOWN" for s in e.gps.slots):
        reasons.add("GPS_COVERAGE_UNKNOWN")
    # Exact aligned synthetic slots only. Observed jitter policy is unapproved.
    if e.gps.sample_interval_seconds == MODEL_INTERVAL_SECONDS:
        step = timedelta(seconds=MODEL_INTERVAL_SECONDS)
        latest = e.route_started_at + ((e.as_of-e.route_started_at)//step)*step
        expected = set()
        while latest >= max(e.route_started_at, e.as_of-timedelta(minutes=10)):
            expected.add(latest)
            latest -= step
        actual = {s.slot_at for s in e.gps.slots if s.slot_at >= e.as_of-timedelta(minutes=10)}
        if actual != expected or any(s.captured_at != s.slot_at for s in e.gps.slots if s.state == "VALID"):
            reasons.add("GPS_COVERAGE_UNKNOWN")
    if e.gps.last_valid_captured_at is None or e.as_of-e.gps.last_valid_captured_at > timedelta(minutes=1):
        reasons.add("GPS_STALE_OR_UNKNOWN")
    return tuple(sorted(reasons))


if __name__ == "__main__":
    import json
    print(json.dumps(Evidence.model_json_schema(), indent=2, sort_keys=True))
