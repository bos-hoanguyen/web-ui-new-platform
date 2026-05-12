# JIRA API Component

REST API integration for JIRA issue tracking and management. This component provides interfaces to query, create, and update JIRA issues based on test results from Codebeamer.

## Overview

The JIRA component enables:
- Create issues from test failures
- Query and search existing issues
- Update issue status and comments
- Automatic issue prefix assignment
- Batch issue operations

## Architecture

```
jira/
├── jira.py              # JIRA client implementation
├── jira_auth.json       # Authentication credentials
├── endpoints.py         # REST endpoint definitions
└── README.md            # This file
```

### Key Classes

#### `JiraClient`
High-level client for JIRA API operations.

```python
from api.jira.jira import JiraClient

client = JiraClient()

# Create issue
issue = client.create_issue(
    project="PROJ",
    summary="Test failed: Integration test",
    description="Test Case #123 failed"
)

# Query issues
issues = client.search_issues(jql="project = PROJ AND status = Open")

# Update issue
client.update_issue(issue_id="PROJ-456", status="In Progress")
```

## Configuration

### Authentication Setup

#### Option 1: Using `jira_auth.json` (Recommended)

Create `api/jira/jira_auth.json`:

```json
{
  "jira_url": "https://bos-semi.atlassian.net",
  "email": "your-email@example.com",
  "api_token": "your-jira-api-token"
}
```

#### Option 2: Using Environment Variables

```bash
export JIRA_URL="https://bos-semi.atlassian.net"
export JIRA_EMAIL="your-email@example.com"
export JIRA_API_TOKEN="your-jira-api-token"
```

The component checks auth config in this order:
1. `JIRA_AUTH_JSON` environment variable path
2. `api/jira/jira_auth.json`
3. Fallback to environment variables: `JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`

### Obtaining JIRA API Token

1. Log in to your JIRA instance
2. Go to Account Settings → Security
3. Create API Token
4. Copy token to `jira_auth.json` or environment variable

**Default Configuration:**

```bash
JIRA_URL="https://bos-semi.atlassian.net"
JIRA_EMAIL=""                  # Must be set
JIRA_API_TOKEN=""              # Must be set
```

## REST Endpoints

### Issue Creation

#### Create Issue
```bash
POST /jira/issues
```

Create a new JIRA issue (typically from test results).

**Request Body:**
```json
{
  "project": "PROJ",
  "summary": "Test failed: Integration test",
  "description": "Test Case #123 failed during integration testing",
  "issue_type": "Bug",
  "priority": "High",
  "labels": ["automation", "test-failure"],
  "components": ["Backend"],
  "assignee": "user@example.com"
}
```

**Response:**
```json
{
  "id": "PROJ-123",
  "key": "PROJ-123",
  "self": "https://bos-semi.atlassian.net/rest/api/2/issue/PROJ-123",
  "summary": "Test failed: Integration test"
}
```

### Issue Queries

#### Search Issues
```bash
GET /jira/issues/search?jql={jql_query}
```

Search issues using JQL (JIRA Query Language).

**Parameters:**
- `jql`: JIRA Query Language string

**Examples:**
```bash
# Get open issues
GET /jira/issues/search?jql=status=Open

# Get recent failures
GET /jira/issues/search?jql=issuetype=Bug AND created>=-7d

# Get assigned to user
GET /jira/issues/search?jql=assignee=userlogin AND status!=Done
```

**Response:**
```json
{
  "issues": [
    {
      "key": "PROJ-123",
      "summary": "Test failed: Integration test",
      "status": "Open",
      "assignee": "user@example.com"
    }
  ],
  "total": 1
}
```

#### Get Issue Details
```bash
GET /jira/issues/{issue_key}
```

Get detailed information about a specific issue.

**Response:**
```json
{
  "key": "PROJ-123",
  "summary": "Test failed: Integration test",
  "description": "Test Case #123 failed",
  "status": "Open",
  "priority": "High",
  "assignee": "user@example.com",
  "reporter": "automation@example.com",
  "created": "2024-04-08T10:00:00.000Z",
  "updated": "2024-04-08T10:00:00.000Z"
}
```

### Issue Updates

#### Update Issue
```bash
PUT /jira/issues/{issue_key}
```

Update an existing issue (status, assignee, comment, etc.).

**Request Body:**
```json
{
  "summary": "Updated summary",
  "status": "In Progress",
  "assignee": "new-user@example.com",
  "comment": "Issue is being investigated"
}
```

#### Add Comment
```bash
POST /jira/issues/{issue_key}/comment
```

Add a comment to an existing issue.

**Request Body:**
```json
{
  "comment": "Test passed in latest run. Closing issue."
}
```

## Usage Examples

### Client Library Usage

```python
from api.jira.jira import JiraClient

client = JiraClient()

# ─── Create Issues ───

# Create issue from test failure
issue = client.create_issue(
    project="PTTM",
    summary="[AUTO] Test failed: TC-001",
    description="Automated test TC-001 failed:\n\nError: Assertion failed",
    issue_type="Bug",
    priority="High",
    labels=["automation", "critical"]
)
print(f"Created issue: {issue.get('key')}")

# ─── Search Issues ───

# Find all open test failures
issues = client.search_issues(
    jql="project = PTTM AND issuetype = Bug AND status = Open"
)
for issue in issues.get("issues", []):
    print(f"{issue['key']}: {issue['summary']}")

# Find issues created today
from datetime import date
today = date.today()
issues = client.search_issues(
    jql=f"project = PTTM AND created >= {today}"
)

# ─── Update Issues ───

# Resolve issue
client.update_issue(
    issue_key="PTTM-456",
    status="Done",
    resolution="Fixed",
    comment="Fix verified in latest build"
)

# Assign to user
client.update_issue(
    issue_key="PTTM-456",
    assignee="engineer@example.com"
)

# Add comment
client.add_comment(
    issue_key="PTTM-456",
    comment="Retesting with latest fix applied"
)
```

