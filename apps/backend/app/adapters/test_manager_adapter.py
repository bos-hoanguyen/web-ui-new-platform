from app.adapters.base import AdapterResult
from app.adapters.http_utils import build_fallback_result, get_json_with_candidates, post_json_with_candidates
from app.core.config import settings


class TestManagerAdapter:
    async def run_selected_test_cases(self, date_id: str, payload: dict) -> AdapterResult:
        response_payload, url, status, reason = await post_json_with_candidates(
            service="test-manager",
            base_url=settings.app_backend_url,
            paths=settings.pollux_run_paths,
            timeout=settings.http_timeout,
            params={"date_id": date_id},
            payload=payload,
        )
        if response_payload is None:
            return build_fallback_result(
                service="test-manager",
                reason=reason or "upstream unavailable",
                data={"ok": False, "date_id": date_id},
                url=url,
                status_code=status,
            )

        if isinstance(response_payload, dict):
            return AdapterResult(
                service="test-manager",
                source="real",
                data=response_payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="test-manager",
            source="real",
            data={"result": response_payload},
            upstream_url=url,
            upstream_status_code=status,
        )

    async def cancel_test_run(self, date_id: str) -> AdapterResult:
        response_payload, url, status, reason = await post_json_with_candidates(
            service="test-manager",
            base_url=settings.app_backend_url,
            paths=settings.pollux_cancel_paths,
            timeout=settings.http_timeout,
            params={"date_id": date_id},
            payload=None,
        )
        if response_payload is None:
            return build_fallback_result(
                service="test-manager",
                reason=reason or "upstream unavailable",
                data={"ok": False, "date_id": date_id},
                url=url,
                status_code=status,
            )

        if isinstance(response_payload, dict):
            return AdapterResult(
                service="test-manager",
                source="real",
                data=response_payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="test-manager",
            source="real",
            data={"result": response_payload},
            upstream_url=url,
            upstream_status_code=status,
        )

    async def get_pollux_date_id(self, test_run_name: str, board: str | None = None, host: str | None = None) -> AdapterResult:
        params = {"test_run_name": test_run_name}
        if board:
            params["board"] = board
        if host:
            params["host"] = host

        payload, url, status, reason = await get_json_with_candidates(
            service="test-manager",
            base_url=settings.app_backend_url,
            paths=settings.pollux_date_id_paths,
            timeout=settings.http_timeout,
            params=params,
        )
        if payload is None:
            return build_fallback_result(
                service="test-manager",
                reason=reason or "upstream unavailable",
                data={"date_id": ""},
                url=url,
                status_code=status,
            )

        if isinstance(payload, dict):
            return AdapterResult(
                service="test-manager",
                source="real",
                data=payload,
                upstream_url=url,
                upstream_status_code=status,
            )

        return AdapterResult(
            service="test-manager",
            source="real",
            data={"value": payload},
            upstream_url=url,
            upstream_status_code=status,
        )
