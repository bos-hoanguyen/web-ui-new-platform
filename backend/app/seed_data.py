from __future__ import annotations

from datetime import datetime, timedelta, timezone
from .models import ChartWidget, DeviceHost, DeviceStatus, KpiCard, RunningRun, RunStatus, TestCase, TestRun, CaseStatus

NOW = datetime.now(timezone.utc).replace(microsecond=0)


def seed_kpis() -> list[KpiCard]:
    return [
        KpiCard(label="Total Runs", value="1,284", trend="+8.4% vs last week", tone="neutral", sparkline=[18, 21, 19, 25, 31, 29, 34]),
        KpiCard(label="Pass Rate", value="94.2%", trend="+2.1% vs last week", tone="pass", sparkline=[82, 86, 84, 89, 91, 93, 94]),
        KpiCard(label="Fail Rate", value="4.7%", trend="-1.2% vs last week", tone="fail", sparkline=[8, 7, 6, 7, 5, 5, 4]),
        KpiCard(label="Running", value="3", trend="2 queued", tone="running", sparkline=[1, 2, 2, 3, 3, 2, 3]),
        KpiCard(label="Critical Fail", value="11", trend="CAN, Boot, Memory", tone="warning", sparkline=[16, 15, 14, 12, 13, 11, 11]),
        KpiCard(label="Avg Duration", value="37m", trend="-5m improvement", tone="pass", sparkline=[48, 46, 43, 42, 40, 38, 37]),
    ]


def seed_charts() -> list[ChartWidget]:
    return [
        ChartWidget(id="chart-pass-fail", title="Pass / Fail Trend", subtitle="Daily history under active filters", type="trend", size="wide", source="History DB", metric="pass_fail", group_by="date", data=[{"day":"Mon","pass":91,"fail":9},{"day":"Tue","pass":94,"fail":6},{"day":"Wed","pass":88,"fail":12},{"day":"Thu","pass":96,"fail":4},{"day":"Fri","pass":93,"fail":7}]),
        ChartWidget(id="chart-failure-category", title="Failure Category Breakdown", subtitle="Top failure classes", type="bar", size="normal", source="Result DB", metric="failures", group_by="category", data=[{"label":"Timeout","value":42},{"label":"CAN Signal","value":31},{"label":"Environment","value":18},{"label":"Assertion","value":14},{"label":"Token","value":9}]),
        ChartWidget(id="chart-stability", title="Test Stability Heatmap", subtitle="Flaky behavior across board pool", type="heatmap", size="normal", source="History DB", metric="stability", group_by="board"),
        ChartWidget(id="chart-device-runtime", title="Device Usage / Runtime", subtitle="Lab utilization and duration", type="timeline", size="wide", source="Runner Metrics", metric="duration", group_by="device"),
        ChartWidget(id="chart-distribution", title="Result Distribution", subtitle="Pass, fail, skipped, blocked", type="donut", size="normal", source="History DB", metric="status_distribution", group_by="status"),
        ChartWidget(id="chart-scatter", title="Duration vs Failure", subtitle="Regression risk outliers", type="scatter", size="normal", source="Analytics", metric="duration_failure", group_by="test_set"),
    ]


def seed_history() -> list[TestRun]:
    rows: list[TestRun] = []
    statuses = [RunStatus.PASS, RunStatus.FAIL, RunStatus.PASS, RunStatus.BLOCKED, RunStatus.PASS, RunStatus.FAIL, RunStatus.SKIPPED, RunStatus.PASS]
    boards = ["BOS-AURIX-01", "BOS-S32G-02", "BOS-J721E-03", "BOS-AURIX-04"]
    test_sets = ["BSP Smoke", "CAN Regression", "AI Runtime", "Boot Validation", "Memory Stress"]
    for idx in range(18):
        status = statuses[idx % len(statuses)]
        fail_count = 0 if status == RunStatus.PASS else (idx % 5) + 1
        pass_count = 110 + idx * 3
        start = NOW - timedelta(hours=idx * 8 + 2)
        finish = start + timedelta(minutes=28 + idx % 12)
        rows.append(TestRun(
            id=f"RUN-{2048 + idx}",
            project="ADAS BSP Platform" if idx % 2 else "Runtime SDK",
            test_set=test_sets[idx % len(test_sets)],
            platform="Linux/QNX" if idx % 3 else "Linux",
            board=boards[idx % len(boards)],
            host=f"lab-host-{idx % 6 + 1:02d}",
            status=status,
            pass_count=pass_count,
            fail_count=fail_count,
            skip_count=idx % 4,
            duration=f"{28 + idx % 12}m {10 + idx}s",
            owner="Hoa Nguyen" if idx % 3 == 0 else "SQA Automation",
            started_at=start,
            finished_at=finish if status != RunStatus.BLOCKED else None,
            artifacts=["console.log", "report.html", "trace.zip"] if status in {RunStatus.PASS, RunStatus.FAIL} else [],
        ))
    return rows


