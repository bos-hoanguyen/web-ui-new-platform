# Copilot Instructions for Web UI New Platform

This repository is a Vue 3 + FastAPI QA dashboard control plane. Copilot should optimize for typed contracts, testability, and operator workflows.

## Always Read First

- `.skills/dashboard-control-plane/skill.md`
- `.skills/dashboard-control-plane/references/module-map.md`
- `.skills/dashboard-control-plane/references/ui-ux-patterns.md`
- `.agents/dashboard-ux-agent/AGENT.md` for UI/dashboard work
- `.agents/test-run-platform-agent/AGENT.md` for execution/history/backend work
- `docs/api/api-contracts.md` before changing API shapes

## Architecture Direction

Build around this workflow:

```text
Dashboard -> Run Control -> Active Runs -> Test History -> Run Detail -> Reports -> Configuration
```

Do not grow `App.vue` as a monolith. Split page-level code into `pages/`, feature code into `features/`, and common UI/API code into `shared/`.

## Coding Rules

- Use Vue 3 Composition API and TypeScript.
- Use FastAPI and Pydantic for explicit contracts.
- Keep frontend TypeScript types aligned with backend schemas.
- Handle loading, empty, error, fallback/stale, and success states.
- Keep integration details behind backend adapters.
- Add/update tests with any meaningful behavior change.
- Do not remove validation, contract, or smoke coverage to make tests pass.

## UX Rules

- Put critical release/test health at the top of the dashboard.
- Make run, cancel, rerun, upload result, create defect, export report, and test connection actions visible in context.
- Use tables for history, cards for KPIs, timelines for run detail, and charts for trends.
- Keep labels action-oriented and QA-domain-specific.

## Preferred Prompts in VS Code Copilot Chat

```text
@workspace Read .skills/dashboard-control-plane/skill.md and .agents/dashboard-ux-agent/AGENT.md. Refactor the frontend so App.vue only mounts an AppShell with Vue Router, then create DashboardPage, TestRunsPage, RunControlPage, ReportsPage, DevicesPage, and ConfigurationPage placeholders. Preserve existing tests or update them correctly.
```

```text
@workspace Read .skills/dashboard-control-plane/skill.md and .agents/test-run-platform-agent/AGENT.md. Add typed backend schemas and mock-first endpoints for GET /api/test-runs, GET /api/test-runs/{run_id}, POST /api/test-runs, POST /api/test-runs/{run_id}/cancel, and POST /api/test-runs/{run_id}/rerun. Add contract tests.
```

```text
@workspace Read .skills/dashboard-control-plane/references/ui-ux-patterns.md. Create shared Vue components for PageHeader, StatusBadge, LoadingState, EmptyState, and ErrorState. Replace duplicated status/loading markup in dashboard code.
```
