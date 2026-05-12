# Build, Test, and Docker Runbook

## After Unzip

From the repository root:

```bash
chmod +x scripts/run-all.sh
./scripts/run-all.sh --skip-docker
```

On Windows PowerShell:

```powershell
.\scripts\run-all.ps1 -SkipDocker
```

## Full Pipeline with Docker

macOS/Linux:

```bash
./scripts/run-all.sh
```

Windows PowerShell:

```powershell
.\scripts\run-all.ps1
```

## What the Pipeline Runs

1. Checks Python, Node, and npm availability.
2. Creates `backend/.venv` if missing.
3. Installs backend dependencies from `backend/requirements.txt`.
4. Compiles backend Python files.
5. Runs backend pytest suite.
6. Installs frontend dependencies with `npm ci`.
7. Runs frontend TypeScript validation.
8. Builds frontend production bundle.
9. Builds Docker images with `docker compose build`.
10. Starts services with `docker compose up -d`.
11. Checks backend and frontend health endpoints.

## Useful Options

```bash
./scripts/run-all.sh --skip-docker
./scripts/run-all.sh --clean --skip-docker
./scripts/run-all.sh --no-cache
./scripts/run-all.sh --down-after
```

PowerShell equivalents:

```powershell
.\scripts\run-all.ps1 -SkipDocker
.\scripts\run-all.ps1 -Clean -SkipDocker
.\scripts\run-all.ps1 -NoCache
.\scripts\run-all.ps1 -DownAfter
```

## Expected URLs

```text
Frontend: http://localhost:5150
Backend:  http://localhost:8000/api/health
API docs: http://localhost:8000/docs
```

## Manual Commands

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m compileall app tests
python -m pytest -q
```

Frontend:

```bash
cd frontend
npm ci
npm run typecheck
npm run build
```

Docker:

```bash
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f
```

Stop containers:

```bash
docker compose down --remove-orphans
```

## Debugging Order

Use this order to avoid chasing secondary errors:

1. Dependency install errors.
2. Python compile/import errors.
3. Backend route/model/test errors.
4. TypeScript errors.
5. Frontend build errors.
6. Docker build errors.
7. Docker runtime and health-check errors.

Always re-run the exact failed command after each fix.
