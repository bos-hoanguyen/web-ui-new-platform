# DUT Manager API

A RESTful API service for managing DUTs (Devices Under Test) including boards and hosts with real-time status monitoring.

## Features

- **Full CRUD Operations**: Create, Read, Update, and Delete DUT configurations via REST API
- **Simplified API Format**: Flat dictionary input for creating DUTs (no nested structures required)
- **Static Configuration**: Loaded from individual JSON files in `dut_configs/boards/` and `dut_configs/hosts/` directories
- **Dynamic Configuration**: Real-time runtime configuration with automatic status checking
  - **Boards**: Telnet-based connectivity check to Raspberry Pi for power and usage status
  - **Hosts**: SSH port connectivity check for reachability status
- **RESTful API**: Full CRUD operations for DUT management
- **Advanced Querying**: Query boards/hosts by ANY configuration field with support for boolean, numeric, and string filters
- **Thread-Safe**: Concurrent access protection using locks
- **Persistent Storage**: Static config changes are saved to individual JSON files
- **Optimized Performance**: 
  - Concurrent board evaluation with bounded thread pool (up to 32 workers)
  - TTL caching (3 seconds) prevents redundant network checks
  - Static filter short-circuit avoids unnecessary dynamic status queries
  - Smart lock strategy eliminates I/O serialization bottlenecks
- **Docker Support**: Complete Docker deployment with auto-start on boot

## Performance Characteristics

### Query Optimization

The DUT Manager implements several optimization strategies:

1. **Static vs Dynamic Filter Detection**: Queries using only static fields (e.g., `rasp_ip`, `pdu_port`) skip network checks entirely
2. **Concurrent Evaluation**: When querying multiple boards with dynamic filters, telnet checks run in parallel (up to 32 concurrent checks)
3. **TTL Caching**: Dynamic status cached for 3 seconds to prevent redundant network calls
4. **Request Coalescing**: Concurrent requests for the same board share network I/O via double-checked locking

### Expected Performance

| Scenario | Approximate Response Time |
|----------|--------------------------|
| Query 20 boards (static filters only) | <100ms |
| Query 20 boards (dynamic filters, cold cache) | ~3 seconds |
| Query 20 boards (dynamic filters, warm cache) | <100ms |
| Single board status check (cached) | <5ms |
| Concurrent API clients | No queue delay (parallel processing) |

## Installation

Install required dependencies:

```bash
pip install fastapi uvicorn pydantic
```

## Running the Server

Default configuration (172.16.10.6:8899):
```bash
cd /home/hungtran/pollux/base/dut
python dut_manager.py
```

Custom host and port:
```bash
python dut_manager.py --host 0.0.0.0 --port 8000
```

View help:
```bash
python dut_manager.py --help
```

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://172.16.10.6:8899/docs`
- ReDoc: `http://172.16.10.6:8899/redoc`

## API Endpoints

All endpoints are organized into two groups:
- **Boards** - Board DUT management
- **Hosts** - Host DUT management

### Board Endpoints

#### List All Boards
```bash
GET /api/boards
```

Response:
```json
{
  "boards": ["evk_2", "evk_3", "evk_22"],
  "count": 3
}
```

#### Query Boards (Filter by ANY Field)
```bash
GET /api/boards/query
```

**Query by any configuration field from static or dynamic config. Supports multiple filters.**

Examples:
```bash
# Query by dynamic status (real-time check)
curl "http://172.16.10.6:8899/api/boards/query?power_status=off"
curl "http://172.16.10.6:8899/api/boards/query?is_used=false"

# Query by static configuration
curl "http://172.16.10.6:8899/api/boards/query?pdu_port=8"
curl "http://172.16.10.6:8899/api/boards/query?rasp_ip=172.16.20.11"
curl "http://172.16.10.6:8899/api/boards/query?protocol=usb"
curl "http://172.16.10.6:8899/api/boards/query?console_cpu=yic41_cpu"

# Multiple filters (AND logic)
curl "http://172.16.10.6:8899/api/boards/query?power_status=off&pdu_port=8"
curl "http://172.16.10.6:8899/api/boards/query?is_used=false&rasp_user=pi"
```

