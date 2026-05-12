# DUT (Device Under Test) API Component

REST API integration for accessing and managing Device Under Test (DUT) boards and host systems. This component provides interfaces to query board information, host status, and dynamic properties.

## Overview

The DUT component enables:
- Query available test boards
- List and access host systems
- Monitor power status across hosts
- Retrieve dynamic device information
- Parallel request handling for efficiency

## Architecture

```
dut/
├── dut.py              # DUT client classes (Board, Host)
├── endpoint.py         # REST endpoint definitions
├── helper.py           # Helper functions and utilities
└── README.md           # This file
```

### Key Classes

#### `Board`
Interface for accessing test board information.

```python
from api.dut.dut import Board

board = Board(dut_ip="192.168.1.100", board_id="board_1")

# Get board information
info = board.get_board_info()

# Get all available boards
all_boards = Board.get_all(dut_ip="192.168.1.100")

# Monitor power status
power_status = board.get_value("power_status")
```

#### `Host`
Interface for accessing host system information.

```python
from api.dut.dut import Host

host = Host(dut_ip="192.168.1.100", host_id="host_6")

# Get host information
info = host.get_host_info()

# Get all available hosts
all_hosts = Host.get_all(dut_ip="192.168.1.100")

# Get power status for all hosts (parallel)
status_map = Host.get_all_power_status(dut_ip="192.168.1.100")

# Get specific value
value = host.get_value("power_status")
```

## Configuration

### Environment Variables

```bash
# DUT API Configuration
export DUT_BASE_URL="http://192.168.10.230:8899"
export DUT_BOARDS_PATH="/api/boards"
export DUT_HOSTS_PATH="/api/hosts"
export DUT_TIMEOUT="10"
```

### Configuration Reference

From `config/config.py`:

```python
dut_base_url       # Default: http://192.168.10.230:8899
dut_boards_path    # Default: /api/boards
dut_hosts_path     # Default: /api/hosts
dut_timeout        # Default: 10 seconds
```

## REST Endpoints

### Board Endpoints

#### Get All Boards
```bash
GET /dut/boards
```

Retrieve list of all available test boards.

**Response:**
```json
{
  "boards": [
    {
      "id": "board_1",
      "name": "N1-A0 Board 1",
      "status": "online",
      "device": "N1-A0"
    },
    {
      "id": "board_2",
      "name": "N1-A0 Board 2",
      "status": "online",
      "device": "N1-A0"
    }
  ]
}
```

#### Get Board Details
```bash
GET /dut/boards/{board_id}
```

Get detailed information about a specific board.

**Response:**
```json
{
  "id": "board_1",
  "name": "N1-A0 Board 1",
  "status": "online",
  "device": "N1-A0",
  "hosts": ["host_1", "host_2", "host_3"],
  "dynamic": {
    "power_status": "on",
    "temperature": 45.2,
    "uptime": 3600
  }
}
```

#### Get Board Power Status
```bash
GET /dut/boards/{board_id}/power-status
```

Check power status of a specific board.

**Response:**
```json
{
  "board_id": "board_1",
  "power_status": "on"
}
```

### Host Endpoints

#### Get All Hosts
```bash
GET /dut/hosts
```

Retrieve list of all available hosts.

**Response:**
```json
{
  "hosts": [
    {
      "id": "host_1",
      "name": "Host 1 (Console CPU)",
      "type": "console",
      "device_type": "cpu"
    },
    {
      "id": "host_6",
      "name": "Host 6",
      "type": "generic",
      "device_type": "generic"
    }
  ]
}
```

#### Get Host Details
```bash
GET /dut/hosts/{host_id}
```

Get detailed information about a specific host.

**Response:**
```json
{
  "id": "host_6",
  "name": "Host 6",
  "type": "generic",
  "status": "ready",
  "dynamic": {
    "power_status": "on",
    "connection": "stable",
    "last_check": "2024-04-08T10:30:00Z"
  }
}
```

#### Get All Hosts Power Status
```bash
GET /dut/hosts/power-status
```

Retrieve power status for all hosts in parallel.

**Response:**
```json
{
  "host_1": "on",
  "host_2": "on",
  "host_3": "off",
  "host_6": "on"
}
```

#### Get Specific Host Value
```bash
GET /dut/hosts/{host_id}/{key}
```

Retrieve a specific value from host information (e.g., power_status, connection).

**Response:**
```json
{
  "host_id": "host_6",
  "key": "power_status",
  "value": "on"
}
```

## Usage Examples

### Client Library Usage

