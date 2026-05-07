from app.adapters.base import AdapterResult
from app.adapters.http_utils import build_fallback_result, get_json_with_candidates
from app.core.config import settings


class DutAdapter:
    async def get_devices(self) -> AdapterResult:
        boards_payload, boards_url, boards_status, boards_reason = await get_json_with_candidates(
            service="database",
            base_url=settings.dut_base_url,
            paths=[settings.dut_boards_path],
            timeout=settings.http_timeout,
        )
        hosts_payload, hosts_url, hosts_status, hosts_reason = await get_json_with_candidates(
            service="database",
            base_url=settings.dut_base_url,
            paths=[settings.dut_hosts_path],
            timeout=settings.http_timeout,
        )

        if boards_payload is None or hosts_payload is None:
            return build_fallback_result(
                service="database",
                reason=boards_reason or hosts_reason or "upstream unavailable",
                data={"boards": [], "hosts": []},
                url=boards_url or hosts_url,
                status_code=boards_status or hosts_status,
            )

        boards = self._extract_list(boards_payload, ["items", "data", "results", "boards"])
        hosts = self._extract_list(hosts_payload, ["items", "data", "results", "hosts"])
        return AdapterResult(
            service="database",
            source="real",
            data={"boards": boards, "hosts": hosts},
            upstream_url=boards_url,
            upstream_status_code=boards_status,
        )

    async def get_board_detail(self, board_id: str) -> AdapterResult:
        payload, url, status, reason = await get_json_with_candidates(
            service="database",
            base_url=settings.dut_base_url,
            paths=[f"{settings.dut_boards_path.rstrip('/')}/{board_id}"],
            timeout=settings.http_timeout,
        )
        if payload is None:
            return build_fallback_result(
                service="database",
                reason=reason or "upstream unavailable",
                data={"id": board_id},
                url=url,
                status_code=status,
            )
        if isinstance(payload, dict):
            return AdapterResult(
                service="database",
                source="real",
                data=payload,
                upstream_url=url,
                upstream_status_code=status,
            )
        return AdapterResult(
            service="database",
            source="real",
            data={"item": payload},
            upstream_url=url,
            upstream_status_code=status,
        )

    @staticmethod
    def _extract_list(payload: object, keys: list[str]) -> list:
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in keys:
                value = payload.get(key)
                if isinstance(value, list):
                    return value
        return []
