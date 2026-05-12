#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
LOG_DIR="$ROOT_DIR/.logs"
LOG_FILE="$LOG_DIR/run-all-$(date +%Y%m%d-%H%M%S).log"

SKIP_DOCKER=0
NO_CACHE=0
DOWN_AFTER=0
CLEAN=0
PYTHON_BIN="${PYTHON:-python3}"
FRONTEND_PORT_FIXED=5150

usage() {
  cat <<USAGE
Usage: ./scripts/run-all.sh [options]

Runs the full local validation pipeline:
  1. Backend dependency install
  2. Backend compile
  3. Backend tests
  4. Frontend dependency install
  5. Frontend typecheck
  6. Frontend production build
  7. Docker compose build and run health checks

Options:
  --skip-docker    Run only compile/build/tests, skip Docker stages.
  --no-cache       Build Docker images with --no-cache.
  --down-after     Stop Docker containers after health checks pass.
  --clean          Remove generated local artifacts before running.
  -h, --help       Show this help.

Examples:
  ./scripts/run-all.sh --skip-docker
  ./scripts/run-all.sh
  ./scripts/run-all.sh --no-cache --down-after
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-docker) SKIP_DOCKER=1 ;;
    --no-cache) NO_CACHE=1 ;;
    --down-after) DOWN_AFTER=1 ;;
    --clean) CLEAN=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 2 ;;
  esac
  shift
done

mkdir -p "$LOG_DIR"
exec > >(tee -a "$LOG_FILE") 2>&1

on_error() {
  local exit_code=$?
  echo
  echo "[FAIL] Pipeline failed with exit code $exit_code"
  echo "[INFO] Log file: $LOG_FILE"
  echo "[INFO] Re-run the failed command after applying the smallest safe fix."
  exit "$exit_code"
}
trap on_error ERR

step() {
  echo
  echo "================================================================"
  echo "[STEP] $1"
  echo "================================================================"
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Required command not found: $1" >&2
    exit 127
  fi
}

is_port_in_use() {
  local port="$1"
  "$PYTHON_BIN" - "$port" <<'PY' >/dev/null 2>&1
import socket
import sys

port = int(sys.argv[1])
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    sock.bind(("0.0.0.0", port))
except OSError:
    sys.exit(0)
finally:
    sock.close()
sys.exit(1)
PY
}

resolve_frontend_port() {
  if [[ -n "${SQA_WEB_PORT:-}" && "${SQA_WEB_PORT}" != "$FRONTEND_PORT_FIXED" ]]; then
    echo "[INFO] SQA_WEB_PORT is fixed for this project. Overriding SQA_WEB_PORT=${SQA_WEB_PORT} to $FRONTEND_PORT_FIXED"
  fi
  export SQA_WEB_PORT="$FRONTEND_PORT_FIXED"
}

stop_docker_containers_on_port() {
  local port="$1"
  local container_ids=()

  mapfile -t container_ids < <(
    docker ps --format '{{.ID}}\t{{.Ports}}\t{{.Names}}' \
      | awk -F'\t' -v p=":${port}->" '$2 ~ p {print $1}'
  )

  if [[ "${#container_ids[@]}" -gt 0 ]]; then
    echo "[INFO] Stopping Docker containers using port $port: ${container_ids[*]}"
    docker stop "${container_ids[@]}" >/dev/null
  fi
}

stop_local_processes_on_port() {
  local port="$1"
  local pids=""

  if command -v lsof >/dev/null 2>&1; then
    pids="$(lsof -tiTCP:"$port" -sTCP:LISTEN || true)"
  elif command -v fuser >/dev/null 2>&1; then
    pids="$(fuser -n tcp "$port" 2>/dev/null || true)"
  fi

  if [[ -n "$pids" ]]; then
    echo "[INFO] Stopping local processes using port $port: $pids"
    # shellcheck disable=SC2086
    kill -TERM $pids 2>/dev/null || true
    sleep 1
    if is_port_in_use "$port"; then
      # shellcheck disable=SC2086
      kill -KILL $pids 2>/dev/null || true
    fi
  fi
}

ensure_frontend_port_available() {
  local port="$1"

  if ! is_port_in_use "$port"; then
    echo "[OK] Frontend port $port is free"
    return 0
  fi

  echo "[INFO] Port $port is in use. Cleaning existing bindings before start."

  if command -v docker >/dev/null 2>&1; then
    stop_docker_containers_on_port "$port"
  fi

  if is_port_in_use "$port"; then
    stop_local_processes_on_port "$port"
  fi

  if is_port_in_use "$port"; then
    echo "[FAIL] Port $port is still in use after cleanup." >&2
    echo "[INFO] Free the port manually and rerun ./scripts/run-all.sh" >&2
    exit 1
  fi

  echo "[OK] Frontend port $port is ready"
}

