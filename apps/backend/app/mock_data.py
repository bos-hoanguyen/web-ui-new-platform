from app.models import (
    ActivitiesList,
    ActivityItem,
    DashboardOverview,
    DashboardSummary,
    OverviewCard,
    PlatformOverview,
    ProjectsList,
    ProjectSummary,
    SummaryMetric,
)


def get_platform_overview() -> PlatformOverview:
    return PlatformOverview(
        environment="staging",
        generatedAt="2026-05-07T09:00:00Z",
        summary=[
            SummaryMetric(
                label="Active workspaces",
                value="12",
                trend="+3 this week",
            ),
            SummaryMetric(
                label="Passing validations",
                value="27",
                trend="94% success rate",
            ),
            SummaryMetric(
                label="Open incidents",
                value="2",
                trend="-1 since yesterday",
            ),
        ],
        projects=[
            ProjectSummary(
                id="platform-core",
                name="Platform Core",
                status="On track",
                owner="Builder Agent",
                completion=72,
            ),
            ProjectSummary(
                id="browser-validation",
                name="Browser Validation",
                status="Needs review",
                owner="QA Loop",
                completion=58,
            ),
            ProjectSummary(
                id="release-orchestration",
                name="Release Orchestration",
                status="Blocked",
                owner="Ops Console",
                completion=41,
            ),
        ],
        activity=[
            ActivityItem(
                id="evt-001",
                title="Backend contract published",
                description="Platform overview payload is now available for frontend integration.",
                timestamp="2h ago",
            ),
            ActivityItem(
                id="evt-002",
                title="Frontend dashboard synced",
                description="Vue client now renders summary cards, activity, and project health.",
                timestamp="45m ago",
            ),
            ActivityItem(
                id="evt-003",
                title="Validation smoke suite enabled",
                description="Blank-screen and missing-data checks are active in the validation workflow.",
                timestamp="10m ago",
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Phase-1 dedicated mock data functions
# ---------------------------------------------------------------------------


def get_dashboard_overview() -> DashboardOverview:
    """Phase-1 mock: platform status overview cards."""
    return DashboardOverview(
        environment="staging",
        generatedAt="2026-05-07T09:00:00Z",
        cards=[
            OverviewCard(
                id="platform-health",
                title="Platform Health",
                status="healthy",
                value="All systems operational",
                description="No critical alerts or degraded services detected.",
            ),
            OverviewCard(
                id="build-status",
                title="Build Status",
                status="passing",
                value="v0.1.0 — latest",
                description="All make targets pass: bootstrap, build, test, validate.",
            ),
            OverviewCard(
                id="agent-loop",
                title="Agent Loop",
                status="active",
                value="3 agents running",
                description="Architect, Builder, and Validation agents are active.",
            ),
            OverviewCard(
                id="deployment-env",
                title="Deployment",
                status="deployed",
                value="staging",
                description="Frontend on :5176, backend on :8000. Phase-1 mock data.",
            ),
        ],
    )


def get_dashboard_summary() -> DashboardSummary:
    """Phase-1 mock: summary metrics."""
    return DashboardSummary(
        metrics=[
            SummaryMetric(label="Active workspaces", value="12", trend="+3 this week"),
            SummaryMetric(label="Passing validations", value="27", trend="94% success rate"),
            SummaryMetric(label="Open incidents", value="2", trend="-1 since yesterday"),
        ],
    )


def get_projects() -> ProjectsList:
    """Phase-1 mock: project delivery watchlist."""
    return ProjectsList(
        projects=[
            ProjectSummary(
                id="platform-core",
                name="Platform Core",
                status="On track",
                owner="Builder Agent",
                completion=72,
            ),
            ProjectSummary(
                id="browser-validation",
                name="Browser Validation",
                status="Needs review",
                owner="QA Loop",
                completion=58,
            ),
            ProjectSummary(
                id="release-orchestration",
                name="Release Orchestration",
                status="Blocked",
                owner="Ops Console",
                completion=41,
            ),
        ],
    )


def get_activities() -> ActivitiesList:
    """Phase-1 mock: recent platform activity events."""
    return ActivitiesList(
        activities=[
            ActivityItem(
                id="evt-001",
                title="Backend contract published",
                description="Platform overview payload is now available for frontend integration.",
                timestamp="2h ago",
            ),
            ActivityItem(
                id="evt-002",
                title="Frontend dashboard synced",
                description="Vue client now renders summary cards, activity, and project health.",
                timestamp="45m ago",
            ),
            ActivityItem(
                id="evt-003",
                title="Validation smoke suite enabled",
                description="Blank-screen and missing-data checks active in the validation workflow.",
                timestamp="10m ago",
            ),
        ],
    )