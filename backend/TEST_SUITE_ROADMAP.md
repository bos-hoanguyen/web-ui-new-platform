# Test Suite & API Implementation Roadmap

## 📊 Complete Test Suite Status

### Tests Created
- ✅ `tests/test_comprehensive_api.py` - 100+ comprehensive test cases covering all 27+ endpoints
- ✅ `tests/test_auth_api.py` - 15 authentication test cases  
- ✅ `tests/conftest.py` - Pytest fixtures, mocks, utilities
- ✅ `pytest.ini` - Pytest configuration with coverage settings
- ✅ `API_IMPLEMENTATION_GUIDE.md` - Complete API specification

### Test Coverage by Category

| Category | Endpoint Count | Test Cases | Status |
|----------|---|---|---|
| Authentication | 5 | 15+ | ✅ Ready |
| Device Management | 2 | 8+ | ✅ Ready |
| Codebeamer Integration | 5 | 15+ | ✅ Ready |
| Pollux Execution | 4 | 12+ | ✅ Ready |
| Results Management | 3 | 9+ | ✅ Ready |
| Jira Integration | 2 | 6+ | ✅ Ready |
| Dashboard & Analytics | 6+ | 18+ | ✅ Ready |
| Integration & Error Handling | - | 30+ | ✅ Ready |
| **TOTAL** | **27+** | **100+** | ✅ **COMPLETE** |

---

## 🚀 Running the Test Suite

### Quick Start

```bash
cd /home/bos/hoanguyen/sqa-dashboard-platform-full/backend

# Run all tests with coverage
pytest tests/ -v

# Run specific test file
pytest tests/test_auth_api.py -v

# Run specific test
pytest tests/test_comprehensive_api.py::TestAuthentication::test_login_success -v

# Run by marker
pytest tests/ -m auth -v
pytest tests/ -m integration -v

# Generate coverage report
pytest tests/ --cov=app --cov-report=html
open htmlcov/index.html
```

### Test Categories

```bash
# Run tests by category
pytest tests/ -m auth              # Authentication tests
pytest tests/ -m device            # Device management tests
pytest tests/ -m codebeamer        # Codebeamer integration tests
pytest tests/ -m execution         # Test execution tests
pytest tests/ -m results           # Results management tests
pytest tests/ -m jira              # Jira integration tests
pytest tests/ -m dashboard         # Dashboard tests
pytest tests/ -m integration       # Integration tests
pytest tests/ -m error_handling    # Error handling tests
pytest tests/ -m performance       # Performance tests
```

### Continuous Testing

```bash
# Watch mode - rerun tests on file changes
pytest tests/ --watch

# Parallel execution
pytest tests/ -n auto

# Verbose with timestamps
pytest tests/ -v --capture=no --tb=short
```

---

## 🏗️ API Implementation Roadmap

### Phase 1: Core APIs (Week 1)

#### 1. Authentication Routers → `backend/app/routers/auth.py`
- [ ] POST `/api/auth/login` - User authentication
- [ ] POST `/api/auth/logout` - Logout
- [ ] GET `/api/auth/me` - Current user
- [ ] POST `/api/auth/register` - User registration
- [ ] POST `/api/auth/jira-token` - Update Jira token

**Tests**: `tests/test_auth_api.py` (15+ test cases)

```python
# Example implementation
@router.post("/login")
def login(request: LoginRequest) -> LoginResponse:
    # Authenticate against database or LDAP
    user = authenticate_user(request.username, request.password)
    token = create_jwt_token(user.id)
    return LoginResponse(token=token, user=user)
```

---

#### 2. Device Management Router → `backend/app/routers/devices.py`
- [ ] GET `/api/devices` - Available boards and hosts
- [ ] GET `/api/devices/{board_id}` - Board details

**Tests**: `tests/test_comprehensive_api.py` - TestDeviceManagement (8+ test cases)

**Integration**: DUT API at `http://192.128.10.230:8899`

```python
# Example implementation
@router.get("/")
async def get_devices():
    # Fetch from DUT API
    boards = await fetch_from_dut_api("/boards")
    hosts = await fetch_from_dut_api("/hosts")
    return {"boards": boards, "hosts": hosts}
```

---

#### 3. Codebeamer Integration Router → `backend/app/routers/codebeamer.py`
- [ ] GET `/api/codebeamer/test-sets` - Test sets
- [ ] GET `/api/codebeamer/test-sets/{test_set_id}/cases` - Test cases
- [ ] GET `/api/codebeamer/features` - Features/requirements
- [ ] GET `/api/codebeamer/components` - Components
- [ ] GET `/api/codebeamer/automation-status` - Automation status

