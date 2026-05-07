from app.adapters.base import AdapterResult
from app.adapters.http_utils import build_fallback_result, get_json_with_candidates
from app.core.config import settings


class ResultManagerAdapter:
    async def get_test_runs(self) -> AdapterResult:
        payload, url, status, reason = await get_json_with_candidates(
            service="result-manager",
            base_url=settings.results_manager_url,
            paths=settings.results_manager_test_runs_paths,
            timeout=settings.http_timeout,
        )
        if payload is None:
            return build_fallback_result(
                service="result-manager",
                reason=reason or "upstream unavailable",
                data={"runs": []},
                url=url,
                status_code=status,
            )

        rows = self._extract_rows(payload)
        rows = [item for item in rows if str(item.get("test_run_name") or "").strip()]
        return AdapterResult(
            service="result-manager",
            source="real",
            data={"runs": rows},
            upstream_url=url,
            upstream_status_code=status,
        )

    @staticmethod
    def _extract_rows(payload: object) -> list[dict]:
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ["test_runs", "runs", "sessions", "data", "items"]:
                value = payload.get(key)
                if isinstance(value, list):
                    return value
        return []
