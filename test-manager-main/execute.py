"""FastAPI application entry point for the Test Manager service."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from api.dut import DutRequestError, DutTimeoutError
from api.codebeamer.endpoint import cb_router, cc_router, webui_router
from api.dut.endpoint import dut_router
from api.jira.endpoints import jira_router
from api.pollux.endpoint import pollux_router
from config import config

app = FastAPI(title=config.api_title, description=config.api_description)


@app.exception_handler(DutTimeoutError)
async def dut_timeout_handler(request, error):
    return JSONResponse(status_code=504, content={"detail": str(error)})


@app.exception_handler(DutRequestError)
async def dut_request_handler(request, error):
    return JSONResponse(status_code=503, content={"detail": str(error)})


app.include_router(cb_router, include_in_schema=False)
app.include_router(cc_router)
app.include_router(dut_router, include_in_schema=False)
app.include_router(webui_router)
app.include_router(pollux_router)
app.include_router(jira_router)

