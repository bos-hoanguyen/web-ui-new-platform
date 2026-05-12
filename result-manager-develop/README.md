# Results Manager

FastAPI microservice for storing and serving Pollux test run data in MongoDB, including live updates (SSE) and artifact files (GridFS).

Repository structure and responsibilities are documented in `REPOSITORY_STRUCTURE.md`.

## Features
- Test run lifecycle APIs (create, update status, update test case result, list, detail).
- Realtime updates via Server-Sent Events (SSE).
- Artifact upload/download/list/delete backed by MongoDB GridFS.
- Dockerized deployment and local development support.

## Tech Stack
- Python 3.10+
- FastAPI + Uvicorn
- MongoDB + PyMongo + GridFS

## Quick Start

### Prerequisites
- Docker and Docker Compose, or
- Python 3.10+ and a reachable MongoDB instance

### 1. Configure environment
Create `.env` in the project root:

```env
MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=password
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB_NAME=pollux_results
```

### 2. Run with Docker
```bash
docker-compose up -d --build
```

Service URL: `http://localhost:11002`

### 3. Run locally
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 11002 --reload
```

## API Docs
- Swagger UI: `http://localhost:11002/docs`
- ReDoc: `http://localhost:11002/redoc`

Base API prefix: ` /api/v1`

## Data Model (Core)

### `TestRun`
Main fields:
- `host`: `{ "name": str, "id": str }`
- `board`: `str`
- `status`: `PENDING | RUNNING | COMPLETED` (optional on create)
- `test_set_id`: `int` (optional)
- `upload_to_codebeamer`: `bool`
- `test_run_name`: `str` (optional)
- `test_description`: `str` (optional)
- `test_suite`: `str` (optional)
- `selected_test_cases`: object map by test case id (optional)

### `TestResult`
- `nodeid`: `str`
- `status`: `PENDING | RUNNING | COMPLETED`
- `result`: `"" | PASS | FAIL | ABORTED`
- `duration`: `float`

## Endpoints

### Test run APIs
- `POST /api/v1/result-manager/test-runs`
  - Create test run
- `PATCH /api/v1/result-manager/test-runs/{test_run_id}/results/{test_case_id}`
  - Update a single test case result in `selected_test_cases`
- `PATCH /api/v1/result-manager/test-runs/{test_run_id}/status`
  - Update run status only
  - Body format: `{ "status": "RUNNING" }`
- `PATCH /api/v1/result-manager/test-runs/{test_run_id}/abort`
  - Finalize the run as `COMPLETED` and bulk-update every unfinished selected test case to `COMPLETED/ABORTED`
- `GET /api/v1/result-manager/test-runs`
  - List all test runs (newest first)
- `GET /api/v1/result-manager/test-runs/{test_run_id}`
  - Get one test run by id

### Artifact APIs (GridFS)
- `POST /api/v1/result-manager/artifact/upload/{test_run_id}`
  - Upload file (`multipart/form-data`, field name: `file`)
- `GET /api/v1/result-manager/artifact/download/{file_id}`
  - Download artifact by file id
- `GET /api/v1/result-manager/artifact/list/{test_run_id}`
  - List artifacts of a test run
- `DELETE /api/v1/result-manager/artifact/delete/{file_id}`
  - Delete artifact

### Realtime API (SSE)
- `GET /api/v1/result-manager/get-live-result`
  - Sends initial `snapshot` event, then live events:
    - `test_run_created`
    - `test_run_updated`
    - `test_result_updated`
    - `test_run_deleted` (published by service layer when used)

### Export API
- `POST /api/v1/result-manager/test-runs/{test_run_id}/export-to-codebeamer`
  - Export finalized test run results to external Codebeamer API
  - Request body: `{ "external_test_run_id": str, "parent_result_propagation": bool }`
  - Only allowed for runs with status `COMPLETED` and `upload_to_codebeamer: true`
  - Calls external API: `PUT http://192.128.10.230:11000/cc/testruns/update-results`

## Request Examples

