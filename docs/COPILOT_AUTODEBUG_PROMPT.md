# Copilot Auto-Debug Prompt

Copy this prompt into GitHub Copilot Chat from the repository root.

```text
You are acting as a senior full-stack software quality engineer for this SQA Dashboard Platform repository.

Goal:
Make the project pass the full local pipeline and Docker pipeline without weakening tests, removing required features, or changing the intended technical SQA control-room UX.

Required behavior:
1. First read these files:
   - skill.md
   - README.md
   - docs/ARCHITECTURE.md
   - docs/API.md
   - docs/BUILD_RUNBOOK.md
   - frontend/package.json
   - backend/requirements.txt
   - docker-compose.yml
2. Run the validation pipeline from the repository root:
   - macOS/Linux: ./scripts/run-all.sh --skip-docker
   - Windows PowerShell: ./scripts/run-all.ps1 -SkipDocker
3. If any command fails, inspect the first meaningful error and classify it as one of:
   - dependency install failure
   - Python compile/import failure
   - FastAPI/backend test failure
   - TypeScript type failure
   - Vite production build failure
   - Docker build failure
   - Docker runtime/health-check failure
4. Fix only the smallest safe set of files needed for the current failure.
5. Re-run the exact failed command.
6. Continue iterating until the non-Docker pipeline passes.
7. Then run the Docker pipeline:
   - macOS/Linux: ./scripts/run-all.sh
   - Windows PowerShell: ./scripts/run-all.ps1
8. If Docker fails, debug Dockerfile, docker-compose.yml, nginx.conf, build args, exposed ports, or health checks as needed.
9. Stop only after all stages pass or after you have produced a precise final report explaining the remaining external blocker.

Hard constraints:
- Do not delete tests to make the pipeline pass.
- Do not disable TypeScript checks.
- Do not replace typed models with broad `any` unless there is a narrow documented reason.
- Do not remove the dark industrial dashboard design system.
- Do not remove the Home, Configuration, Run Monitor, Login, or Account workflows.
- Do not remove `/api/health` or existing dashboard/test-run/codebeamer route contracts.
- Do not commit generated folders: node_modules, dist, backend/.venv, .logs, __pycache__, .pytest_cache.
- Preserve Docker ports: frontend on 5150, backend on 8000.

Expected success signals:
- Backend compile passes.
- Backend pytest passes.
- Frontend npm ci passes.
- Frontend typecheck passes.
- Frontend production build passes.
- Docker compose build passes.
- Docker compose up starts both API and web.
- http://localhost:8000/api/health responds.
- http://localhost:5150 responds.

When finished, produce a final summary with:
- changed files
- commands executed
- pass/fail status of each stage
- any remaining risks or assumptions
```
