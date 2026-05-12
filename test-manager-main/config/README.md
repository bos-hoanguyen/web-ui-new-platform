# Configuration Reference

The service configuration lives in `config/config.py`.

## Overview

`Config` is a static configuration object that reads values from environment variables and falls back to hard-coded defaults.

The package exports:

| Name | Meaning |
|---|---|
| `Config` | Configuration class |
| `config` | Shared `Config()` instance used across the service |

## Main settings

### Codebeamer

| Setting | Purpose |
|---|---|
| `codebeamer_base_url` | Base URL for the Codebeamer v3 API |
| `codebeamer_username` | Codebeamer username |
| `codebeamer_password` | Codebeamer password |
| `codebeamer_timeout` | Request timeout in seconds |
| `codebeamer_retry_attempts` | Retry count used by the Web UI helper module |
| `CB_SQA_TRACKER_ID` | Default SQA test case tracker |
| `CB_TEST_SET_TRACKER_ID` | Default test set tracker |

### DUT

| Setting | Purpose |
|---|---|
| `dut_base_url` | DUT API base URL |
| `dut_boards_path` | Boards endpoint path |
| `dut_hosts_path` | Hosts endpoint path |
| `dut_timeout` | DUT request timeout |

### Pollux

| Setting | Purpose |
|---|---|
| `pollux_path` | Path to the Pollux repository |
| `pollux_log_dir` | Directory for Pollux logs |
| `pollux_output_dir` | Directory containing Web UI output JSON files |
| `pollux_default_command` | Default Pollux command template |
| `pollux_placeholders` | Placeholder variants recognized by the configuration |

### FastAPI

| Setting | Purpose |
|---|---|
| `api_host` | Host for the FastAPI server |
| `api_port` | Port for the FastAPI server |
| `api_server_ip` | Server IP metadata |
| `api_title` | OpenAPI title |
| `api_description` | OpenAPI description |

## Authentication helper

`config.get_auth_headers()` returns the default Codebeamer request headers and `HTTPBasicAuth` object used by the Codebeamer modules.

## Environment override model

Every setting in `Config` can be overridden by environment variables at runtime. The repository defaults are suitable for development only.