Response:
```json
{
  "boards": ["evk_2", "evk_3"],
  "count": 2,
  "filters": {
    "power_status": "off",
    "pdu_port": "8"
  }
}
```
```

Response:
```json
{
  "boards": ["evk_2", "evk_3", "evk_22"],
  "count": 3
}
```

#### Get Board Full Configuration
```bash
GET /api/boards/{board_id}
```

**Note**: Dynamic configuration (power_status, is_used) is checked in real-time via telnet to Raspberry Pi.

Response:
```json
{
  "id": "evk_2",
  "static": {
    "id": "evk_2",
    "pdu_port": "8",
    "console_cpu": "yic41_cpu",
    "protocol": "usb",
    "rasp_ip": "172.16.20.11",
    "rasp_user": "pi",
    "rasp_port_cpu": 7000
  },
  "dynamic": {
    "power_status": "off",
    "is_used": false
  }
}
```

#### Get Board Static Configuration Only
```bash
GET /api/boards/{board_id}/static
```

#### Get Board Dynamic Configuration Only
```bash
GET /api/boards/{board_id}/dynamic
```

**Real-time check**: This endpoint checks telnet connectivity to the board's Raspberry Pi and updates status before returning.

Response:
```json
{
  "power_status": "off",
  "is_used": false
}
```

#### Update Board Static Configuration
```bash
PUT /api/boards/{board_id}/static
Content-Type: application/json
```

**Supports two formats:**

Format 1 - Nested (recommended):
```json
{
  "config": {
    "pdu_port": "9",
    "rasp_ip": "172.16.20.99"
  }
}
```

Format 2 - Direct:
```json
{
  "pdu_port": "9",
  "rasp_ip": "172.16.20.99"
}
```

Response:
```json
{
  "message": "Board 'evk_2' static config updated successfully"
}
```

#### Create New Board
```bash
POST /api/boards
Content-Type: application/json
```

**Request body (flat dictionary with board_id included):**
```json
{
  "board_id": "evk_50",
  "pdu_port": "10",
  "dram": "3200",
  "console_cpu": "new_console",
  "console_rt_cpu": "new_console_rt640",
  "console_m7": "new_safe_m7",
  "console_rt_m7": "new_safe_rt640",
  "protocol": "usb",
  "rasp_ip": "172.16.20.100",
  "rasp_user": "pi",
  "rasp_password": "password",
  "rasp_power_port": 8000,
  "rasp_port_cpu": 7010,
  "rasp_port_rt_cpu": 7011,
  "rasp_port_m7": 7012,
  "rasp_port_rt_m7": 7013
}
```

Response (201 Created):
```json
{
  "message": "Board 'evk_50' created successfully",
  "board_id": "evk_50"
}
```

Error (409 Conflict - if board already exists):
```json
{
  "detail": "Board 'evk_50' already exists"
}
```

#### Delete Board
```bash
DELETE /api/boards/{board_id}
```

Response (200 OK):
```json
{
  "message": "Board 'evk_50' deleted successfully"
}
```

Error (404 Not Found):
```json
{
  "detail": "Board 'evk_50' not found"
}
```

### Host Endpoints

#### List All Hosts
```bash
GET /api/hosts
```

Response:
```json
{
  "hosts": ["host_6", "host_7", "host_104"],
  "count": 3
}
```

#### Query Hosts (Filter by ANY Field)
```bash
GET /api/hosts/query
```

**Query by any configuration field from static or dynamic config. Supports multiple filters.**

Examples:
```bash
# Query by dynamic status (real-time check)
curl "http://172.16.10.6:8899/api/hosts/query?power_status=on"

# Query by static configuration
curl "http://172.16.10.6:8899/api/hosts/query?user=sqa"
curl "http://172.16.10.6:8899/api/hosts/query?ip=172.16.10.6"
curl "http://172.16.10.6:8899/api/hosts/query?pdu_port=2"

