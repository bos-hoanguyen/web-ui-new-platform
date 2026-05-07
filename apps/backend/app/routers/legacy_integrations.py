from fastapi import APIRouter, Depends

from app.adapters.codebeamer_adapter import CodebeamerAdapter
from app.adapters.dut_adapter import DutAdapter
from app.adapters.result_manager_adapter import ResultManagerAdapter
from app.core.dependencies import (
    get_codebeamer_adapter,
    get_dut_adapter,
    get_result_manager_adapter,
    require_auth,
)
from app.repositories.database import User

router = APIRouter(tags=["legacy-integrations"])


@router.get("/devices")
async def devices(
    current_user: User = Depends(require_auth),
    dut: DutAdapter = Depends(get_dut_adapter),
):
    _ = current_user
    result = await dut.get_devices()
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/api/boards/{board_id}")
async def board_detail(board_id: str, dut: DutAdapter = Depends(get_dut_adapter)):
    result = await dut.get_board_detail(board_id)
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/api/v1/result-manager/test-runs")
async def result_manager_test_runs(
    current_user: User = Depends(require_auth),
    rm: ResultManagerAdapter = Depends(get_result_manager_adapter),
):
    _ = current_user
    result = await rm.get_test_runs()
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/cc/test-sets")
async def cb_test_sets(
    current_user: User = Depends(require_auth),
    cb: CodebeamerAdapter = Depends(get_codebeamer_adapter),
):
    _ = current_user
    result = await cb.get_test_sets()
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/cc/test-sets/items-in-test-set-id")
async def cb_test_set_items(
    test_set_id: int,
    current_user: User = Depends(require_auth),
    cb: CodebeamerAdapter = Depends(get_codebeamer_adapter),
):
    _ = current_user
    result = await cb.get_test_set_items(test_set_id)
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/cb/trackers/list-children")
async def cb_tracker_children(
    page: int = 1,
    page_size: int = 25,
    current_user: User = Depends(require_auth),
    cb: CodebeamerAdapter = Depends(get_codebeamer_adapter),
):
    _ = current_user
    result = await cb.get_tracker_children(page=page, page_size=page_size)
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/cb/items/children-items-in-item")
async def cb_item_children(
    item_id: int = 0,
    page: int = 1,
    page_size: int = 100,
    current_user: User = Depends(require_auth),
    cb: CodebeamerAdapter = Depends(get_codebeamer_adapter),
):
    _ = current_user
    result = await cb.get_item_children(item_id=item_id, page=page, page_size=page_size)
    return {"source": result.source, "reason": result.reason, **result.data}


@router.get("/web-support/testcases-load-all-status")
async def web_support_status(
    automation_status: str | None = None,
    current_user: User = Depends(require_auth),
    cb: CodebeamerAdapter = Depends(get_codebeamer_adapter),
):
    _ = current_user
    result = await cb.get_testcase_statuses(automation_status=automation_status)
    return {"source": result.source, "reason": result.reason, **result.data}
