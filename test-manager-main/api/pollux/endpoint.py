"""Pollux executor routes."""

import logging
from typing import Any
from pathlib import Path

from fastapi import APIRouter, Body

from api.pollux import create_data as pollux_create_data_file
from api.pollux import cancel_test as pollux_cancel_test_file
from api.pollux import start_test as pollux_start_test
from api.pollux import execute_pollux_repo_command
from api.utils import call

logger = logging.getLogger(__name__)

pollux_router = APIRouter(prefix="/pollux", tags=["Pollux Run Test, Cancel Test"])


@pollux_router.post("/run", status_code=202)
async def pollux_run(
    payload: dict[str, Any] = Body(...),
    date_id: str | None = None,
):
    create_result = await call(pollux_create_data_file, payload, date_id)
    run_result = await call(pollux_start_test, create_result["date_id"])
    return {**create_result, "run": run_result}


@pollux_router.post("/cancel")
async def pollux_cancel(date_id: str | None = None):
    result = await call(pollux_cancel_test_file, date_id)

    if date_id:
        project_root = Path(__file__).resolve().parent.parent.parent
        log_dir = project_root / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        cancel_log_file = log_dir / f"cancel_{date_id}.log"
        cancel_log_file.write_text("CANCEL\n")

        logger.info("Cancel log created: %s", cancel_log_file)
    else:
        logger.info("Cancel log not created because date_id was not provided")
    return result


@pollux_router.post("/repo-command/{command}")
async def pollux_repo_command(command: str):
    return await call(execute_pollux_repo_command, command)
