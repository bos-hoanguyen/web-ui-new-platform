#!/bin/bash

# Local run script for Test Manager FastAPI server
# Usage: ./run.sh [host] [port]
# Example: ./run.sh 0.0.0.0 8082

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -f "$SCRIPT_DIR/execute.py" ]]; then
	APP_DIR="$SCRIPT_DIR"
	APP_MODULE="execute:app"
elif [[ -f "$SCRIPT_DIR/script/execute.py" ]]; then
	APP_DIR="$SCRIPT_DIR/script"
	APP_MODULE="execute:app"
else
	echo "Error: could not find FastAPI entrypoint at execute.py or script/execute.py"
	exit 1
fi

if [[ -f "$SCRIPT_DIR/docker/.env" ]]; then
	set -a
	# shellcheck disable=SC1091
	source "$SCRIPT_DIR/docker/.env"
	set +a
fi

HOST="${1:-0.0.0.0}"
PORT="${2:-8082}"

echo "=== Test Manager FastAPI Local Server ==="
echo "Starting uvicorn..."
echo "Host: $HOST"
echo "Port: $PORT"
echo "App directory: $APP_DIR"
echo ""
echo "API will be available at: http://$HOST:$PORT"
echo "Swagger UI: http://$HOST:$PORT/docs"
echo ""

cd "$APP_DIR"
exec uvicorn "$APP_MODULE" --host "$HOST" --port "$PORT" --reload

