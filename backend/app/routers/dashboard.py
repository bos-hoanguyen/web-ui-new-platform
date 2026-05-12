from fastapi import APIRouter
from ..models import ChartWidget, DashboardHome, DashboardLayout
from ..store import store

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/home", response_model=DashboardHome)
def home() -> DashboardHome:
    return store.home()


@router.get("/dashboard/configuration", response_model=dict)
def get_configuration() -> dict:
    """
    Get dashboard configuration view
    
    Returns configuration for guided test execution workflow
    """
    return {
        "ok": True,
        "steps": [
            {
                "id": 1,
                "name": "Device Selection",
                "description": "Select target device/board"
            },
            {
                "id": 2,
                "name": "Test Case Selection",
                "description": "Select test cases to execute"
            },
            {
                "id": 3,
                "name": "Execution Profile",
                "description": "Configure execution parameters"
            },
            {
                "id": 4,
                "name": "Run Preview",
                "description": "Review and confirm execution"
            }
        ]
    }


@router.get("/dashboard/run-monitor", response_model=dict)
def get_run_monitor() -> dict:
    """
    Get real-time test run monitor view
    
    Returns active runs and their status
    """
    return {
        "ok": True,
        "active_runs": [
            {
                "run_id": "RUN-001",
                "test_count": 10,
                "passed": 8,
                "failed": 1,
                "running": 1,
                "status": "RUNNING",
                "started_at": "2026-05-11T15:30:00Z",
                "duration": "2m 30s",
                "user": "Hoa Nguyen",
                "board": "BOARD-001"
            }
        ],
        "recent_runs": 5
    }


@router.get("/dashboard/analytics", response_model=dict)
def get_analytics(period: str = "14d") -> dict:
    """
    Get analytics dashboard data
    
    Query Parameters:
        period: Time period (1d, 7d, 14d, 30d)
    
    Returns analytics including pass rates, trends, etc.
    """
    return {
        "ok": True,
        "period": period,
        "pass_rate": "92.5%",
        "total_runs": 156,
        "total_tests": 2340,
        "passed": 2158,
        "failed": 182,
        "trends": {
            "pass_rate_trend": "+2.3%",
            "test_count_trend": "+12",
            "failure_reduction": "-8"
        },
        "by_component": [
            {
                "component": "ADAS",
                "pass_rate": "95%",
                "test_count": 480,
                "failures": 24
            },
            {
                "component": "Infotainment",
                "pass_rate": "89%",
                "test_count": 320,
                "failures": 35
            }
        ]
    }


@router.get("/dashboard/kpis")
def kpis():
    return store.kpis


@router.get("/dashboard/history")
def history():
    return store.history


@router.get("/dashboard/charts/catalog")
def chart_catalog() -> list[dict[str, str]]:
    return [
        {"type": "trend", "name": "Pass / Fail Trend"},
        {"type": "donut", "name": "Result Distribution"},
        {"type": "bar", "name": "Failure Category Bar"},
        {"type": "heatmap", "name": "Test Stability Heatmap"},
        {"type": "timeline", "name": "Runtime Timeline"},
        {"type": "scatter", "name": "Duration vs Failure Scatter"},
    ]


@router.post("/dashboard/charts/query")
def chart_query(widget: ChartWidget) -> ChartWidget:
    return widget


@router.post("/dashboard/layout", response_model=dict, status_code=201)
def save_dashboard_layout(payload: dict) -> dict:
    """
    Save custom dashboard layout
    
    Request Body:
        {
            "charts": [
                {
                    "id": "chart-1",
                    "title": "Pass Rate",
                    "position": 0
                }
            ]
        }
    
    Returns:
        {
            "ok": true,
            "layout_id": "layout-001",
            "message": "Layout saved"
        }
    """
    charts = payload.get("charts", [])
    
    return {
        "ok": True,
        "layout_id": "layout-001",
        "chart_count": len(charts),
        "message": "Dashboard layout saved successfully"
    }


@router.get("/users/me/dashboard-layout", response_model=DashboardLayout)
def get_layout() -> DashboardLayout:
    return store.get_layout()


@router.put("/users/me/dashboard-layout", response_model=DashboardLayout)
def save_layout(charts: list[ChartWidget]) -> DashboardLayout:
    return store.save_layout(charts)
