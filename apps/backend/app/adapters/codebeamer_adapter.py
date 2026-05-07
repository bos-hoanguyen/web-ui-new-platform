import httpx

from app.adapters.base import AdapterResult
from app.core.config import settings


class CodebeamerAdapter:
    async def get_test_sets(self) -> AdapterResult:
        url = f"{settings.app_backend_url}{settings.cb_test_sets_path}?test_set_id=238839&page_size=500"
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            payload = response.json()
            return AdapterResult(source="real", data={"test_sets": self._extract_rows(payload)})
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"test_sets": [], "error": str(exc)})

    async def get_test_set_items(self, test_set_id: int) -> AdapterResult:
        url = f"{settings.app_backend_url}{settings.cb_test_set_items_path}?test_set_id={test_set_id}"
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            return AdapterResult(source="real", data=response.json())
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"items": [], "error": str(exc)})

    async def get_tracker_children(self, page: int, page_size: int) -> AdapterResult:
        url = (
            f"{settings.app_backend_url}{settings.cb_trackers_children_path}"
            f"?tracker_id=238730&page={page}&page_size={page_size}"
        )
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            return AdapterResult(source="real", data=response.json())
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"items": [], "error": str(exc)})

    async def get_item_children(self, item_id: int, page: int, page_size: int) -> AdapterResult:
        url = (
            f"{settings.app_backend_url}{settings.cb_items_children_path}"
            f"?item_id={item_id}&page={page}&page_size={page_size}"
        )
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            return AdapterResult(source="real", data=response.json())
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"items": [], "error": str(exc)})

    async def get_testcase_statuses(self, automation_status: str | None = None) -> AdapterResult:
        url = f"{settings.app_backend_url}{settings.web_support_testcases_path}"
        if automation_status:
            url += f"?automation_status={automation_status}"
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            return AdapterResult(source="real", data=response.json())
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"items": [], "error": str(exc)})

    @staticmethod
    def _extract_rows(payload: object) -> list[dict]:
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ["items", "data", "results", "trackerItems", "itemRefs", "testSets", "test_sets"]:
                value = payload.get(key)
                if isinstance(value, list):
                    return value
        return []
