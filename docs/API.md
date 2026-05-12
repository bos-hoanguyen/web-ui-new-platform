# API Summary

## Auth

```text
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
```

## Dashboard

```text
GET  /api/dashboard/home
GET  /api/dashboard/kpis
GET  /api/dashboard/history
GET  /api/dashboard/charts/catalog
POST /api/dashboard/charts/query
```

## Layout

```text
GET  /api/users/me/dashboard-layout
PUT  /api/users/me/dashboard-layout
```

## Codebeamer

```text
GET  /api/codebeamer/projects
GET  /api/codebeamer/trackers
POST /api/codebeamer/query-test-cases
```

## Test Runs

```text
POST /api/test-runs
GET  /api/test-runs/{run_id}
POST /api/test-runs/{run_id}/cancel
GET  /api/test-runs/{run_id}/events
GET  /api/test-runs/{run_id}/logs
GET  /api/test-runs/{run_id}/artifacts
```
