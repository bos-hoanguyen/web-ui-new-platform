# Build Verification

Last verification performed in this packaging environment: 2026-05-09.

## Verified Commands

```bash
python -m compileall -q backend/app backend/tests
cd backend && python -m pytest -q
cd frontend && npm ci
cd frontend && npm run build
./scripts/run-all.sh --skip-docker
```

## Result

```text
Backend compile: PASS
Backend tests:   PASS, 3 tests
Frontend npm ci: PASS
Frontend build:  PASS
run-all no Docker: PASS
```

## Docker Verification Note

Docker CLI was not available in the packaging environment, so Docker runtime validation was not executed here. The repository includes Docker automation and health checks through:

```bash
./scripts/run-all.sh
```

Expected Docker services:

```text
Frontend: http://localhost:5150
Backend:  http://localhost:8000/api/health
API docs: http://localhost:8000/docs
```
