# Pollux Component

REST API integration for executing and managing Pollux-based test suites. This component provides interfaces to start test execution, monitor progress, retrieve results, and manage WebUI output.

## Overview

The Pollux component enables:
- Start test execution with custom parameters
- Monitor running test processes
- Retrieve and parse test results
- Manage WebUI output generation
- Handle test result uploads
- Support for cancellation and timeout management

## Architecture

```
pollux/
├── pollux_executor.py   # Test executor implementation
├── endpoint.py          # REST endpoint definitions
├── helper.py            # Helper functions and utilities
└── README.md            # This file
```

### Key Classes

#### `PolluxExecutor`
Main class for executing Pollux test suites.

```python
from api.pollux.pollux_executor import PolluxExecutor

executor = PolluxExecutor()

# Start test execution
result = executor.run_tests(
    test_cases=["tc_001", "tc_002"],
    command="python -m pytest -v test_suites/n1_a0/"
)

# Monitor execution
status = executor.get_execution_status(process_id)

# Cancel execution
executor.cancel_execution(process_id)
```

## Configuration

### Environment Variables

```bash
# Pollux Framework Configuration
export POLLUX_PATH="/path/to/pollux"
export POLLUX_USERNAME="current_user"
export POLLUX_PASSWORD="qwer1234!"
export POLLUX_LOG_DIR="logs"
export POLLUX_OUTPUT_DIR="web_ui_output"
export POLLUX_RUN_TIMEOUT="40000"
export POLLUX_DEFAULT_COMMAND="python -m pytest -v test_suites/n1_a0/"
```

### Configuration Reference

From `config/config.py`:

```python
pollux_path                 # Default: PolluxTestManager/pollux
pollux_username             # Default: current user
pollux_password             # Default: qwer1234!
pollux_log_dir              # Default: logs
pollux_output_dir           # Default: web_ui_output
pollux_run_timeout          # Default: 40000 (milliseconds)
pollux_default_command      # Default: python -m pytest -v test_suites/n1_a0/
pollux_placeholders         # Template variables
pollux_usb_console_keys     # USB console identifiers
```

## REST Endpoints

### Test Execution Endpoints

#### Start Test Execution
```bash
POST /pollux/run
```

Start a new test execution with specified test cases or command.

**Request Body Options:**

Option 1: With test case IDs
```json
{
  "test_case_ids": ["TC-001", "TC-002", "TC-003"],
  "command_template": "python -m pytest -v test_suites/n1_a0/ --cb-ids={TC_IDS}"
}
```

Option 2: With custom command
```json
{
  "command": "python -m pytest -v test_suites/n1_a0/ -k 'test_feature'"
}
```

**Response:**
```json
{
  "process_id": 12345,
  "test_run_id": 67890,
  "status": "running",
  "command": "python -m pytest -v test_suites/n1_a0/",
  "start_time": "2024-04-08T10:00:00Z"
}
```

#### Get Execution Status
```bash
GET /pollux/run/{process_id}
```

Get the status and details of a running or completed test execution.

**Response:**
```json
{
  "process_id": 12345,
  "status": "completed",
  "exit_code": 0,
  "duration": 3600,
  "passed": 15,
  "failed": 0,
  "skipped": 2,
  "log_file": "logs/test_run_12345.log",
  "webui_output": "web_ui_output/report_12345.html"
}
```

#### List Running Executions
```bash
GET /pollux/runs
```

Get list of all running and recently completed test executions.

**Response:**
```json
{
  "running": [
    {
      "process_id": 12345,
      "test_run_id": 67890,
      "status": "running",
      "command": "python -m pytest ...",
      "elapsed": 1800
    }
  ],
  "recent": [
    {
      "process_id": 12340,
      "test_run_id": 67885,
      "status": "completed",
      "exit_code": 0,
      "duration": 3600
    }
  ]
}
```

### Test Result Endpoints

#### Get Test Results
```bash
GET /pollux/run/{process_id}/results
```

Retrieve parsed test results from a completed execution.

