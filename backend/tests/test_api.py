from fastapi.testclient import TestClient
from uuid import uuid4
from app.main import app
from app.config import Settings, get_settings
from unittest.mock import AsyncMock, patch

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_home():
    response = client.get("/api/dashboard/home")
    assert response.status_code == 200
    body = response.json()
    assert body["kpis"]
    assert body["charts"]
    assert body["history"]


def test_codebeamer_query():
    response = client.post("/api/codebeamer/query-test-cases", json={
        "project": "ADAS BSP Platform",
        "tracker": "System Test Cases",
        "condition": "Status = Approved",
    })
    assert response.status_code == 200
    assert response.json()["items"]


def test_register_and_login_with_new_account():
    suffix = uuid4().hex[:8]
    username = f"new-user-{suffix}"
    email = f"new-user-{suffix}@example.com"

    register_response = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "name": "New User",
            "email": email,
            "password": "secret123",
        },
    )
    assert register_response.status_code == 201
    register_body = register_response.json()
    assert register_body["token"]
    assert register_body["user"]["email"] == email

    login_response = client.post(
        "/api/auth/login",
        json={"username": username, "password": "secret123"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["user"]["name"] == "New User"


def test_forgot_password_allows_login_with_temporary_password():
    suffix = uuid4().hex[:8]
    username = f"reset-user-{suffix}"
    email = f"reset-user-{suffix}@example.com"

    register_response = client.post(
        "/api/auth/register",
        json={
            "username": username,
            "name": "Reset User",
            "email": email,
            "password": "secret123",
        },
    )
    assert register_response.status_code == 201

    reset_response = client.post(
        "/api/auth/forgot-password",
        json={"username_or_email": username},
    )
    assert reset_response.status_code == 200
    reset_body = reset_response.json()
    assert reset_body["ok"] is True
    assert reset_body["temporary_password"]

    login_response = client.post(
        "/api/auth/login",
        json={"username": username, "password": reset_body["temporary_password"]},
    )
    assert login_response.status_code == 200


def test_component_roots_are_built_from_tracker_hierarchy():
    app.dependency_overrides[get_settings] = lambda: Settings(codebeamer_base_url="http://cb.example")

    tracker_page = {
        "page": 1,
        "pageSize": 500,
        "total": 4,
        "items": [
            {"id": 10, "name": "BSP System"},
            {"id": 11, "name": "Power-on", "parent": {"id": 10}},
            {"id": 20, "name": "AI models"},
            {"id": 21, "name": "QWEN 2.5", "parent": {"id": 20}},
        ],
    }

    try:
        with patch("app.routers.codebeamer_proxy._cb_get", new=AsyncMock(return_value=tracker_page)):
            response = client.get("/cb/trackers/component-roots")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"id": 20, "name": "AI models", "child_count": 1},
            {"id": 10, "name": "BSP System", "child_count": 1},
        ],
        "total": 2,
    }


def test_get_test_set_items_parses_custom_field_test_cases():
    """Test that test set items are extracted from the 'Test Cases' custom field."""
    app.dependency_overrides[get_settings] = lambda: Settings(
        codebeamer_base_url="http://cb.example",
        cb_feature_tracker_id=238730,
    )

    test_set_item = {
        "id": 200869,
        "name": "FC RC6",
        "customFields": [
            {
                "fieldId": 1000000,
                "name": "Test Cases",
                "values": [
                    [{"fieldId": 1000001, "name": "Test Case", "values": [{"id": 80802, "name": "BOOTING_01_01"}]}],
                    [{"fieldId": 1000001, "name": "Test Case", "values": [{"id": 80803, "name": "BOOTING_01_02"}]}],
                ],
            }
        ],
    }

    tracker_page = {
        "page": 1, "pageSize": 500, "total": 2,
        "items": [
            {"id": 80802, "name": "BOOTING_01_01", "customFields": [
                {"fieldId": 1001, "name": "Automation Status",
                 "values": [{"id": 1, "name": "Automated", "type": "ChoiceOptionReference"}],
                 "type": "ChoiceFieldValue"},
            ]},
            {"id": 80803, "name": "BOOTING_01_02", "customFields": [
                {"fieldId": 1001, "name": "Automation Status",
                 "values": [{"id": 3, "name": "Non-Automatable", "type": "ChoiceOptionReference"}],
                 "type": "ChoiceFieldValue"},
            ]},
        ],
    }

    async def _mock_cb_get(url: str, headers: dict, **kwargs):
        if "/items/200869" in url:
            return test_set_item
        return tracker_page

    try:
        with patch("app.routers.codebeamer_proxy._cb_get", new=AsyncMock(side_effect=_mock_cb_get)):
            response = client.get("/cc/test-sets/items-in-test-set-id?test_set_id=200869")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2
    item_map = {item["id"]: item for item in body["items"]}
    assert item_map["80802"]["name"] == "BOOTING_01_01"
    assert item_map["80802"]["automation_status"] == "Automated"
    assert item_map["80803"]["automation_status"] == "Non-Automatable"