```python
from api.dut.dut import Board, Host

# Initialize with custom DUT IP
dut_ip = "192.168.1.100"

# ─── Board Operations ───

# List all boards
boards = Board.get_all(dut_ip=dut_ip)
for board in boards:
    print(f"Board {board['id']}: {board['name']} - {board['status']}")

# Get specific board info
board = Board(dut_ip=dut_ip, board_id="board_1")
info = board.get_board_info()
print(f"Board: {info['name']}")
print(f"Status: {info.get('dynamic', {}).get('power_status')}")

# ─── Host Operations ───

# List all hosts
hosts = Host.get_all(dut_ip=dut_ip)
for host in hosts:
    print(f"Host {host['id']}: {host.get('name')}")

# Get host information
host = Host(dut_ip=dut_ip, host_id="host_6")
info = host.get_host_info()
print(f"Host: {info['name']}")

# Get power status for all hosts
power_status = Host.get_all_power_status(dut_ip=dut_ip)
for host_id, status in power_status.items():
    print(f"{host_id}: {status}")

# Get specific host value
value = host.get_value("power_status")
print(f"Power Status: {value}")
```

### REST API Usage

```bash
# List all boards
curl http://localhost:8082/dut/boards

# Get board details
curl http://localhost:8082/dut/boards/board_1

# Get board power status
curl http://localhost:8082/dut/boards/board_1/power-status

# List all hosts
curl http://localhost:8082/dut/hosts

# Get host details
curl http://localhost:8082/dut/hosts/host_6

# Get all power status
curl http://localhost:8082/dut/hosts/power-status

# Get specific host value
curl http://localhost:8082/dut/hosts/host_6/power_status
```

## Helper Functions

### `helper.py` Utilities

**Common operations:**

```python
from api.dut.helper import (
    _get_base_url,
    _get_json,
    _fetch_in_parallel,
    DutRequestError,
    DutTimeoutError
)

# Get DUT base URL
base_url = _get_base_url(dut_ip="192.168.1.100")

# Fetch JSON data from DUT
data = _get_json(dut_ip="192.168.1.100", path="/api/boards")

# Parallel fetch multiple endpoints
def fetch_board_info(board_id):
    return _get_json(dut_ip="192.168.1.100", path=f"/api/boards/{board_id}")

results = _fetch_in_parallel(
    items=["board_1", "board_2", "board_3"],
    fetch_fn=fetch_board_info
)
```

### Error Handling

```python
from api.dut.helper import DutRequestError, DutTimeoutError

try:
    boards = Board.get_all()
except DutTimeoutError as e:
    # Handle timeout (HTTP 504)
    print(f"DUT request timed out: {e}")
except DutRequestError as e:
    # Handle other errors (HTTP 503)
    print(f"DUT request failed: {e}")
```

## Performance Considerations

### Parallel Operations

The component automatically handles parallel requests efficiently:

```python
# Parallel fetch - fetches all hosts' power status concurrently
power_status = Host.get_all_power_status()  # Fast!

# Instead of sequential requests - much slower
for host_id in Host.get_all():
    status = Host(host_id=host_id).get_value("power_status")
```

### Timeout Configuration

- Default timeout: 10 seconds
- Configure: `DUT_TIMEOUT` environment variable
- Use longer timeouts for slow networks

```bash
export DUT_TIMEOUT=30  # 30 second timeout
./run.sh
```

### Connection Pooling

The `requests` library automatically pools connections for efficiency.

## Error Handling

HTTP Status Codes:
- **200**: Success
- **400**: Invalid request
- **404**: Board/host not found
- **503**: Service unavailable (DutRequestError)
- **504**: Gateway timeout (DutTimeoutError)

### Common Issues

1. **Timeout Errors (504)**
   - Increase `DUT_TIMEOUT`
   - Check DUT server load
   - Verify network connectivity

2. **Service Unavailable (503)**
   - Verify DUT server is running
   - Check `DUT_BASE_URL` is correct
   - Verify firewall/network rules

3. **Not Found Errors (404)**
   - Verify board/host ID is correct
   - Check device is registered with DUT
   - Confirm DUT has latest device list

## Debugging

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("api.dut")
```

### Test DUT Connectivity

```bash
# Test DUT server connectivity
curl http://192.168.10.230:8899/api/boards

# With auth if required
curl -u username:password http://192.168.10.230:8899/api/boards

# Check timeout settings
time curl http://192.168.10.230:8899/api/boards
```

## Integration with Other Components

The DUT component integrates with:

- **Pollux**: Uses DUT info to identify test boards
- **Codebeamer**: Associates test cases with specific boards
- **Web UI**: Displays board and host status

## Reference

- [DUT Server Documentation](http://192.168.10.230:8899)
- [Pollux Component](../pollux/README.md)
- [Main API Documentation](../README.md)
