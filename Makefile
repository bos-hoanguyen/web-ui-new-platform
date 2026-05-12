.PHONY: docker-up docker-down backend-test backend-run frontend-dev frontend-build package

docker-up:
	docker compose up --build

docker-down:
	docker compose down --remove-orphans

backend-test:
	cd backend && python -m compileall app && python -m pytest

backend-run:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend-dev:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run typecheck && npm run build

package:
	cd .. && zip -r sqa-dashboard-platform-full-source.zip sqa-dashboard-platform-full -x '*/node_modules/*' '*/dist/*' '*/.venv/*' '*/__pycache__/*' '*/.pytest_cache/*' '*/.logs/*'


.PHONY: run-all run-all-no-docker

run-all:
	./scripts/run-all.sh

run-all-no-docker:
	./scripts/run-all.sh --skip-docker
