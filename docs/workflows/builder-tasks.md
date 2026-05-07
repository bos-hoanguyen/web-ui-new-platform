# Builder Tasks & Roadmap

## Phase 1: MVP Platform (✅ Complete)

**Target**: Deliver the minimum complete working platform for the web UI program

### Completed Tasks

1. ✅ **Document the contract** for the first dashboard payload
	- See [API Contracts](../api/api-contracts.md)
	- Root status, health check, and platform overview endpoints specified
	- Complete schema with examples and design decisions documented

2. ✅ **Implement FastAPI endpoints** with stable mock data
	- See [apps/backend](../../apps/backend/app/main.py)
	- `GET /` root status endpoint
	- `GET /api/health` health check endpoint  
	- `GET /api/platform/overview` main dashboard payload
	- Pydantic models enforce type safety
	- Mock data in [mock_data.py](../../apps/backend/app/mock_data.py)

3. ✅ **Implement Vue dashboard** that reads from the contract
	- See [App.vue](../../apps/frontend/src/App.vue)
	- Composition API with reactive state
	- Sections: Hero, Summary Metrics, Projects, Activity Timeline
	- Responsive glass-morphism design system
	- TypeScript types mirror backend models

4. ✅ **Add backend and frontend tests**
	- Backend: [test_main.py](../../apps/backend/tests/test_main.py) (functional), [test_contract.py](../../apps/backend/tests/test_contract.py) (contract)
	- Frontend: [App.test.ts](../../apps/frontend/src/App.test.ts) (rendering)
	- See [Testing Architecture](../testing/README.md) for details

5. ✅ **Add validation smoke suite** that catches regressions
	- Frontend: [validation.test.ts](../../apps/frontend/src/validation.test.ts)
	- Catches console errors, blank screens, missing data
	- See [Validation Strategy](../validation/README.md) for details

6. ✅ **Wire Make targets** to concrete commands
	- See [Makefile](../../Makefile)
	- `make bootstrap` → Install dependencies
	- `make build` → Compile and bundle
	- `make test` → Run all tests
	- `make validate` → Smoke validation pass
	- `make autonomous` → Full pipeline

**Status**: Phase 1 is complete. Platform is runnable with `make bootstrap && make loop`.

---

## Phase 2: Agentic Orchestration (🔄 In Progress)

**Target**: Enable autonomous validation and remediation workflows

### Planned Tasks

1. 🔄 **Agentic Loop Infrastructure**
	- See [orchestration/loop/main_graph.py](../../orchestration/loop/main_graph.py)
	- Structure ready for LangGraph integration
	- Workflow stages: Architect → Builder → Validation → Auto Fix
	- `make loop` command triggers orchestration

2. 🔄 **Failure Tracking & Learning**
	- See [orchestration/state/state.json](../../orchestration/state/state.json)
	- Track known_failures, fixed_patterns, regressions
	- Enable learning across validation runs

3. 📋 **Auto-Fix Rules** (Not started)
	- Define rules for common failures:
	  - Missing API fields
	  - Type mismatches
	  - Rendering errors
	- Automatically apply fixes and re-run tests

4. 📋 **LangGraph Integration** (Not started)
	- Convert ValidationLoop to use LangGraph
	- Implement state management and routing
	- Enable complex agentic workflows

---

## Phase 3: Advanced Validation (📋 Planned)

**Target**: Browser-native and visual regression testing

### Planned Tasks

1. 📋 **Browser Automation** (Not started)
	- Integrate Playwright or Puppeteer
	- See [validation/browser-use/validator.md](../../validation/browser-use/validator.md)
	- Automated screenshots and DOM checks
	- Visual regression detection

2. 📋 **Snapshot Testing** (Not started)
	- Capture component snapshots
	- Detect visual regressions automatically
	- Baseline management

3. 📋 **End-to-End Testing** (Not started)
	- Cross-browser testing
	- Performance monitoring
	- Accessibility validation

---

## Phase 4: Multi-Dashboard Platform (📋 Planned)

**Target**: Expand platform with additional dashboard views and features

### Envisioned Features

1. 📋 **Additional Dashboards** (Not started)
	- Build deeper views for projects, activity, analytics
	- Multi-user support
	- User preferences and settings

2. 📋 **Database Persistence** (Not started)
	- Move from mock data to real backend storage
	- Event sourcing for audit trail
	- Time-series metrics

3. 📋 **Real-Time Updates** (Not started)
	- WebSocket support
	- Live notifications
	- Collaborative features

---

## Development Workflow

```
make bootstrap   # Phase 1: Install dependencies
make build       # Phase 1: Compile sources
make test        # Phase 1: Run tests
make validate    # Phase 1: Smoke validation
make loop        # Phase 2: Agentic orchestration
make autonomous  # All phases: Full pipeline
```

See [Architecture](../architecture/README.md) for details on each stage.

---

## Next Steps

1. Complete LangGraph integration in Phase 2
2. Implement auto-fix rules for common test failures
3. Integrate browser automation for visual testing
4. Expand to multi-dashboard platform (Phase 4)