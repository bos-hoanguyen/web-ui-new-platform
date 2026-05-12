# Utils Component

Shared utility functions and database operations for the Test Manager API. This component provides result mapping, test case database operations, and helper functions used across other API components.

## Overview

The Utils component provides:
- Async/sync function invocation wrapper
- Test result mapping and database operations
- Result upload to MongoDB
- Test case result tracking
- Database connection management

## Architecture

```
utils/
├── utils.py                           # General utility functions
├── _util_upload_generate_result_map.py # Result mapping and database ops
└── README.md                          # This file
```

### Key Components

#### `utils.py` - API Utilities

Provides async-friendly function invocation:

```python
from api.utils import call

# Call sync function from async context
result = await call(sync_function, arg1, arg2)

# Call async function from async context
result = await call(async_function, arg1, arg2)
```

#### `_util_upload_generate_result_map.py` - Result Database

Manages test result storage and mapping:

```python
from api.utils._util_upload_generate_result_map import (
    _util_generate_testcase_result_map,
    _util_upload_test_results,
    URI as RESULT_DB_URI,
    DB_NAME as RESULT_DB_NAME,
    COLLECTION_NAME as RESULT_COLLECTION_NAME
)

# Generate result mapping
result_map = _util_generate_testcase_result_map(
    test_results=results,
    test_run_id=67890
)

# Upload to database
_util_upload_test_results(
    results=result_map,
    db_uri=RESULT_DB_URI
)
```

## Configuration

### Database Configuration

Result storage uses MongoDB. Configure via environment variables:

```bash
# MongoDB connection
export MONGODB_URI="mongodb://localhost:27017"
export MONGODB_USER="admin"
export MONGODB_PASSWORD="password"
```

From `_util_upload_generate_result_map.py`:

```python
URI = "mongodb://localhost:27017"  # MongoDB connection URI
DB_NAME = "test_results"           # Database name
COLLECTION_NAME = "test_executions" # Collection for test results
```

## Usage Examples

### Function Invocation

```python
from api.utils import call

# Define a sync function
def process_results(results):
    # Synchronous processing
    return [r for r in results if r['status'] == 'failed']

# Define an async function
async def fetch_remote_data(url):
    # Asynchronous operation
    async with httpx.AsyncClient() as client:
        return await client.get(url)

# Use in async context
@app.get("/process")
async def endpoint():
    # Call sync function from async context
    failed = await call(process_results, all_results)
    
    # Call async function
    data = await call(fetch_remote_data, "./api/data")
    
    return {"failed": failed, "data": data}
```

### Result Mapping

```python
from api.utils._util_upload_generate_result_map import (
    _util_generate_testcase_result_map,
    _util_upload_test_results
)

# Typical workflow after test execution
def process_test_execution(process_id, test_run_id):
    # Get test results from Pollux
    results = pollux_executor.get_test_results(process_id)
    
    # Generate result map
    result_map = _util_generate_testcase_result_map(
        test_results=results['test_cases'],
        test_run_id=test_run_id
    )
    
    # Upload to database
    _util_upload_test_results(
        results=result_map
    )
    
    return result_map
```

### Database Operations

```python
from api.utils._util_upload_generate_result_map import (
    _util_get_test_results,
    _util_query_results,
    DB_NAME, COLLECTION_NAME
)

# Query test results
results = _util_query_results(
    query={"test_run_id": 67890},
    limit=100
)

# Get specific test results
test_results = _util_get_test_results(
    test_run_id=67890
)

# Aggregate results
summary = _util_aggregate_results(
    group_by="status"
)
```

## REST Endpoints

The Utils component mostly provides internal utilities, but some operations may be exposed:

### Query Test Results
```bash
GET /utils/results?test_run_id={id}
```

Query stored test results.

**Parameters:**
- `test_run_id`: Test run ID to query
- `limit`: Maximum results (default: 100)
- `skip`: Number of results to skip

**Response:**
```json
{
  "results": [
    {
      "test_case_id": "TC-001",
      "test_run_id": 67890,
      "status": "passed",
      "duration": 10.5,
      "timestamp": "2024-04-08T10:00:00Z"
    }
  ],
  "total": 1
}
```

### Get Result Statistics
```bash
GET /utils/results/statistics?test_run_id={id}
```

Get summary statistics for a test run.

**Response:**
```json
{
  "test_run_id": 67890,
  "total": 17,
  "passed": 15,
  "failed": 1,
  "skipped": 1,
  "average_duration": 12.5,
  "total_duration": 212.5
}
```

## Result Mapping

### Data Structure

Results are mapped to a standardized format:

```python
result_map = {
    "test_run_id": 67890,
    "execution_id": "exec-12345",
    "timestamp": "2024-04-08T10:00:00Z",
    "test_cases": [
        {
            "test_case_id": "TC-001",
            "name": "test_feature_a",
            "status": "passed",      # passed, failed, skipped, error
            "duration": 10.5,        # seconds
            "error_message": None,
            "logs": "..."
        },
        {
            "test_case_id": "TC-002",
            "name": "test_feature_b",
            "status": "failed",
            "duration": 5.2,
            "error_message": "AssertionError: expected True",
            "logs": "..."
        }
    ],
    "summary": {
        "total": 17,
        "passed": 15,
        "failed": 1,
        "skipped": 1,
        "total_duration": 212.5
    }
}
```

