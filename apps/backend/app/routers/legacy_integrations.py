import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.adapters.codebeamer_adapter import CodebeamerAdapter
from app.adapters.dut_adapter import DutAdapter
from app.adapters.result_manager_adapter import ResultManagerAdapter
from app.adapters.test_manager_adapter import TestManagerAdapter
from app.core.dependencies import (
    get_codebeamer_adapter,
    get_dut_adapter,
    get_result_manager_adapter,
    get_test_manager_adapter,
    require_auth,
)
from app.core.config import settings
from app.repositories.database import User

router = APIRouter(tags=["legacy-integrations"])


class PolluxRunPayload(BaseModel):
    test_case_ids: list[str]
    board: str | None = None
    host: str | None = None
    test_set_id: int | str | None = None
    test_set_name: str | None = None
    upload_to_codebeamer: bool = False
    test_run_name: str | None = None
    description: str | None = None
    user: str | None = None


class PolluxCancelPayload(BaseModel):
    date_id: str | None = None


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


@router.get("/api/v1/result-manager/get-live-result")
async def result_manager_live_result(
    current_user: User = Depends(require_auth),
):
    _ = current_user
    url = f"{settings.results_manager_url}{settings.results_manager_live_result_path}"

    async def event_stream():
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("GET", url, headers={"Accept": "text/event-stream"}) as resp:
                    resp.raise_for_status()
                    async for chunk in resp.aiter_raw():
                        yield chunk
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text or str(exc)
            yield f"event: error\\ndata: {detail}\\n\\n".encode("utf-8")
        except httpx.HTTPError as exc:
            yield f"event: error\\ndata: upstream unavailable ({exc})\\n\\n".encode("utf-8")

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/api/v1/result-manager/artifact/download/{file_id}")
async def result_manager_artifact_download(
    file_id: str,
    current_user: User = Depends(require_auth),
):
    _ = current_user
    url = f"{settings.results_manager_url}{settings.results_manager_artifact_download_path}/{file_id}"
    try:
        async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
            response = await client.get(url)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=exc.response.status_code, detail=exc.response.text or str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail=f"upstream unavailable ({exc})") from exc

    headers: dict[str, str] = {}
    content_disposition = response.headers.get("content-disposition")
    if content_disposition:
        headers["Content-Disposition"] = content_disposition

    return Response(
        content=response.content,
        media_type=response.headers.get("content-type") or "application/octet-stream",
        headers=headers,
    )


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


@router.post("/pollux/run")
async def pollux_run(
    payload: PolluxRunPayload,
    current_user: User = Depends(require_auth),
    test_manager: TestManagerAdapter = Depends(get_test_manager_adapter),
):
    _ = current_user
    run_name = (payload.test_run_name or "run").strip() or "run"
    date_id = f"{run_name}-{abs(hash(run_name)) % 100000}"
    result = await test_manager.run_selected_test_cases(date_id=date_id, payload=payload.model_dump())
    return {"source": result.source, "reason": result.reason, "date_id": date_id, **result.data}


@router.post("/pollux/cancel")
async def pollux_cancel(
    payload: PolluxCancelPayload,
    current_user: User = Depends(require_auth),
    test_manager: TestManagerAdapter = Depends(get_test_manager_adapter),
):
    _ = current_user
    date_id = (payload.date_id or "").strip()
    result = await test_manager.cancel_test_run(date_id=date_id)
    return {"source": result.source, "reason": result.reason, "date_id": date_id, **result.data}


@router.get("/pollux/date-id")
async def pollux_date_id(
    test_run_name: str,
    board: str | None = None,
    host: str | None = None,
    current_user: User = Depends(require_auth),
    test_manager: TestManagerAdapter = Depends(get_test_manager_adapter),
):
    _ = current_user
    result = await test_manager.get_pollux_date_id(test_run_name=test_run_name, board=board, host=host)
    return {"source": result.source, "reason": result.reason, **result.data}