### Create test run
```bash
curl -X POST "http://localhost:11002/api/v1/result-manager/test-runs" \
  -H "Content-Type: application/json" \
  -d '{
    "host": {"name": "lab-host-01", "id": "192.168.1.10"},
    "board": "n1_a0",
    "test_run_name": "nightly-smoke",
    "test_suite": "smoke",
    "selected_test_cases": {
      "TC_001": {"nodeid": "tests/test_login.py::test_ok", "status": "PENDING", "result": "", "duration": 0.0}
    }
  }'
```

### Update test case result
```bash
curl -X PATCH "http://localhost:11002/api/v1/result-manager/test-runs/{test_run_id}/results/TC_001" \
  -H "Content-Type: application/json" \
  -d '{
    "nodeid": "tests/test_login.py::test_ok",
    "status": "COMPLETED",
    "result": "PASS",
    "duration": 1.27
  }'
```

### Update test run status
```bash
curl -X PATCH "http://localhost:11002/api/v1/result-manager/test-runs/{test_run_id}/status" \
  -H "Content-Type: application/json" \
  -d '{"status": "COMPLETED"}'
```

### Abort test run
```bash
curl -X PATCH "http://localhost:11002/api/v1/result-manager/test-runs/{test_run_id}/abort"
```

### Export to Codebeamer
```bash
curl -X POST "http://localhost:11002/api/v1/result-manager/test-runs/{test_run_id}/export-to-codebeamer" \
  -H "Content-Type: application/json" \
  -d '{
    "external_test_run_id": "000000000000000000000",
    "parent_result_propagation": true
  }'
```

### Upload artifact
```bash
curl -X POST "http://localhost:11002/api/v1/result-manager/artifact/upload/{test_run_id}" \
  -F "file=@report.html"
```

### Consume live updates (SSE)
```bash
curl -N "http://localhost:11002/api/v1/result-manager/get-live-result"
```

## Health Check

Root endpoint:

```bash
curl "http://localhost:11002/"
```

Expected response:

```json
{"message":"Welcome to Pollux Results Manager (MongoDB Backed)"}
```

## Pollux Integration

Pollux test framework automatically integrates with Results Manager through the plugin at `pollux/test_suites/conftest_results_manager_plugin.py`.

### Environment Variables

**Results Manager Connection:**
- `RESULTS_MANAGER_HOST` (default: `192.128.10.230`) - Results Manager host
- `RESULTS_MANAGER_PORT` (default: `11002`) - Results Manager port
- `DISABLE_RESULTS_MANAGER` - Set to disable plugin (optional)

**Test Run Configuration:**
- `HOST` - Host name for test execution
- `BOARD` - Board name for test execution
- `TEST_SET_ID` - Codebeamer test set ID (optional)
- `UPLOAD_TO_CODEBEAMER` - Enable Codebeamer upload flag (`true`/`false`, default: `false`)
- `TEST_RUN_NAME` - Human-readable test run name (optional)
- `TEST_DESCRIPTION` - Test run description (optional)
- `TEST_SUITE` - Test suite name (auto-detected from pytest args if not set)
- `POLLUX_RUN_DIR` - Directory for test run artifacts (used for HTML report upload)

**Codebeamer Export:**
- `TEST_RUN_ID` - External Codebeamer test run ID for export (optional)
  - This is the external Codebeamer test run ID, not the internal Results Manager run ID used in API paths
  - When set, Pollux will automatically export finalized test results to Codebeamer
  - Export only happens if `UPLOAD_TO_CODEBEAMER=true` and test run is `COMPLETED`
  - Uses Results Manager endpoint: `POST /api/v1/result-manager/test-runs/{id}/export-to-codebeamer`

### Workflow

1. **Test Start**: Plugin creates test run when pytest collection completes
2. **Test Execution**: Plugin updates test case status/result in realtime
3. **Test Finish**: Plugin finalizes test run status to `COMPLETED`
4. **HTML Report Upload**: Plugin uploads HTML report artifact if `POLLUX_RUN_DIR` is set
5. **Codebeamer Export**: Plugin exports results if `TEST_RUN_ID` is set

Example usage:
```bash
export UPLOAD_TO_CODEBEAMER=true
export TEST_RUN_ID=000000000000000000000
export TEST_RUN_NAME="Nightly Smoke Test"
pytest test_suites/smoke/
```