# Multiple filters (AND logic)
curl "http://172.16.10.6:8899/api/hosts/query?power_status=on&user=sqa"
curl "http://172.16.10.6:8899/api/hosts/query?pdu_port=2&ip=172.16.10.6"
```

Response:
```json
{
  "hosts": ["host_6", "host_7"],
  "count": 2,
  "filters": {
    "power_status": "on",
    "user": "sqa"
  }
}
```

#### Get Host Full Configuration
```bash
GET /api/hosts/{host_id}
```

**Note**: Dynamic configuration (power_status) is checked in real-time via SSH port connectivity.

Response:
```json
{
  "id": "host_6",
  "static": {
    "id": "host_6",
    "ip": "172.16.10.6",
    "user": "sqa",
    "password": "qwer1234!",
    "pdu_port": "2"
  },
  "dynamic": {
    "power_status": "on"
  }
}
```

#### Get Host Static Configuration
```bash
GET /api/hosts/{host_id}/static
```

#### Get Host Dynamic Configuration
```bash
GET /api/hosts/{host_id}/dynamic
```

**Real-time check**: This endpoint checks SSH port (22) connectivity and updates status before returning.

Response:
```json
{
  "power_status": "on"
}
```

#### Update Host Static Configuration
```bash
PUT /api/hosts/{host_id}/static
Content-Type: application/json
```

**Supports two formats:**

Format 1 - Nested (recommended):
```json
{
  "config": {
    "user": "new-user",
    "ip": "172.16.10.50"
  }
}
```

Format 2 - Direct:
```json
{
  "user": "new-user",
  "ip": "172.16.10.50"
}
```

Response:
```json
{
  "message": "Host 'host_6' static config updated successfully"
}
```

#### Create New Host
```bash
POST /api/hosts
Content-Type: application/json
```

**Request body (flat dictionary with host_id included):**
```json
{
  "host_id": "host_10",
  "ip": "172.16.10.10",
  "user": "admin",
  "password": "admin123",
  "pdu_port": "5"
}
```

Response (201 Created):
```json
{
  "message": "Host 'host_10' created successfully",
  "host_id": "host_10"
}
```

Error (409 Conflict - if host already exists):
```json
{
  "detail": "Host 'host_10' already exists"
}
```

#### Delete Host
```bash
DELETE /api/hosts/{host_id}
```

Response (200 OK):
```json
{
  "message": "Host 'host_10' deleted successfully"
}
```

Error (404 Not Found):
```json
{
  "detail": "Host 'host_10' not found"
}
```
```

## Example Usage with curl

```bash
# List all boards
curl http://172.16.10.6:8899/api/boards

# Get specific board with real-time status
curl http://172.16.10.6:8899/api/boards/evk_2

# Query boards by power status
curl "http://172.16.10.6:8899/api/boards/query?power_status=off"

# Query boards by multiple filters
curl "http://172.16.10.6:8899/api/boards/query?power_status=off&pdu_port=8"

# Query boards by is_used status (boolean)
curl "http://172.16.10.6:8899/api/boards/query?is_used=false"

# Get board dynamic config (real-time check)
curl http://172.16.10.6:8899/api/boards/evk_2/dynamic

# Create new board (flat dictionary format)
curl -X POST http://172.16.10.6:8899/api/boards \
  -H "Content-Type: application/json" \
  -d '{
    "board_id": "evk_50",
    "pdu_port": "10",
    "dram": "3200",
    "console_cpu": "new_console",
    "protocol": "usb",
    "rasp_ip": "172.16.20.100",
    "rasp_user": "pi",
    "rasp_password": "password",
    "rasp_power_port": 8000,
    "rasp_port_cpu": 7010
  }'

# Update board static config
curl -X PUT http://172.16.10.6:8899/api/boards/evk_2/static \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "pdu_port": "9",
      "rasp_ip": "172.16.20.99"
    }
  }'

# Delete board
curl -X DELETE http://172.16.10.6:8899/api/boards/evk_50

# Create new host (flat dictionary format)
curl -X POST http://172.16.10.6:8899/api/hosts \
  -H "Content-Type: application/json" \
  -d '{
    "host_id": "host_10",
    "ip": "172.16.10.10",
    "user": "admin",
    "password": "admin123",
    "pdu_port": "5"
  }'

# Query hosts by power status (real-time check)
curl "http://172.16.10.6:8899/api/hosts/query?power_status=on"

# Query hosts by user
curl "http://172.16.10.6:8899/api/hosts/query?user=sqa"

# Delete host
curl -X DELETE http://172.16.10.6:8899/api/hosts/host_10
```

## Example Usage with Python

```python
import httpx

# Get board configuration with real-time status
response = httpx.get("http://172.16.10.6:8899/api/boards/evk_2")
board_config = response.json()
print(f"Board config: {board_config}")
print(f"Power status: {board_config['dynamic']['power_status']}")

# Query boards that are off
response = httpx.get("http://172.16.10.6:8899/api/boards/query?power_status=off")
offline_boards = response.json()
print(f"Offline boards: {offline_boards['boards']}")

# Query boards that are available (not in use)
response = httpx.get("http://172.16.10.6:8899/api/boards/query?is_used=false")
available_boards = response.json()
print(f"Available boards: {available_boards['boards']}")

# Create new board (flat dictionary format)
response = httpx.post(
    "http://172.16.10.6:8899/api/boards",
    json={
        "board_id": "evk_50",
        "pdu_port": "10",
        "dram": "3200",
        "console_cpu": "new_console",
        "protocol": "usb",
        "rasp_ip": "172.16.20.100",
        "rasp_user": "pi",
        "rasp_password": "password",
        "rasp_power_port": 8000,
        "rasp_port_cpu": 7010
    }
)
print(response.json())

# Update board static configuration
response = httpx.put(
    "http://172.16.10.6:8899/api/boards/evk_2/static",
    json={"config": {"pdu_port": "9", "rasp_ip": "172.16.20.99"}}
)
print(response.json())

# Delete board
response = httpx.delete("http://172.16.10.6:8899/api/boards/evk_50")
print(response.json())

# Create new host (flat dictionary format)
response = httpx.post(
    "http://172.16.10.6:8899/api/hosts",
    json={
        "host_id": "host_10",
        "ip": "172.16.10.10",
        "user": "admin",
        "password": "admin123",
        "pdu_port": "5"
    }
)
print(response.json())

# Get host dynamic configuration (real-time SSH check)
response = httpx.get("http://172.16.10.6:8899/api/hosts/host_6/dynamic")
dynamic_config = response.json()
print(f"Host power status: {dynamic_config['power_status']}")

# Query online hosts
response = httpx.get("http://172.16.10.6:8899/api/hosts/query?power_status=on")
online_hosts = response.json()
print(f"Online hosts: {online_hosts['hosts']}")

# Delete host
response = httpx.delete("http://172.16.10.6:8899/api/hosts/host_10")
print(response.json())
```

