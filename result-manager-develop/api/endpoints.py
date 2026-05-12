import asyncio
import json
import httpx

from fastapi import APIRouter, Body, File, HTTPException, Request, UploadFile, status
from fastapi.responses import Response, StreamingResponse

from models import schemas
from core.artifact import ArtifactService
from core.database_services import DatabaseServices, live_result_stream

router = APIRouter()

CODEBEAMER_UPDATE_RESULTS_URL = "http://192.128.10.230:11000/cc/testruns/update-results"

@router.post(
    "/result-manager/test-runs",
    status_code=status.HTTP_201_CREATED,
)
async def create_test_run(test_run_in: schemas.TestRun):
    """Create a new test run in MongoDB and notify live SSE subscribers."""
    try:
        created = DatabaseServices.create_test_run(test_run_in)
        return {"status": "created", "test_run": created}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create test run: {str(e)}")


@router.patch(
    "/result-manager/test-runs/{test_run_id}/results/{test_case_id}",
    status_code=status.HTTP_200_OK,
)
async def update_test_case(test_run_id: str, test_case_id: str, result_in: schemas.TestResult):
    """Update one test case result in a run and publish realtime update events."""
    try:
        updated = DatabaseServices.update_test_case(test_run_id, test_case_id, result_in)
        return {"status": "updated", "test_run": updated}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update test result: {str(e)}")


@router.patch(
    "/result-manager/test-runs/{test_run_id}/status",
    status_code=status.HTTP_200_OK,
)
async def update_test_run_status(
    test_run_id: str,
    status_in: schemas.TestRunStatus = Body(..., embed=True, alias="status"),
):
    """Update only the status field of a test run."""
    try:
        updated = DatabaseServices.update_test_run(test_run_id, status_in)
        return {"status": "updated", "test_run": updated}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update test run status: {str(e)}")


@router.patch(
    "/result-manager/test-runs/{test_run_id}/abort",
    status_code=status.HTTP_200_OK,
)
async def abort_test_run(test_run_id: str):
    """Finalize a test run and bulk-mark unfinished test cases as ABORTED."""
    try:
        updated = DatabaseServices.abort_test_run(test_run_id)
        return {"status": "aborted", "test_run": updated}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to abort test run: {str(e)}")


@router.get("/result-manager/test-runs")
async def list_test_runs():
    """List all test runs currently stored in MongoDB."""
    try:
        runs = DatabaseServices.list_all_test_runs()
        return {"count": len(runs), "test_runs": runs}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list test runs: {str(e)}")


@router.get("/result-manager/test-runs/{test_run_id}")
async def get_test_run(test_run_id: str):
    """Get one test run by ID for details page or direct refresh."""
    try:
        run = DatabaseServices.get_test_run(test_run_id)
        if run is None:
            raise HTTPException(status_code=404, detail="Test run not found")
        return run
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get test run: {str(e)}")