**Response:**
```json
{
  "process_id": 12345,
  "test_cases": [
    {
      "name": "test_feature_a",
      "status": "passed",
      "duration": 10.5
    },
    {
      "name": "test_feature_b",
      "status": "failed",
      "duration": 5.2,
      "error": "AssertionError: expected True"
    }
  ],
  "summary": {
    "total": 17,
    "passed": 15,
    "failed": 1,
    "skipped": 1
  }
}
```

#### Get WebUI Report
```bash
GET /pollux/run/{process_id}/report
```

Retrieve WebUI generated test report.

**Response:**
```json
{
  "process_id": 12345,
  "report_url": "web_ui_output/report_12345.html",
  "report_content": "<html>...</html>"
}
```

### Process Control Endpoints

#### Cancel Execution
```bash
DELETE /pollux/run/{process_id}
```

Cancel a running test execution.

**Response:**
```json
{
  "process_id": 12345,
  "status": "cancelled",
  "message": "Test execution cancelled successfully"
}
```

#### Get Execution Logs
```bash
GET /pollux/run/{process_id}/logs
```

Retrieve logs from a test execution.

**Response:**
```json
{
  "process_id": 12345,
  "log_content": "...",
  "log_file": "logs/test_run_12345.log"
}
```

## Usage Examples

### Client Library Usage

```python
from api.pollux.pollux_executor import PolluxExecutor

executor = PolluxExecutor()

# ─── Start Execution ───

# With test case IDs
result = executor.run_tests(
    test_case_ids=["TC-001", "TC-002"],
    command_template="python -m pytest -v test_suites/ --cb-ids={TC_IDS}"
)
print(f"Process ID: {result['process_id']}")
print(f"Test Run ID: {result['test_run_id']}")

# With custom command
result = executor.run_tests(
    command="python -m pytest -v test_suites/n1_a0/ -m critical"
)

# ─── Monitor Execution ───

# Get status
status = executor.get_execution_status(process_id=result['process_id'])
print(f"Status: {status['status']}")
print(f"Passed: {status['passed']}, Failed: {status['failed']}")

# Get detailed results
results = executor.get_test_results(process_id=result['process_id'])
for test_case in results['test_cases']:
    print(f"{test_case['name']}: {test_case['status']}")

# ─── Get Output ───

# Get WebUI report
report = executor.get_webui_report(process_id=result['process_id'])
print(f"Report URL: {report['report_url']}")

# Get execution logs
logs = executor.get_execution_logs(process_id=result['process_id'])
print(logs['log_content'][:500])  # First 500 chars

# ─── Manage Execution ───

# Cancel running tests
executor.cancel_execution(process_id=result['process_id'])

# List running executions
running = executor.get_running_executions()
for exec_info in running:
    print(f"Process {exec_info['process_id']}: {exec_info['status']}")
```

### REST API Usage

```bash
# Start test execution with test case IDs
curl -X POST http://localhost:8082/pollux/run \
  -H "Content-Type: application/json" \
  -d '{
    "test_case_ids": ["TC-001", "TC-002"],
    "command_template": "python -m pytest -v --cb-ids={TC_IDS}"
  }'

# Get execution status
curl http://localhost:8082/pollux/run/12345

# List running tests
curl http://localhost:8082/pollux/runs

# Get test results
curl http://localhost:8082/pollux/run/12345/results

# Get WebUI report
curl http://localhost:8082/pollux/run/12345/report

# Get execution logs
curl http://localhost:8082/pollux/run/12345/logs

# Cancel execution
curl -X DELETE http://localhost:8082/pollux/run/12345
```

## Helper Functions

### `helper.py` Utilities

**Common operations:**

```python
from api.pollux.helper import (
    check_pollux_repo,
    build_argument_parser,
    ParsingWebUIJson,
    _resolve_log_dir,
    _get_log_file,
    _write_process_id_into_json,
    _write_test_run_id_into_json
)

# Validate Pollux repository
check_pollux_repo(pollux_path="/path/to/pollux")

# Parse command-line arguments
parser = build_argument_parser()
args = parser.parse_args()

# Parse WebUI JSON output
webui_parser = ParsingWebUIJson()
results = webui_parser.parse("web_ui_output/results.json")

# Manage log files
log_dir = _resolve_log_dir("logs")
log_file = _get_log_file(process_id=12345)

# Store execution info
_write_process_id_into_json(12345)
_write_test_run_id_into_json(67890)
```

