# Architecture

Updated: 2026-05-12

## System topology

This repository currently contains three implementation surfaces that coexist:

1. `apps/` (modular workspace target)
	 - `apps/frontend`: Vue 3 + TypeScript with page-oriented routing (`Dashboard`, `TestRuns`, `RunControl`, `Reports`, `Devices`, `Configuration`)
	 - `apps/backend`: FastAPI with schema/repository/service/adapter layers
2. Root-level `frontend/` + `backend/` (feature-rich active stack)
	 - `frontend`: Vue app with route guards, auth/session bootstrap, and operational workflow components
	 - `backend`: FastAPI app with broader QA endpoints and integration routes
3. `web-ui-develop/` (legacy UI surface)
	 - Static HTML/CSS/JS plus lightweight Python support scripts

## Canonical-target guidance

- New modularization work should target `apps/*`.
- Current end-to-end QA workflow behavior is richer in root-level `frontend/` and `backend/`.
- `web-ui-develop/` should be treated as legacy/reference unless explicitly maintained.

## Frontend architecture

### Root frontend (`frontend/`)

- Entry path: `src/main.ts` -> Pinia -> Router -> `App.vue` -> route views.
- Route structure in `src/router/index.ts`:
	- `/` home
	- `/configuration`
	- `/monitor/:runId?`
	- `/account`
	- `/login`
- Auth/session flow:
	- Token bootstrap from localStorage
	- `session.bootstrap()` validates with `/api/auth/me`
	- Router guard redirects unauthenticated users to `/login`
- State stores:
	- `stores/session.ts`
	- `stores/dashboard.ts`
	- `stores/theme.ts`
- Domain contract source on frontend: `src/types/domain.ts`

### Apps frontend (`apps/frontend/`)

- Route definitions are page-based under `src/router/index.ts` and map to `src/pages/*`.
- Current page components are mostly scaffolded placeholders.
- `src/main.ts` currently mounts app without wired Pinia/router flow equivalent to root frontend behavior.

## Backend architecture

### Root backend (`backend/`)

- Entry: `app/main.py`.
- CORS-enabled FastAPI app exposing health endpoint and multiple router modules.
- Router coverage includes:
	- `auth`
	- `dashboard`
	- `codebeamer`
	- `codebeamer_proxy`
	- `test_runs`
	- `devices`
	- `execution`
	- `results`
	- `jira`
- Supports local fallback behavior via in-memory/store-driven data in development paths.

### Apps backend (`apps/backend/`)

- Entry: `app/main.py` with startup DB initialization.
- Layered structure:
	- `schemas/`
	- `repositories/`
	- `services/`
	- `adapters/`
	- `routers/`
- Session model is cookie-based and database-backed (`session_token`) with dependency-injected auth checks.

## Integration and adapter model

- `apps/backend/app/adapters/*` encapsulates external calls and fallback semantics.
- Integration surfaces include:
	- test manager / run-control style adapters
	- result manager adapters
	- codebeamer and middleware-style routes
- Root backend also includes direct integration routes and proxy endpoints for upstream platform APIs.

## Realtime and workflow execution

- Root backend provides server-sent event streaming for run monitoring:
	- `GET /api/test-runs/{run_id}/events`
- Workflow actions (create run, cancel run, log streaming) are implemented primarily in root-level backend/frontend paths.

## Testing landscape

- Root backend tests (`backend/tests`) are broad and include auth/API/comprehensive workflow coverage.
- Apps backend tests (`apps/backend/tests`) currently focus on auth, contracts, fallback paths, and startup.
- Frontend test coverage is split between root/frontend and apps/frontend assets (unit/e2e scaffolding).

## Deployment

- Dockerized web + API stack at repository root:
	- backend served by Uvicorn
	- frontend served by Nginx
	- Nginx reverse proxies `/api` to backend
- Build/run automation is provided by root `Makefile` and `scripts/run-all.sh`.

## Current architectural risks

- Duplicate active implementation surfaces can cause feature drift.
- Auth/session patterns diverge between root stack (token-centric) and apps stack (cookie/session).
- Type contracts are not auto-generated end-to-end; manual sync remains required.

## Recommended next consolidation step

Define one production-canonical execution path and align:

1. frontend routing/state implementation
2. backend auth/session strategy
3. API contracts and generated frontend types
4. test matrix and CI entrypoints