**Tests**: `tests/test_comprehensive_api.py` - TestCodebeamerIntegration (15+ test cases)

**Integration**: Codebeamer at `http://172.16.11.6:8082`

```python
# Example implementation
@router.get("/test-sets")
async def fetch_test_sets(page: int = 1, page_size: int = 500):
    # Fetch from Codebeamer
    response = await codebeamer_client.get(
        "/cc/test-sets",
        params={"page": page, "page_size": page_size}
    )
    return response
```

---

#### 4. Pollux Execution Router → `backend/app/routers/execution.py`
- [ ] POST `/api/execution/run` - Run tests
- [ ] POST `/api/execution/cancel/{date_id}` - Cancel execution
- [ ] GET `/api/execution/resolve/{date_id}` - Resolve date ID
- [ ] POST `/api/execution/validate` - Validate payload

**Tests**: `tests/test_comprehensive_api.py` - TestPolluxExecution (12+ test cases)

**Integration**: Pollux service

```python
# Example implementation
@router.post("/run")
async def run_tests(payload: CreateRunRequest):
    # Validate payload
    validation = validate_execution(payload)
    if not validation["valid"]:
        raise HTTPException(status_code=422, detail=validation["errors"])
    
    # Execute via Pollux
    result = await pollux_client.run_tests(payload)
    return result
```

---

### Phase 2: Advanced APIs (Week 2)

#### 5. Results Management Router → `backend/app/routers/results.py`
- [ ] GET `/api/results/test-runs` - Test run history
- [ ] GET `/api/results/live-stream/{date_id}` - SSE stream
- [ ] GET `/api/results/runs/{run_id}/artifacts` - Download artifacts

**Tests**: `tests/test_comprehensive_api.py` - TestResultsManagement (9+ test cases)

**Integration**: Results Manager at `http://192.128.10.230:11002`

**Special**: Server-Sent Events (SSE) streaming

```python
# Example implementation (async generator for SSE)
@router.get("/live-stream/{date_id}")
async def live_stream(date_id: str):
    async def event_generator():
        async for event in results_manager_stream(date_id):
            yield f"data: {json.dumps(event)}\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

---

#### 6. Jira Integration Router → `backend/app/routers/jira.py`
- [ ] POST `/api/jira/bugs` - File bug
- [ ] GET `/api/jira/sessions/{session_id}/tickets` - Query tickets

**Tests**: `tests/test_comprehensive_api.py` - TestJiraIntegration (6+ test cases)

**Integration**: Jira Cloud REST API v3

```python
# Example implementation
@router.post("/bugs")
async def file_bug(bug_payload: dict, current_user: User):
    # Get user's Jira token
    jira_token = get_user_jira_token(current_user.id)
    
    # File bug in Jira
    ticket = await jira_client.create_issue(bug_payload, jira_token)
    return {"ok": True, "ticket_id": ticket.key, "url": ticket.url}
```

---

### Phase 3: Dashboard & Analytics (Week 3)

#### 7. Dashboard Router → `backend/app/routers/dashboard.py`
- [ ] GET `/api/dashboard/home` - Home view
- [ ] GET `/api/dashboard/configuration` - Configuration view
- [ ] GET `/api/dashboard/run-monitor` - Run monitor view
- [ ] GET `/api/dashboard/analytics` - Analytics data
- [ ] GET `/api/dashboard/export` - Export data
- [ ] POST `/api/dashboard/layout` - Save layout

**Tests**: `tests/test_comprehensive_api.py` - TestDashboard (18+ test cases)

```python
# Example implementation
@router.get("/home")
async def get_dashboard_home(current_user: User):
    # Aggregate data from all sources
    kpis = calculate_kpis()
    charts = get_dashboard_charts()
    running = get_running_tests()
    history = get_recent_history()
    
    return {
        "kpis": kpis,
        "charts": charts,
        "running": running,
        "history": history
    }