## Test Case Parameter Substitution

The component supports template variables in commands:

### Placeholders

- `{TC_IDS}`: Comma-separated test case IDs
- `{TC_ID}`: Single test case ID
- `{TEST_CASE_IDS}`: Alternative format for IDs
- `{TC_ID parsing}`: Special parsing format

### Examples

```python
# Template with {TC_IDS}
command = "python -m pytest -v test_suites/n1_a0/ --cb-ids={TC_IDS}"
test_cases = ["TC-001", "TC-002", "TC-003"]
# Becomes: python -m pytest -v test_suites/n1_a0/ --cb-ids=TC-001,TC-002,TC-003

# Execute with substitution
executor.run_tests(
    test_case_ids=test_cases,
    command_template=command
)
```

## Output Management

### Log Files

Test logs are stored in the configured log directory:

```bash
logs/
├── test_run_12345.log
├── test_run_12346.log
└── ...
```

### WebUI Output

WebUI-generated reports are stored in the output directory:

```bash
web_ui_output/
├── report_12345.html
├── assets/
├── styles/
└── ...
```

### Accessing Output

```bash
# Get paths
log_file = executor.get_log_file_path(process_id)
report_file = executor.get_report_path(process_id)

# Read content
with open(log_file, 'r') as f:
    logs = f.read()

# Serve via HTTP
executor.get_webui_report(process_id)  # Returns HTTP-accessible path
```

## Result Database

Results can be stored in MongoDB for analysis:

```python
from api.utils._util_upload_generate_result_map import (
    _util_generate_testcase_result_map,
    URI as RESULT_DB_URI,
    DB_NAME as RESULT_DB_NAME
)

# Generate result mapping
result_map = _util_generate_testcase_result_map(
    test_results=test_results,
    test_run_id=67890
)

# Store in database
# (automatic if configured)
```

## Error Handling

HTTP Status Codes:
- **200**: Success
- **202**: Accepted (async operation)
- **400**: Invalid request
- **404**: Process/test run not found
- **500**: Server error
- **503**: Service unavailable

### Common Issues

1. **Pollux Not Found**
   - Verify `POLLUX_PATH` is correct
   - Check Pollux installation is complete
   - Ensure Python environment is set up

2. **Timeout Errors**
   - Increase `POLLUX_RUN_TIMEOUT`
   - Check system resources (CPU, memory)
   - Verify network connectivity

3. **Command Issues**
   - Verify `POLLUX_DEFAULT_COMMAND` is correct
   - Check test case syntax
   - Ensure pytest is installed

## Debugging

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("api.pollux")
```

### Verify Pollux Installation

```bash
# Check Pollux path
echo $POLLUX_PATH
ls -la $POLLUX_PATH

# Test Pollux command
cd $POLLUX_PATH
python -m pytest --version

# Run single test
python -m pytest -v test_suites/n1_a0/test_example.py::test_one
```

### Monitor Process

```bash
# Check running processes
ps aux | grep pytest

# Check resource usage
top -p <process_id>

# Check logs
tail -f logs/test_run_*.log
```

## Integration with Other Components

The Pollux component integrates with:

- **Codebeamer**: Gets test cases to execute, reports results back
- **JIRA**: Creates issues from failed tests
- **DUT**: Queries board status before execution
- **Web UI**: Displays test progress and reports

## Performance Considerations

1. **Parallel Execution**: Manage with Pollux pytest configuration
2. **Resource Limits**: Monitor CPU and memory usage
3. **Timeout Settings**: Balance between test duration and responsiveness
4. **Log File Size**: Rotate logs to prevent disk space issues

```bash
# Rotate logs
find logs/ -name "*.log" -mtime +30 -delete
```

## Reference

- [Pollux Test Framework](../../../PolluxTestManager/README.md)
- [Pytest Documentation](https://docs.pytest.org/)
- [Codebeamer Component](../codebeamer/README.md)
- [JIRA Component](../jira/README.md)
- [Main API Documentation](../README.md)
