"""US-011 driver candidate API tests; no cloud or Firestore access."""
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth import UserContext, require_operator
from app.driver_assignment import DriverPage, DriverSummary
from app.main import app, get_driver_assignment_repository


class FakeDrivers:
    def list_available(self, *, limit, after):
        assert limit == 20
        assert after is None
        return DriverPage(items=[
            DriverSummary(uid="synthetic-driver-1",
                          display_name="Conductor piloto", active=True, available=True)
        ])


def test_operator_can_list_available_driver_candidates():
    app.dependency_overrides[require_operator] = lambda: UserContext(
        uid="synthetic-operator", role="OPERATOR")
    app.dependency_overrides[get_driver_assignment_repository] = FakeDrivers
    try:
        resp = TestClient(app).get("/api/v1/drivers?available=true")
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["items"][0]["uid"] == "synthetic-driver-1"
        assert "email" not in data["items"][0]
    finally:
        app.dependency_overrides.clear()


def test_candidates_require_auth_and_operator_role():
    assert TestClient(app).get("/api/v1/drivers").status_code == 401
    def deny():
        raise HTTPException(403, "Operator role required")
    app.dependency_overrides[require_operator] = deny
    try:
        assert TestClient(app).get("/api/v1/drivers").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_invalid_listing_requests_rejected():
    app.dependency_overrides[require_operator] = lambda: UserContext(
        uid="synthetic-operator", role="OPERATOR")
    app.dependency_overrides[get_driver_assignment_repository] = FakeDrivers
    try:
        c = TestClient(app)
        assert c.get("/api/v1/drivers?limit=21").status_code == 422
        assert c.get("/api/v1/drivers?available=false").status_code == 422
    finally:
        app.dependency_overrides.clear()


class FakeDirectory:
    def list_directory(self, *, limit, after):
        assert limit == 20
        assert after is None
        return DriverPage(items=[
            DriverSummary(uid="busy-uid", display_name="Conductor ocupado", active=True, available=False),
            DriverSummary(uid="inactive-uid", display_name="Conductor inactivo", active=False, available=False),
        ])


def test_operator_can_see_busy_and_inactive_driver_names_in_directory():
    app.dependency_overrides[require_operator] = lambda: UserContext(
        uid="synthetic-operator", role="OPERATOR")
    app.dependency_overrides[get_driver_assignment_repository] = FakeDirectory
    try:
        response = TestClient(app).get("/api/v1/drivers/directory")
        assert response.status_code == 200, response.text
        values = response.json()["items"]
        assert [x["uid"] for x in values] == ["busy-uid", "inactive-uid"]
        assert values[0]["available"] is False
        assert values[1]["active"] is False
        assert all("email" not in x for x in values)
    finally:
        app.dependency_overrides.clear()


def test_driver_directory_is_operator_only_and_read_only():
    assert TestClient(app).get("/api/v1/drivers/directory").status_code == 401
    def deny():
        raise HTTPException(403, "Operator role required")
    app.dependency_overrides[require_operator] = deny
    try:
        assert TestClient(app).get("/api/v1/drivers/directory").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_driver_directory_validates_page_limit():
    app.dependency_overrides[require_operator] = lambda: UserContext(
        uid="synthetic-operator", role="OPERATOR")
    app.dependency_overrides[get_driver_assignment_repository] = FakeDirectory
    try:
        assert TestClient(app).get("/api/v1/drivers/directory?limit=21").status_code == 422
    finally:
        app.dependency_overrides.clear()
