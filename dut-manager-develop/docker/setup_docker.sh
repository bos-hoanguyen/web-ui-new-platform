#!/bin/bash

# Setup script for DUT Manager Docker deployment
# This script configures auto-start on boot

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_FILE="$SCRIPT_DIR/dut-manager.service"
SYSTEMD_DIR="/etc/systemd/system"

echo "=== DUT Manager Docker Setup ==="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Error: This script must be run as root (use sudo)"
    exit 1
fi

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

# Add current user to docker group if not already
ACTUAL_USER="${SUDO_USER:-$USER}"
if ! groups "$ACTUAL_USER" | grep -q '\bdocker\b'; then
    echo "Adding user '$ACTUAL_USER' to docker group..."
    usermod -aG docker "$ACTUAL_USER"
    echo "Note: You may need to log out and back in for group changes to take effect."
fi

# Stop and remove existing containers/services
echo ""
echo "Checking for existing DUT Manager instances..."
cd "$SCRIPT_DIR"

# Stop systemd service if running
if systemctl is-active --quiet dut-manager.service 2>/dev/null; then
    echo "Stopping existing DUT Manager systemd service..."
    systemctl stop dut-manager.service
fi

# Stop and remove existing Docker containers
if [ "$(docker ps -a -q -f name=dut-manager)" ]; then
    echo "Stopping and removing existing dut-manager container..."
    docker-compose down --remove-orphans
    # Force remove if still exists
    docker rm -f dut-manager 2>/dev/null || true
fi

# Remove old images (optional, keeps only latest)
if [ "$(docker images -q dut-manager 2> /dev/null)" ]; then
    echo "Cleaning up old dut-manager images..."
    docker images dut-manager --format "{{.ID}} {{.CreatedAt}}" | tail -n +2 | awk '{print $1}' | xargs -r docker rmi -f 2>/dev/null || true
fi

# Build the Docker image
echo ""
echo "Building Docker image..."
docker-compose build

# Copy systemd service file
echo ""
echo "Installing systemd service..."
cp "$SERVICE_FILE" "$SYSTEMD_DIR/dut-manager.service"
chmod 644 "$SYSTEMD_DIR/dut-manager.service"

# Reload systemd daemon
echo "Reloading systemd daemon..."
systemctl daemon-reload

# Enable service to start on boot
echo "Enabling service to start on boot..."
systemctl enable dut-manager.service

# Start the service
echo ""
read -p "Do you want to start the service now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Starting DUT Manager service..."
    systemctl start dut-manager.service
    sleep 3
    
    # Check status
    echo ""
    echo "Service status:"
    systemctl status dut-manager.service --no-pager
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Useful commands:"
echo "  - Check status:   sudo systemctl status dut-manager"
echo "  - Start service:  sudo systemctl start dut-manager"
echo "  - Stop service:   sudo systemctl stop dut-manager"
echo "  - Restart:        sudo systemctl restart dut-manager"
echo "  - View logs:      cd /home/hungtran/dut-manager/docker && sudo docker-compose logs -f"
echo "  - Disable auto-start: sudo systemctl disable dut-manager"
echo ""
echo "API will be available at: http://172.16.10.6:8899"
echo "Swagger UI: http://172.16.10.6:8899/docs"
