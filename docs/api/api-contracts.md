# API Contracts

## `GET /api/health`

Response:

```json
{
  "status": "ok"
# API Contracts

## Root Status

**Endpoint**: `GET /`

**Purpose**: Verify backend service is running

**Response**:
```json
{
  "status": "ok",
  "service": "backend"
}
```

---

## Health Check

**Endpoint**: `GET /api/health`

**Purpose**: Lightweight health probe for load balancers and uptime monitoring
**Response**:
```json
{
  "status": "ok"
}
```

---

## Platform Overview

**Endpoint**: `GET /api/platform/overview`

**Purpose**: Main dashboard data payload with summary metrics, projects, and recent activity

**Response** (complete example with all three items of each section):

```json
{
  "environment": "staging",
  "generatedAt": "2026-05-07T09:00:00Z",
  "summary": [
    {
      "label": "Active workspaces",
      "value": "12",
      "trend": "+3 this week"
    },
    {
      "label": "Passing validations",
      "value": "156",
      "trend": "+12 this week"
    },
    {
      "label": "Open incidents",
      "value": "3",
      "trend": "-1 this week"
    }
  ],
  "projects": [
    {
      "id": "platform-core",
      "name": "Platform Core",
      "status": "On track",
      "owner": "Builder Agent",
      "completion": 72
    },
    {
      "id": "browser-validation",
      "name": "Browser Validation",
      "status": "On track",
      "owner": "Validation Agent",
      "completion": 45
    },
    {
      "id": "release-orchestration",
      "name": "Release Orchestration",
      "status": "At risk",
      "owner": "Architect Agent",
      "completion": 28
    }
  ],
  "activity": [
    {
      "id": "evt-001",
      "title": "Backend contract published",
      "description": "Platform overview payload is now available for frontend integration.",
      "timestamp": "2h ago"
    },
    {
      "id": "evt-002",
      "title": "Frontend synced",
      "description": "Dashboard components render API data without errors.",
      "timestamp": "1h ago"
    },
    {
      "id": "evt-003",
      "title": "Validation enabled",
      "description": "Contract tests and regression detection active.",
      "timestamp": "30m ago"
    }
  ]
}
```

---

## Schema

### Top-Level Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `environment` | string | Yes | Deployment environment (e.g., "staging", "production") |
| `generatedAt` | string (ISO-8601) | Yes | Timestamp when payload was generated |
| `summary` | array | Yes | Array of summary metrics (exactly 3 items) |
| `projects` | array | Yes | Array of project summaries (exactly 3 items) |
| `activity` | array | Yes | Array of recent activity events (exactly 3 items) |

### SummaryMetric Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `label` | string | Yes | Metric name |
| `value` | string | Yes | Formatted count (e.g., "12", "156") |
| `trend` | string | Yes | Trend indicator (e.g., "+3 this week", "-1 this week") |

### ProjectSummary Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique project identifier |
| `name` | string | Yes | Project display name |
| `status` | string | Yes | Status (e.g., "On track", "At risk", "Completed") |
| `owner` | string | Yes | Project owner or team name |
| `completion` | integer | Yes | Progress percentage (0-100) |

### ActivityItem Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique activity identifier |
| `title` | string | Yes | Activity headline |
| `description` | string | Yes | Detailed description |
| `timestamp` | string | Yes | Relative time (e.g., "2h ago", "30m ago") |

---

## Design Decisions

- **Mock-First**: Payload is intentionally mock data until downstream consumers finalize schemas
- **String Values for Metrics**: `summary.value` is a string to support formatted counts (e.g., "1.2K", "156") without adding formatting logic to the frontend
- **Exact Item Counts**: Currently 3 of each section (summary, projects, activity); can be expanded without breaking clients
- **ISO-8601 Timestamps**: `generatedAt` uses standardized format; `activity.timestamp` uses relative format for UI display
- **Integer Completion**: `projects.completion` is an integer (0-100) to support progress bars and calculations

---

## Testing & Validation

**Contract Verification**: See [API Contract Testing](../testing/README.md#layer-2-contract-verification)
- Backend test validates schema structure and field types
- Frontend types mirror Pydantic models for compile-time safety

**Development**:
- Base URL: `http://localhost:8000` (local) or `VITE_API_BASE_URL` env var
- CORS enabled for all origins in local development
- See [Architecture](../architecture/README.md) for setup instructions

## Notes
    }
- The payload is intentionally mock-first until downstream schemas are finalized
- `summary.value` is a string to support formatted counts without adding presentation logic to the client
- `projects.completion` is an integer from `0` to `100`

---

## Codebeamer Component Roots

**Endpoint**: `GET /cb/trackers/component-roots`

**Purpose**: Return dynamic top-level component or suite roots from the configured Codebeamer feature tracker so the frontend can populate the Test Component selector without hardcoded names.

**Query Parameters**:
- `tracker_id` optional integer override for the feature tracker
- `page_size` optional integer, defaults to `500`

**Response**:
```json
{
  "items": [
    {
      "id": 20,
      "name": "AI models",
      "child_count": 1
    },
    {
      "id": 10,
      "name": "BSP System",
      "child_count": 1
    }
  ],
  "total": 2
}
```

**Notes**:
- Uses direct Codebeamer `items/query` results so parent relationships are available.
- The frontend should use each returned `id` with `GET /cb/items/children-items-in-item` to load the next level of features or direct test cases.
---

## Test Set Items (inline test case loading)

**Endpoint**: `GET /cc/test-sets/items-in-test-set-id?test_set_id=<id>`

**Purpose**: Return all test cases contained in a Codebeamer test set, enriched with automation status.

**How it works**:
1. Fetches the test set item via `GET /api/v3/items/{test_set_id}` to read the `"Test Cases"` custom field.
2. The `"Test Cases"` field contains a nested table of `TrackerItemReference` rows.
3. Concurrently queries all test cases from the feature tracker to build an automation-status index.
4. Returns a flat list of `CbItem` with `id` (string), `name`, and `automation_status`.

**Response**:
```json
{
  "items": [
    { "id": "80802", "name": "BOOTING_01_01", "automation_status": "Automated" },
    { "id": "80803", "name": "BOOTING_01_02", "automation_status": "Non-Automatable" }
  ],
  "total": 664
}
```

**Notes**:
- Item `id` values are returned as **strings** so the frontend can distinguish test cases from feature/tracker items (numeric IDs).
- Codebeamer's `GET /api/v3/items/{id}/children` returns empty for test set items; the correct path is via `customFields[name=="Test Cases"].values`.
- The automation-status fetch uses the Codebeamer query API with sequential pagination to respect Codebeamer rate limits (HTTP 429).
- Tracker IDs: Test Set tracker = `238839`, Feature/Test Case tracker = `238730`.

---

## Frontend: Configuration & Test Execution — Step 1 (Codebeamer Test Source)

The `CodebeamerQueryStep` component renders test cases **inline** immediately after a Test Source is selected.

**Test Source dropdown**:
- **Test Set** group: lists all items from tracker `238839` (FC RC6, FC RC5, …)
- **Test Component** group: lists top-level roots from `GET /cb/trackers/component-roots` — AI Models (14), BSP Safety (13), BSP Security (12), BSP System (32), SW Integration Test (2)

**Inline table columns**: Select | CB ID | Test Case Name | Automation Status

**Selection flow**: checked IDs are emitted via `selection-changed` → `ConfigurationView.selectedIds` → passed to Preview & run creation steps.
