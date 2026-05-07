from typing import Literal

from pydantic import BaseModel, Field

SourceType = Literal["real", "fallback", "unavailable"]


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


class OverviewCard(BaseModel):
    id: str
    title: str
    status: str
    value: str
    description: str


class DashboardOverviewResponse(BaseModel):
    source: SourceType
    reason: str | None = None
    environment: str
    generatedAt: str
    cards: list[OverviewCard]


class DashboardSummaryResponse(BaseModel):
    source: SourceType
    reason: str | None = None
    metrics: list[SummaryMetric]


class ProjectsResponse(BaseModel):
    source: SourceType
    reason: str | None = None
    projects: list[ProjectSummary]


class ActivitiesResponse(BaseModel):
    source: SourceType
    reason: str | None = None
    activities: list[ActivityItem]


class PlatformOverviewResponse(BaseModel):
    environment: str
    generatedAt: str
    source: SourceType
    reason: str | None = None
    summary: list[SummaryMetric]
    projects: list[ProjectSummary]
    activity: list[ActivityItem]


class IntegrationStatusItem(BaseModel):
    name: str
    status: Literal["ok", "fallback", "unavailable"]
    source: SourceType
    reason: str | None = None
    upstreamUrl: str | None = None
    upstreamStatusCode: int | None = None


class IntegrationsStatusResponse(BaseModel):
    source: SourceType
    reason: str | None = None
    integrations: list[IntegrationStatusItem]
