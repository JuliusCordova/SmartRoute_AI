from datetime import datetime, timezone
from unittest.mock import Mock

from fastapi.testclient import TestClient
from app import main
from app.model_loader import FEATURES

TOKEN = "synthetic-test-token-not-a-real-secret-000"


def payload():
    f = dict.fromkeys(FEATURES, 0.0)
    f.update(elapsed_min=20., target_planned_service_min=2., mean_service_min=2.,
             telemetry_confidence=1., evidence_completeness_score=1.,
             gps_valid_count_5m=11., gps_valid_count_10m=21.)
    return dict(route_id="synthetic-route", order_id="synthetic-order",
                as_of=datetime.now(timezone.utc).isoformat(), data_origin="synthetic",
                feature_version="2.4.5.5-M3", service_phase="BEFORE_SERVICE",
                contingency_state="BREAKDOWN", features=f)


def test_unconfigured_fails_closed():
    with TestClient(main.create_app()) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
        assert client.post("/v1/predictions", json=payload()).status_code == 401


def test_authenticated_breakdown(monkeypatch):
    models = Mock()
    monkeypatch.setattr(main, "load_models", lambda _: models)
    with TestClient(main.create_app(model_dir="synthetic", local_token=TOKEN)) as client:
        assert client.get("/ready").status_code == 200
        headers = {"Authorization": "Bearer " + TOKEN}
        assert client.post("/v1/predictions", json=payload(), headers={"Authorization": "Bearer wrong"}).status_code == 403
        response = client.post("/v1/predictions", json=payload(), headers=headers)
        assert response.status_code == 200
        result = response.json()
        assert result["status"] == "ABSTAINED"
        assert result["completion_remaining_min"] is None
        assert result["review_required"]
        assert "CONTINGENCY_BREAKDOWN" in result["reasons"]
        assert not models.mock_calls
        data = payload()
        data["data_origin"] = "observed"
        assert client.post("/v1/predictions", json=data, headers=headers).status_code == 422
        data = payload()
        data["features"]["elapsed_min"] = True
        assert client.post("/v1/predictions", json=data, headers=headers).status_code == 422


def test_guard_rejects_inconsistent_uncertainty(monkeypatch):
    models = Mock()
    monkeypatch.setattr(main, "load_models", lambda _: models)
    data = payload()
    data["contingency_state"] = "NONE"
    data["features"]["telemetry_uncertainty_score"] = .9
    with TestClient(main.create_app(model_dir="synthetic", local_token=TOKEN)) as client:
        response = client.post("/v1/predictions", json=data, headers={"Authorization": "Bearer " + TOKEN})
        assert response.status_code == 200
        assert response.json()["status"] == "ABSTAINED"
        assert "UNCERTAINTY_INCONSISTENT" in response.json()["reasons"]
        assert not models.mock_calls
