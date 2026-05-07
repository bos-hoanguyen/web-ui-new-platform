import httpx

from app.adapters.base import AdapterResult
from app.core.config import settings


class DutAdapter:
    async def get_devices(self) -> AdapterResult:
        boards_url = f"{settings.dut_base_url}{settings.dut_boards_path}"
        hosts_url = f"{settings.dut_base_url}{settings.dut_hosts_path}"
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                boards_resp, hosts_resp = await client.get(boards_url), await client.get(hosts_url)
            boards_resp.raise_for_status()
            hosts_resp.raise_for_status()
            boards_payload = boards_resp.json()
            hosts_payload = hosts_resp.json()

            boards = self._extract_list(boards_payload, ["items", "data", "results", "boards"])
            hosts = self._extract_list(hosts_payload, ["items", "data", "results", "hosts"])
            return AdapterResult(source="real", data={"boards": boards, "hosts": hosts})
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"boards": [], "hosts": [], "error": str(exc)})

    async def get_board_detail(self, board_id: str) -> AdapterResult:
        url = f"{settings.dut_base_url}{settings.dut_boards_path.rstrip('/')}/{board_id}"
        try:
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                response = await client.get(url)
            response.raise_for_status()
            return AdapterResult(source="real", data=response.json())
        except Exception as exc:
            return AdapterResult(source="fallback", reason="upstream unavailable", data={"id": board_id, "error": str(exc)})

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
