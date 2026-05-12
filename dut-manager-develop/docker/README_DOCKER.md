# DUT Manager Docker Deployment

This document describes how to deploy the DUT Manager as a Docker container that automatically starts on boot.

## Quick Start

### Prerequisites

1. **Docker** - Install Docker if not already installed:
   ```bash
   curl -fsSL https://get.docker.com | sh
   ```

2. **Docker Compose** - Install Docker Compose:
   ```bash
   sudo apt-get update
   sudo apt-get install docker-compose
   ```

3. **Configuration Files** - Ensure your board and host configurations exist:
   ```
   /home/hungtran/dut-manager/dut_configs/
   ├── boards/
   │   ├── evk_2.json
   │   ├── evk_3.json
   │   └── ...
   └── hosts/
       └── (individual host JSON files)
   ```

### Installation

Run the setup script to build the Docker image and configure auto-start:

```bash
cd /home/hungtran/dut-manager/docker
sudo ./setup_docker.sh
```

The script will:
- Build the Docker image
- Install the systemd service
- Enable auto-start on boot
- Optionally start the service immediately

### Manual Setup (Alternative)

If you prefer manual setup:

1. **Build the Docker image:**
   ```bash
   cd /home/hungtran/dut-manager/docker
   docker-compose build
   ```

2. **Start the container:**
   ```bash
   docker-compose up -d
   ```

3. **Enable auto-start on boot:**
   ```bash
   sudo cp dut-manager.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable dut-manager.service
   sudo systemctl start dut-manager.service
   ```

## Docker Architecture

### Dockerfile
- Base image: `python:3.11-slim` (minimal size)
- Includes telnet for board connectivity checks
- Installs only required Python packages
- Exposes port 8899

### Docker Compose Configuration
- **Network Mode**: `host` - Direct access to host network (required for telnet/SSH checks)
- **Restart Policy**: `unless-stopped` - Auto-restart on failures, survives reboot
- **Volume Mount**: Configs directory mounted from host
- **Logging**: JSON logs with 10MB rotation, keeps 3 files

### Systemd Service
- **Auto-start**: Enabled via systemd
- **Dependencies**: Waits for Docker and network
- **Restart Policy**: Automatic restart on failure with 10s delay

## Usage

### Service Management

Check service status:
```bash
sudo systemctl status dut-manager
```

Start the service:
```bash
sudo systemctl start dut-manager
```

Stop the service:
```bash
sudo systemctl stop dut-manager
```

Restart the service:
```bash
sudo systemctl restart dut-manager
```

Disable auto-start on boot:
```bash
sudo systemctl disable dut-manager
```

### Docker Container Management

View logs:
```bash
cd /home/hungtran/dut-manager/docker
docker-compose logs -f
```

Check container status:
```bash
docker ps | grep dut-manager
```

Restart container:
```bash
cd /home/hungtran/dut-manager/docker
docker-compose restart
```

Stop and remove container:
```bash
cd /home/hungtran/dut-manager/docker
docker-compose down
```

Rebuild after code changes:
```bash
cd /home/hungtran/dut-manager/docker
docker-compose down
docker-compose build
docker-compose up -d
```

### Access the API

The DUT Manager API will be available at:
- **Base URL**: http://172.16.10.6:8899
- **Swagger UI**: http://172.16.10.6:8899/docs
- **ReDoc**: http://172.16.10.6:8899/redoc
- **OpenAPI Schema**: http://172.16.10.6:8899/openapi.json

## Configuration Updates

The configs directory is mounted from host. To update configurations:

1. **Edit config files on host:**
   ```bash
   vim /home/hungtran/dut-manager/dut_configs/boards/evk_2.json
   ```

2. **Restart container to reload:**
   ```bash
   cd /home/hungtran/dut-manager/docker
   docker-compose restart
   ```

Or use the API to update configurations dynamically (no restart needed).

## Troubleshooting

### Container won't start

Check logs:
```bash
cd /home/hungtran/dut-manager/docker
docker-compose logs
```

Verify configs directory exists:
```bash
ls -la /home/hungtran/dut-manager/dut_configs/
```

### Service fails to start on boot

Check service status:
```bash
sudo systemctl status dut-manager
sudo journalctl -u dut-manager -n 50
```

Verify Docker is running:
```bash
sudo systemctl status docker
```

### API not accessible

Check if container is running:
```bash
docker ps | grep dut-manager
```

Check port binding:
```bash
sudo netstat -tlnp | grep 8899
```

Test locally on host:
```bash
curl http://127.0.0.1:8899/api/boards
```

### Permission issues

Ensure configs directory is readable:
```bash
sudo chmod -R 755 /home/hungtran/dut-manager/dut_configs/
```

Add user to docker group:
```bash
sudo usermod -aG docker $USER
```
Then log out and back in.

## Security Considerations

1. **Network Mode**: Using `host` network mode gives container full host network access. This is required for telnet/SSH connectivity checks but means the container is not network-isolated.

2. **Config Volume**: Configuration files are mounted from host for easy updates.

3. **Firewall**: Consider restricting access to port 8899:
   ```bash
   sudo ufw allow from 172.16.10.0/24 to any port 8899
   ```

## Monitoring

### Check if service is running on boot

After system restart:
```bash
sudo systemctl is-active dut-manager
sudo systemctl is-enabled dut-manager
```

Expected output:
```
active
enabled
```

### View startup logs

```bash
sudo journalctl -u dut-manager -b
```

### Monitor resource usage

```bash
docker stats dut-manager
```

## Updating the Application

1. **Stop the service:**
   ```bash
   sudo systemctl stop dut-manager
   ```

2. **Update code** (git pull, edit files, etc.)

3. **Rebuild the image:**
   ```bash
   cd /home/hungtran/dut-manager/docker
   docker-compose build
   ```

4. **Start the service:**
   ```bash
   sudo systemctl start dut-manager
   ```

## Uninstallation

To completely remove the DUT Manager service:

```bash
# Stop and disable service
sudo systemctl stop dut-manager
sudo systemctl disable dut-manager

# Remove systemd service file
sudo rm /etc/systemd/system/dut-manager.service
sudo systemctl daemon-reload

# Remove Docker container and image
cd /home/hungtran/dut-manager/docker
docker-compose down
docker rmi dut-manager-dut-manager

# Optionally remove Docker volumes
docker volume prune
```

## Performance Notes

- **Startup Time**: ~2-3 seconds from power-on to API ready
- **Memory Usage**: ~50-100 MB
- **CPU Usage**: Minimal (<1% idle, <5% during status checks)
- **Image Size**: ~200 MB (python:3.11-slim base)

## Development Mode

For development with live code reloading, modify docker-compose.yml:

```yaml
volumes:
  - ../dut_configs:/app/dut_configs
  - ..:/app  # Mount entire source directory
```

Change CMD in Dockerfile to:
```dockerfile
CMD ["uvicorn", "dut_main:app", "--host", "172.16.10.6", "--port", "8899", "--reload"]
```

Then restart:
```bash
cd /home/hungtran/dut-manager/docker
docker-compose down && docker-compose up -d
```
