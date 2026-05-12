"""
Results Management Router
Endpoints for test run history and live streaming via Results Manager and SSE
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
import json
import asyncio

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("/test-runs", response_model=list)
async def list_test_runs(
    limit: int = 50,
    offset: int = 0,
    status: str | None = None,
    board: str | None = None
) -> list:
    """
    Fetch test run history from Results Manager
    
    Query Parameters:
        limit: Number of runs to return (default 50)
        offset: Pagination offset (default 0)
        status: Filter by status (COMPLETE, RUNNING, FAILED, etc.)
        board: Filter by board ID
    
    Returns:
        [
            {
                "session_id": "SES-001",
                "test_run_name": "ADAS Test Run 001",
                "status": "COMPLETE",
                "board": "BOARD-001",
                "host": "HOST-001",
                "user": "Hoa Nguyen",
                "saved_at": "2026-05-11T15:45:00Z",
                "passed": 95,
                "failed": 2,
                "skipped": 3,
                "duration": "45m 30s"
            }
        ]
    """
    # TODO: Integrate with Results Manager API
    # GET from http://192.128.10.230:11002/test-runs
    
    # Mock data
    mock_runs = [
        {
            "session_id": "SES-001",
            "test_run_name": "ADAS Test Run 001",
            "status": "COMPLETE",
            "board": "BOARD-001",
            "host": "HOST-001",
            "user": "Hoa Nguyen",
            "saved_at": "2026-05-11T15:45:00Z",
            "passed": 95,
            "failed": 2,
            "skipped": 3,
            "duration": "45m 30s",
            "selected_test_cases": [
                {"tc_id": "TC-001", "status": "PASSED"},
                {"tc_id": "TC-002", "status": "FAILED"}
            ]
        },
        {
            "session_id": "SES-002",
            "test_run_name": "ADAS Test Run 002",
            "status": "COMPLETE",
            "board": "BOARD-002",
            "host": "HOST-002",
            "user": "John Doe",
            "saved_at": "2026-05-10T14:30:00Z",
            "passed": 98,
            "failed": 0,
            "skipped": 2,
            "duration": "42m 15s",
            "selected_test_cases": []
        }
    ]
    
    # Apply filters
    if status:
        mock_runs = [r for r in mock_runs if r["status"] == status]
    
    if board:
        mock_runs = [r for r in mock_runs if r["board"] == board]
    
    # Apply pagination
    return mock_runs[offset:offset + limit]


@router.get("/live-stream/{date_id}")
async def live_stream(date_id: str):
    """
    Stream live test execution updates via Server-Sent Events (SSE)
    
    Path Parameters:
        date_id: Test run date ID from Pollux
    
    Returns:
        Server-Sent Events stream with format:
        event: progress
        data: {"current": 2, "total": 10, "percentage": 20, "status": "RUNNING"}
        
        event: test-update
        data: {"tc_id": "TC-001", "status": "PASSED", "duration": "2m 30s"}
        
        event: complete
        data: {"status": "COMPLETE", "total": 10, "passed": 9, "failed": 1}
    """
    if not date_id or len(date_id) < 10:
        raise HTTPException(status_code=404, detail=f"Date ID {date_id} not found")
    
    # TODO: Integrate with Results Manager SSE stream
    # GET from Results Manager streaming endpoint
    
    async def event_generator():
        """
        Generate SSE events for test execution progress
        """
        # Simulate test execution with progress updates
        test_cases = [
            ("TC-001", "AEB System", "PASSED"),
            ("TC-002", "Lane Keep Assist", "PASSED"),
            ("TC-003", "Adaptive Cruise", "FAILED"),
            ("TC-004", "Collision Warning", "PASSED"),
            ("TC-005", "Blind Spot Detection", "PASSED"),
        ]
        
        total = len(test_cases)
        
        # Progress event
        yield f'event: progress\ndata: {json.dumps({"current": 0, "total": total, "percentage": 0, "status": "RUNNING"})}\n\n'
        
        # Test update events
        for idx, (tc_id, tc_name, status) in enumerate(test_cases):
            await asyncio.sleep(1)  # Simulate test execution time
            
            percentage = int((idx + 1) / total * 100)
            
            # Test completion event
            yield f'event: test-update\ndata: {json.dumps({"tc_id": tc_id, "name": tc_name, "status": status, "duration": "2m 30s"})}\n\n'
            
            # Progress update
            yield f'event: progress\ndata: {json.dumps({"current": idx + 1, "total": total, "percentage": percentage, "status": "RUNNING"})}\n\n'
        
        # Completion event
        yield f'event: complete\ndata: {json.dumps({"status": "COMPLETE", "total": total, "passed": 4, "failed": 1, "duration": "12m 30s"})}\n\n'
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/runs/{run_id}/artifacts", response_model=dict)
async def download_test_run_artifacts(
    run_id: str,
    artifact_type: str | None = None
) -> dict:
    """
    Get test run artifacts for download
    
    Path Parameters:
        run_id: Test run ID
    
    Query Parameters:
        type: Filter artifacts (report, trace, coverage, all)
    
    Returns:
        {
            "artifacts": [
                {
                    "name": "report.html",
                    "size": 1024000,
                    "type": "text/html",
                    "url": "/api/results/artifacts/run-001/report.html"
                }
            ]
        }
    """
    # TODO: Integrate with Results Manager to fetch artifacts
    
    # Mock data
    all_artifacts = [
        {
            "name": "report.html",
            "size": 1024000,
            "type": "text/html",
            "url": f"/api/results/artifacts/{run_id}/report.html"
        },
        {
            "name": "trace.zip",
            "size": 5242880,
            "type": "application/zip",
            "url": f"/api/results/artifacts/{run_id}/trace.zip"
        },
        {
            "name": "coverage.xml",
            "size": 2048,
            "type": "application/xml",
            "url": f"/api/results/artifacts/{run_id}/coverage.xml"
        },
        {
            "name": "console.log",
            "size": 512000,
            "type": "text/plain",
            "url": f"/api/results/artifacts/{run_id}/console.log"
        }
    ]
    
    # Filter by type if specified
    if artifact_type and artifact_type != "all":
        if artifact_type == "report":
            artifacts = [a for a in all_artifacts if "report" in a["name"]]
        elif artifact_type == "trace":
            artifacts = [a for a in all_artifacts if "trace" in a["name"]]
        elif artifact_type == "coverage":
            artifacts = [a for a in all_artifacts if "coverage" in a["name"]]
        else:
            artifacts = []
    else:
        artifacts = all_artifacts
    
    return {
        "run_id": run_id,
        "artifacts": artifacts
    }


@router.post("/runs/{run_id}/upload-artifact", response_model=dict, status_code=201)
async def upload_test_artifact(
    run_id: str,
    file: UploadFile = File(...)
) -> dict:
    """
    Upload test artifact file
    
    Path Parameters:
        run_id: Test run ID
    
    Form Parameters:
        file: File to upload
    
    Returns:
        {
            "ok": true,
            "filename": "test.html",
            "size": 1024000,
            "url": "/api/results/artifacts/run-001/test.html"
        }
    """
    # Check file size (limit to 50MB)
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    
    file_size = 0
    file_data = await file.read()
    file_size = len(file_data)
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: 50MB, received: {file_size / (1024*1024):.1f}MB"
        )
    
    if file_size == 0:
        raise HTTPException(
            status_code=400,
            detail="File is empty"
        )
    
    # Validate file type (basic whitelist)
    allowed_extensions = ['.html', '.txt', '.log', '.zip', '.xml', '.json', '.csv']
    file_ext = '.' + file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Call helper to upload (can be mocked in tests)
    result = await upload_artifact(run_id, file_data, file.filename)
    
    return result


# Note: Additional endpoints for downloading individual artifacts
# can be implemented as needed


# ============================================================================
# Results Management Utilities
# ============================================================================

async def upload_artifact(run_id: str, file_data: bytes, filename: str) -> dict:
    """
    Upload test artifact (helper function for testing)
    
    TODO: Integrate with Results Manager file storage (S3, local filesystem, etc.)
    """
    if not file_data or not filename:
        raise HTTPException(status_code=400, detail="File data and filename required")
    
    # Mock response
    return {
        "ok": True,
        "filename": filename,
        "size": len(file_data),
        "url": f"/api/results/artifacts/{run_id}/{filename}"
    }

