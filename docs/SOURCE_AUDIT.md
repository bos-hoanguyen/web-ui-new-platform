# Source Audit

Updated: 2026-05-12

## Scan scope

This audit was generated from a fresh source scan with these exclusions:

- All paths ignored by `.gitignore`
- `test-manager-main/`

Ignored patterns from `.gitignore` include:

- `node_modules`, `dist`, `coverage`
- `.env`, `.venv`, `.pytest_cache`, `__pycache__`
- `playwright-report`, `test-results`, `*.log`
- `.vscode`, `.idea`, `.tools`

## Current repository shape

The codebase currently contains three main implementation surfaces:

1. `apps/` (new modular workspace)
	- `apps/frontend`: Vue 3 + TypeScript app with page routing under `src/pages/` and shell layout in `src/layouts/AppShell.vue`
	- `apps/backend`: FastAPI app with routers, services, repositories, schemas, and adapters
2. Root-level `frontend/` + `backend/` (full-stack implementation)
	- `frontend`: Vue 3 + TypeScript app with route views and auth/session flow
	- `backend`: FastAPI app with multiple QA endpoints (`dashboard`, `test_runs`, `codebeamer`, `devices`, `execution`, `results`, `jira`)
3. `web-ui-develop/` (legacy/static web UI stack)
	- HTML/CSS/JS pages and local Python helpers

## Inventory snapshot (excluded scope applied)

- File extension mix (top): `py` 56, `vue` 35, `md` 26, `ts` 22, `css` 18, `js` 14
- Source files scanned in major code directories: 145
- Largest active code roots by file count:
  - `frontend/src`: 40
  - `apps/backend`: 34
  - `apps/frontend`: 27
  - `backend/app`: 18
  - `web-ui-develop/css`: 15
  - `web-ui-develop/js`: 13

## Key observations

- The previous audit is obsolete; this repository now includes multiple backend/frontend implementations, Docker assets, tests, and API contracts.
- Architectural duplication exists between:
  - `apps/backend` and `backend/app`
  - `apps/frontend` and `frontend/src`
- The `apps/` tree reflects the newer page-level split (`Dashboard`, `TestRuns`, `RunControl`, `Reports`, `Devices`, `Configuration`).
- The root-level `frontend/` and `backend/` remain actively populated and include richer QA workflow endpoints and components.
- `web-ui-develop/` appears to be a retained legacy UI track and should be treated as a separate surface during feature planning.

## Deep scan findings

### Backend divergence

- Root backend (`backend/app/main.py`) includes broad router coverage for QA workflows and integrations.
- Apps backend (`apps/backend/app/main.py`) is structurally cleaner but currently exposes fewer router domains.
- Session strategy differs:
  - Root backend: token-oriented flows through auth endpoints.
  - Apps backend: cookie/session-token model with repository/service layers.

### Frontend divergence

- Root frontend (`frontend/src/router/index.ts`) is functional and guarded by session bootstrap logic.
- Apps frontend has the intended page split but remains partially scaffold-level in behavior depth.
- Store wiring differs between surfaces; root frontend has active Pinia stores while apps frontend remains lighter.

### Integration topology

- Root backend contains direct integration routes and proxy-style endpoints for Codebeamer/Jira-related workflows.
- Apps backend defines an adapter abstraction boundary (`apps/backend/app/adapters/*`) for external services and fallback handling.

### Testing spread

- Root backend tests are broad and include comprehensive API categories.
- Apps backend tests validate startup/auth/contracts/fallbacks but cover fewer end-to-end workflow paths.
- Frontend testing exists across both root and apps surfaces, resulting in split validation entrypoints.

## Recommended documentation alignment

- Keep `docs/ARCHITECTURE.md` focused on multi-surface topology and canonical-target guidance.
- Keep `docs/api/api-contracts.md` explicit about which backend surface each endpoint contract represents.
- Add/maintain one matrix in docs showing:
  - feature ownership (`apps/*` vs root stack)
  - auth model used
  - test command source of truth

## Practical impact

- Any feature or refactor work should first choose a canonical target surface (`apps/*` vs root-level `frontend`/`backend`) to avoid divergence.
- Validation and build instructions should explicitly mention which surface they apply to.
- CI and release gates should verify the selected canonical surface first, then run compatibility checks for secondary surfaces.
