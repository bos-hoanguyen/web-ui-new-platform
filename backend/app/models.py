from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class RunStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    RUNNING = "RUNNING"
    BLOCKED = "BLOCKED"
    SKIPPED = "SKIPPED"
    CANCELLED = "CANCELLED"


class CaseStatus(str, Enum):
    APPROVED = "Approved"
    DRAFT = "Draft"
    BLOCKED = "Blocked"


class DeviceStatus(str, Enum):
    FREE = "Free"
    RUNNING = "Running"
    OFFLINE = "Offline"
    RESERVED = "Reserved"


class User(BaseModel):
    id: str
    name: str
    email: str
    role: str
    title: str
    avatar: str


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    token: str
    user: User


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    name: str = Field(min_length=1, max_length=128)
    email: str = Field(min_length=3, max_length=256)
    password: str = Field(min_length=6, max_length=256)


class RegisterResponse(BaseModel):
    token: str
    user: User
    message: str


class ForgotPasswordRequest(BaseModel):
    username_or_email: str = Field(min_length=1, max_length=256)


class ForgotPasswordResponse(BaseModel):
    ok: bool
    message: str
    temporary_password: str | None = None


class DashboardFilter(BaseModel):
    date_range: str = "Last 14 days"
    project: str = "All Projects"
    platform: str = "All Platforms"
    board: str = "All Boards"
    status: str = "All Statuses"
    owner: str = "All Owners"
    test_set: str = "All Test Sets"


class KpiCard(BaseModel):
    label: str
    value: str
    trend: str
    tone: str
    sparkline: list[int]


class ChartWidget(BaseModel):
    id: str
    title: str
    subtitle: str
    type: str
    size: str
    source: str
    metric: str = "pass_rate"
    group_by: str = "date"
    refresh_interval: int = 60
    data: list[dict[str, Any]] = Field(default_factory=list)


class TestRun(BaseModel):
    id: str
    project: str
    test_set: str
    platform: str
    board: str
    host: str
    status: RunStatus
    pass_count: int
    fail_count: int
    skip_count: int
    duration: str
    owner: str
    started_at: datetime
    finished_at: datetime | None = None
    artifacts: list[str] = Field(default_factory=list)


class RunningRun(BaseModel):
    id: str
    title: str
    board: str
    host: str
    progress: int
    elapsed: str
    eta: str
    phase: str
    status: RunStatus = RunStatus.RUNNING


class TestCase(BaseModel):
    id: str
    name: str
    priority: str
    component: str
    status: CaseStatus
    owner: str
    estimate: str
    requirement_link: str | None = None
    last_updated: str


class DeviceHost(BaseModel):
    board: str
    status: DeviceStatus
    host: str
    owner: str
    last_used: str
    capabilities: list[str] = Field(default_factory=list)


class ExecutionProfile(BaseModel):
    name: str = "BSP Smoke Default"
    command: str = "pytest -m smoke --target ${BOARD}"
    environment: str = "lab-staging"
    retries: int = 1
    timeout_minutes: int = 60
    parallelism: int = 2
    artifact_rules: list[str] = Field(default_factory=lambda: ["console.log", "report.html", "trace.zip"])


class CodebeamerQuery(BaseModel):
    project: str
    tracker: str
    fields: list[str] = Field(default_factory=lambda: ["ID", "Name", "Priority", "Component", "Status"])
    condition: str = "Status = Approved"
    page: int = 1
    page_size: int = 25


class CodebeamerQueryResponse(BaseModel):
    total: int
    items: list[TestCase]
    connection_status: str


class CreateRunRequest(BaseModel):
    test_case_ids: list[str]
    profile: ExecutionProfile
    device: DeviceHost
    owner: str = "Hoa Nguyen"


class ValidationItem(BaseModel):
    label: str
    valid: bool
    message: str


class DashboardHome(BaseModel):
    filters: DashboardFilter
    kpis: list[KpiCard]
    charts: list[ChartWidget]
    history: list[TestRun]
    running: list[RunningRun]
    test_cases: list[TestCase]
    devices: list[DeviceHost]


class DashboardLayout(BaseModel):
    charts: list[ChartWidget]
    updated_at: datetime