```

---

## 📋 Implementation Checklist

### Week 1 - Core APIs

- [ ] **Authentication Router**
  - [ ] Create `routers/auth.py` with 5 endpoints
  - [ ] Implement JWT token generation
  - [ ] Add password hashing (bcrypt)
  - [ ] Pass all 15 auth tests

- [ ] **Device Management Router**
  - [ ] Create `routers/devices.py` with 2 endpoints
  - [ ] Integrate with DUT API
  - [ ] Add caching for device list
  - [ ] Pass all 8 device tests

- [ ] **Codebeamer Router**
  - [ ] Create `routers/codebeamer.py` with 5 endpoints
  - [ ] Implement Codebeamer API client
  - [ ] Add pagination support
  - [ ] Handle missing fields → "--- None ---"
  - [ ] Pass all 15 Codebeamer tests

- [ ] **Execution Router**
  - [ ] Create `routers/execution.py` with 4 endpoints
  - [ ] Implement payload validation
  - [ ] Integrate with Pollux
  - [ ] Pass all 12 execution tests

**Verification**: `pytest tests/ -v` should pass 50+ tests

---

### Week 2 - Advanced APIs

- [ ] **Results Management Router**
  - [ ] Create `routers/results.py` with 3 endpoints
  - [ ] Implement SSE streaming
  - [ ] Integrate with Results Manager
  - [ ] Pass all 9 results tests

- [ ] **Jira Integration Router**
  - [ ] Create `routers/jira.py` with 2 endpoints
  - [ ] Implement Jira API client
  - [ ] Handle file attachments
  - [ ] Pass all 6 Jira tests

**Verification**: `pytest tests/ -v` should pass 65+ tests

---

### Week 3 - Dashboard & Analytics

- [ ] **Dashboard Router**
  - [ ] Create `routers/dashboard.py` with 6+ endpoints
  - [ ] Implement analytics calculations
  - [ ] Add caching layer
  - [ ] Pass all 18 dashboard tests

- [ ] **Integration Tests**
  - [ ] Test complete workflows (login → execute → monitor)
  - [ ] Test error scenarios
  - [ ] Test concurrent requests
  - [ ] Pass all 30 integration tests

**Verification**: `pytest tests/ -v` should pass 100+ tests

---

## 🔧 Development Setup

### Create router template:

```bash
# Create new router file
cat > backend/app/routers/my_router.py << 'EOF'
from fastapi import APIRouter, HTTPException, Depends
from ..models import *
from ..store import store

router = APIRouter(prefix="/api/endpoint", tags=["endpoint"])

@router.get("")
async def get_data():
    """Get data endpoint"""
    return []

@router.post("")
async def create_data(payload: dict):
    """Create data endpoint"""
    return {"ok": True}
EOF

# Update main.py to include router
# Add: from .routers import my_router
# Add: app.include_router(my_router.router)
```

---

## 📦 Dependencies to Add

```bash
# Add to backend/requirements.txt
pytest>=7.0.0
pytest-asyncio>=0.21.0
pytest-cov>=4.0.0
pytest-mock>=3.10.0
httpx>=0.23.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
```

---

## 🧪 Test Execution Examples

### Run all tests with detailed output:
```bash
pytest tests/ -v --tb=short --capture=no
```

### Run and stop on first failure:
```bash
pytest tests/ -x
```

### Run tests matching pattern:
```bash
pytest tests/ -k "auth"
pytest tests/ -k "test_login"
```

### Run with specific markers:
```bash
pytest tests/ -m auth
pytest tests/ -m "auth or device"
```

---

## 📊 Expected Test Coverage

After full implementation:
- **Line Coverage**: >80%
- **Branch Coverage**: >75%
- **Function Coverage**: >85%

Current test suite structure supports this with:
- 100+ unit/integration tests
- 30+ error handling tests
- 20+ performance tests
- 15+ security tests

---

## 🔗 Key Files

| File | Purpose |
|------|---------|
| `API_IMPLEMENTATION_GUIDE.md` | Complete API specification |
| `tests/test_comprehensive_api.py` | 100+ comprehensive tests |
| `tests/test_auth_api.py` | Auth-specific tests |
| `tests/conftest.py` | Pytest fixtures and mocks |
| `pytest.ini` | Test configuration |

---

## 📞 Quick Commands

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run specific test category
pytest tests/ -m auth
pytest tests/ -m integration

# Run single test
pytest tests/test_auth_api.py::TestAuthenticationAPI::test_login_success -v

# Generate HTML coverage report
pytest tests/ --cov=app --cov-report=html && open htmlcov/index.html
```

---

**Status**: ✅ Test suite complete and ready for API implementation

**Next Step**: Begin Phase 1 implementation following the checklist above
