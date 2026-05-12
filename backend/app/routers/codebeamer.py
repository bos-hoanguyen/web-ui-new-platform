from fastapi import APIRouter, Depends
from ..codebeamer_client import CodebeamerClient
from ..config import Settings, get_settings
from ..models import CodebeamerQuery, CodebeamerQueryResponse

router = APIRouter(prefix="/api/codebeamer", tags=["codebeamer"])


def client(settings: Settings = Depends(get_settings)) -> CodebeamerClient:
    return CodebeamerClient(settings)


@router.get("/projects")
async def projects(cb: CodebeamerClient = Depends(client)) -> list[str]:
    return await cb.projects()


@router.get("/trackers")
async def trackers(cb: CodebeamerClient = Depends(client)) -> list[str]:
    return await cb.trackers()


@router.post("/query-test-cases", response_model=CodebeamerQueryResponse)
async def query_test_cases(payload: CodebeamerQuery, cb: CodebeamerClient = Depends(client)) -> CodebeamerQueryResponse:
    return await cb.query_test_cases(payload)


def fetch_test_sets() -> dict:
    return {
        "items": [
            {
                "id": 238839,
                "name": "ADAS Test Suite",
                "description": "Advanced Driver Assistance Tests",
                "created_at": "2026-05-01T10:00:00Z",
            }
        ],
        "total": 1,
    }


def fetch_test_cases(test_set_id: int) -> dict:
    _ = test_set_id
    return {
        "items": [
            {
                "id": "TC-001",
                "name": "AEB System Activation",
                "automation_status": "Automated",
                "priority": "High",
                "component": "ADAS",
                "owner": "Hoa Nguyen",
                "estimate": "2h",
            }
        ],
        "total": 1,
    }


def fetch_features() -> dict:
    return {
        "items": [
            {
                "id": "FEAT-001",
                "name": "Emergency Brake",
                "tracker": "Features",
            }
        ],
        "total": 1,
    }


def fetch_components() -> dict:
    return {
        "items": [
            {
                "id": "COMP-001",
                "name": "ADAS Module",
                "description": "ADAS component tests",
            }
        ],
        "total": 1,
    }


def load_automation_status() -> list[dict]:
    return [
        {
            "tc_id": "TC-001",
            "automation_status": "Automated",
            "last_run": "2026-05-10T15:00:00Z",
        }
    ]


@router.get("/test-sets")
async def test_sets() -> dict:
    return fetch_test_sets()


@router.get("/test-sets/{test_set_id}/cases")
async def test_cases_from_set(test_set_id: int) -> dict:
    return fetch_test_cases(test_set_id)


@router.get("/features")
async def features() -> dict:
    return fetch_features()


@router.get("/components")
async def components() -> dict:
    return fetch_components()


@router.get("/automation-status")
async def automation_status() -> list[dict]:
    return load_automation_status()


