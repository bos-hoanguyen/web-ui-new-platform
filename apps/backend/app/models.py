from pydantic import BaseModel, Field


class SummaryMetric(BaseModel):
    label: str
    value: str
    trend: str


class ProjectSummary(BaseModel):
    id: str
    name: str
    status: str
    owner: str
    completion: int = Field(ge=0, le=100)


class ActivityItem(BaseModel):
    id: str
    title: str
    description: str
    timestamp: str


class PlatformOverview(BaseModel):
    environment: str
    generatedAt: str
    summary: list[SummaryMetric]
    projects: list[ProjectSummary]
    activity: list[ActivityItem]


# ---------------------------------------------------------------------------
# Phase-1 dedicated dashboard models
# ---------------------------------------------------------------------------


class OverviewCard(BaseModel):
    """Phase-1 mock: a single status card in the dashboard overview section."""

    id: str
    title: str
    status: str
    value: str
    description: str


class DashboardOverview(BaseModel):
    """Phase-1 mock: top-level dashboard section with platform status cards."""

    environment: str
    generatedAt: str
    cards: list[OverviewCard]


class DashboardSummary(BaseModel):
    """Phase-1 mock: summary metrics section."""

    metrics: list[SummaryMetric]


class ProjectsList(BaseModel):
    """Phase-1 mock: project delivery watchlist."""

    projects: list[ProjectSummary]


class ActivitiesList(BaseModel):
    """Phase-1 mock: recent platform activity events."""

    activities: list[ActivityItem]