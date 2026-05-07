from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_dashboard_service
from app.services.dashboard_service import DashboardService

class _NoopAdapter:
    async def get_devices(self):
        return type("Result", (), {"source": "fallback", "reason": "upstream unavailable", "data": {"boards": [], "hosts": []}})()

    async def get_board_detail(self, board_id: str):
        return type("Result", (), {"source": "fallback", "reason": "upstream unavailable", "data": {"id": board_id}})()


class _NoopResultAdapter:
    async def get_test_runs(self):
        return type("Result", (), {"source": "fallback", "reason": "upstream unavailable", "data": {"runs": []}})()


class _NoopCodebeamerAdapter:
    async def get_test_sets(self):
        return type("Result", (), {"source": "fallback", "reason": "upstream unavailable", "data": {"test_sets": []}})()


def _override_dashboard_service() -> DashboardService:
    return DashboardService(
        dut_adapter=_NoopAdapter(),
        result_manager_adapter=_NoopResultAdapter(),
        codebeamer_adapter=_NoopCodebeamerAdapter(),
    )


client = TestClient(app)


def test_codebeamer_fallback_behavior() -> None:
    app.dependency_overrides[get_dashboard_service] = _override_dashboard_service
    response = client.get("/api/projects")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] in {"fallback", "unavailable"}
    assert payload["reason"] == "upstream unavailable"
    assert payload["projects"] == []


def test_result_manager_fallback_behavior() -> None:
    app.dependency_overrides[get_dashboard_service] = _override_dashboard_service
    response = client.get("/api/activities")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] in {"fallback", "unavailable"}
    assert payload["reason"] == "upstream unavailable"
    assert payload["activities"] == []
