# Test Manager

A comprehensive test management system that integrates with Codebeamer, JIRA, and the Pollux test execution framework. This FastAPI-based service provides REST endpoints for managing test cases, test runs, and device access.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Configuration](#configuration)
  - [Environment Variables](#environment-variables)
  - [Setup](#setup)
- [Running the Application](#running-the-application)
  - [Local Development](#local-development)
  - [Docker](#docker)
- [Project Structure](#project-structure)
- [API Components](#api-components)
- [Testing](#testing)

## Overview

Test Manager provides:
- **Codebeamer Integration**: Manage test cases, test runs, and tracker interactions
- **JIRA Integration**: Create and manage issues from test results
- **Device Under Test (DUT) Access**: Interact with test boards and hosts via REST API
- **Pollux Test Execution**: Execute and manage Pollux-based test suites
- **Web UI Support**: Manage test execution through web interface

## Architecture

```
FastAPI Application
├── Codebeamer API Integration (CB)
├── JIRA Integration
├── Device Under Test (DUT) API
├── Pollux Test Executor
└── Configuration & Utilities
```

## Prerequisites

- **Python 3.8+**
- **Codebeamer**: Access to Codebeamer instance with valid credentials
- **JIRA**: Access to JIRA instance with API token
- **DUT Server**: Access to Device Under Test API server
- **Pollux**: Pollux test framework installation
- **pip**: Python package manager
- **Docker** (optional): For containerized deployment

### Required Python Packages

See [docker/requirements.txt](docker/requirements.txt) for a complete list. Main dependencies:
- `fastapi`: Web framework
- `uvicorn`: ASGI server
- `requests`: HTTP client for external APIs
- `pytest`: Testing framework (optional)

## Configuration

### Environment Variables

The application uses environment variables for configuration. These can be set directly in your shell or in a `.env` file.

#### Codebeamer Configuration
```bash
CODEBEAMER_BASE_URL            # Default: http://192.128.1.100:8080/cb/api/v3
CODEBEAMER_USERNAME            # Default: SQEngineer
CODEBEAMER_PASSWORD            # Default: qwer1234!
CODEBEAMER_TIMEOUT             # Default: 30 (seconds)
CODEBEAMER_RETRY_ATTEMPTS      # Default: 5
CB_SQA_TRACKER_ID              # Default: 238730
CB_TEST_SET_TRACKER_ID         # Default: 238839
CB_TEST_RUN_TRACKER_ID         # Default: 238885
```

#### DUT (Device Under Test) Configuration
```bash
DUT_BASE_URL                   # Default: http://192.128.10.230:8899
DUT_BOARDS_PATH                # Default: /api/boards
DUT_HOSTS_PATH                 # Default: /api/hosts
DUT_TIMEOUT                    # Default: 10 (seconds)
```

#### Pollux Configuration
```bash
POLLUX_PATH                    # Path to Pollux test framework
POLLUX_USERNAME                # Default: current user
POLLUX_PASSWORD                # Default: qwer1234!
POLLUX_LOG_DIR                 # Default: logs
POLLUX_OUTPUT_DIR              # Default: web_ui_output
POLLUX_RUN_TIMEOUT             # Default: 40000 (milliseconds)
POLLUX_DEFAULT_COMMAND         # Default: python -m pytest -v -s test_suites/n1_a0/
```

#### JIRA Configuration
```bash
JIRA_AUTH_JSON                 # Path to jira_auth.json (default: api/jira/jira_auth.json)
JIRA_URL                       # Default: https://bos-semi.atlassian.net
JIRA_EMAIL                     # Email for JIRA authentication
JIRA_API_TOKEN                 # API token for JIRA authentication
```

#### FastAPI Server Configuration
```bash
API_HOST                       # Default: 0.0.0.0
API_PORT                       # Default: 8082
SERVER_IP                      # Default: auto-detected
```

### Setup

#### 1. Initial Setup

Run the setup script to configure the environment:

```bash
./set-up-test-manager.sh
```

This script will:
- Prompt for configuration values
- Create `docker/.env` file with your settings
- Validate Pollux repository

#### 2. Configure JIRA (Optional)

If using JIRA integration, create `api/jira/jira_auth.json`:

```json
{
  "jira_url": "https://bos-semi.atlassian.net",
  "email": "your-email@example.com",
  "api_token": "your-jira-api-token"
}
```

Or set environment variables:
```bash
export JIRA_URL="https://bos-semi.atlassian.net"
export JIRA_EMAIL="your-email@example.com"
export JIRA_API_TOKEN="your-jira-api-token"
```

#### 3. Install Dependencies

```bash
pip install -r docker/requirements.txt
```

## Running the Application

### Local Development

#### Start the Server

```bash
./run.sh [host] [port]
```

Examples:
```bash
./run.sh                      # Runs on 0.0.0.0:8082
./run.sh localhost 8000       # Runs on localhost:8000
./run.sh 127.0.0.1 5000       # Runs on 127.0.0.1:5000
```

The server will start and display:
```
INFO:     Uvicorn running on http://0.0.0.0:8082
```

#### Access the API

- **API Docs**: http://localhost:8082/docs
- **ReDoc**: http://localhost:8082/redoc
- **API Base**: http://localhost:8082

### Docker

#### Build the Image

```bash
docker-compose -f docker/docker-compose.yml build
```

#### Start the Service

```bash
docker-compose -f docker/docker-compose.yml up -d
```

#### Check Service Status

```bash
docker-compose -f docker/docker-compose.yml logs -f
```

#### Stop the Service

```bash
docker-compose -f docker/docker-compose.yml down
```

## Project Structure

```
test-manager/
├── api/                              # API components
│   ├── codebeamer/                   # Codebeamer integration
│   │   ├── codebeamer.py             # Core Codebeamer client
│   │   ├── endpoint.py               # REST endpoints
│   │   ├── helper.py                 # Helper utilities
│   │   └── README.md                 # Codebeamer documentation
│   ├── dut/                          # Device Under Test
│   │   ├── dut.py                    # DUT client (boards, hosts)
│   │   ├── endpoint.py               # REST endpoints
│   │   ├── helper.py                 # Helper utilities
│   │   └── README.md                 # DUT documentation
│   ├── jira/                         # JIRA integration
│   │   ├── jira.py                   # JIRA client
│   │   ├── endpoints.py              # REST endpoints
│   │   ├── jira_auth.json            # JIRA credentials
│   │   └── README.md                 # JIRA documentation
│   ├── pollux/                       # Pollux test executor
│   │   ├── pollux_executor.py        # Test execution engine
│   │   ├── endpoint.py               # REST endpoints
│   │   ├── helper.py                 # Helper utilities
│   │   └── README.md                 # Pollux documentation
│   ├── utils/                        # Shared utilities
│   │   ├── utils.py                  # General utilities
│   │   ├── _util_upload_generate_result_map.py
│   │   └── README.md                 # Utils documentation
│   ├── utils.py                      # API-wide utilities (async/sync call wrapper)
│   └── README.md                     # API documentation
├── config/                           # Configuration
│   ├── config.py                     # Configuration class
│   └── README.md                     # Config documentation
├── docker/                           # Docker setup
│   ├── Dockerfile                    # Docker image definition
│   ├── docker-compose.yml            # Docker Compose config
│   ├── requirements.txt              # Python dependencies
│   ├── setup.sh                      # Docker setup script
│   └── test-manager.service          # Systemd service file
├── logs/                             # Application logs
├── PolluxTestManager/                # Pollux test framework
├── web_ui_output/                    # Web UI output files
├── execute.py                        # FastAPI application entry point
├── run.sh                            # Local development startup
├── set-up-test-manager.sh            # Interactive setup script
├── clean_log.sh                      # Clean log files
└── README.md                         # This file
```

## API Components

### 1. [Codebeamer](api/codebeamer/README.md)

Manages test cases, test runs, and tracker interactions in Codebeamer.

**Key Features:**
- Create and update test cases
- Manage test runs and results
- Query tracker items and documents

### 2. [DUT (Device Under Test)](api/dut/README.md)

Provides access to test boards and hosts.

**Key Features:**
- Query available boards and hosts
- Monitor power status
- Host information retrieval

### 3. [JIRA](api/jira/README.md)

Integration with JIRA for issue tracking and management.

**Key Features:**
- Create issues from test results
- Query and update existing issues
- Automatic issue prefixing

### 4. [Pollux](api/pollux/README.md)

Executes and manages Pollux-based test suites.

**Key Features:**
- Start test execution
- Monitor running tests
- Retrieve test results
- Handle WebUI output

### 5. [Utils](api/utils/README.md)

Shared utilities across API components.

**Key Features:**
- Async/sync function invocation
- Result mapping and database operations
- Test result uploads

## Testing

### Run Tests Locally

```bash
pytest PolluxTestManager/pollux/test_suites/ -v
```

### Run Specific Test Suite

```bash
pytest PolluxTestManager/pollux/test_suites/n1_a0/ -v -s
```

### Generate Test Report

Reports are generated in the `web_ui_output/` directory after test execution.

## Troubleshooting

### Connection Issues

1. Verify environment variables are set correctly
2. Check network connectivity to external services:
   ```bash
   curl http://192.128.1.100:8080/cb/api/v3/status
   curl http://192.128.10.230:8899/api/boards
   ```

### Authentication Errors

1. Verify Codebeamer credentials in environment variables
2. Check JIRA auth JSON file exists and contains valid token
3. Ensure Pollux credentials are correct

### Test Execution Issues

1. Verify Pollux path is correctly configured
2. Check log files in `logs/` directory
3. Ensure test environment dependencies are installed

## Support

For issues or questions:
1. Check log files in the `logs/` directory
2. Review specific component READMEs in `api/` subdirectories
3. Consult Codebeamer and Pollux documentation

## License

Proprietary - BOS Semi
