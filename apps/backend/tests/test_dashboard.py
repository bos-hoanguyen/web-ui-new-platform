from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dashboard_overview_returns_200() -> None:
    response = client.get("/api/dashboard/overview")
    assert response.status_code == 200


def test_dashboard_overview_schema() -> None:
    payload = client.get("/api/dashboard/overview").json()
    assert set(payload) == {"source", "reason", "environment", "generatedAt", "cards"}
    assert payload["source"] in {"real", "fallback", "unavailable"}


def test_dashboard_summary_schema() -> None:
    payload = client.get("/api/dashboard/summary").json()
    assert set(payload) == {"source", "reason", "metrics"}
    assert payload["source"] in {"real", "fallback", "unavailable"}


def test_projects_schema() -> None:
    payload = client.get("/api/projects").json()
    assert set(payload) == {"source", "reason", "projects"}
    assert isinstance(payload["projects"], list)


def test_activities_schema() -> None:
    payload = client.get("/api/activities").json()
    assert set(payload) == {"source", "reason", "activities"}
    assert isinstance(payload["activities"], list)


def test_integrations_status_schema() -> None:
    payload = client.get("/api/integrations/status").json()
    assert set(payload) == {"source", "reason", "integrations"}
    assert isinstance(payload["integrations"], list)
