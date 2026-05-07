from app.adapters.base import AdapterResult
from app.adapters.http_utils import build_fallback_result, get_json_with_candidates
from app.core.config import settings


class CodebeamerAdapter:
    async def get_test_sets(self) -> AdapterResult:
        payload, url, status, reason = await get_json_with_candidates(
            service="codebeamer",
            base_url=settings.app_backend_url,
            paths=settings.cb_test_sets_paths,
            timeout=settings.http_timeout,
            params={"test_set_id": settings.cb_test_set_tracker_id, "page_size": 500},
        )
        if payload is None:
            return build_fallback_result(
                service="codebeamer",
                reason=reason or "upstream unavailable",
                data={"test_sets": []},
                url=url,
                status_code=status,
            )
        return AdapterResult(
            service="codebeamer",
            source="real",
            data={"test_sets": self._extract_rows(payload)},
            upstream_url=url,
            upstream_status_code=status,
        )

    async def get_test_set_items(self, test_set_id: int) -> AdapterResult:
        payload, url, status, reason = await get_json_with_candidates(
            service="codebeamer",
            base_url=settings.app_backend_url,
            paths=settings.cb_test_set_items_paths,
            timeout=settings.http_timeout,
            params={"test_set_id": test_set_id},
        )
        if payload is None:
            return build_fallback_result(
                service="codebeamer",
                reason=reason or "upstream unavailable",
                data={"items": []},
                url=url,
                status_code=status,
            )
        if isinstance(payload, dict):
            return AdapterResult(
                service="codebeamer",
                source="real",
                data=payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="codebeamer",
            source="real",
            data={"items": payload},
            upstream_url=url,
            upstream_status_code=status,
        )

    async def get_tracker_children(self, page: int, page_size: int) -> AdapterResult:
        payload, url, status, reason = await get_json_with_candidates(
            service="codebeamer",
            base_url=settings.app_backend_url,
            paths=settings.cb_trackers_children_paths,
            timeout=settings.http_timeout,
            params={"tracker_id": settings.cb_feature_tracker_id, "page": page, "page_size": page_size},
        )
        if payload is None:
            return build_fallback_result(
                service="codebeamer",
                reason=reason or "upstream unavailable",
                data={"items": []},
                url=url,
                status_code=status,
            )
        if isinstance(payload, dict):
            return AdapterResult(
                service="codebeamer",
                source="real",
                data=payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="codebeamer",
            source="real",
            data={"items": payload},
            upstream_url=url,
            upstream_status_code=status,
        )

    async def get_item_children(self, item_id: int, page: int, page_size: int) -> AdapterResult:
        payload, url, status, reason = await get_json_with_candidates(
            service="codebeamer",
            base_url=settings.app_backend_url,
            paths=settings.cb_items_children_paths,
            timeout=settings.http_timeout,
            params={"item_id": item_id, "page": page, "page_size": page_size},
        )
        if payload is None:
            return build_fallback_result(
                service="codebeamer",
                reason=reason or "upstream unavailable",
                data={"items": []},
                url=url,
                status_code=status,
            )
        if isinstance(payload, dict):
            return AdapterResult(
                service="codebeamer",
                source="real",
                data=payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="codebeamer",
            source="real",
            data={"items": payload},
            upstream_url=url,
            upstream_status_code=status,
        )

    async def get_testcase_statuses(self, automation_status: str | None = None) -> AdapterResult:
        params = {"automation_status": automation_status} if automation_status else None
        payload, url, status, reason = await get_json_with_candidates(
            service="codebeamer",
            base_url=settings.app_backend_url,
            paths=settings.web_support_testcases_paths,
            timeout=settings.http_timeout,
            params=params,
        )
        if payload is None:
            return build_fallback_result(
                service="codebeamer",
                reason=reason or "upstream unavailable",
                data={"items": []},
                url=url,
                status_code=status,
            )
        if isinstance(payload, dict):
            return AdapterResult(
                service="codebeamer",
                source="real",
                data=payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="codebeamer",
            source="real",
            data={"items": payload},
            upstream_url=url,
            upstream_status_code=status,
        )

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
