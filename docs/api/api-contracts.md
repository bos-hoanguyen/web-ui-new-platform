# API Contracts

Base URL: `http://localhost:8000` (local) or `VITE_API_BASE_URL` env var.  
CORS is enabled for all origins in local development.  
All authenticated endpoints require `Authorization: Bearer <token>` header.

---

## Health Check

**Endpoint**: `GET /api/health`

**Purpose**: Lightweight health probe for load balancers and uptime monitoring.

**Response**:
```json
{ "status": "ok" }
```

---

## Auth — Login

**Endpoint**: `POST /api/auth/login`

**Request**:
```json
{ "username": "admin", "password": "secret" }
```

**Response** `200`:
```json
{
  "token": "token-admin",
  "user": {
    "id": "1",
    "name": "Hoa Nguyen",
    "email": "hoa@example.com",
    "role": "Member / Engineer",
    "title": "Software Quality Engineer",
    "avatar": "HN"
  }
}
```

**Error** `401`: `{ "detail": "Invalid username or password" }`

---

## Auth — Register

**Endpoint**: `POST /api/auth/register`

**Request**:
```json
{
  "username": "johndoe",
  "name": "John Doe",
  "email": "john@example.com",
  "password": "securepass"
}
```

**Response** `201`:
```json
{
  "token": "token-johndoe",
  "user": { "id": "2", "name": "John Doe", "email": "john@example.com", "role": "Member / Engineer", "title": "Software Quality Engineer", "avatar": "JO" },
  "message": "Account created successfully"
}
```

**Errors**: `400` username/email already taken; `422` invalid email format.

---

## Auth — Forgot Password

**Endpoint**: `POST /api/auth/forgot-password`

**Request**: `{ "username_or_email": "john@example.com" }`

**Response** `200` (account found):
```json
{ "ok": true, "message": "Temporary password issued.", "temporary_password": "tmp-xxxxx" }
```

**Response** `200` (account not found):
```json
{ "ok": false, "message": "No account found for that username or email.", "temporary_password": null }
```

---

## Auth — Current User

**Endpoint**: `GET /api/auth/me`

**Response** `200`: `User` object (same shape as login response `user` field).  
**Error** `401`: Missing or invalid token.

---

## Auth — Logout

**Endpoint**: `POST /api/auth/logout`

**Response** `200`: `{ "ok": true }`

---

## Dashboard — Home

**Endpoint**: `GET /api/dashboard/home`

**Purpose**: Main dashboard KPIs, active/recent runs, and chart widgets.

**Response** (`DashboardHome`):
```json
{
  "filter": {
    "date_range": "Last 14 days",
    "project": "All Projects",
    "platform": "All Platforms",
    "board": "All Boards",
    "status": "All Statuses",
    "owner": "All Owners",
    "test_set": "All Test Sets"
  },
  "kpis": [
    { "id": "k1", "label": "Total Runs", "value": "48", "trend": "+12%", "status": "PASS" }
  ],
  "running": [],
  "recent": [],
  "charts": []
}
```

---

## Dashboard — Configuration

**Endpoint**: `GET /api/dashboard/configuration`

**Purpose**: Metadata for the 4-step guided test execution wizard.

**Response**:
```json
{
  "ok": true,
  "steps": [
    { "id": 1, "name": "Device Selection", "description": "Select target device/board" },
    { "id": 2, "name": "Test Case Selection", "description": "Select test cases to execute" },
    { "id": 3, "name": "Execution Profile", "description": "Configure execution parameters" },
    { "id": 4, "name": "Run Preview", "description": "Review and confirm execution" }
  ]
}
```

---

## Dashboard — Run Monitor

**Endpoint**: `GET /api/dashboard/run-monitor`

**Purpose**: Active runs and a count of recent completed runs.

**Response**:
```json
{
  "ok": true,
  "active_runs": [
    {
      "run_id": "RUN-001",
      "test_count": 10,
      "passed": 8,
      "failed": 1,
      "running": 1,
      "status": "RUNNING",
      "started_at": "2026-05-11T15:30:00Z",
      "duration": "2m 30s",
      "user": "Hoa Nguyen",
      "board": "BOARD-001"
    }
  ],
  "recent_runs": 5
}
```

---

## Dashboard — Analytics

**Endpoint**: `GET /api/dashboard/analytics?period=14d`

**Query Parameters**: `period` — `1d`, `7d`, `14d` (default), `30d`.

**Response**: trend series and summary stats for the requested period.

---

## Test Runs — Create

**Endpoint**: `POST /api/test-runs`

**Request** (`CreateRunRequest`):
```json
{
  "test_case_ids": ["TC-001", "TC-002"],
  "device": { "id": "BOARD-001", "name": "Board 001", "status": "Free" },
  "profile": { "name": "Default", "command": "pytest -q", "timeout": 600 },
  "query": { "project_id": 1, "tracker_id": 2, "item_ids": [] }
}
```

**Response** `200`: `RunningRun` object.  
**Error** `422`: validation failures list.

---

## Test Runs — Validate

**Endpoint**: `POST /api/test-runs/validate`

**Request**: Same `CreateRunRequest` shape.

