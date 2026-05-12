#!/bin/bash

# Setup script for Test Manager Docker deployment
# This script configures auto-start on boot

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_FILE="$SCRIPT_DIR/test-manager.service"
SYSTEMD_DIR="/etc/systemd/system"

echo "=== Test Manager Docker Setup ==="
echo ""

if [ "$EUID" -eq 0 ]; then
    SUDO=""
else
    if ! command -v sudo &> /dev/null; then
        echo "Error: sudo is required to install systemd service files."
        exit 1
    fi
    SUDO="sudo"
fi

DOCKER_CMD="docker"
COMPOSE_CMD="docker-compose"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    echo "Run: curl -fsSL https://get.docker.com | sh"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed."
    echo "Run: sudo apt-get install docker-compose"
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    if [ -n "$SUDO" ] && $SUDO docker info >/dev/null 2>&1; then
        DOCKER_CMD="$SUDO docker"
        COMPOSE_CMD="$SUDO docker-compose"
        echo "Docker socket requires elevated access in this shell; using sudo for Docker commands."
    else
        echo "Error: cannot access Docker daemon."
        echo "Run: sudo usermod -aG docker ${SUDO_USER:-$USER} and log out/in, or run this script with sudo."
        exit 1
    fi
fi

# Add current user to docker group if not already
ACTUAL_USER="${SUDO_USER:-$USER}"
ACTUAL_UID="$(id -u "$ACTUAL_USER")"
ACTUAL_GID="$(id -g "$ACTUAL_USER")"
ACTUAL_HOME="$(getent passwd "$ACTUAL_USER" | cut -d: -f6)"
ENV_FILE="$SCRIPT_DIR/.env"

if [ -z "$ACTUAL_HOME" ]; then
    echo "Error: Could not resolve home directory for user '$ACTUAL_USER'."
    exit 1
fi

if [ ! -f "$ENV_FILE" ]; then
    echo "Error: Missing $ENV_FILE"
    echo "Run ../set-up-test-manager.sh first to generate Docker environment variables."
    exit 1
fi

set -a
. "$ENV_FILE"
set +a

if [ "${LOCAL_USER:-}" != "$ACTUAL_USER" ] || [ "${LOCAL_UID:-}" != "$ACTUAL_UID" ] || [ "${LOCAL_GID:-}" != "$ACTUAL_GID" ] || [ "${LOCAL_HOME:-}" != "$ACTUAL_HOME" ]; then
    echo "Refreshing docker/.env for current user: $ACTUAL_USER"
    sed -i "s|^LOCAL_USER=.*|LOCAL_USER=$ACTUAL_USER|" "$ENV_FILE"
    sed -i "s|^LOCAL_UID=.*|LOCAL_UID=$ACTUAL_UID|" "$ENV_FILE"
    sed -i "s|^LOCAL_GID=.*|LOCAL_GID=$ACTUAL_GID|" "$ENV_FILE"
    sed -i "s|^LOCAL_HOME=.*|LOCAL_HOME=$ACTUAL_HOME|" "$ENV_FILE"

    LOCAL_USER="$ACTUAL_USER"
    LOCAL_UID="$ACTUAL_UID"
    LOCAL_GID="$ACTUAL_GID"
    LOCAL_HOME="$ACTUAL_HOME"
fi

if [ -n "${POLLUX_HOST_PATH:-}" ]; then
    echo "Ensuring Pollux host path exists: $POLLUX_HOST_PATH"
    $SUDO mkdir -p "$POLLUX_HOST_PATH"

    POLLUX_OWNER_UID="$($SUDO stat -c %u "$POLLUX_HOST_PATH")"
    POLLUX_OWNER_GID="$($SUDO stat -c %g "$POLLUX_HOST_PATH")"
    if [ "$POLLUX_OWNER_UID" != "$ACTUAL_UID" ] || [ "$POLLUX_OWNER_GID" != "$ACTUAL_GID" ]; then
        echo "Fixing Pollux path ownership for $ACTUAL_USER: $POLLUX_HOST_PATH"
        $SUDO chown -R "$ACTUAL_UID:$ACTUAL_GID" "$POLLUX_HOST_PATH"
    fi
fi

for runtime_dir in "$SCRIPT_DIR/../logs" "$SCRIPT_DIR/../web_ui_output"; do
    echo "Ensuring runtime path exists: $runtime_dir"
    $SUDO mkdir -p "$runtime_dir"

    RUNTIME_OWNER_UID="$($SUDO stat -c %u "$runtime_dir")"
    RUNTIME_OWNER_GID="$($SUDO stat -c %g "$runtime_dir")"
    if [ "$RUNTIME_OWNER_UID" != "$ACTUAL_UID" ] || [ "$RUNTIME_OWNER_GID" != "$ACTUAL_GID" ]; then
        echo "Fixing runtime path ownership for $ACTUAL_USER: $runtime_dir"
        $SUDO chown -R "$ACTUAL_UID:$ACTUAL_GID" "$runtime_dir"
    fi
