"""
Device Management Router
Endpoints for managing available boards and hosts from DUT API
"""

from fastapi import APIRouter, HTTPException
from ..models import DeviceHost, DeviceStatus

router = APIRouter(prefix="/api/devices", tags=["devices"])


# ============================================================================
# Helper Functions (for testing and modularity)
# ============================================================================

async def get_available_boards(status: str | None = None, board: str | None = None) -> list:
    """
    Get available boards from DUT API
    
    TODO: Integrate with DUT API at http://192.128.10.230:8899
    """
    mock_boards = [
        {
            "id": "BOARD-001",
            "name": "Board 001",
            "status": "Free",
            "power_status": "ON",
            "is_used": False,
            "owner": "Lab Admin",
            "capabilities": ["PowerControl", "SerialAccess", "NetworkAccess"],
            "last_checked": "2026-05-11T17:00:00Z"
        },
        {
            "id": "BOARD-002",
            "name": "Board 002",
            "status": "Running",
            "power_status": "ON",
            "is_used": True,
            "owner": "John Doe",
            "capabilities": ["PowerControl", "SerialAccess"],
            "last_checked": "2026-05-11T17:01:00Z"
        }
    ]
    
    # Apply status filter if provided
    if status:
        mock_boards = [b for b in mock_boards if b["status"].lower() == status.lower()]
    
    # Apply board filter if provided
    if board:
        mock_boards = [b for b in mock_boards if b["id"] == board]
    
    return mock_boards


async def get_board_detail(board_id: str) -> dict:
    """
    Get detailed information about a specific board
    
    TODO: Integrate with DUT API
    """
    boards = {
        "BOARD-001": {
            "board": "BOARD-001",
            "name": "Board 001",
            "status": "Free",
            "power_status": "ON",
            "is_used": False,
            "owner": "Lab Admin",
            "capabilities": ["PowerControl", "SerialAccess", "NetworkAccess"],
            "last_checked": "2026-05-11T17:00:00Z",
            "power_history": [
                {
                    "timestamp": "2026-05-11T16:00:00Z",
                    "status": "ON"
                },
                {
                    "timestamp": "2026-05-11T15:00:00Z",
                    "status": "ON"
                }
            ]
        }
    }
    
    if board_id not in boards:
        raise HTTPException(status_code=404, detail=f"Board {board_id} not found")
    
    return boards[board_id]


async def get_available_hosts() -> list:
    """Get available execution hosts"""
    return [
        {
            "id": "HOST-001",
            "name": "Execution Host 1",
            "status": "Available",
            "ip_address": "192.168.1.100",
            "last_used": "2026-05-10T15:30:00Z"
        },
        {
            "id": "HOST-002",
            "name": "Execution Host 2",
            "status": "Available",
            "ip_address": "192.168.1.101",
            "last_used": "2026-05-11T10:00:00Z"
        }
    ]


# ============================================================================
# API Endpoints
# ============================================================================


@router.get("", response_model=dict)
async def get_devices(status: str | None = None, board: str | None = None) -> dict:
    """
    Fetch available boards and hosts
    
    Query Parameters:
        status: Optional filter by status (free, running, offline, reserved)
        board: Optional specific board ID filter
    
    Returns:
        {
            "boards": [DeviceHost],
            "hosts": [...]
        }
    """
    boards = await get_available_boards(status, board)
    hosts = await get_available_hosts()
    
    return {
        "boards": boards,
        "hosts": hosts
    }


@router.get("/{board_id}", response_model=DeviceHost)
async def get_board_info(board_id: str) -> DeviceHost:
    """
    Get detailed information about a specific board
    
    Path Parameters:
        board_id: Board ID (e.g., BOARD-001)
    
    Returns DeviceHost object with board details and power history
    """
    board_detail = await get_board_detail(board_id)
    
    # If it's already a DeviceHost object (from mock), return it
    if isinstance(board_detail, DeviceHost):
        return board_detail
    
    # Otherwise, it should be a dict from the real implementation
    return board_detail
