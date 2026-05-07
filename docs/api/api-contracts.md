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