def seed_running() -> list[RunningRun]:
    return [
        RunningRun(id="RUN-3001", title="BSP Smoke", board="BOS-AURIX-01", host="lab-host-03", progress=42, elapsed="00:18:32", eta="00:24:10", phase="Executing TC-BOOT-019"),
        RunningRun(id="RUN-3002", title="CAN Regression", board="BOS-S32G-02", host="lab-host-04", progress=78, elapsed="00:31:11", eta="00:08:02", phase="Collecting CAN traces"),
        RunningRun(id="RUN-3003", title="AI Runtime", board="BOS-J721E-03", host="lab-host-05", progress=16, elapsed="00:06:45", eta="00:35:20", phase="Preparing model artifacts"),
    ]


def seed_test_cases() -> list[TestCase]:
    base = [
        ("CB-9012", "Boot time smoke validation", "Critical", "Boot", CaseStatus.APPROVED, "12m"),
        ("CB-9020", "CAN signal integrity regression", "High", "CAN", CaseStatus.APPROVED, "9m"),
        ("CB-9044", "Memory pressure long-run", "High", "Memory", CaseStatus.APPROVED, "18m"),
        ("CB-9051", "Diagnostic token refresh", "Medium", "Security", CaseStatus.DRAFT, "7m"),
        ("CB-9068", "Device recovery after brownout", "Critical", "Power", CaseStatus.APPROVED, "15m"),
        ("CB-9077", "Runtime model cold start", "High", "AI Runtime", CaseStatus.APPROVED, "11m"),
        ("CB-9089", "QNX network stack smoke", "Medium", "Networking", CaseStatus.BLOCKED, "10m"),
        ("CB-9094", "Artifact upload pipeline", "Low", "Infrastructure", CaseStatus.APPROVED, "5m"),
    ]
    return [
        TestCase(
            id=item[0],
            name=item[1],
            priority=item[2],
            component=item[3],
            status=item[4],
            owner="Hoa Nguyen" if idx % 2 == 0 else "Automation Team",
            estimate=item[5],
            requirement_link=f"https://codebeamer.local/item/{item[0]}",
            last_updated=(NOW - timedelta(days=idx + 1)).date().isoformat(),
        )
        for idx, item in enumerate(base)
    ]


def seed_devices() -> list[DeviceHost]:
    return [
        DeviceHost(board="BOS-AURIX-01", status=DeviceStatus.FREE, host="lab-host-03", owner="-", last_used="12m ago", capabilities=["CAN", "Boot", "Power"]),
        DeviceHost(board="BOS-S32G-02", status=DeviceStatus.RUNNING, host="lab-host-04", owner="Hoa Nguyen", last_used="now", capabilities=["CAN", "Ethernet", "QNX"]),
        DeviceHost(board="BOS-J721E-03", status=DeviceStatus.RESERVED, host="lab-host-05", owner="Automation", last_used="5m ago", capabilities=["AI Runtime", "GPU"]),
        DeviceHost(board="BOS-AURIX-04", status=DeviceStatus.OFFLINE, host="lab-host-02", owner="-", last_used="2d ago", capabilities=["CAN", "Memory"]),
        DeviceHost(board="BOS-S32G-05", status=DeviceStatus.FREE, host="lab-host-06", owner="-", last_used="44m ago", capabilities=["Networking", "QNX"]),
    ]
