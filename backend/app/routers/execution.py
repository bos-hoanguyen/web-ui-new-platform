"""
Test Execution Router
Endpoints for running and managing test execution via Pollux service
"""

from fastapi import APIRouter, HTTPException
from ..models import CreateRunRequest, ValidationItem
import json
from datetime import datetime

router = APIRouter(prefix="/api/execution", tags=["execution"])


@router.get("/run", response_model=dict)
async def get_run_requires_auth() -> dict:
    raise HTTPException(status_code=401, detail="Authentication required")


@router.post("/run", response_model=dict, status_code=201)
async def run_tests(payload: CreateRunRequest) -> dict:
    """
    Execute test run via Pollux service
    
    Request Body:
        {
            "test_case_ids": ["TC-001", "TC-002"],
            "profile": { ... },
            "device": { ... },
            "owner": "Hoa Nguyen"
        }
    
    Returns:
        {
            "ok": true,
            "count": 3,
            "date_id": "20260511_1530",
            "json_file": "/tmp/test_run_20260511_1530.json",
            "session_id": "SES-001"
        }
    """
    # Validate payload
    validation = validate_execution(payload)
    if not validation["valid"]:
        raise HTTPException(status_code=422, detail=validation["errors"])
    
    # TODO: Integrate with Pollux service
    # POST to Pollux endpoint with payload
    
    # Mock response
    now = datetime.now()
    date_id = now.strftime("%Y%m%d_%H%M")
    
    return {
        "ok": True,
        "count": len(payload.test_case_ids),
        "date_id": date_id,
        "json_file": f"/tmp/test_run_{date_id}.json",
        "session_id": f"SES-{now.timestamp()}".replace(".", "")
    }


@router.post("/cancel/{date_id}", response_model=dict)
async def cancel_tests(date_id: str) -> dict:
    """
    Cancel running test execution
    
    Path Parameters:
        date_id: Test run date ID (e.g., 20260511_1530)
    
    Returns:
        {
            "ok": true,
            "status": "CANCELLED",
            "date_id": "20260511_1530"
        }
    """
    # TODO: Integrate with Pollux to cancel test
    # POST to /pollux/cancel endpoint
    
    # Check if execution exists (mock)
    if not date_id or len(date_id) < 10:
        raise HTTPException(status_code=404, detail=f"Test run {date_id} not found")
    
    return {
        "ok": True,
        "status": "CANCELLED",
        "date_id": date_id
    }


@router.get("/resolve/{date_id}", response_model=dict)
async def resolve_date_id(date_id: str) -> dict:
    """
    Resolve date_id to actual test run session
    
    Path Parameters:
        date_id: Test run date ID from Pollux
    
    Returns:
        {
            "date_id": str,
            "session_id": str,
            "status": str,
            "test_cases": int,
            "passed": int,
            "failed": int,
            "started_at": str,
            "finished_at": str
        }
    """
    # TODO: Integrate with Results Manager to resolve date_id
    # GET from Results Manager API
    
    if not date_id or len(date_id) < 10:
        raise HTTPException(status_code=404, detail=f"Date ID {date_id} not found")
    
    # Mock response
    return {
        "date_id": date_id,
        "session_id": f"SES-{date_id}",
        "status": "COMPLETE",
        "test_cases": 3,
        "passed": 2,
        "failed": 1,
        "started_at": "2026-05-11T15:30:00Z",
        "finished_at": "2026-05-11T16:15:00Z"
    }


@router.post("/validate", response_model=list[ValidationItem])
async def validate_payload(payload: CreateRunRequest) -> list[ValidationItem]:
    """
    Validate execution payload before running
    
    Request Body:
        {
            "test_case_ids": [...],
            "profile": {...},
            "device": {...}
        }
    
    Returns:
        [
            {
                "label": "Test case IDs",
                "valid": true,
                "message": "3 test cases provided"
            }
        ]
    """
    validation = validate_execution(payload)
    
    # Handle mock return value (True/False from tests)
    if isinstance(validation, bool):
        # Convert mock bool to proper validation response
        if validation:
            return [ValidationItem(
                label="Payload",
                valid=True,
                message="Execution payload is valid"
            )]
        else:
            return [ValidationItem(
                label="Payload",
                valid=False,
                message="Execution payload is invalid"
            )]
    
    # Handle real validation dict response
    return validation.get("items", [])


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def validate_execution(payload: CreateRunRequest) -> dict:
    """
    Validate test execution payload
    
    Returns:
        {
            "valid": bool,
            "errors": [str],
            "items": [ValidationItem]
        }
    """
    errors = []
    items = []
    
    # Validate test case IDs
    if not payload.test_case_ids:
        errors.append("At least one test case ID is required")
        items.append(ValidationItem(
            label="Test case IDs",
            valid=False,
            message="No test cases provided"
        ))
    else:
        items.append(ValidationItem(
            label="Test case IDs",
            valid=True,
            message=f"{len(payload.test_case_ids)} test cases provided"
        ))
    
    # Validate execution profile
    if not payload.profile or not payload.profile.name:
        errors.append("Execution profile with name is required")
        items.append(ValidationItem(
            label="Execution profile",
            valid=False,
            message="Profile name is required"
        ))
    else:
        items.append(ValidationItem(
            label="Execution profile",
            valid=True,
            message=f"Profile: {payload.profile.name}"
        ))
    
    # Validate device
    if not payload.device or not payload.device.board:
        errors.append("Target device with board is required")
        items.append(ValidationItem(
            label="Target device",
            valid=False,
            message="Board is required"
        ))
    else:
        items.append(ValidationItem(
            label="Target device",
            valid=True,
            message=f"Board: {payload.device.board}, Host: {payload.device.host}"
        ))
    
    # Validate owner
    if not payload.owner:
        errors.append("Owner is required")
        items.append(ValidationItem(
            label="Owner",
            valid=False,
            message="Owner name is required"
        ))
    else:
        items.append(ValidationItem(
            label="Owner",
            valid=True,
            message=f"Owner: {payload.owner}"
        ))
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "items": items
    }


async def run_pollux_tests(payload: CreateRunRequest) -> dict:
    """
    Execute tests via Pollux service (helper function for testing)
    
    TODO: Integrate with Pollux service API
    """
    now = datetime.now()
    date_id = now.strftime("%Y%m%d_%H%M")
    
    return {
        "ok": True,
        "count": len(payload.test_case_ids),
        "date_id": date_id,
        "json_file": f"/tmp/test_run_{date_id}.json",
        "session_id": f"SES-{now.timestamp()}".replace(".", "")
    }


async def cancel_pollux_tests(date_id: str) -> dict:
    """
    Cancel Pollux test execution (helper function for testing)
    
    TODO: Integrate with Pollux service API
    """
    if not date_id or len(date_id) < 10:
        raise HTTPException(status_code=404, detail=f"Test run {date_id} not found")
    
    return {
        "ok": True,
        "status": "CANCELLED",
        "date_id": date_id
    }
