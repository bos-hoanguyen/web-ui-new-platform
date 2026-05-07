import httpx

from app.adapters.base import AdapterResult
from app.core.config import settings


class ResultManagerAdapter:
    async def get_test_runs(self) -> AdapterResult:
        url = f"{settings.results_manager_url}{settings.results_manager_test_runs_path}"
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            payload = response.json()
            rows = self._extract_rows(payload)
            rows = [item for item in rows if str(item.get("test_run_name") or "").strip()]
            return AdapterResult(source="real", data={"runs": rows})
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"runs": [], "error": str(exc)})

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
