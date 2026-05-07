from datetime import datetime, timezone

from app.adapters.codebeamer_adapter import CodebeamerAdapter
from app.adapters.dut_adapter import DutAdapter
from app.adapters.result_manager_adapter import ResultManagerAdapter
from app.adapters.test_manager_adapter import TestManagerAdapter
from sqlalchemy.exc import OperationalError

from app.repositories.database import SessionLocal, User, init_db
from app.schemas.dashboard import (
    ActivitiesResponse,
    ActivityItem,
    DashboardOverviewResponse,
    DashboardSummaryResponse,
    IntegrationStatusItem,
    IntegrationsStatusResponse,
    OverviewCard,
    PlatformOverviewResponse,
    ProjectSummary,
    ProjectsResponse,
    SummaryMetric,
)


class DashboardService:
    def __init__(
        self,
        dut_adapter: DutAdapter,
        result_manager_adapter: ResultManagerAdapter,
        codebeamer_adapter: CodebeamerAdapter,
        test_manager_adapter: TestManagerAdapter,
    ):
        self.dut_adapter = dut_adapter
        self.result_manager_adapter = result_manager_adapter
        self.codebeamer_adapter = codebeamer_adapter
        self.test_manager_adapter = test_manager_adapter

    async def get_overview(self) -> DashboardOverviewResponse:
        devices = await self.dut_adapter.get_devices()
        runs = await self.result_manager_adapter.get_test_runs()
        test_sets = await self.codebeamer_adapter.get_test_sets()

        boards = devices.data.get("boards", [])
        hosts = devices.data.get("hosts", [])
        run_rows = runs.data.get("runs", [])
        set_rows = test_sets.data.get("test_sets", [])

        used_boards = 0
        for item in boards:
            if isinstance(item, dict):
                if bool(item.get("dynamic", {}).get("is_used", item.get("is_used", False))):
                    used_boards += 1
        running_runs = sum(1 for item in run_rows if str(item.get("status") or item.get("session_status") or "").upper() == "RUNNING")

        source, reason = self._merge_sources([devices.source, runs.source, test_sets.source], [devices.reason, runs.reason, test_sets.reason])
        cards = [
            OverviewCard(
                id="device-pool",
                title="Device Pool",
                status="healthy" if boards else "warning",
                value=f"{len(boards)} boards / {len(hosts)} hosts",
                description=f"{used_boards} board(s) currently in use.",
            ),
            OverviewCard(
                id="result-manager",
                title="Result Manager",
                status="active" if runs.source == "real" else "fallback",
                value=f"{len(run_rows)} visible test run(s)",
                description=f"{running_runs} run(s) currently running.",
            ),
            OverviewCard(
                id="codebeamer",
                title="CodeBeamer",
                status="connected" if test_sets.source == "real" else "fallback",
                value=f"{len(set_rows)} test set(s)",
                description="Legacy CodeBeamer integration via backend BFF adapter.",
            ),
        ]

        if source != "real":
            cards.append(
                OverviewCard(
                    id="integration-fallback",
                    title="Integration Status",
                    status=source,
                    value="Fallback mode",
                    description=reason or "One or more upstream systems are unavailable.",
                )
            )

        return DashboardOverviewResponse(
            source=source,
            reason=reason,
            environment="staging",
            generatedAt=datetime.now(timezone.utc).isoformat(),
            cards=cards,
        )

    async def get_summary(self) -> DashboardSummaryResponse:
        runs = await self.result_manager_adapter.get_test_runs()
        test_sets = await self.codebeamer_adapter.get_test_sets()

        run_rows = runs.data.get("runs", [])
        test_set_rows = test_sets.data.get("test_sets", [])

        running_count = sum(1 for item in run_rows if str(item.get("status") or item.get("session_status") or "").upper() == "RUNNING")
        complete_count = sum(1 for item in run_rows if str(item.get("status") or item.get("session_status") or "").upper() in {"COMPLETE", "COMPLETED"})
        db_users = self._count_users()

        source, reason = self._merge_sources([runs.source, test_sets.source], [runs.reason, test_sets.reason])

        metrics = [
            SummaryMetric(label="Registered users", value=str(db_users), trend="Cookie-session enabled auth"),
            SummaryMetric(label="CodeBeamer test sets", value=str(len(test_set_rows)), trend="Synced from legacy integration"),
            SummaryMetric(label="Result manager runs", value=str(len(run_rows)), trend=f"{running_count} running / {complete_count} completed"),
        ]

        return DashboardSummaryResponse(source=source, reason=reason, metrics=metrics)

    async def get_projects(self) -> ProjectsResponse:
        test_sets = await self.codebeamer_adapter.get_test_sets()
        rows = test_sets.data.get("test_sets", [])

        projects: list[ProjectSummary] = []
        for index, item in enumerate(rows[:8]):
            name = str(item.get("name") or item.get("title") or f"Test Set {index + 1}")
            item_id = str(item.get("id") or item.get("itemId") or f"cb-set-{index}")
            projects.append(
                ProjectSummary(
                    id=item_id,
                    name=name,
                    status="Active" if test_sets.source == "real" else "Fallback",
                    owner="CodeBeamer",
                    completion=50,
                )
            )

        source = test_sets.source
        reason = test_sets.reason
        if not projects:
            source = "fallback" if source == "real" else source
            reason = reason or "upstream unavailable"

        return ProjectsResponse(source=source, reason=reason, projects=projects)

    async def get_activities(self) -> ActivitiesResponse:
        runs = await self.result_manager_adapter.get_test_runs()
        rows = runs.data.get("runs", [])

        activities: list[ActivityItem] = []
        for index, item in enumerate(rows[:8]):
            run_name = str(item.get("test_run_name") or f"Run {index + 1}")
            session_id = str(item.get("session_id") or item.get("id") or f"session-{index + 1}")
            status = str(item.get("status") or item.get("session_status") or "UNKNOWN")
            saved_at = str(item.get("saved_at") or item.get("created_at") or "recently")
            activities.append(
                ActivityItem(
                    id=session_id,
                    title=f"{run_name}",
                    description=f"Result manager status: {status}",
                    timestamp=saved_at,
                )
            )

        source = runs.source
        reason = runs.reason
        if not activities:
            source = "fallback" if source == "real" else source
            reason = reason or "upstream unavailable"

        return ActivitiesResponse(source=source, reason=reason, activities=activities)

    async def get_platform_overview(self) -> PlatformOverviewResponse:
        summary = await self.get_summary()
        projects = await self.get_projects()
        activities = await self.get_activities()
        source, reason = self._merge_sources(
            [summary.source, projects.source, activities.source],
            [summary.reason, projects.reason, activities.reason],
        )

        return PlatformOverviewResponse(
            environment="staging",
            generatedAt=datetime.now(timezone.utc).isoformat(),
            source=source,
            reason=reason,
            summary=summary.metrics,
            projects=projects.projects,
            activity=activities.activities,
        )

    async def get_integrations_status(self, jira_token: str | None = None) -> IntegrationsStatusResponse:
        devices = await self.dut_adapter.get_devices()
        runs = await self.result_manager_adapter.get_test_runs()
        test_sets = await self.codebeamer_adapter.get_test_sets()
        test_manager_probe = await self.test_manager_adapter.get_pollux_date_id("__healthcheck__")

        db_ok, db_reason = self._database_health()
        database_item = IntegrationStatusItem(
            name="database",
            status="ok" if db_ok else "fallback",
            source="real" if db_ok else "fallback",
            reason=db_reason,
            upstreamUrl="sqlite:///apps/backend/auth.db",
            upstreamStatusCode=200 if db_ok else None,
        )

        jira_source = "real" if jira_token else "fallback"
        jira_reason = None if jira_token else "jira token not configured"
        jira_item = IntegrationStatusItem(
            name="jira",
            status="ok" if jira_source == "real" else "fallback",
            source=jira_source,
            reason=jira_reason,
            upstreamUrl=None,
            upstreamStatusCode=None,
        )

        integrations = [
            database_item,
            self._integration_item(
                "result-manager",
                runs.source,
                runs.reason,
                getattr(runs, "upstream_url", None),
                getattr(runs, "upstream_status_code", None),
            ),
            self._integration_item(
                "test-manager",
                test_manager_probe.source,
                test_manager_probe.reason,
                getattr(test_manager_probe, "upstream_url", None),
                getattr(test_manager_probe, "upstream_status_code", None),
            ),
            self._integration_item(
                "codebeamer",
                test_sets.source,
                test_sets.reason,
                getattr(test_sets, "upstream_url", None),
                getattr(test_sets, "upstream_status_code", None),
            ),
            jira_item,
        ]

        source, reason = self._merge_sources(
            [item.source for item in integrations],
            [item.reason for item in integrations],
        )

        # Promote DUT/board availability into database health reason if DUT is unavailable.
        if devices.source != "real" and database_item.reason is None:
            database_item.reason = devices.reason

        return IntegrationsStatusResponse(source=source, reason=reason, integrations=integrations)

    @staticmethod
    def _merge_sources(sources: list[str], reasons: list[str | None]) -> tuple[str, str | None]:
        if all(item == "real" for item in sources):
            return "real", None
        filtered = [item for item in reasons if item]
        if any(item == "unavailable" for item in sources):
            return "unavailable", "; ".join(filtered) if filtered else "upstream unavailable"
        return "fallback", "; ".join(filtered) if filtered else "upstream unavailable"

    @staticmethod
    def _integration_item(
        name: str,
        source: str,
        reason: str | None,
        upstream_url: str | None,
        upstream_status_code: int | None,
    ) -> IntegrationStatusItem:
        if source == "real":
            status = "ok"
        elif source == "unavailable":
            status = "unavailable"
        else:
            status = "fallback"
        return IntegrationStatusItem(
            name=name,
            status=status,
            source=source,
            reason=reason,
            upstreamUrl=upstream_url,
            upstreamStatusCode=upstream_status_code,
        )

    @staticmethod
    def _database_health() -> tuple[bool, str | None]:
        init_db()
        with SessionLocal() as db:
            try:
                db.query(User).count()
            except OperationalError:
                return False, "database unavailable"
        return True, None

    @staticmethod
    def _count_users() -> int:
        init_db()
        with SessionLocal() as db:
            try:
                return db.query(User).count()
            except OperationalError:
                return 0
