"""
Pytest configuration and fixtures for SQA Dashboard Platform backend tests
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from fastapi.testclient import TestClient
from app.main import app
from app.models import (
    User, TestCase, CaseStatus, DeviceHost, DeviceStatus,
    ExecutionProfile, RunStatus, TestRun
)


# ============================================================================
# TEST CLIENT
# ============================================================================

@pytest.fixture(scope="session")
def test_client():
    """FastAPI test client"""
    return TestClient(app)


# ============================================================================
# MOCK DATA FIXTURES
# ============================================================================

@pytest.fixture
def sample_user():
    """Sample user"""
    return User(
        id="user-001",
        name="Hoa Nguyen",
        email="hoa.nguyen@example.com",
        role="QA Engineer",
        title="Senior QA",
        avatar="https://example.com/avatar.jpg"
    )


@pytest.fixture
def sample_test_case():
    """Sample test case"""
    return TestCase(
        id="TC-001",
        name="AEB System Activation Test",
        priority="High",
        component="ADAS",
        status=CaseStatus.APPROVED,
        owner="Hoa Nguyen",
        estimate="2h",
        requirement_link="REQ-001",
        last_updated="2026-05-11T10:00:00Z"
    )


@pytest.fixture
def sample_device_host():
    """Sample device host"""
    return DeviceHost(
        board="BOARD-001",
        status=DeviceStatus.FREE,
        host="HOST-001",
        owner="Lab Admin",
        last_used="2026-05-10T15:30:00Z",
        capabilities=["PowerControl", "SerialAccess", "NetworkAccess"]
    )


@pytest.fixture
def sample_execution_profile():
    """Sample execution profile"""
    return ExecutionProfile(
        name="ADAS Test Suite",
        command="pytest -m adas --target ${BOARD}",
        environment="production",
        retries=2,
        timeout_minutes=120,
        parallelism=4,
        artifact_rules=["console.log", "report.html", "trace.zip"]
    )


@pytest.fixture
def sample_test_run():
    """Sample test run"""
    return TestRun(
        id="run-001",
        project="ADAS",
        test_set="ADAS Test Suite",
        platform="Linux",
        board="BOARD-001",
        host="HOST-001",
        status=RunStatus.PASS,
        pass_count=95,
        fail_count=2,
        skip_count=3,
        duration="45m 30s",
        owner="Hoa Nguyen",
        started_at=datetime.now(),
        finished_at=datetime.now(),
        artifacts=["report.html", "trace.zip"]
    )


# ============================================================================
# MOCK SERVICE FIXTURES
# ============================================================================

@pytest.fixture
def mock_codebeamer():
    """Mock Codebeamer API service"""
    mock = AsyncMock()
    mock.fetch_test_sets = AsyncMock(return_value={
        "items": [
            {
                "id": 238839,
                "name": "ADAS Test Suite",
                "description": "Advanced Driver Assistance Tests",
                "created_at": "2026-05-01T10:00:00Z"
            }
        ],
        "total": 1
    })
    mock.fetch_test_cases = AsyncMock(return_value={
        "items": [],
        "total": 0
    })
    return mock


@pytest.fixture
def mock_pollux():
    """Mock Pollux execution service"""
    mock = AsyncMock()
    mock.run_tests = AsyncMock(return_value={
        "ok": True,
        "count": 3,
        "date_id": "20260511_1530",
        "json_file": "/tmp/test_run.json"
    })
    mock.cancel_tests = AsyncMock(return_value={
        "ok": True,
        "status": "CANCELLED"
    })
    return mock


@pytest.fixture
def mock_results_manager():
    """Mock Results Manager service"""
    mock = AsyncMock()
    mock.list_test_runs = AsyncMock(return_value=[])
    mock.get_live_stream = AsyncMock(return_value=None)
    return mock


@pytest.fixture
def mock_dut_api():
    """Mock DUT API service"""
    mock = AsyncMock()
    mock.get_available_boards = AsyncMock(return_value={
        "boards": [],
        "hosts": []
    })
    mock.get_board_detail = AsyncMock(return_value=None)
    return mock


@pytest.fixture
def mock_jira():
    """Mock Jira integration"""
    mock = AsyncMock()
    mock.file_bug = AsyncMock(return_value={
        "ok": True,
        "ticket_id": "ADAS-1234",
        "url": "https://jira.example.com/ADAS-1234"
    })
    mock.query_tickets = AsyncMock(return_value={
        "tickets": []
    })
    return mock


# ============================================================================
# DATABASE FIXTURES
# ============================================================================

@pytest.fixture
def in_memory_db():
    """In-memory database for testing"""
    return {
        "users": {},
        "test_runs": {},
        "test_cases": {},
        "devices": {}
    }


# ============================================================================
# AUTHENTICATION FIXTURES
# ============================================================================

@pytest.fixture
def auth_token():
    """Sample authentication token"""
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTAwMSJ9.fake_token"


@pytest.fixture
def auth_headers(auth_token):
    """Authorization headers with token"""
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def session_cookie():
    """Sample session cookie"""
    return "session_id=test_session_12345"


# ============================================================================
# MOCK RESPONSES
# ============================================================================

@pytest.fixture
def mock_test_sets_response():
    """Mock response from Codebeamer test sets endpoint"""
    return {
        "items": [
            {
                "id": 238839,
                "name": "ADAS Test Suite",
                "description": "Advanced Driver Assistance System tests",
                "created_at": "2026-05-01T10:00:00Z",
                "item_count": 156
            }
        ],
        "total": 5
    }


@pytest.fixture
def mock_test_cases_response():
    """Mock response from Codebeamer test cases endpoint"""
    return {
        "items": [
            {
                "id": "TC-001",
                "name": "AEB System Activation",
                "automation_status": "Automated",
                "priority": "High",
                "component": "ADAS",
                "owner": "Hoa Nguyen",
                "estimate": "2h"
            },
            {
                "id": "TC-002",
                "name": "Lane Keep Assist",
                "automation_status": None,  # Missing status
                "priority": "Medium",
                "component": "ADAS",
                "owner": None,  # Missing owner
                "estimate": None
            }
        ],
        "total": 156
    }


@pytest.fixture
def mock_devices_response():
    """Mock response from DUT API"""
    return {
        "boards": [
            {
                "id": "BOARD-001",
                "name": "Board 001",
                "status": "Free",
                "power_status": "ON",
                "is_used": False,
                "owner": "Lab Admin"
            }
        ],
        "hosts": [
            {
                "id": "HOST-001",
                "name": "Execution Host 1",
                "status": "Available",
                "ip_address": "192.168.1.100"
            }
        ]
    }


@pytest.fixture
def mock_test_cases_with_steps_response():
    """Mock Codebeamer test cases with steps data"""
    return {
        "page": 1,
        "pageSize": 500,
        "total": 2,
        "items": [
            {
                "id": 80802,
                "name": "BOOTING_01_01",
                "type": {"name": "Test Case"},
                "customFields": [
                    {
                        "fieldId": 1001,
                        "name": "Automation Status",
                        "values": [{"id": 1, "name": "Automated", "type": "ChoiceOptionReference"}],
                        "type": "ChoiceFieldValue"
                    },
                    {
                        "fieldId": 1002,
                        "name": "Steps",
                        "type": "TableFieldValue",
                        "values": [
                            [
                                {"name": "Step", "values": [{"description": "Power on the device", "name": "Step 1"}]},
                                {"name": "Expected Result", "values": [{"description": "Device boots successfully"}]}
                            ],
                            [
                                {"name": "Step", "values": [{"description": "Check LED indicators", "name": "Step 2"}]},
                                {"name": "Expected Result", "values": [{"description": "All LEDs are green"}]}
                            ],
                            [
                                {"name": "Step", "values": [{"description": "Verify CAN communication", "name": "Step 3"}]},
                                {"name": "Expected Result", "values": [{"description": "CAN bus is active"}]}
                            ]
                        ]
                    }
                ]
            },
            {
                "id": 80803,
                "name": "BOOTING_01_02",
                "type": {"name": "Test Case"},
                "customFields": [
                    {
                        "fieldId": 1001,
                        "name": "Automation Status",
                        "values": [{"id": 3, "name": "Non-Automatable", "type": "ChoiceOptionReference"}],
                        "type": "ChoiceFieldValue"
                    }
                ]
            }
        ]
    }


@pytest.fixture
def mock_execution_response():
    """Mock response from Pollux execution"""
    return {
        "ok": True,
        "count": 3,
        "date_id": "20260511_1530",
        "json_file": "/tmp/test_run_20260511_1530.json"
    }


@pytest.fixture
def mock_history_response():
    """Mock response from Results Manager"""
    return [
        {
            "session_id": "SES-001",
            "test_run_name": "ADAS Test Run 001",
            "status": "COMPLETE",
            "board": "BOARD-001",
            "host": "HOST-001",
            "user": "Hoa Nguyen",
            "saved_at": "2026-05-11T15:45:00Z",
            "passed": 95,
            "failed": 2,
            "skipped": 3,
            "duration": "45m 30s"
        }
    ]


# ============================================================================
# ERROR RESPONSE FIXTURES
# ============================================================================

@pytest.fixture
def mock_error_response_400():
    """Mock 400 Bad Request response"""
    return {
        "detail": "Invalid request payload",
        "status": 400
    }


@pytest.fixture
def mock_error_response_404():
    """Mock 404 Not Found response"""
    return {
        "detail": "Resource not found",
        "status": 404
    }


@pytest.fixture
def mock_error_response_503():
    """Mock 503 Service Unavailable response"""
    return {
        "detail": "Service temporarily unavailable",
        "status": 503
    }


# ============================================================================
# UTILITIES
# ============================================================================

def create_auth_headers(token: str = "test_token") -> dict:
    """Create authorization headers"""
    return {"Authorization": f"Bearer {token}"}


def create_test_case(tc_id: str = "TC-001", **kwargs) -> dict:
    """Create test case dictionary for testing"""
    default = {
        "id": tc_id,
        "name": f"Test Case {tc_id}",
        "priority": "Medium",
        "component": "ADAS",
        "status": "Approved",
        "owner": "Test Owner",
        "estimate": "1h"
    }
    default.update(kwargs)
    return default


def create_device(board_id: str = "BOARD-001", **kwargs) -> dict:
    """Create device dictionary for testing"""
    default = {
        "board": board_id,
        "status": "Free",
        "host": "HOST-001",
        "owner": "Lab Admin",
        "last_used": "2026-05-10T15:30:00Z"
    }
    default.update(kwargs)
    return default


# ============================================================================
# HOOKS
# ============================================================================

def pytest_configure(config):
    """Pytest configuration hook"""
    config.addinivalue_line(
        "markers", "auth: Authentication tests"
    )


@pytest.fixture(autouse=True)
def reset_mocks():
    """Reset all mocks before each test"""
    yield
    # Cleanup after test