@router.post(
    "/result-manager/artifact/upload/{test_run_id}",
    status_code=status.HTTP_201_CREATED,
)
async def upload_artifact(test_run_id: str, file: UploadFile = File(...)):
    """Upload one artifact file for a test run."""
    try:
        content = await file.read()
        content_type = file.content_type or "application/octet-stream"
        file_id = ArtifactService.upload_artifact(
            test_run_id=test_run_id,
            filename=file.filename or "artifact.bin",
            content=content,
            content_type=content_type,
        )
        return {
            "status": "created",
            "file_id": file_id,
            "filename": file.filename,
            "content_type": content_type,
            "size": len(content),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload artifact: {str(e)}")


@router.get("/result-manager/artifact/download/{file_id}")
async def download_artifact(file_id: str):
    """Download an artifact file by file_id."""
    try:
        content, filename, content_type = ArtifactService.get_artifact(file_id)
        disposition = "inline" if content_type == "text/html" else "attachment"
        return Response(
            content=content,
            media_type=content_type,
            headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download artifact: {str(e)}")


@router.get("/result-manager/artifact/list/{test_run_id}")
async def list_artifacts(test_run_id: str):
    """List all artifacts linked to a test run."""
    try:
        artifacts = ArtifactService.list_artifacts(test_run_id)
        return {
            "test_run_id": test_run_id,
            "count": len(artifacts),
            "artifacts": artifacts,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list artifacts: {str(e)}")


@router.delete("/result-manager/artifact/delete/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_artifact(file_id: str):
    """Delete one artifact file by file_id."""
    try:
        ArtifactService.delete_artifact(file_id)
        return None
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete artifact: {str(e)}")


@router.get("/result-manager/get-live-result")
async def stream_live_results(request: Request):
    """SSE endpoint that streams test run changes in realtime for Web UI."""
    try:
        queue = live_result_stream.subscribe()
        initial_runs = DatabaseServices.list_all_test_runs()
        snapshot = {
            "count": len(initial_runs),
            "test_runs": initial_runs,
        }

        async def event_generator():
            """Yield initial DB snapshot then stream live events."""
            try:
                yield f"event: snapshot\ndata: {json.dumps(snapshot, default=str)}\n\n"
                while True:
                    if await request.is_disconnected():
                        break

                    try:
                        message = await asyncio.wait_for(queue.get(), timeout=15.0)
                        yield f"event: {message['event']}\ndata: {json.dumps(message['data'], default=str)}\n\n"
                    except asyncio.TimeoutError:
                        yield ": keep-alive\n\n"
            finally:
                live_result_stream.unsubscribe(queue)

        return StreamingResponse(event_generator(), media_type="text/event-stream")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stream live results: {str(e)}")


@router.post(
    "/result-manager/test-runs/{test_run_id}/export-to-codebeamer",
    status_code=status.HTTP_200_OK,
)
async def export_to_codebeamer(
    test_run_id: str,
    export_request: schemas.ExportToCodebeamerRequest,
):
    """Export test run results to external Codebeamer API."""
    try:
        # Validate test run exists and is eligible for export
        test_run = DatabaseServices.get_test_run(test_run_id)
        if test_run is None:
            raise HTTPException(status_code=404, detail="Test run not found")
        
        # Check that run is finalized (COMPLETED)
        if test_run.get("status") != schemas.TestRunStatus.COMPLETED.value:
            raise HTTPException(
                status_code=400,
                detail=f"Test run must be COMPLETED before export (current status: {test_run.get('status')})"
            )
        
        # Check that upload_to_codebeamer is enabled
        if not test_run.get("upload_to_codebeamer", False):
            raise HTTPException(
                status_code=400,
                detail="Test run does not have upload_to_codebeamer enabled"
            )
        
        # Build export payload from selected test cases
        selected_cases = test_run.get("selected_test_cases", {})
        if not selected_cases:
            raise HTTPException(
                status_code=400,
                detail="Test run has no selected test cases to export"
            )
        
        query_params = {
            "test_run_id": export_request.external_test_run_id,
            "parent_result_propagation": str(export_request.parent_result_propagation).lower(),
        }
        external_url = str(httpx.URL(CODEBEAMER_UPDATE_RESULTS_URL, params=query_params))
        
        # Prepare export body: map of test case results
        export_body = {}
        for case_id, case_data in selected_cases.items():
            export_body[case_id] = {
                "nodeid": case_data.get("nodeid", ""),
                "status": case_data.get("status", ""),
                "result": case_data.get("result", ""),
                "duration": case_data.get("duration", 0.0),
            }
        
        # Call external Codebeamer API
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.put(
                CODEBEAMER_UPDATE_RESULTS_URL,
                params=query_params,
                json=export_body,
            )
            response.raise_for_status()
        
        return schemas.ExportToCodebeamerResponse(
            status="exported",
            external_url=external_url,
            external_test_run_id=export_request.external_test_run_id,
            parent_result_propagation=export_request.parent_result_propagation,
            test_cases_exported=len(export_body),
        )
    
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=f"External Codebeamer API returned error: {e.response.status_code} {e.response.text}"
        )
    except httpx.RequestError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Failed to connect to external Codebeamer API: {str(e)}"
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export to Codebeamer: {str(e)}")
