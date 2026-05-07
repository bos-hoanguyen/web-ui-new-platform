# Testing Architecture

This project implements a multi-layer testing strategy to ensure contract compliance, rendering correctness, and regression prevention.

## Test Layers

### Layer 1: Functional Tests
These verify that endpoints return valid responses and basic behavior works.

**Backend**: [apps/backend/tests/test_main.py](../../apps/backend/tests/test_main.py)
- `test_root_status()`: Verifies `GET /` returns `{"status": "ok", "service": "backend"}`
- `test_health_status()`: Verifies `GET /api/health` returns `{"status": "ok"}`
- `test_platform_overview_has_expected_sections()`: Validates response schema structure

**Frontend**: [apps/frontend/src/App.test.ts](../../apps/frontend/src/App.test.ts)
- `test_renders_dashboard_data_from_the_api_contract()`: Verifies components render with mock data

### Layer 2: Contract Verification
These strictly verify that implementations match documented API contracts.

**Backend**: [apps/backend/tests/test_contract.py](../../apps/backend/tests/test_contract.py)
- `test_platform_overview_matches_documented_contract()`: Exact schema verification
  - Validates all required keys: `{environment, generatedAt, summary, projects, activity}`
  - Verifies nested object structure and type constraints
  - Ensures `projects.completion` is an integer (not string)
  - Catches breaking changes to API contract

### Layer 3: Regression Detection
These catch silent failures like blank screens, missing data, and console errors.

**Frontend**: [apps/frontend/src/validation.test.ts](../../apps/frontend/src/validation.test.ts)
- `test_renders_navigation_and_data_without_console_errors()`: Detects regressions
  - Spies on `console.error` to catch uncaught exceptions
  - Verifies all major sections render (navigation, data, project list)
  - Prevents blank-screen and missing-data bugs

## Running Tests

**Backend**:
```bash
make test
# Or directly: PYTHONPATH=apps/backend pytest apps/backend/tests
```

**Frontend**:
```bash
make test
# Or directly: pnpm --filter @web-ui-new-platform/frontend test
```

## Test Coverage

| Layer | Backend | Frontend | Purpose |
|-------|---------|----------|---------|
| **Functional** | test_main.py (3 tests) | App.test.ts (1 test) | Endpoint and component correctness |
| **Contract** | test_contract.py (1 test) | N/A (contract enforced by TS types) | API contract fidelity |
| **Regression** | N/A | validation.test.ts (1 test) | Console errors, UI completeness |

**Total**: 5 tests (3 backend + 2 frontend)

## Test-Driven Development

1. **Contract-First**: API contract is documented before implementation.
2. **Backend Tests**: Contract test fails until API exactly matches spec.
3. **Frontend Tests**: Component test mocks the contract and verifies rendering.
4. **Regression Prevention**: Validation test catches silent failures.

This ensures frontend and backend can be developed independently while maintaining compatibility.
