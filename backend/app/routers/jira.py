"""
Jira Integration Router
Endpoints for filing bugs and querying Jira tickets
"""

from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime

router = APIRouter(prefix="/api/jira", tags=["jira"])


@router.post("/bugs", status_code=201, response_model=dict)
async def file_bug(payload: dict) -> dict:
    """
    File bug in Jira with attachment from test run
    
    Request Body:
        {
            "project": "ADAS",
            "summary": "AEB test failed",
            "description": "Emergency brake test failed on board BOARD-001",
            "issue_type": "Bug",
            "priority": "High",
            "test_run_id": "run-001",
            "test_case_id": "TC-001",
            "attachment": "trace.zip"
        }
    
    Returns:
        {
            "ok": true,
            "ticket_id": "ADAS-1234",
            "url": "https://jira.example.com/ADAS-1234",
            "created_at": "2026-05-11T17:00:00Z"
        }
    """
    # Validate required fields
    required_fields = ["project", "summary", "issue_type"]
    for field in required_fields:
        if field not in payload or not payload[field]:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required field: {field}"
            )
    
    # TODO: Integrate with Jira Cloud REST API v3
    # POST to Jira endpoint with OAuth token
    # Handle attachment upload to Jira
    
    # Mock response
    ticket_number = int(datetime.now().timestamp()) % 10000
    ticket_id = f"{payload['project']}-{ticket_number}"
    
    return {
        "ok": True,
        "ticket_id": ticket_id,
        "url": f"https://jira.example.com/{ticket_id}",
        "created_at": datetime.now().isoformat()
    }


@router.get("/sessions/{session_id}/tickets", response_model=dict)
async def get_session_tickets(session_id: str) -> dict:
    """
    Query Jira tickets linked to test session
    
    Path Parameters:
        session_id: Test session ID from Results Manager
    
    Returns:
        {
            "session_id": "SES-001",
            "tickets": [
                {
                    "id": "ADAS-1234",
                    "summary": "AEB test failed",
                    "status": "Open",
                    "priority": "High",
                    "assignee": "John Doe",
                    "url": "https://jira.example.com/ADAS-1234"
                }
            ]
        }
    """
    # Use the helper function to get tickets
    tickets = await query_tickets(session_id)
    return {
        "session_id": session_id,
        "tickets": tickets
    }


# ============================================================================
# Jira Integration Utilities
# ============================================================================

async def query_tickets(session_id: str) -> list:
    """
    Query Jira tickets linked to test session (helper function)
    
    TODO: Integrate with Jira Cloud REST API v3 to query tickets by session ID
    """
    # Mock data
    mock_tickets = {
        "SES-001": [
            {
                "id": "ADAS-1234",
                "summary": "AEB test failed",
                "status": "Open",
                "priority": "High",
                "assignee": "John Doe",
                "url": "https://jira.example.com/ADAS-1234"
            },
            {
                "id": "ADAS-1235",
                "summary": "Lane detection issue",
                "status": "In Progress",
                "priority": "Medium",
                "assignee": "Jane Smith",
                "url": "https://jira.example.com/ADAS-1235"
            }
        ],
        "SES-002": [
            {
                "id": "ADAS-1236",
                "summary": "Collision detection timeout",
                "status": "Open",
                "priority": "High",
                "assignee": "Bob Wilson",
                "url": "https://jira.example.com/ADAS-1236"
            }
        ]
    }
    
    # Return tickets for session, or empty list if none
    return mock_tickets.get(session_id, [])


async def get_jira_token(user_id: str) -> str:
    """
    Get Jira API token for user
    
    TODO: Implement token retrieval from database/secrets
    """
    # This would retrieve the user's stored Jira API token
    # For now, return mock token
    return f"mock_jira_token_for_{user_id}"


async def validate_jira_token(token: str) -> bool:
    """
    Validate Jira API token
    
    TODO: Implement token validation by calling Jira API
    """
    # This would validate the token by calling Jira's /rest/api/3/myself
    # For now, accept any non-empty token
    return bool(token) and len(token) > 0