remove_conflicting_named_container() {
  local name="$1"
  local container_id=""

  container_id="$(docker ps -aq -f "name=^/${name}$")"
  if [[ -n "$container_id" ]]; then
    echo "[INFO] Removing existing container with reserved name '${name}' ($container_id)"
    docker rm -f "$container_id" >/dev/null
  fi
}

health_check() {
  local name="$1"
  local url="$2"
  local attempts="${3:-30}"
  local delay="${4:-2}"

  echo "[INFO] Waiting for $name at $url"
  for i in $(seq 1 "$attempts"); do
    if "$PYTHON_BIN" - "$url" <<'PY' >/dev/null 2>&1
import sys
import urllib.request
url = sys.argv[1]
with urllib.request.urlopen(url, timeout=3) as response:
    if 200 <= response.status < 500:
        sys.exit(0)
sys.exit(1)
PY
    then
      echo "[OK] $name is reachable"
      return 0
    fi
    echo "[INFO] $name not ready yet ($i/$attempts)"
    sleep "$delay"
  done

  echo "[FAIL] $name did not become healthy: $url" >&2
  return 1
}

step "Prerequisite check"
require_cmd "$PYTHON_BIN"
require_cmd npm
require_cmd node
"$PYTHON_BIN" --version
node --version
npm --version

if [[ "$CLEAN" -eq 1 ]]; then
  step "Clean generated artifacts"
  rm -rf "$BACKEND_DIR/.venv" "$FRONTEND_DIR/node_modules" "$FRONTEND_DIR/dist" "$ROOT_DIR/.pytest_cache"
  find "$ROOT_DIR" -type d -name '__pycache__' -prune -exec rm -rf {} +
  echo "[OK] Clean complete"
fi

step "Backend dependency install"
cd "$BACKEND_DIR"
if [[ ! -d .venv ]]; then
  "$PYTHON_BIN" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

step "Backend compile"
python -m compileall app tests

step "Backend tests"
TEST_DB_PATH="$BACKEND_DIR/data/sqa_dashboard_test.db"
rm -f "$TEST_DB_PATH"
SQA_DATABASE_URL="$TEST_DB_PATH" python -m pytest -q
rm -f "$TEST_DB_PATH"

deactivate

step "Frontend dependency install"
cd "$FRONTEND_DIR"
npm ci

step "Frontend typecheck"
npm run typecheck

step "Frontend production build"
npm run build

if [[ "$SKIP_DOCKER" -eq 0 ]]; then
  step "Docker prerequisite check"
  require_cmd docker
  docker --version
  docker compose version
  resolve_frontend_port
  ensure_frontend_port_available "$SQA_WEB_PORT"

  cd "$ROOT_DIR"
  if [[ "$CLEAN" -eq 1 ]]; then
    docker compose down --remove-orphans || true
  fi

  step "Docker compose build"
  if [[ "$NO_CACHE" -eq 1 ]]; then
    docker compose build --no-cache
  else
    docker compose build
  fi

  step "Docker compose up"
  # Compose file reserves fixed container names; remove stale conflicts before start.
  remove_conflicting_named_container "sqa-dashboard-api"
  remove_conflicting_named_container "sqa-dashboard-web"
  docker compose up -d --remove-orphans

  step "Docker health checks"
  health_check "backend API" "http://localhost:8000/api/health" 45 2
  FRONTEND_URL="${FRONTEND_URL:-http://localhost:${SQA_WEB_PORT:-$FRONTEND_PORT_FIXED}}"
  health_check "frontend web" "$FRONTEND_URL" 45 2

  echo "[OK] Docker services are running"
  echo "[INFO] Frontend: $FRONTEND_URL"
  echo "[INFO] Backend:  http://localhost:8000/api/health"
  echo "[INFO] API docs: http://localhost:8000/docs"

  if [[ "$DOWN_AFTER" -eq 1 ]]; then
    step "Docker compose down"
    docker compose down --remove-orphans
  fi
else
  echo
  echo "[INFO] Docker stages skipped by --skip-docker"
fi

echo
echo "[PASS] Full pipeline completed successfully"
echo "[INFO] Log file: $LOG_FILE"