## Integration with Other Components

The Utils component is used by:

- **Pollux**: Result upload after test execution
- **Codebeamer**: Mapping results back to test tracker
- **Web UI**: Displaying test result statistics
- **JIRA**: Data for issue creation

## Helper Functions

### Available Utilities

```python
from api.utils._util_upload_generate_result_map import (
    _util_generate_testcase_result_map,
    _util_upload_test_results,
    _util_get_test_results,
    _util_query_results,
    _util_aggregate_results,
    _util_cleanup_old_results,
    parse_test_output,
    format_result_report
)

# Generate mapping from raw test results
result_map = _util_generate_testcase_result_map(
    test_results=[
        {"name": "test_a", "status": "passed", "duration": 10.5},
        {"name": "test_b", "status": "failed", "duration": 5.2}
    ],
    test_run_id=67890
)

# Upload to MongoDB
_util_upload_test_results(
    results=result_map,
    db_uri="mongodb://localhost:27017",
    db_name="test_results"
)

# Query stored results
results = _util_query_results(
    query={"status": "failed"},
    limit=50
)

# Aggregate statistics
stats = _util_aggregate_results(
    match_query={"test_run_id": 67890},
    group_by="status"
)

# Clean up old results (retention policy)
_util_cleanup_old_results(
    days_to_keep=30
)

# Parse test output formats
results = parse_test_output(
    output_format="pytest",
    output_content="..."
)

# Generate formatted report
report = format_result_report(
    results=result_map,
    format="html"  # or "json", "csv"
)
```

## Database Connection

### MongoDB Setup

```bash
# Start MongoDB (if using local instance)
mongod --dbpath /var/lib/mongodb

# Connect to database
mongo mongodb://localhost:27017/test_results

# Example queries
db.test_executions.find({"test_run_id": 67890})
db.test_executions.aggregate([
  {"$match": {"status": "failed"}},
  {"$group": {"_id": "$test_run_id", "count": {"$sum": 1}}}
])
```

### Connection Pooling

The component automatically manages connection pooling for efficiency.

## Performance Considerations

1. **Database Indexing**: Create indexes on frequently queried fields
   ```javascript
   db.test_executions.createIndex({"test_run_id": 1})
   db.test_executions.createIndex({"timestamp": 1})
   ```

2. **Batch Operations**: Upload results in batches for efficiency
   ```python
   _util_upload_test_results(batch_size=1000)
   ```

3. **Result Retention**: Clean up old results to manage storage
   ```python
   _util_cleanup_old_results(days_to_keep=90)
   ```

## Error Handling

Common errors and handling:

```python
from api.utils._util_upload_generate_result_map import (
    DatabaseError,
    ResultMappingError
)

try:
    _util_upload_test_results(results)
except DatabaseError as e:
    # Handle database connection issues
    logger.error(f"Database error: {e}")
except ResultMappingError as e:
    # Handle result format issues
    logger.error(f"Result mapping error: {e}")
```

## Debugging

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("api.utils")
```

### Check Database Connection

```python
from api.utils._util_upload_generate_result_map import (
    _util_test_database_connection
)

try:
    _util_test_database_connection()
    print("Database connection successful")
except Exception as e:
    print(f"Database connection failed: {e}")
```

### Verify Result Mapping

```python
from api.utils._util_upload_generate_result_map import (
    _util_validate_result_map
)

# Validate result structure
if _util_validate_result_map(result_map):
    print("Result map is valid")
else:
    print("Result map validation failed")
```

## Integration Patterns

### Pollux → Utils → Database

```python
# 1. Execute tests via Pollux
exec_result = pollux_executor.run_tests(test_cases)

# 2. Get results
test_results = pollux_executor.get_test_results(exec_result['process_id'])

# 3. Map results using Utils
result_map = _util_generate_testcase_result_map(
    test_results=test_results['test_cases'],
    test_run_id=test_results['test_run_id']
)

# 4. Upload to database
_util_upload_test_results(result_map)

# 5. Report back to Codebeamer
codebeamerconnector.update_test_run_results(result_map)
```

## Testing

### Test Database Operations

```python
import pytest
from api.utils._util_upload_generate_result_map import (
    _util_generate_testcase_result_map
)

def test_result_mapping():
    # Sample test results
    results = [
        {"name": "test_a", "status": "passed", "duration": 10},
        {"name": "test_b", "status": "failed", "duration": 5}
    ]
    
    # Generate mapping
    result_map = _util_generate_testcase_result_map(results, 67890)
    
    # Verify
    assert result_map['test_run_id'] == 67890
    assert len(result_map['test_cases']) == 2
    assert result_map['summary']['total'] == 2
    assert result_map['summary']['passed'] == 1
    assert result_map['summary']['failed'] == 1
```

## Reference

- [MongoDB Documentation](https://docs.mongodb.com/)
- [Pollux Component](../pollux/README.md)
- [Codebeamer Component](../codebeamer/README.md)
- [Main API Documentation](../README.md)
