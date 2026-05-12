#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=== Test Manager WebUI Setup ==="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "Error: This script must be run as root (use sudo)"
    exit 1
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed."
    echo "Run: curl -fsSL https://get.docker.com | sh"
    exit 1
fi

cd "$SCRIPT_DIR"

# Stop and remove existing container
if [ "$(docker ps -a -q -f name=docker-test-manager-webui)" ]; then
    echo "Stopping and removing existing docker-test-manager-webui container..."
    docker rm -f docker-test-manager-webui 2>/dev/null || true
fi

# Build the image
echo ""
echo "Building WebUI Docker image..."
docker compose build

# Start the container
echo ""
echo "Starting WebUI container..."
docker compose up -d

sleep 2

echo ""
echo "WebUI container status:"
docker compose ps

echo ""
echo "=== WebUI Setup Complete ==="
echo ""
echo "WebUI available at: http://$(hostname -I | awk '{print $1}')"
echo ""
echo "Useful commands:"
echo "  - View logs:    cd $(pwd) && sudo docker compose logs -f"
echo "  - Stop:         cd $(pwd) && sudo docker compose down"
echo "  - Restart:      cd $(pwd) && sudo docker compose restart"
