from fastapi import APIRouter, Depends

from app.core.dependencies import get_dashboard_service
from app.schemas.dashboard import (
    ActivitiesResponse,
    DashboardOverviewResponse,
    DashboardSummaryResponse,
    PlatformOverviewResponse,
    ProjectsResponse,
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/platform/overview", response_model=PlatformOverviewResponse)
async def platform_overview(service: DashboardService = Depends(get_dashboard_service)) -> PlatformOverviewResponse:
    return await service.get_platform_overview()


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
async def dashboard_overview(service: DashboardService = Depends(get_dashboard_service)) -> DashboardOverviewResponse:
    return await service.get_overview()


@router.get("/dashboard/summary", response_model=DashboardSummaryResponse)
async def dashboard_summary(service: DashboardService = Depends(get_dashboard_service)) -> DashboardSummaryResponse:
    return await service.get_summary()


@router.get("/projects", response_model=ProjectsResponse)
async def projects(service: DashboardService = Depends(get_dashboard_service)) -> ProjectsResponse:
    return await service.get_projects()


@router.get("/activities", response_model=ActivitiesResponse)
async def activities(service: DashboardService = Depends(get_dashboard_service)) -> ActivitiesResponse:
    return await service.get_activities()
