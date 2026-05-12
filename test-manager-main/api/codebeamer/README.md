# Codebeamer API Component

REST API integration for Codebeamer test case management. This component provides both low-level REST client access and high-level helpers for managing test cases, test runs, and tracker items.

## Overview

The Codebeamer component enables:
- Query and create test cases
- Manage test runs and results
- Access tracker items and documents
- Automated result reporting
- Concurrent request handling with rate limiting

## Architecture

```
codebeamer/
├── codebeamer.py       # Low-level REST client (CodebeamerAPI, CodebeamerConnector)
├── endpoint.py         # REST endpoint definitions (cb_router, webui_router)
├── helper.py           # Helper functions for common operations
└── README.md           # This file
```

### Key Classes

#### `CodebeamerAPI`
Low-level REST client for raw Codebeamer API access.

```python
from api.codebeamer.codebeamer import CodebeamerAPI

api = CodebeamerAPI()
response = api._request("GET", "/trackers/238730/items")
```

**Features:**
- Automatic retry on failure (429, 502, 503, 504)
- Request semaphore for concurrency control (max 3 concurrent)
- Configurable timeout and retry attempts
- Detailed error handling

#### `CodebeamerConnector`
High-level interface for common Codebeamer operations.

```python
from api.codebeamer.codebeamer import codebeamerconnector

# Get test case
case = codebeamerconnector.get_test_case(case_id)

# Create test run
run = codebeamerconnector.create_test_run(tracker_id, title, description)

# Update test case result
codebeamerconnector.update_test_case_result(case_id, status, comment)
```

## Configuration

### Environment Variables

```bash
# Codebeamer API Configuration
export CODEBEAMER_BASE_URL="http://192.128.1.100:8080/cb/api/v3"
export CODEBEAMER_USERNAME="SQEngineer"
export CODEBEAMER_PASSWORD="qwer1234!"
export CODEBEAMER_TIMEOUT="30"
export CODEBEAMER_RETRY_ATTEMPTS="5"

# Tracker IDs
export CB_SQA_TRACKER_ID="238730"        # SQA test cases
export CB_TEST_SET_TRACKER_ID="238839"   # Test sets
export CB_TEST_RUN_TRACKER_ID="238885"   # Test runs
```

### Configuration Reference

From `config/config.py`:

```python
codebeamer_base_url         # Default: http://192.128.1.100:8080/cb/api/v3
codebeamer_username         # Default: SQEngineer
codebeamer_password         # Default: qwer1234!
codebeamer_timeout          # Default: 30 seconds
codebeamer_retry_attempts   # Default: 5
CB_SQA_TRACKER_ID           # Default: 238730
CB_TEST_SET_TRACKER_ID      # Default: 238839
CB_TEST_RUN_TRACKER_ID      # Default: 238885
```

## REST Endpoints

### Test Case Endpoints

#### Get Test Cases
```bash
GET /codebeamer/cases
GET /codebeamer/cases/{case_id}
```

Query test cases from the SQA tracker.

**Response:**
```json
{
  "id": 12345,
  "name": "Test Case Name",
  "description": "Test description",
  "tracker_id": 238730,
  "status": "Active"
}
```

#### Create Test Case
```bash
POST /codebeamer/cases
```

Create a new test case in the SQA tracker.

**Request Body:**
```json
{
  "name": "New Test Case",
  "description": "Test description",
  "expected_result": "Expected result"
}
```

#### Update Test Case
```bash
PUT /codebeamer/cases/{case_id}
```

Update an existing test case.

**Request Body:**
```json
{
  "name": "Updated Name",
  "status": "Completed"
}
```

### Test Run Endpoints

#### Get Test Runs
```bash
GET /codebeamer/runs
GET /codebeamer/runs/{run_id}
```

Query test runs from the Test Run tracker.

#### Create Test Run
```bash
POST /codebeamer/runs
```

Create a new test run.

**Request Body:**
```json
{
  "name": "Test Run Name",
  "description": "Run description",
  "test_cases": [12345, 12346, 12347]
}
```

#### Update Test Run Result
```bash
PUT /codebeamer/runs/{run_id}/result
```

Update test run result with status and details.

**Request Body:**
```json
{
  "status": "Completed",
  "passed": 10,
  "failed": 2,
  "skipped": 1
}
```

### Content Query Endpoints

#### Get Test Case Content
```bash
GET /codebeamer/content/{item_id}
```

Retrieve detailed content/attachments for a test case.

#### Get Tracker Items
```bash
GET /codebeamer/tracker/{tracker_id}/items
```

Query all items in a specific tracker.

## Usage Examples