done

if ! groups "$ACTUAL_USER" | grep -q '\bdocker\b'; then
    echo "Adding user '$ACTUAL_USER' to docker group..."
    $SUDO usermod -aG docker "$ACTUAL_USER"
    echo "Note: You may need to log out and back in for group changes to take effect."
fi

# Note: Docker environment variables (.env file) are configured by set-up-test-manager.sh

# Stop and remove existing containers/services
echo ""
echo "Checking for existing Test Manager instances..."
cd "$SCRIPT_DIR"

# Stop systemd service if running
if systemctl is-active --quiet test-manager.service 2>/dev/null; then
    echo "Stopping existing Test Manager systemd service..."
    $SUDO systemctl stop test-manager.service
fi

# Stop and remove existing Docker containers (only the test-manager container, not orphans)
if [ "$($DOCKER_CMD ps -a -q -f name=docker-test-manager)" ]; then
    echo "Stopping and removing existing docker-test-manager container..."
    $COMPOSE_CMD down
    # Force remove if still exists
    $DOCKER_CMD rm -f docker-test-manager 2>/dev/null || true
fi

# Remove old images (optional, keeps only latest)
if [ "$($DOCKER_CMD images -q docker-test-manager 2> /dev/null)" ]; then
    echo "Cleaning up old docker-test-manager images..."
    $DOCKER_CMD images docker-test-manager --format "{{.ID}} {{.CreatedAt}}" | tail -n +2 | awk '{print $1}' | xargs -r $DOCKER_CMD rmi -f 2>/dev/null || true
fi

# Build the Docker image
echo ""
echo "Building Docker image..."
$COMPOSE_CMD build

# Copy systemd service file
echo ""
echo "Installing systemd service..."
$SUDO cp "$SERVICE_FILE" "$SYSTEMD_DIR/test-manager.service"

# Populate the systemd service with the invoking user and the current checkout path.
if $SUDO grep -q '^User=' "$SYSTEMD_DIR/test-manager.service"; then
    $SUDO sed -i "s/^User=.*/User=$ACTUAL_USER/" "$SYSTEMD_DIR/test-manager.service"
else
    $SUDO sed -i "/^\[Service\]/a User=$ACTUAL_USER" "$SYSTEMD_DIR/test-manager.service"
fi

if $SUDO grep -q '^WorkingDirectory=' "$SYSTEMD_DIR/test-manager.service"; then
    $SUDO sed -i "s|^WorkingDirectory=.*|WorkingDirectory=$SCRIPT_DIR|" "$SYSTEMD_DIR/test-manager.service"
else
    $SUDO sed -i "/^Group=/a WorkingDirectory=$SCRIPT_DIR" "$SYSTEMD_DIR/test-manager.service"
fi

if $SUDO grep -q '^Group=' "$SYSTEMD_DIR/test-manager.service"; then
    $SUDO sed -i "s/^Group=.*/Group=docker/" "$SYSTEMD_DIR/test-manager.service"
else
    $SUDO sed -i "/^User=/a Group=docker" "$SYSTEMD_DIR/test-manager.service"
fi

$SUDO chmod 644 "$SYSTEMD_DIR/test-manager.service"

# Reload systemd daemon
echo "Reloading systemd daemon..."
$SUDO systemctl daemon-reload

# Enable service to start on boot
echo "Enabling service to start on boot..."
$SUDO systemctl enable test-manager.service

# Start the service
echo ""
read -p "Do you want to start the service now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting Test Manager service..."
    $SUDO systemctl start test-manager.service
    sleep 3
    
    # Check status
    echo ""
    echo "Service status:"
    $SUDO systemctl status test-manager.service --no-pager
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Useful commands:"
echo "  - Check status:   sudo systemctl status test-manager"
echo "  - Start service:  sudo systemctl start test-manager"
echo "  - Stop service:   sudo systemctl stop test-manager"
echo "  - Restart:        sudo systemctl restart test-manager"
echo "  - View logs:      cd $SCRIPT_DIR && $COMPOSE_CMD logs -f"
echo "  - Disable auto-start: sudo systemctl disable test-manager"
echo ""
echo "API will be available at: http://$SERVER_IP:$API_PORT"
echo "Swagger UI: http://$SERVER_IP:$API_PORT/docs"
