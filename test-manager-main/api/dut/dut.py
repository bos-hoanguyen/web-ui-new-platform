"""Device Under Test (DUT) access helpers for boards and hosts."""

import logging
from config import config
from api.dut.helper import _get_base_url, _get_json, _fetch_in_parallel, DutRequestError, DutTimeoutError

logger = logging.getLogger(__name__)


class Host:
    """Host-side DUT access helpers."""

    def __init__(self, dut_ip: str | None = None, host_id: str = "host_6"):
        self.dut_ip = dut_ip
        self.host_id = host_id

    @classmethod
    def get_all(cls, dut_ip: str | None = None) -> list[str]:
        return _get_json(dut_ip, config.dut_hosts_path).get("hosts", [])

    @classmethod
    def get_all_power_status(cls, value: str = "power_status", dut_ip: str | None = None) -> dict[str, str | bool | None]:
        """Retrieve power status for all hosts in parallel."""
        hosts = cls.get_all(dut_ip)
        return _fetch_in_parallel(hosts, lambda host_id: cls(dut_ip=dut_ip, host_id=host_id).get_value(value))

    def get_host_info(self, host_id: str | None = None) -> dict:
        """Retrieve full host information."""
        target_host_id = host_id or self.host_id
        return _get_json(self.dut_ip, f"{config.dut_hosts_path.rstrip('/')}/{target_host_id}")

    def get_value(self, key: str, host_id: str | None = None):
        """Retrieve a specific value from host information."""
        payload = self.get_host_info(host_id)

        if key == "id":
            return payload.get("id")

        if key == "power_status":
            return (payload.get("dynamic") or {}).get(key)

        return (payload.get("static") or {}).get(key)

    def get_all_info(self) -> dict:
        """Retrieve complete host information including dynamic and static fields."""
        payload = self.get_host_info()
        dynamic = payload.get("dynamic") or {}
        static = payload.get("static") or {}
        return {
            "id": payload.get("id"),
            "host_id": static.get("host_id"),
            "ip": static.get("ip"),
            "user": static.get("user"),
            "password": static.get("password"),
            "pdu_port": static.get("pdu_port"),
            "static_id": static.get("id"),
            "power_status": dynamic.get("power_status"),
        }


class Board:
    """Board-side DUT access helpers."""

    def __init__(self, dut_ip: str | None = None, board_id: str = "evk_22"):
        self.dut_ip = dut_ip
        self.board_id = board_id

    @classmethod
    def get_all(cls, dut_ip: str | None = None) -> list[str]:
        return _get_json(dut_ip, config.dut_boards_path).get("boards", [])

    @classmethod
    def get_all_used_status(cls, value: str = "is_used", dut_ip: str | None = None) -> dict[str, str | bool | None]:
        """Retrieve is_used status for all boards in parallel."""
        boards = cls.get_all(dut_ip)
        return _fetch_in_parallel(boards, lambda board_id: cls(dut_ip=dut_ip, board_id=board_id).get_value(value))

    def get_board_info(self, board_id: str | None = None) -> dict:
        """Retrieve full board information."""
        target_board_id = board_id or self.board_id
        return _get_json(self.dut_ip, f"{config.dut_boards_path.rstrip('/')}/{target_board_id}")

    def get_value(self, key: str, board_id: str | None = None):
        """Retrieve a specific value from board information."""
        payload = self.get_board_info(board_id)

        if key == "id":
            return payload.get("id")

        dynamic_keys = {"power_status", "is_used"}
        if key in dynamic_keys:
            return (payload.get("dynamic") or {}).get(key)

        return (payload.get("static") or {}).get(key)

    def get_all_info(self) -> dict:
        """Retrieve complete board information including dynamic and static fields."""
        payload = self.get_board_info()
        dynamic = payload.get("dynamic") or {}
        static = payload.get("static") or {}
        return {
            "id": payload.get("id"),
            "board_id": static.get("board_id"),
            "pdu_port": static.get("pdu_port"),
            "console_cpu": static.get("console_cpu"),
            "console_rt_cpu": static.get("console_rt_cpu"),
            "console_m7": static.get("console_m7"),
            "console_rt_m7": static.get("console_rt_m7"),
            "protocol": static.get("protocol"),
            "rasp_ip": static.get("rasp_ip"),
            "rasp_user": static.get("rasp_user"),
            "rasp_password": static.get("rasp_password"),
            "rasp_power_port": static.get("rasp_power_port"),
            "rasp_port_cpu": static.get("rasp_port_cpu"),
            "rasp_port_rt_cpu": static.get("rasp_port_rt_cpu"),
            "rasp_port_m7": static.get("rasp_port_m7"),
            "rasp_port_rt_m7": static.get("rasp_port_rt_m7"),
            "static_id": static.get("id"),
            "power_status": dynamic.get("power_status"),
            "is_used": dynamic.get("is_used"),
        }


class Dut(Host, Board):
    """Aggregate DUT helper built from Host and Board behaviors."""

    def __init__(self, dut_ip: str | None = None, default_host_id: str = "host_6", default_board_id: str = "evk_22"):
        self.dut_ip = dut_ip
        self.default_host_id = default_host_id
        self.default_board_id = default_board_id

    @classmethod
    def get_all_devices(cls, dut_ip: str | None = None) -> dict[str, list[str]]:
        return {
            "boards": Board.get_all(dut_ip),
            "hosts": Host.get_all(dut_ip),
        }

    def host(self, host_id: str | None = None) -> Host:
        return Host(dut_ip=self.dut_ip, host_id=host_id or self.default_host_id)

    def evk(self, board_id: str | None = None) -> Board:
        return Board(dut_ip=self.dut_ip, board_id=board_id or self.default_board_id)
