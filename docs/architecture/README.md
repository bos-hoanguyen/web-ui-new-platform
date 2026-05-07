# Architecture

This repository uses a minimal two-service architecture with orchestration and validation:

## Core Services

- **[apps/backend](../../apps/backend)**: FastAPI service exposing a mock-first platform overview contract
	- Pydantic models enforce type safety
	- Mock data enables parallel frontend development
	- See [API Contracts](../api/api-contracts.md)

- **[apps/frontend](../../apps/frontend)**: Vue 3 + Vite application rendering platform overview
	- Composition API with reactive state management
	- Responsive glass-morphism design system
	- TypeScript types mirror backend models

## Support Systems

- **[Testing](../testing/README.md)**: Multi-layer test strategy
	- Functional tests (endpoint behavior)
	- Contract verification (API fidelity)
	- Regression detection (console errors, UI completeness)

- **[Validation](../validation/README.md)**: Multi-stage validation pipeline
	- Contract validation (schema compliance)
	- Rendering validation (UI correctness)
	- Orchestration loop (agentic remediation)

- **[Orchestration](../orchestration/README.md)**: Agentic loop infrastructure
	- ValidationLoop class for autonomous workflows
	- State tracking for learned patterns
	- Ready for LangGraph integration

## Runtime Flow

1. The frontend requests `GET /api/platform/overview`
2. The backend returns stable JSON with summary metrics, project status, and recent activity
3. Validation suites verify:
	 - Contract compliance (schema matches specification)
	 - Rendering correctness (UI displays data)
	 - Regressions (no console errors, no missing data)
4. Orchestration loop can trigger remediation if needed

## Build and Validation Flow

```
make bootstrap  → Install Node v22 + Python venv + all dependencies
make build      → Compile backend + build frontend
make test       → Run pytest (backend) + vitest (frontend)
make validate   → Smoke validation: contract + rendering + regression checks
make loop       → Run agentic validation loop
make autonomous → Full pipeline: build → test → validate → loop
```

**Detailed flows**:
- [Build and Test](../testing/README.md)
- [Validation Pipeline](../validation/README.md)
- [Orchestration Stages](../orchestration/README.md)

## Directory Structure

```
apps/
├── backend/        # FastAPI service (Python)
│   ├── app/
│   │   ├── main.py         # Endpoints
│   │   ├── models.py       # Pydantic models
│   │   └── mock_data.py    # Test fixtures
│   └── tests/              # Contract & functional tests
└── frontend/       # Vue 3 dashboard (TypeScript)
		├── src/
		│   ├── App.vue         # Main component
		│   ├── api.ts          # HTTP client
		│   ├── types.ts        # TypeScript interfaces
		│   └── *.test.ts       # Component & validation tests
		└── vite.config.ts      # Build configuration

orchestration/
├── loop/          # Agentic workflow (placeholder)
└── state/         # Failure tracking (JSON)

validation/
└── browser-use/   # Browser validation checklist

docs/
├── api/           # API contract specifications
├── architecture/  # System design (this file)
├── testing/       # Test strategy and layers
├── validation/    # Validation pipeline stages
├── orchestration/ # Agentic loop architecture
├── workflows/     # Developer tasks and roadmap
└── research/      # Long-term architecture research
```

## Design Principles

1. **Contract-First**: API contracts are documented before implementation
2. **Type-Safe Full Stack**: Pydantic (backend) + TypeScript (frontend) for runtime/compile-time safety
3. **Mock-First Development**: Frontend tests mock API; backend tests verify contract
4. **Parallel Development**: Frontend and backend can be developed independently
5. **Agentic-Ready**: Orchestration loop infrastructure ready for autonomous workflows
6. **Minimal Viable Platform**: Single dashboard view with three data sections
7. **Regression Prevention**: Multi-layer validation catches silent failures

## Runtime Flow

1. The frontend requests `GET /api/platform/overview`.
2. The backend returns stable JSON with summary metrics, project status, and recent activity.
3. Validation suites verify the contract and the rendered experience.

## Build Flow

- `make bootstrap` installs Python and Node dependencies.
- `make build` compiles backend sources and produces the frontend build output.
- `make test` runs backend unit tests and frontend rendering tests.
- `make validate` runs a smoke validation pass against the documented contract and UI.