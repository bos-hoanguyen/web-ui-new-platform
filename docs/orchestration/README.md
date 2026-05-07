# Orchestration Architecture

The orchestration layer provides infrastructure for autonomous workflows and agentic loops.

## Components

### 1. Validation Loop
**File**: [orchestration/loop/main_graph.py](../../orchestration/loop/main_graph.py)

A structured workflow for continuous validation and remediation.

**Current Implementation**:
- `ValidationLoop` class with `run()` method
- Prints workflow stages: `Architect → Builder → Validation → Auto Fix`
- Acts as entry point for agentic orchestration
- Ready for LangGraph integration

**Run**: `make loop`

**Usage**:
```python
from orchestration.loop.main_graph import ValidationLoop

loop = ValidationLoop()
loop.run()
```

**Future**: Will integrate LangGraph for state management and agent routing.

### 2. State Management
**File**: [orchestration/state/state.json](../../orchestration/state/state.json)

Persistent state tracking for failures and learned patterns.

**Structure**:
```json
{
  "known_failures": [],    // Historical failures to avoid
  "fixed_patterns": [],    // Successful remediation patterns
  "regressions": []        // Detected regressions
}
```

**Purpose**:
- Enables learning across validation runs
- Supports auto-fix decision making
- Tracks regression patterns for prevention

## Workflow Stages

### Stage 1: Architect
**Input**: Documentation and API contracts
**Output**: Validated specifications
**Tool**: Contract verification tests

### Stage 2: Builder
**Input**: Specifications and current implementation
**Output**: Updated code and configurations
**Tool**: Build system (Makefile)

### Stage 3: Validation
**Input**: Built artifacts
**Output**: Test results and regression detection
**Tool**: Test suites and browser validation

### Stage 4: Auto Fix (Placeholder)
**Input**: Validation failures and learned patterns
**Output**: Remediated code
**Tool**: Not yet implemented; ready for LangGraph integration

## Architecture Diagram

```
┌─────────────────────────────────────────────────┐
│         Orchestration Loop                       │
├─────────────────────────────────────────────────┤
│  Architect                                      │
│  ├─ Verify contracts match implementation       │
│  └─ Validate documentation                      │
├─────────────────────────────────────────────────┤
│  Builder                                        │
│  ├─ Update code based on validation failures    │
│  └─ Re-compile and rebuild                      │
├─────────────────────────────────────────────────┤
│  Validation                                     │
│  ├─ Run contract tests (backend)                │
│  ├─ Run rendering tests (frontend)              │
│  └─ Run regression detection (browser)          │
├─────────────────────────────────────────────────┤
│  Auto Fix                                       │
│  ├─ Analyze failures                            │
│  ├─ Apply learned patterns                      │
│  └─ Loop back to Builder                        │
├─────────────────────────────────────────────────┤
│  State (/orchestration/state/state.json)        │
│  └─ Tracks: known_failures, fixed_patterns,    │
│     regressions                                 │
└─────────────────────────────────────────────────┘
```

## Integration Points

### With Makefile
```bash
make loop           # Runs ValidationLoop.run()
make autonomous     # Calls: build → test → validate → loop
```

### With Testing Layer
Orchestration leverages test infrastructure:
- **Contract tests**: [apps/backend/tests/test_contract.py](../../apps/backend/tests/test_contract.py)
- **Rendering tests**: [apps/frontend/src/App.test.ts](../../apps/frontend/src/App.test.ts)
- **Regression tests**: [apps/frontend/src/validation.test.ts](../../apps/frontend/src/validation.test.ts)

### With Validation Layer
Orchestration uses validation checklist:
- **Browser validation**: [validation/browser-use/validator.md](../../validation/browser-use/validator.md)

## Implementation Status

| Component | Status | Notes |
|-----------|--------|-------|
| ValidationLoop class | ✅ Implemented | Placeholder; ready for LangGraph |
| State tracking | ✅ Partial | JSON structure defined; logic not yet integrated |
| Architect stage | ✅ Via contracts | Delegated to test layer |
| Builder stage | ✅ Via Makefile | Delegated to build system |
| Validation stage | ✅ Via tests | Fully implemented |
| Auto Fix stage | 🔄 Placeholder | Ready for LangGraph integration |

## Next Steps

1. **LangGraph Integration**: Convert ValidationLoop to use LangGraph for state and routing
2. **Failure Analysis**: Parse test failures and categorize by type
3. **Auto-fix Rules**: Define rules for common failures (e.g., missing fields, type mismatches)
4. **Learning Loop**: Track successful fixes and apply them to new failures
5. **Browser Automation**: Integrate Playwright for visual regression detection

## Related Documentation

- [Testing Architecture](../testing/README.md)
- [Validation Strategy](../validation/README.md)
- [API Contracts](../api/api-contracts.md)
