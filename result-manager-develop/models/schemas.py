from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
from enum import Enum


# --- Enums ---
class TestCaseStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"

class TestCaseResult(str, Enum):
    NO_RESULT = ""
    PASS = "PASS"
    FAIL = "FAIL"
    ABORTED = "ABORTED"

class TestRunStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"

# 1. Initialize Test Session
class HostInfo(BaseModel):
    name: str
    id: str

class TestResult(BaseModel):
    nodeid: str = ""
    status: TestCaseStatus = TestCaseStatus.PENDING
    result: Optional[TestCaseResult] = TestCaseResult.NO_RESULT
    duration: float = 0.0

class Artifact(BaseModel):
    file_id: str
    filename: str
    content_type: str
    uploaded_at: datetime
    size: int

class TestRun(BaseModel):
    host: HostInfo
    board: str
    status: Optional[TestRunStatus] = None
    test_set_id: Optional[int] = None
    upload_to_codebeamer: bool = False
    test_run_name: Optional[str] = None
    test_description: Optional[str] = None
    test_suite: Optional[str] = None
    selected_test_cases: Optional[Dict[str, TestResult]] = None
    artifact: Optional[Artifact] = None

class ExportToCodebeamerRequest(BaseModel):
    external_test_run_id: str
    parent_result_propagation: bool = True

class ExportToCodebeamerResponse(BaseModel):
    status: str
    external_url: str
    external_test_run_id: str
    parent_result_propagation: bool
    test_cases_exported: int