def test_get_test_set_items_extracts_steps_from_custom_field():
    """Test that test case steps are extracted from custom field."""
    app.dependency_overrides[get_settings] = lambda: Settings(
        codebeamer_base_url="http://cb.example",
        cb_feature_tracker_id=238730,
    )

    test_set_item = {
        "id": 200869,
        "name": "FC RC6",
        "customFields": [
            {
                "fieldId": 1000000,
                "name": "Test Cases",
                "values": [
                    [{"fieldId": 1000001, "name": "Test Case", "values": [{"id": 80802, "name": "BOOTING_01_01"}]}],
                ],
            }
        ],
    }

    tracker_page = {
        "page": 1, "pageSize": 500, "total": 1,
        "items": [
            {
                "id": 80802,
                "name": "BOOTING_01_01",
                "type": {"name": "Test Case"},
                "customFields": [
                    {
                        "fieldId": 1001,
                        "name": "Automation Status",
                        "values": [{"id": 1, "name": "Automated"}],
                        "type": "ChoiceFieldValue"
                    },
                    {
                        "fieldId": 1002,
                        "name": "Steps",
                        "type": "TableFieldValue",
                        "values": [
                            [
                                {"name": "Step", "values": [{"description": "Power on the device"}]},
                                {"name": "Expected Result", "values": [{"description": "Device boots"}]}
                            ],
                            [
                                {"name": "Step", "values": [{"description": "Check LED indicators"}]},
                                {"name": "Expected Result", "values": [{"description": "LEDs are green"}]}
                            ]
                        ]
                    }
                ]
            }
        ],
    }

    async def _mock_cb_get(url: str, headers: dict, **kwargs):
        if "/items/200869" in url:
            return test_set_item
        return tracker_page

    try:
        with patch("app.routers.codebeamer_proxy._cb_get", new=AsyncMock(side_effect=_mock_cb_get)):
            response = client.get("/cc/test-sets/items-in-test-set-id?test_set_id=200869")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert len(body["items"]) == 1
    
    item = body["items"][0]
    assert item["id"] == "80802"
    assert item["name"] == "BOOTING_01_01"
    assert item["automation_status"] == "Automated"
    
    # Verify steps are extracted
    assert "steps" in item
    assert len(item["steps"]) == 2
    assert "Power on the device" in item["steps"]
    assert "Check LED indicators" in item["steps"]


def test_get_test_set_items_returns_empty_for_no_cb():
    """When no CB URL is configured, endpoint returns empty list."""
    app.dependency_overrides[get_settings] = lambda: Settings(
        codebeamer_base_url=None,
        app_backend_url=None,
    )
    try:
        response = client.get("/cc/test-sets/items-in-test-set-id?test_set_id=999")
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_custom_field_reads_choice_values_list():
    """_custom_field must handle 'values' (list) not just 'value' (scalar)."""
    from app.routers.codebeamer_proxy import _custom_field

    item = {
        "customFields": [
            {
                "fieldId": 1001,
                "name": "Automation Status",
                "values": [{"id": 1, "name": "Automated", "type": "ChoiceOptionReference"}],
                "type": "ChoiceFieldValue",
            }
        ]
    }
    assert _custom_field(item, "Automation Status") == "Automated"
    # Underscore variant must be passed together with the space variant to match
    assert _custom_field(item, "automation_status", "Automation Status") == "Automated"
    assert _custom_field(item, "Does Not Exist") == ""


def test_custom_field_reads_scalar_value():
    """_custom_field must also handle scalar 'value' fields."""
    from app.routers.codebeamer_proxy import _custom_field

    item = {
        "customFields": [
            {"name": "Estimated effort", "value": "2h", "type": "TextFieldValue"},
        ]
    }
    assert _custom_field(item, "Estimated effort") == "2h"
