# SQA Dashboard Platform

Full-stack source scaffold for a centralized SQA intelligence workspace. The package implements the dashboard workflow and the UI design direction from the provided reports: Home as the main dashboard, Configuration as a guided execution workflow, and Run Monitor as the live operational view.

## What is included

- Vue 3 + TypeScript + Vite frontend
- Pinia stores and Vue Router
- Premium dark technical control-room UI
- Draggable/editable dashboard chart workspace
- Global dashboard filters, KPI cards, running tests, history table, run detail drawer
- Guided Configuration workflow: Codebeamer query, test case selection, execution profile, device/host selection, run preview, real-time monitor
- FastAPI backend with REST endpoints and SSE event stream
- In-memory seed data for local development and demo usage
- Dockerfile for frontend, Dockerfile for backend, Nginx proxy, and docker-compose
- Architecture, source audit, and build documentation

## Build with Docker

```bash
unzip sqa-dashboard-platform-full-source.zip
cd sqa-dashboard-platform-full
docker compose up --build
```

Open:

```text
Frontend: http://localhost:5150
Backend API docs: http://localhost:8000/docs
Health check: http://localhost:8000/api/health
```

## Run locally without Docker

Terminal 1:

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Terminal 2:

```bash
cd frontend
npm ci
npm run dev
```

Open:

```text
Frontend dev server: http://localhost:5173
Backend: http://localhost:8000
```

## Frontend build

```bash
cd frontend
npm ci
npm run typecheck
npm run build
npm run preview
```

## Backend validation

```bash
cd backend
python -m compileall app
python -m pytest
```

## Demo login

Any non-empty username/password is accepted in local mode. Recommended demo:

```text
Username: Hoa Nguyen
Password: demo
```

## Project structure

```text
sqa-dashboard-platform-full/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── seed_data.py
│   │   ├── store.py
│   │   └── routers/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── data/
│   │   ├── router/
│   │   ├── services/
│   │   ├── stores/
│   │   ├── styles/
│   │   ├── types/
│   │   ├── utils/
│   │   └── views/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/
├── docker-compose.yml
├── Makefile
└── .dockerignore
```

## One-command Validation After Unzip

Run the full non-Docker validation pipeline:

```bash
chmod +x scripts/run-all.sh
./scripts/run-all.sh --skip-docker
```

Run build, compile, tests, Docker build, Docker up, and health checks:

```bash
./scripts/run-all.sh
```

Windows PowerShell equivalents:

```powershell
.\scripts\run-all.ps1 -SkipDocker
.\scripts\run-all.ps1
```

The generated project-level AI guide is available at `skill.md`. The Copilot auto-debug prompt is available at `docs/COPILOT_AUTODEBUG_PROMPT.md`.


## Latest UI/Auth Update

This package includes light/dark mode, database-backed login, and reduced custom chart layout motion.

Default demo login:

```text
Username: hoanguyen
Password: demo
```

Docker uses a fixed web port for this UI:

```text
http://localhost:5150
```

The backend stores users and sessions in SQLite. Docker persists the database in the `sqa-dashboard-data` volume.
