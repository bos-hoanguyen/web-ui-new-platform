# Validation Strategy

This project uses multi-stage validation to ensure code quality, contract compliance, and runtime reliability.

## Validation Stages

### Stage 1: Contract Validation
Ensures API implementation matches documented contracts.

**Documentation**: [docs/api/api-contracts.md](../api/api-contracts.md)

**Test**: [apps/backend/tests/test_contract.py](../../apps/backend/tests/test_contract.py)
- Verifies exact schema structure (`environment`, `generatedAt`, `summary`, `projects`, `activity`)
- Validates field types (e.g., `projects.completion` is integer 0-100, not string)
- Prevents breaking API changes

**Run**: `make validate` → Contract verification passes before UI testing

### Stage 2: Rendering Validation
Ensures frontend correctly renders data from API.

**Documentation**: [validation/browser-use/validator.md](../../validation/browser-use/validator.md)

**Test**: [apps/frontend/src/validation.test.ts](../../apps/frontend/src/validation.test.ts)
- Checks for console errors (catches uncaught exceptions)
- Verifies navigation renders without errors
- Ensures project list and activity timeline appear
- Detects blank-screen and missing-data regressions

**Run**: `make validate` → Smoke validation pass catches UI regressions

### Stage 3: Orchestration Loop (Placeholder)
Automated remediation and continuous validation.

**Documentation**: [docs/orchestration/README.md](../orchestration/README.md)

**Implementation**: [orchestration/loop/main_graph.py](../../orchestration/loop/main_graph.py)
- Structure ready for agentic integration (LangGraph)
- Tracks known failures and fixed patterns in [orchestration/state/state.json](../../orchestration/state/state.json)
- Workflow: Architect → Builder → Validation → Auto Fix

**Run**: `make loop` → Triggers validation orchestration

## Validation Checklist

Per [validation/browser-use/validator.md](../../validation/browser-use/validator.md):

- [ ] **No console errors**: Check browser console for exceptions
- [ ] **Not a blank screen**: Verify content renders
- [ ] **Navigation works**: Links and sections load without errors
- [ ] **No layout regressions**: CSS and responsive grid display correctly
- [ ] **API data appears**: Summary metrics, projects, and activity items render
- [ ] **All sections load**: Hero, summary grid, project list, activity timeline visible

## Validation Pipeline

```
1. make build       → Compile sources
2. make test        → Unit and contract tests
3. make validate    → Contract + rendering validation
4. make loop        → Agentic loop (orchestration)
```

**Full pipeline**: `make autonomous` runs all stages

## Integration with Make

| Command | Purpose |
|---------|---------|
| `make test` | Backend unit tests + contract tests + frontend rendering |
| `make validate` | Smoke validation pass (contract + UI regression) |
| `make loop` | Orchestration validation loop (placeholder) |
| `make autonomous` | Full build → test → validate pipeline |

## Future Enhancements

- **Auto-fix Loop**: Automatically fix common failures detected by validation
- **LangGraph Integration**: Structured agentic workflow for remediation
- **Browser Automation**: Full Playwright/Puppeteer integration for visual regressions
- **Regression Tracking**: Learn from failures to improve auto-fix strategies
