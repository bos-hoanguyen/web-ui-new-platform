# API Components

This directory contains all REST API components integrated into the Test Manager FastAPI application.

## Overview

The `api/` directory is organized by integration: Codebeamer, JIRA, Device Under Test (DUT), and Pollux test execution. Each component provides both client libraries and REST endpoints.

## Directory Structure

```
api/
├── codebeamer/       # Codebeamer test case management
├── dut/              # Device Under Test API integration
├── jira/             # JIRA issue tracking integration
├── pollux/           # Pollux test execution framework
├── utils/            # Shared utilities
├── utils.py          # API-wide async/sync utilities
└── __init__.py       # Package initialization
```

## Component Overview

### 1. **Codebeamer** (`codebeamer/`)
REST API integration for Codebeamer test case management.

- **Endpoints**: Test case CRUD, test run management, tracker queries
- **Dependencies**: Codebeamer API credentials, network access
- See [codebeamer/README.md](codebeamer/README.md) for details

### 2. **DUT** (`dut/`)
Device Under Test API for board and host management.

- **Endpoints**: Board/host queries, power status, dynamic information
- **Dependencies**: DUT API server, network access
- See [dut/README.md](dut/README.md) for details

### 3. **JIRA** (`jira/`)
JIRA REST API integration for issue tracking.

- **Endpoints**: Issue creation, querying, updating
- **Dependencies**: JIRA credentials, network access
- See [jira/README.md](jira/README.md) for details

### 4. **Pollux** (`pollux/`)
Pollux test execution framework integration.

- **Endpoints**: Start/stop tests, query results, manage test execution
- **Dependencies**: Pollux installation, test configuration
- See [pollux/README.md](pollux/README.md) for details

### 5. **Utils** (`utils/`)
Shared utility functions and result mapping.

- **Functions**: Result database operations, test case mapping
- **Dependencies**: MongoDB (for result storage)
- See [utils/README.md](utils/README.md) for details

## Usage

### Accessing API Endpoints

All endpoints are integrated into the main FastAPI application. Start the server:

```bash
./run.sh
```

Then access:
- **API Documentation**: http://localhost:8082/docs
- **ReDoc**: http://localhost:8082/redoc

### Typical Workflow

1. **Query Test Cases** (Codebeamer)
   ```bash
   GET /codebeamer/cases?tracker_id=238730
   ```

2. **Create Test Run** (Codebeamer)
   ```bash
   POST /codebeamer/runs
   ```

3. **Check Board Status** (DUT)
   ```bash
   GET /dut/boards
   ```

4. **Execute Tests** (Pollux)
   ```bash
   POST /pollux/run
   ```

5. **Report Results** (JIRA)
   ```bash
   POST /jira/issues
   ```

## Configuration

All components use centralized configuration from [`../config/config.py`](../config/config.py). Key settings:

### Codebeamer
```python
CODEBEAMER_BASE_URL       # API endpoint
CODEBEAMER_USERNAME       # Auth username
CODEBEAMER_PASSWORD       # Auth password
CODEBEAMER_TIMEOUT        # Request timeout (seconds)
CODEBEAMER_RETRY_ATTEMPTS # Retry on failure
```

### DUT
```python
DUT_BASE_URL              # API endpoint
DUT_BOARDS_PATH           # Boards endpoint
DUT_HOSTS_PATH            # Hosts endpoint
DUT_TIMEOUT               # Request timeout (seconds)
```

### JIRA
```python
JIRA_AUTH_JSON            # Path to credentials file
JIRA_URL                  # JIRA instance URL
JIRA_EMAIL                # Auth email
JIRA_API_TOKEN            # Auth token
```

### Pollux
```python
POLLUX_PATH               # Pollux installation path
POLLUX_USERNAME           # SSH/system username
POLLUX_PASSWORD           # SSH/system password
POLLUX_LOG_DIR            # Logs output directory
POLLUX_TIMEOUT            # Execution timeout (ms)
```

## Utilities

### `utils.py` - Shared API Utilities

Provides helpers for calling both async and sync functions from async contexts:

```python
from api.utils import call

# Use in async endpoints
result = await call(sync_function, arg1, arg2)
result = await call(async_function, arg1, arg2)
```

## Error Handling

All components follow consistent error handling:

- **DutTimeoutError**: Returns HTTP 504 (Gateway Timeout)
- **DutRequestError**: Returns HTTP 503 (Service Unavailable)
- **CodebeamerError**: Returns HTTP 500 with error details
- **JiraError**: Returns HTTP 500 with error details

## Development

### Adding a New Component

1. Create new directory under `api/`
2. Implement client class (e.g., `MyServiceAPI`)
3. Create endpoints file (`endpoint.py`)
4. Add router to `execute.py`
5. Create README documentation
6. Update this file

Example structure:
```
api/myservice/
├── __init__.py      # Export main classes
├── myservice.py     # Client implementation
├── endpoint.py      # REST endpoints
├── helper.py        # Helper functions
└── README.md        # Documentation
```

### Testing Components

Run component-specific tests:

```bash
# Test all API components
pytest api/ -v

# Test specific component
pytest api/codebeamer/ -v

# Test with coverage
pytest api/ --cov=api/
```

## Performance Considerations

- **Request Limiting**: Codebeamer uses semaphore (max 3 concurrent)
- **Timeouts**: All external API calls have configured timeouts
- **Retries**: Failed requests are retried with exponential backoff
- **Async**: FastAPI endpoints are async for efficient I/O

## Deployment

### Docker

All components are packaged in Docker for consistent deployment:

```bash
docker-compose -f docker/docker-compose.yml up
```

### Systemd Service

Install as system service:

```bash
sudo cp docker/test-manager.service /etc/systemd/system/
sudo systemctl enable test-manager
sudo systemctl start test-manager
```

## Troubleshooting

### Common Issues

1. **Connection Refused**
   - Verify servers are running
   - Check network connectivity
   - Verify environment variables

2. **Authentication Failed**
   - Check credentials in config/environment
   - Verify tokens haven't expired
   - Ensure correct base URLs

3. **Timeout Errors**
   - Increase timeout settings
   - Check server load
   - Verify network quality

### Debug Logging

Enable debug logging:

```bash
export LOG_LEVEL=DEBUG
./run.sh
```

Check logs in `logs/` directory for component-specific issues.

## Related Documentation

- [Main README](../README.md) - Project overview and setup
- [Codebeamer Component](codebeamer/README.md)
- [DUT Component](dut/README.md)
- [JIRA Component](jira/README.md)
- [Pollux Component](pollux/README.md)
- [Utils Component](utils/README.md)
