from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_status() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "backend"}


def test_health_status() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_platform_overview_has_expected_sections() -> None:
    response = client.get("/api/platform/overview")

    assert response.status_code == 200
    payload = response.json()

    assert payload["environment"] == "staging"
    assert payload["source"] in {"real", "fallback", "unavailable"}
    assert isinstance(payload["summary"], list)
    assert isinstance(payload["projects"], list)
    assert isinstance(payload["activity"], list)