from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from ..models import CreateRunRequest, RunningRun, ValidationItem
from ..store import store

router = APIRouter(prefix="/api/test-runs", tags=["test-runs"])


@router.post("", response_model=RunningRun)
def create_run(payload: CreateRunRequest) -> RunningRun:
    validation = validate_request(payload)
    invalid = [item for item in validation if not item.valid]
    if invalid:
        raise HTTPException(status_code=422, detail=[item.model_dump() for item in invalid])
    return store.create_run(payload)


@router.post("/validate", response_model=list[ValidationItem])
def validate_run(payload: CreateRunRequest) -> list[ValidationItem]:
    return validate_request(payload)


@router.get("/{run_id}")
def get_run(run_id: str):
    run = store.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


@router.post("/{run_id}/cancel", response_model=RunningRun)
def cancel_run(run_id: str) -> RunningRun:
    run = store.cancel_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run


@router.get("/{run_id}/logs")
def logs(run_id: str) -> dict[str, list[str]]:
    if store.get_run(run_id) is None:
        raise HTTPException(status_code=404, detail="run not found")
    return {"logs": store.logs.get(run_id, [])}


@router.get("/{run_id}/artifacts")
def artifacts(run_id: str) -> dict[str, list[str]]:
    run = store.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return {"artifacts": ["console.log", "report.html", "trace.zip", "metrics.json"]}


@router.get("/{run_id}/events")
async def events(run_id: str) -> StreamingResponse:
    if store.get_run(run_id) is None:
        raise HTTPException(status_code=404, detail="run not found")
    return StreamingResponse(_event_stream(run_id), media_type="text/event-stream")


def validate_request(payload: CreateRunRequest) -> list[ValidationItem]:
    return [
        ValidationItem(label="Test cases selected", valid=len(payload.test_case_ids) > 0, message="Select at least one test case."),
        ValidationItem(label="Execution profile valid", valid=bool(payload.profile.command.strip()), message="Execution command is required."),
        ValidationItem(label="Device available", valid=payload.device.status in {"Free", "Reserved"}, message="Select a free or reserved device."),
        ValidationItem(label="Codebeamer token valid", valid=True, message="Codebeamer is available in local demo mode."),
        ValidationItem(label="Artifact storage writable", valid=True, message="Artifact storage path is writable in local mode."),
    ]


async def _event_stream(run_id: str):
    for step in range(0, 101, 8):
        run = store.get_run(run_id)
        phase = "Preparing runner" if step < 20 else "Executing test cases" if step < 82 else "Collecting artifacts"
        line = f"{datetime.now(timezone.utc).isoformat()} {run_id} {phase}; progress={min(step, 100)}%"
        logs = store.append_log(run_id, line)
        payload = {"runId": run_id, "progress": min(step, 100), "phase": phase, "logs": logs[-8:]}
        yield f"event: run-update\ndata: {json.dumps(payload)}\n\n"
        await asyncio.sleep(0.7)
    yield f"event: run-complete\ndata: {json.dumps({'runId': run_id, 'progress': 100, 'phase': 'Complete'})}\n\n"