### Client Library Usage

```python
from api.codebeamer.codebeamer import CodebeamerAPI, CodebeamerConnector

# Using low-level API
api = CodebeamerAPI()
response = api._request("GET", "/trackers/238730/items")
print(response)

# Using high-level connector
connector = CodebeamerConnector()

# Get a test case
test_case = connector.get_test_case(case_id=12345)
print(test_case.name, test_case.description)

# Create a test run
run = connector.create_test_run(
    tracker_id=238885,
    title="Automation Test Run",
    description="Test run for automation testing"
)

# Update test case with result
connector.update_test_case_result(
    case_id=12345,
    status="Passed",
    comment="Test executed successfully"
)
```

### REST API Usage

```bash
# Get all test cases
curl -u SQEngineer:qwer1234! \
  http://localhost:8082/codebeamer/cases

# Create test case
curl -X POST http://localhost:8082/codebeamer/cases \
  -H "Content-Type: application/json" \
  -d '{
    "name": "New Test",
    "description": "Test description"
  }'

# Get test run details
curl http://localhost:8082/codebeamer/runs/67890

# Update test run result
curl -X PUT http://localhost:8082/codebeamer/runs/67890/result \
  -H "Content-Type: application/json" \
  -d '{
    "status": "Completed",
    "passed": 15,
    "failed": 0
  }'
```

## Helper Functions

### `helper.py` Utilities

**Common operations:**

```python
from api.codebeamer.helper import (
    get_test_case_by_name,
    query_tracker_items,
    create_batch_items,
    update_item_status
)

# Find test case by name
case = get_test_case_by_name("Integration Test Case")

# Query tracker with filters
items = query_tracker_items(
    tracker_id=238730,
    status_filter="Active",
    limit=50
)

# Bulk create items
new_items = create_batch_items(
    tracker_id=238730,
    items=[
        {"name": "Test 1", "description": "..."},
        {"name": "Test 2", "description": "..."}
    ]
)

# Update item status
update_item_status(item_id=12345, new_status="Completed")
```

## Performance Considerations

### Request Limiting

- **Semaphore**: Maximum 3 concurrent HTTP requests
- **Timeout**: 30 seconds per request (configurable)
- **Retries**: Automatic retry on 429, 502, 503, 504

### Optimization Tips

1. **Batch Operations**: Use bulk endpoints when available
2. **Caching**: Cache frequently accessed test cases
3. **Parallel Queries**: Leverage async endpoints for multiple queries
4. **Pagination**: Use limit/offset for large result sets

```python
# Efficient: Single bulk request
items = api._request("POST", "/tracker/items/bulk-get", json={"ids": [1,2,3]})

# Less efficient: Multiple individual requests
for item_id in [1, 2, 3]:
    item = api._request("GET", f"/items/{item_id}")
```

## Error Handling

The component handles various error scenarios:

```python
try:
    case = codebeamerconnector.get_test_case(case_id)
except Exception as e:
    # Handle authentication, connection, or data errors
    logger.error(f"Failed to get test case: {e}")
    # Retry logic, fallback, or error response
```

HTTP Status Codes:
- **200**: Success
- **400**: Invalid request
- **401**: Authentication failed
- **403**: Permission denied
- **404**: Not found
- **500**: Server error
- **503**: Service unavailable (retry)
- **504**: Gateway timeout (retry)

## Debugging

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("api.codebeamer")
```

### Check Connection

```bash
# Test Codebeamer connectivity
curl -u SQEngineer:qwer1234! \
  http://192.128.1.100:8080/cb/api/v3/status

# If behind proxy, add proxy configuration
export HTTP_PROXY=http://proxy.local:8080
export HTTPS_PROXY=http://proxy.local:8080
```

### Common Issues

1. **Authentication Failed**
   - Verify username and password
   - Check if account is locked/inactive
   - Verify IP whitelist if applicable

2. **Connection Refused**
   - Verify Codebeamer service is running
   - Check BASE_URL is correct
   - Verify firewall/network rules

3. **Timeout Errors**
   - Increase CODEBEAMER_TIMEOUT
   - Check Codebeamer server load
   - Verify network connectivity

## Integration with Other Components

The Codebeamer component integrates with:

- **Pollux**: Reports test execution results back to Codebeamer
- **JIRA**: Can create JIRA issues from Codebeamer test cases
- **Web UI**: Displays test case data and run results

## Reference

- [Codebeamer API Documentation](https://bos-semi.atlassian.net/browse/PTTM-183)
- [JIRA Integration](../jira/README.md)
- [Pollux Component](../pollux/README.md)
- [Main API Documentation](../README.md)
