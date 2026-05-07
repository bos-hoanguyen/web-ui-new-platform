# Web UI New Platform

Contract-first, type-safe autonomous engineering platform with agentic orchestration capabilities.

## Features

- ✅ **Vue 3 + FastAPI**: Full-stack framework with TypeScript and Pydantic type safety
- ✅ **Contract-First API**: Mock-first development with documented schemas
- ✅ **Multi-Layer Testing**: Functional, contract, and regression detection
- ✅ **Smoke Validation**: Automated checks for console errors and missing data
- 🔄 **Agentic Loop**: Orchestration infrastructure for autonomous workflows
- 📋 **Auto-Fix Ready**: Framework for intelligent failure remediation
- 🔄 **LangGraph-Ready**: Prepared for graph-based workflow integration
- ✅ **Dockerized Runtime**: Local development with docker-compose

## Quick Start

```bash
# Install dependencies and initialize the platform
make bootstrap

# Run the full pipeline: build → test → validate → orchestration
make autonomous

# Or run individual stages
make build      # Compile sources
make test       # Run unit and contract tests
make validate   # Smoke validation pass
make loop       # Agentic orchestration
```

## Project Structure

```
apps/
├── backend/    # FastAPI service (Python 3.12)
└── frontend/   # Vue 3 dashboard (Node.js + Vite)

orchestration/  # Agentic workflow (LangGraph-ready)
validation/     # Browser validation checklist
docs/          # Architecture and design documentation
```

## Documentation

**Start here**: [Architecture Overview](docs/architecture/README.md)

- [API Contracts](docs/api/api-contracts.md) — Service interfaces
- [Testing Architecture](docs/testing/README.md) — Multi-layer test strategy
- [Validation Strategy](docs/validation/README.md) — Validation pipeline stages
- [Orchestration](docs/orchestration/README.md) — Agentic loop framework
- [Builder Tasks](docs/workflows/builder-tasks.md) — Development roadmap

## Development Workflow

### Phase 1: MVP Platform ✅
Minimum viable platform with dashboard, API, and tests — **Complete**

### Phase 2: Agentic Orchestration 🔄
LangGraph integration and auto-fix rules — **In Progress**

### Phase 3: Browser Automation 📋
Visual regression and end-to-end testing — **Planned**

### Phase 4: Multi-Dashboard 📋
Expanded features and database persistence — **Planned**

See [Builder Tasks](docs/workflows/builder-tasks.md) for detailed roadmap.

## Architecture Flow

**MVP Pipeline** (Phase 1):
```
make bootstrap   → Install Node v22 + Python venv + dependencies
make build       → Compile backend + build frontend
make test        → Run contract & functional tests
make validate    → Smoke validation pass
```

**Agentic Loop** (Phase 2+):
```
Architect       → Verify contracts match implementation
	↓
Builder         → Update code based on failures
	↓
Validation      → Run tests and regression detection
	↓
Auto Fix        → Apply learned patterns (placeholder)
	↓ (loop back to Architect)
```

Run full pipeline with: `make autonomous`

## Local Development

### With Make (Recommended)
```bash
make bootstrap   # First time only
make build
make test
make validate
```

### With Docker
```bash
docker-compose up
# Frontend: http://localhost:5173
# Backend:  http://localhost:8000
```

### Environment Variables

**Frontend**:
- `VITE_API_BASE_URL` — Backend URL (default: `http://localhost:8000`)

**Backend**:
- `PYTHONPATH=apps/backend` — For running tests

## Technology Stack

**Backend**:
- FastAPI 0.115.12
- Pydantic 2.11.4
- Uvicorn 0.34.2
- pytest 8.3.5

**Frontend**:
- Vue 3.5.13
- Vite 6.3.5
- TypeScript 5.8.3
- Vitest 3.1.3

**Orchestration** (Coming soon):
- LangGraph (ready for integration)

## References

- [System Architecture](docs/architecture/README.md)
- [Test Strategy](docs/testing/README.md)
- [Validation Stages](docs/validation/README.md)
- [API Contracts](docs/api/api-contracts.md)
