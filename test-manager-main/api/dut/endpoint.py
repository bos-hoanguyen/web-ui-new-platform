"""DUT mock endpoint routes."""

from fastapi import APIRouter

from api.dut import Board, Dut, Host
from api.utils import call

dut_router = APIRouter(prefix="/dut", tags=["DUT Mock Access"])


@dut_router.get("/all-devices")
async def get_devices():
    """Fetch boards and hosts from the DUT API and return combined results."""
    return await call(Dut.get_all_devices)


@dut_router.get("/support-ui/board-used-status")
async def get_board_status(board_id: str = "all"):
    """Retrieve the is_used status for a board or all boards."""
    if board_id == "all":
        results = await call(Board.get_all_used_status, "is_used")
        return {bid: {"is_used": is_used} for bid, is_used in results.items()}

    is_used = await call(Board(board_id=board_id).get_value, "is_used")
    return {board_id: {"is_used": is_used}}


@dut_router.get("/support-ui/host-power-status")
async def get_host_status(host_id: str = "all"):
    """Retrieve the power_status status for a host or all hosts."""
    if host_id == "all":
        results = await call(Host.get_all_power_status, "power_status")
        return {hid: {"power_status": power_status} for hid, power_status in results.items()}

    power_status = await call(Host(host_id=host_id).get_value, "power_status")
    return {host_id: {"power_status": power_status}}
