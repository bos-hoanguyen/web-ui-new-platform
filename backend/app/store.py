from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Iterable
from .models import ChartWidget, CreateRunRequest, DashboardFilter, DashboardHome, DashboardLayout, DeviceHost, DeviceStatus, KpiCard, RunningRun, RunStatus, TestCase, TestRun, User
from .database import db


class MemoryStore:
    def __init__(self) -> None:
        self.user = db.default_user()
        self.filters = DashboardFilter()
        now = datetime.now(timezone.utc)
        self.kpis: list[KpiCard] = [
            KpiCard(
                label="Pass Rate",
                value="92.5%",
                trend="+2.3%",
                tone="positive",
                sparkline=[88, 89, 90, 91, 92, 93],
            )
        ]
        self.charts: list[ChartWidget] = [
            ChartWidget(
                id="chart-pass-trend",
                title="Pass / Fail Trend",
                subtitle="Last 7 runs",
                type="trend",
                size="large",
                source="local",
                metric="pass_rate",
                group_by="date",
            )
        ]
        self.history: list[TestRun] = [
            TestRun(
                id="RUN-2999",
                project="ADAS BSP Platform",
                test_set="Smoke Suite",
                platform="Linux",
                board="BOARD-001",
                host="HOST-001",
                status=RunStatus.PASS,
                pass_count=42,
                fail_count=1,
                skip_count=2,
                duration="00:18:31",
                owner="Hoa Nguyen",
                started_at=now,
                finished_at=now,
                artifacts=["report.html"],
            )
        ]
        self.running: list[RunningRun] = []
        self.test_cases: list[TestCase] = [
            TestCase(
                id="TC-001",
                name="AEB System Activation",
                priority="Critical",
                component="ADAS",
                status="Approved",
                owner="Hoa Nguyen",
                estimate="15m",
                requirement_link="REQ-001",
                last_updated=now.isoformat(),
            )
        ]
        self.devices: list[DeviceHost] = [
            DeviceHost(
                board="BOARD-001",
                status=DeviceStatus.FREE,
                host="HOST-001",
                owner="Lab",
                last_used=now.isoformat(),
                capabilities=["serial", "network"],
            )
        ]
        self.sessions: dict[str, str] = {}
        self.logs: dict[str, list[str]] = {}

    def login(self, username: str) -> str:
        token = secrets.token_urlsafe(24)
        self.sessions[token] = username
        return token

    def home(self) -> DashboardHome:
        return DashboardHome(
            filters=self.filters,
            kpis=self.kpis,
            charts=self.charts,
            history=self.history,
            running=self.running,
            test_cases=self.test_cases,
            devices=self.devices,
        )

    def get_layout(self) -> DashboardLayout:
        return DashboardLayout(charts=self.charts, updated_at=datetime.now(timezone.utc))

    def save_layout(self, charts: Iterable[ChartWidget]) -> DashboardLayout:
        self.charts = list(charts)
        return self.get_layout()

    def get_run(self, run_id: str) -> TestRun | RunningRun | None:
        for run in self.running:
            if run.id == run_id:
                return run
        for run in self.history:
            if run.id == run_id:
                return run
        return None

    def create_run(self, request: CreateRunRequest) -> RunningRun:
        run_id = f"RUN-{3000 + len(self.running) + 1}"
        run = RunningRun(
            id=run_id,
            title=request.profile.name,
            board=request.device.board,
            host=request.device.host,
            progress=1,
            elapsed="00:00:01",
            eta="00:42:00",
            phase=f"Queued {len(request.test_case_ids)} test cases",
            status=RunStatus.RUNNING,
        )
        self.running.insert(0, run)
        self.logs[run_id] = [
            f"{run_id} created by {request.owner}",
            f"reserved {request.device.board} on {request.device.host}",
            f"execution command: {request.profile.command}",
        ]
        return run

    def cancel_run(self, run_id: str) -> RunningRun | None:
        for run in self.running:
            if run.id == run_id:
                run.status = RunStatus.CANCELLED
                run.phase = "Cancel requested by user"
                self.logs.setdefault(run_id, []).append("cancel requested; stopping runner")
                return run
        return None

    def append_log(self, run_id: str, line: str) -> list[str]:
        buffer = self.logs.setdefault(run_id, [])
        buffer.append(line)
        return buffer[-200:]


store = MemoryStore()
