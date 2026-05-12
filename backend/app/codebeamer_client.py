from __future__ import annotations

import httpx
from .config import Settings
from .models import CodebeamerQuery, CodebeamerQueryResponse, TestCase
from .store import store


class CodebeamerClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _configured(self) -> bool:
        return bool(self.settings.codebeamer_base_url and self.settings.codebeamer_token)

    def _base(self) -> str:
        assert self.settings.codebeamer_base_url
        return self.settings.codebeamer_base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.settings.codebeamer_token}", "Accept": "application/json"}

    async def projects(self) -> list[str]:
        """Return project names from Codebeamer, or [] if not configured."""
        if not self._configured():
            return []
        url = f"{self._base()}/api/v3/projects"
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=self._headers())
            response.raise_for_status()
            data = response.json()
        items = data if isinstance(data, list) else data.get("items", data.get("projects", []))
        return [str(p.get("name") or p.get("title") or p) for p in items if p]

    async def trackers(self) -> list[str]:
        """Return tracker names from Codebeamer, or [] if not configured."""
        if not self._configured():
            return []
        url = f"{self._base()}/api/v3/trackers"
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=self._headers())
            response.raise_for_status()
            data = response.json()
        items = data if isinstance(data, list) else data.get("items", data.get("trackers", []))
        return [str(t.get("name") or t.get("title") or t) for t in items if t]

    async def query_test_cases(self, query: CodebeamerQuery) -> CodebeamerQueryResponse:
        if self._configured():
            return await self._query_remote(query)
        return self._query_local(query)

    def _query_local(self, query: CodebeamerQuery) -> CodebeamerQueryResponse:
        condition = query.condition.lower()
        items = store.test_cases
        if "approved" in condition:
            items = [item for item in items if item.status == "Approved"]
        if "critical" in condition:
            items = [item for item in items if item.priority == "Critical"]
        start = max(query.page - 1, 0) * query.page_size
        end = start + query.page_size
        return CodebeamerQueryResponse(total=len(items), items=items[start:end], connection_status="local-demo")

    async def _query_remote(self, query: CodebeamerQuery) -> CodebeamerQueryResponse:
        assert self.settings.codebeamer_base_url is not None
        assert self.settings.codebeamer_token is not None
        url = self._base() + self.settings.codebeamer_query_path
        headers = self._headers()
        payload = query.model_dump()
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            raw = response.json()
        items = [self._normalize_remote_item(item) for item in raw.get("items", [])]
        return CodebeamerQueryResponse(total=int(raw.get("total", len(items))), items=items, connection_status="remote")

    @staticmethod
    def _normalize_remote_item(item: dict) -> TestCase:
        item_id = str(item.get("id") or item.get("uri") or "CB-UNKNOWN")
        name = str(item.get("name") or item.get("summary") or "Unnamed Codebeamer test case")
        priority = str(item.get("priority") or "Medium")
        component = str(item.get("component") or item.get("area") or "General")
        status = str(item.get("status") or "Approved")
        if status not in {"Approved", "Draft", "Blocked"}:
            status = "Approved"
        return TestCase(
            id=item_id,
            name=name,
            priority=priority,
            component=component,
            status=status,  # type: ignore[arg-type]
            owner=str(item.get("owner") or "Codebeamer"),
            estimate=str(item.get("estimate") or "10m"),
            requirement_link=str(item.get("url") or ""),
            last_updated=str(item.get("lastUpdated") or item.get("modifiedAt") or "unknown"),
        )

        condition = query.condition.lower()
        items = store.test_cases
        if "approved" in condition:
            items = [item for item in items if item.status == "Approved"]
        if "critical" in condition:
            items = [item for item in items if item.priority == "Critical"]
        start = max(query.page - 1, 0) * query.page_size
        end = start + query.page_size
        return CodebeamerQueryResponse(total=len(items), items=items[start:end], connection_status="local-demo")

    async def _query_remote(self, query: CodebeamerQuery) -> CodebeamerQueryResponse:
        assert self.settings.codebeamer_base_url is not None
        assert self.settings.codebeamer_token is not None
        url = self.settings.codebeamer_base_url.rstrip("/") + self.settings.codebeamer_query_path
        headers = {"Authorization": f"Bearer {self.settings.codebeamer_token}", "Accept": "application/json"}
        payload = query.model_dump()
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            raw = response.json()
        items = [self._normalize_remote_item(item) for item in raw.get("items", [])]
        return CodebeamerQueryResponse(total=int(raw.get("total", len(items))), items=items, connection_status="remote")

    @staticmethod
    def _normalize_remote_item(item: dict) -> TestCase:
        item_id = str(item.get("id") or item.get("uri") or "CB-UNKNOWN")
        name = str(item.get("name") or item.get("summary") or "Unnamed Codebeamer test case")
        priority = str(item.get("priority") or "Medium")
        component = str(item.get("component") or item.get("area") or "General")
        status = str(item.get("status") or "Approved")
        if status not in {"Approved", "Draft", "Blocked"}:
            status = "Approved"
        return TestCase(
            id=item_id,
            name=name,
            priority=priority,
            component=component,
            status=status,  # type: ignore[arg-type]
            owner=str(item.get("owner") or "Codebeamer"),
            estimate=str(item.get("estimate") or "10m"),
            requirement_link=str(item.get("url") or ""),
            last_updated=str(item.get("lastUpdated") or item.get("modifiedAt") or "unknown"),
        )