## Configuration Files

### Board Configuration
Individual board JSON files in `dut_configs/boards/`:
- `evk_2.json`
- `evk_3.json`
- `evk_22.json`
- etc.

Example board config (`evk_2.json`):
```json
{
  "board_id": "evk_2",
  "pdu_port": "8",
  "dram": "3200",
  "console_cpu": "yic41_cpu",
  "console_rt_cpu": "yic41_cpu_rt640",
  "console_m7": "yic41_safe_m7",
  "console_rt_m7": "yic41_safe_rt640",
  "protocol": "usb",
  "rasp_ip": "172.16.20.99",
  "rasp_user": "pi",
  "rasp_password": "12345678",
  "rasp_power_port": 8000,
  "rasp_port_cpu": 7000,
  "rasp_port_rt_cpu": 7001,
  "rasp_port_m7": 7002,
  "rasp_port_rt_m7": 7003
}
```

### Host Configuration
Individual host JSON files in `dut_configs/hosts/`:
- `host_6.json`
- `host_7.json`
- `host_104.json`
- etc.

Example host config (`host_6.json`):
```json
{
  "host_id": "host_6",
  "ip": "172.16.10.6",
  "user": "sqa",
  "password": "qwer1234!",
  "pdu_port": "2"
}
```
## Architecture

### Static Configuration
- Loaded from individual JSON files at startup
- Can be updated via API (PUT endpoints)
- Changes are persisted back to individual JSON files
- Source: 
  - Boards: `dut_configs/boards/*.json` (one file per board)
  - Hosts: `dut_configs/hosts/*.json` (one file per host)

### Dynamic Configuration
- **Real-time runtime configuration** checked on every request
- **NOT persisted to disk** - reflects current device status
- **Boards**: 
  - `power_status`: Determined by telnet connectivity to Raspberry Pi (`rasp_ip:rasp_port_cpu`)
  - `is_used`: Determined by data activity on telnet connection
- **Hosts**: 
  - `power_status`: Determined by SSH port (22) connectivity check
- Automatically checked when:
  - Getting full configuration (`GET /api/{boards|hosts}/{id}`)
  - Getting dynamic configuration (`GET /api/{boards|hosts}/{id}/dynamic`)
  - Querying with filters (`GET /api/{boards|hosts}/query`)

### Query System
- **Universal filtering**: Query by ANY field from static or dynamic configuration
- **Type-aware comparison**:
  - Booleans: `is_used=false` or `is_used=true` (case-insensitive)
  - Numbers: Automatic numeric comparison for ports, IDs, etc.
  - Strings: Exact string matching (case-sensitive)
- **Multiple filters**: All filters use AND logic (all must match)
- **Real-time status**: Dynamic fields are checked in real-time before filtering

## Thread Safety

All operations are thread-safe using Python's `Lock` mechanism. Multiple concurrent API requests can safely access and modify DUT configurations without race conditions.

## Key Features Summary

✅ **Real-time Status Monitoring**
- Board power/usage checked via telnet to Raspberry Pi
- Host reachability checked via SSH port connectivity

✅ **Flexible Querying**
- Query by any configuration field
- Support for boolean, numeric, and string types
- Multiple filter support with AND logic

✅ **Persistent Configuration**
- Individual JSON files for each DUT
- Automatic persistence on updates
- Easy manual configuration editing

✅ **RESTful API**
- Organized endpoints with Swagger UI
- Comprehensive documentation
- Multiple input formats supported

✅ **Production Ready**
- Thread-safe operations
- Error handling
- Type-aware comparisons
