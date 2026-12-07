"""Conservative synthetic-only response guard; not operational evidence parity."""
from .inference import feature_matrix, predict_internal

OUTPUT_KEYS = ("late_probability", "late_risk", "completion_remaining_min",
               "completion_interval_radius_min", "service_duration_min",
               "service_interval_radius_min")


def guarded_prediction(models, request):
    f = request["features"]
    feature_matrix(f)
    reasons = []
    if request["data_origin"] != "synthetic":
        raise ValueError("Only synthetic contexts allowed")
    contingency = request["contingency_state"]
    phase = request["service_phase"]
    if contingency != "NONE":
        reasons.append("CONTINGENCY_" + contingency)
    if phase == "UNKNOWN":
        reasons.append("SERVICE_PHASE_UNKNOWN")
    if phase == "IN_SERVICE" and f["service_in_progress"] != 1:
        reasons.append("SERVICE_PHASE_INCONSISTENT")
    if f["observation_warmup"] != 0 or f["elapsed_min"] is None or f["elapsed_min"] < 5:
        reasons.append("OBSERVATION_WARMUP_OR_UNKNOWN")
    for name in ("remaining_due_min", "planned_remaining_min", "distance_remaining_km",
                 "stops_remaining", "target_planned_service_min", "elapsed_min",
                 "delay_at_last_stop_min", "mean_service_min", "current_service_elapsed_min",
                 "recent_speed_kmh", "gps_age_min"):
        if f[name] is None:
            reasons.append("MISSING_" + name.upper())
    for name in ("planned_remaining_min", "distance_remaining_km", "stops_remaining",
                 "elapsed_min", "mean_service_min", "current_service_elapsed_min",
                 "recent_speed_kmh", "gps_age_min"):
        if f[name] is not None and f[name] < 0:
            reasons.append("INVALID_" + name.upper())
    if f["target_planned_service_min"] is not None and f["target_planned_service_min"] <= 0:
        reasons.append("INVALID_SERVICE_PLAN")
    if f["stops_remaining"] is not None and f["stops_remaining"] % 1:
        reasons.append("INVALID_STOP_COUNT")
    if f["service_in_progress"] not in (0, 1):
        reasons.append("SERVICE_STATE_UNKNOWN")
    if f["service_in_progress"] == 0 and f["current_service_elapsed_min"] != 0:
        reasons.append("SERVICE_ELAPSED_INCONSISTENT")
    for name in ("gps_missing_ratio_5m", "gps_missing_ratio_10m", "telemetry_confidence",
                 "telemetry_uncertainty_score", "operational_uncertainty_score",
                 "order_uncertainty_score", "evidence_completeness_score",
                 "combined_uncertainty_score"):
        if f[name] is None or not 0 <= f[name] <= 1:
            reasons.append("INVALID_OR_UNKNOWN_" + name.upper())
    for name, limit in (("gps_valid_count_5m", 11), ("gps_valid_count_10m", 21)):
        value = f[name]
        if value is None or not 0 <= value <= limit or value % 1:
            reasons.append("INVALID_OR_UNKNOWN_" + name.upper())
    if f["gps_last_fix_age_min"] is None or not 0 <= f["gps_last_fix_age_min"] <= 1:
        reasons.append("GPS_STALE_OR_UNKNOWN")
    if f["gps_observation_unknown"] != 0 or f["contingency_unknown"] != 0:
        reasons.append("OPERATIONAL_EVIDENCE_UNKNOWN")
    if f["order_uncertainty_score"] != 0:
        reasons.append("ORDER_EVIDENCE_INCOMPLETE")
    if f["combined_uncertainty_score"] is None or not 0 <= f["combined_uncertainty_score"] <= .25:
        reasons.append("UNCERTAINTY_EXCEEDS_SHADOW_GATE")
    dims = [f[n] for n in ("telemetry_uncertainty_score", "operational_uncertainty_score", "order_uncertainty_score")]
    if all(v is not None for v in dims):
        if f["combined_uncertainty_score"] is None or abs(f["combined_uncertainty_score"] - max(dims)) > 1e-8:
            reasons.append("UNCERTAINTY_INCONSISTENT")
        if f["evidence_completeness_score"] is None or abs(f["evidence_completeness_score"] - (1-sum(dims)/3)) > 1e-8:
            reasons.append("COMPLETENESS_INCONSISTENT")
    out = dict.fromkeys(OUTPUT_KEYS)
    if not reasons:
        out = predict_internal(models, f, data_origin="synthetic",
                               service_phase=phase, contingency_state=contingency)
        if out["late_probability"] is None:
            reasons.append("ENGINE_ABSTAINED")
        elif phase == "IN_SERVICE":
            reasons.append("SERVICE_DURATION_NOT_ELIGIBLE")
    status = ("ABSTAINED" if out["late_probability"] is None else
              "PARTIAL" if out["service_duration_min"] is None else "PREDICTED")
    return dict(route_id=request["route_id"], order_id=request["order_id"],
                as_of=request["as_of"], mode="SHADOW", model_version="2.4.5.5",
                status=status, **out,
                evidence_completeness_score=f["evidence_completeness_score"] if f["evidence_completeness_score"] is not None and 0 <= f["evidence_completeness_score"] <= 1 else None,
                combined_uncertainty_score=f["combined_uncertainty_score"] if f["combined_uncertainty_score"] is not None and 0 <= f["combined_uncertainty_score"] <= 1 else None,
                review_required=bool(reasons), reasons=reasons)
