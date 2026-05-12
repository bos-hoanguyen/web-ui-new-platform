# API Summary

## Health

```text
GET  /api/health
```

## Auth

```text
POST /api/auth/login
POST /api/auth/register
POST /api/auth/forgot-password
GET  /api/auth/me
POST /api/auth/logout
```

## Dashboard

```text
GET  /api/dashboard/home
GET  /api/dashboard/configuration
GET  /api/dashboard/run-monitor
GET  /api/dashboard/analytics
```

## Test Runs

```text
POST /api/test-runs
POST /api/test-runs/validate
GET  /api/test-runs/{run_id}
POST /api/test-runs/{run_id}/cancel
GET  /api/test-runs/{run_id}/logs
GET  /api/test-runs/{run_id}/artifacts
GET  /api/test-runs/{run_id}/events
```

## Devices

```text
GET  /api/devices/boards
GET  /api/devices/boards/{id}
GET  /api/devices/hosts
```

## Results

```text
GET  /api/results/test-runs
GET  /api/results/live-stream/{date_id}
```

## Execution

```text
POST /api/execution/run
POST /api/execution/cancel/{date_id}
GET  /api/execution/resolve/{date_id}
```

## Jira

```text
POST /api/jira/bugs
GET  /api/jira/sessions/{session_id}/tickets
```

## Codebeamer

```text
GET  /api/codebeamer/projects
GET  /api/codebeamer/trackers
POST /api/codebeamer/query-test-cases
```

## Notes

- `/api/devices`, `/api/execution`, `/api/results`, and `/api/jira` return mock data pending integration with DUT API, Pollux, Results Manager, and Jira Cloud respectively.
- `GET /api/test-runs/{run_id}/events` streams server-sent events (SSE) with `run-update` and `run-complete` event types.
