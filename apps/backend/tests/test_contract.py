from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_platform_overview_matches_documented_contract() -> None:
    response = client.get("/api/platform/overview")

    assert response.status_code == 200
    payload = response.json()

    assert set(payload) == {
        "environment",
        "generatedAt",
        "source",
        "reason",
        "summary",
        "projects",
        "activity",
    }
    assert payload["source"] in {"real", "fallback", "unavailable"}

    if payload["summary"]:
        first_summary = payload["summary"][0]
        assert set(first_summary) == {"label", "value", "trend"}

    if payload["projects"]:
        first_project = payload["projects"][0]
        assert set(first_project) == {"id", "name", "status", "owner", "completion"}
        assert isinstance(first_project["completion"], int)

    if payload["activity"]:
        first_activity = payload["activity"][0]
        assert set(first_activity) == {"id", "title", "description", "timestamp"}