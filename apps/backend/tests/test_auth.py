import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_auth_me_cookie_session_flow() -> None:
    username = f"builder-user-{uuid.uuid4().hex[:8]}"

    register_response = client.post(
        "/auth/register",
        json={
            "username": username,
            "password": "builder-pass-123",
            "confirm_password": "builder-pass-123",
            "jira_token": "jira-token",
        },
    )
    assert register_response.status_code == 200
    assert register_response.json()["ok"] is True

    login_response = client.post(
        "/auth/login",
        json={"username": username, "password": "builder-pass-123"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["ok"] is True

    me_response = client.get("/auth/me")
    assert me_response.status_code == 200
    payload = me_response.json()

    assert payload["username"] == username
    assert payload["jira_token"] == "jira-token"
    assert "id" in payload