### REST API Usage

```bash
# Create issue from test failure
curl -X POST http://localhost:8082/jira/issues \
  -H "Content-Type: application/json" \
  -d '{
    "project": "PTTM",
    "summary": "Test failed: Integration test",
    "description": "Test Case #123 failed during automation"
  }'

# Search open issues
curl "http://localhost:8082/jira/issues/search?jql=status=Open"

# Get issue details
curl http://localhost:8082/jira/issues/PROJ-123

# Update issue status
curl -X PUT http://localhost:8082/jira/issues/PROJ-123 \
  -H "Content-Type: application/json" \
  -d '{
    "status": "In Progress"
  }'

# Add comment
curl -X POST http://localhost:8082/jira/issues/PROJ-123/comment \
  -H "Content-Type: application/json" \
  -d '{
    "comment": "Investigating the failure"
  }'
```

## Integration with Codebeamer

The JIRA component integrates with Codebeamer to automatically create issues:

```python
from api.codebeamer.codebeamer import codebeamerconnector
from api.jira.jira import JiraClient

# Get test case from Codebeamer
test_case = codebeamerconnector.get_test_case(case_id=12345)

# Create JIRA issue if test failed
if test_case.status == "Failed":
    issue = JiraClient.create_issue(
        project="PTTM",
        summary=f"[AUTO] Test failed: {test_case.name}",
        description=f"Test Case #{test_case.id} failed:\n\n{test_case.description}"
    )
```

## Helper Functions

### `endpoints.py` Utilities

**Common patterns:**

```python
from api.jira.jira import (
    SUMMARY_PREFIX,
    DEFAULT_STATUS,
    create_issue,
    search_issues,
    update_issue,
    add_comment
)

# Create issue with auto-prefix
issue = create_issue(
    project="PTTM",
    summary=f"{SUMMARY_PREFIX} Test failed: TC-001"  # Adds "[AUTO]" prefix
)

# Find recent failures
failures = search_issues(
    jql="issuetype = Bug AND created >= -1d"
)

# Update with comment
update_issue(
    issue_key="PTTM-123",
    status="In Progress",
    comment="Developer is investigating"
)
```

## JIRA Query Language (JQL)

Common JQL queries:

```jql
# Open issues
status = Open

# Bugs assigned to current user
issuetype = Bug AND assignee = currentUser()

# Recent failures
created >= -7d AND status = Open

# High priority items
priority = High OR priority = Critical

# By component
component = "Test Manager" AND status = Open

# By label
labels = automation AND issuetype = Bug

# Combined
project = PTTM AND issuetype = Bug AND status = Open AND created >= -1d
```

## Error Handling

HTTP Status Codes:
- **200**: Success
- **201**: Created
- **400**: Invalid request
- **401**: Authentication failed
- **404**: Issue not found
- **500**: Server error

### Common Issues

1. **Authentication Failed (401)**
   - Verify API token is correct
   - Check email address is correct
   - Ensure JIRA URL is correct
   - Generate new token if expired

2. **Invalid Project (400)**
   - Verify project key is correct
   - Check user has permission to create issues
   - Ensure project exists

3. **Connection Issues**
   - Verify JIRA server is accessible
   - Check firewall/proxy settings
   - Verify network connectivity

## Debugging

### Enable Debug Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("api.jira")
```

### Test JIRA Connectivity

```bash
# Test JIRA server connectivity
curl -u email@example.com:api_token \
  https://bos-semi.atlassian.net/rest/api/2/myself

# List projects
curl -u email@example.com:api_token \
  https://bos-semi.atlassian.net/rest/api/2/project
```

### Verify Authentication

```python
from api.jira.jira import JiraClient

client = JiraClient()
# This will fail fast if auth is incorrect
try:
    myself = client.get_current_user()
    print(f"Authenticated as: {myself['name']}")
except Exception as e:
    print(f"Auth failed: {e}")
```

## Security Considerations

1. **API Token Storage**
   - Never commit credentials to version control
   - Use `.gitignore` to exclude `jira_auth.json`
   - Use environment variables in production

2. **Credential File Permissions**
   ```bash
   chmod 600 api/jira/jira_auth.json
   ```

3. **Sensitive Information**
   - Don't include sensitive test data in issue descriptions
   - Sanitize error messages before logging
   - Use restricted projects if needed

## Integration with Other Components

The JIRA component integrates with:

- **Codebeamer**: Automatically create issues from test failures
- **Pollux**: Report test results to JIRA
- **Web UI**: Display linked JIRA issues

## Reference

- [JIRA REST API Documentation](https://docs.atlassian.com/software/jira/docs/api/REST/9.0.0/)
- [JIRA Query Language (JQL)](https://docs.atlassian.com/software/jira/docs/api/REST/9.0.0/#advanced-searching/2--search)
- [Codebeamer Component](../codebeamer/README.md)
- [Pollux Component](../pollux/README.md)
- [Main API Documentation](../README.md)