**Response** `200`:
```json
[
  { "label": "Test cases selected", "valid": true, "message": "Select at least one test case." },
  { "label": "Execution profile valid", "valid": true, "message": "Execution command is required." },
  { "label": "Device available", "valid": true, "message": "Select a free or reserved device." },
  { "label": "Codebeamer token valid", "valid": true, "message": "Codebeamer is available in local demo mode." },
  { "label": "Artifact storage writable", "valid": true, "message": "Artifact storage path is writable in local mode." }
]
```

---

## Test Runs — Get

**Endpoint**: `GET /api/test-runs/{run_id}`

**Response** `200`: `RunningRun` object.  
**Error** `404`: `{ "detail": "run not found" }`

---

## Test Runs — Cancel

**Endpoint**: `POST /api/test-runs/{run_id}/cancel`

**Response** `200`: updated `RunningRun` with `status: "CANCELLED"`.

---

## Test Runs — Logs

**Endpoint**: `GET /api/test-runs/{run_id}/logs`

**Response**: `{ "logs": ["<timestamp> RUN-001 Preparing runner; progress=0%", ...] }`

---

## Test Runs — Artifacts

**Endpoint**: `GET /api/test-runs/{run_id}/artifacts`

**Response**: `{ "artifacts": ["console.log", "report.html", "trace.zip", "metrics.json"] }`

---

## Test Runs — Events (SSE)

**Endpoint**: `GET /api/test-runs/{run_id}/events`

**Media type**: `text/event-stream`

| Event | Payload fields |
|---|---|
| `run-update` | `runId`, `progress` (0–100), `phase`, `logs` (last 8 lines) |
| `run-complete` | `runId`, `progress: 100`, `phase: "Complete"` |

---

## Devices — Boards

**Endpoint**: `GET /api/devices/boards`

**Query Parameters**: `status` (Free, Running, Offline, Reserved), `board` (board ID filter).

**Response**:
```json
[
  {
    "id": "BOARD-001",
    "name": "Board 001",
    "status": "Free",
    "power_status": "ON",
    "is_used": false,
    "owner": "Lab Admin",
    "capabilities": ["PowerControl", "SerialAccess", "NetworkAccess"],
    "last_checked": "2026-05-11T17:00:00Z"
  }
]
```

> **Note**: Mock data. TODO: integrate with DUT API at `http://192.128.10.230:8899`.

---

## Devices — Board Detail

**Endpoint**: `GET /api/devices/boards/{id}`

**Response**: board object with `power_history` array.

---

## Devices — Hosts

**Endpoint**: `GET /api/devices/hosts`

**Response**: list of `DeviceHost` objects.

---

## Results — Test Run History

**Endpoint**: `GET /api/results/test-runs`

**Query Parameters**: `limit` (default 50), `offset` (default 0), `status`, `board`.

**Response**:
```json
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
```

> **Note**: Mock data. TODO: integrate with Results Manager at `http://192.128.10.230:11002`.

---

## Results — Live Stream (SSE)

**Endpoint**: `GET /api/results/live-stream/{date_id}`

**Media type**: `text/event-stream`

Streams live test result updates for an in-progress session.

---

## Execution — Run

**Endpoint**: `POST /api/execution/run`

Triggers test execution via Pollux.  
> **Note**: TODO: integrate with Pollux.

---

## Execution — Cancel

**Endpoint**: `POST /api/execution/cancel/{date_id}`

Cancels an in-progress execution by date/ID.

---

## Execution — Resolve

**Endpoint**: `GET /api/execution/resolve/{date_id}`

Returns resolved execution status for the given date/ID.

---

## Jira — Create Bug

**Endpoint**: `POST /api/jira/bugs`

Creates a Jira defect linked to a test run.  
> **Note**: TODO: integrate with Jira Cloud API.

---

## Jira — Session Tickets

**Endpoint**: `GET /api/jira/sessions/{session_id}/tickets`

Returns Jira tickets linked to the given session.

---

## Codebeamer — Projects

**Endpoint**: `GET /api/codebeamer/projects`

Returns list of available Codebeamer projects.

---

## Codebeamer — Trackers

**Endpoint**: `GET /api/codebeamer/trackers`

Returns list of Codebeamer trackers for the configured project.

---

## Codebeamer — Query Test Cases

**Endpoint**: `POST /api/codebeamer/query-test-cases`

**Request** (`CodebeamerQuery`):
```json
{ "project_id": 1, "tracker_id": 2, "item_ids": [80802, 80803] }
```

**Response** (`CodebeamerQueryResponse`): filtered list of `CbItem` objects.

---

## Schemas

### User

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique user ID |
| `name` | string | Display name |
| `email` | string | Email address |
| `role` | string | e.g. "Member / Engineer" |
| `title` | string | e.g. "Software Quality Engineer" |
| `avatar` | string | 2-character initials |

### RunStatus Enum

`PASS`, `FAIL`, `RUNNING`, `BLOCKED`, `SKIPPED`, `CANCELLED`

### DeviceStatus Enum

`Free`, `Running`, `Offline`, `Reserved`

### ValidationItem

| Field | Type | Description |
|---|---|---|
| `label` | string | Check description |
| `valid` | boolean | Whether the check passed |
| `message` | string | Guidance message |

---

## Testing & Validation

- Backend contract tests: `backend/tests/`
- Frontend types mirror Pydantic models: `frontend/src/types/domain.ts`
- See [Architecture](../architecture/README.md) for local setup instructions
