"""Board DUT (Device Under Test) management.
Contains Board class and related functionality.
"""
from __future__ import annotations
from typing import Dict, Any
import copy
import time

from dut_base import DUTBase

# Board dynamic configuration
DEFAULT_BOARD_DYN_CONFIG = {
    "power_status": "off",
    "is_used": False,
}


# Board class
class Board(DUTBase):
    """Board DUT representation."""
    # Initialize the board configuration table
    def __init__(self, board_id: str, static_config: Dict[str, Any]):
        super().__init__(board_id, static_config, DEFAULT_BOARD_DYN_CONFIG)
        self.type = "board"

    def get_dynamic_config(self) -> Dict[str, Any]:
        """Get dynamic configuration with a short-lived telnet status cache."""
        current_time = time.monotonic()
        with self._lock:
            cache_age = current_time - self._dynamic_cache_timestamp
            if cache_age < self.CACHE_TTL_SECONDS:
                return copy.deepcopy(self._dynamic_config)

        with self._io_lock:
            current_time = time.monotonic()
            with self._lock:
                cache_age = current_time - self._dynamic_cache_timestamp
                if cache_age < self.CACHE_TTL_SECONDS:
                    return copy.deepcopy(self._dynamic_config)

                rasp_ip = self._static_config.get("rasp_ip")
                rasp_port_rt_cpu = self._static_config.get("rasp_port_rt_cpu")
                port_keys = ("rasp_port_cpu", "rasp_port_rt_cpu", "rasp_port_m7", "rasp_port_rt_m7")
                used_ports = [self._static_config.get(key) for key in port_keys]

            if rasp_ip and rasp_port_rt_cpu:
                is_on, is_used = self._check_telnet_connectivity(
                    rasp_ip,
                    check_power_port=rasp_port_rt_cpu,
                    check_used_ports=used_ports,
                )

                with self._lock:
                    self._dynamic_config["power_status"] = "on" if is_on else "off"
                    self._dynamic_config["is_used"] = is_used
                    self._dynamic_cache_timestamp = time.monotonic()
                    return copy.deepcopy(self._dynamic_config)

            with self._lock:
                self._dynamic_cache_timestamp = time.monotonic()
                return copy.deepcopy(self._dynamic_config)
