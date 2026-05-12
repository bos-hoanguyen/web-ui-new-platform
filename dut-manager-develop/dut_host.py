"""Host DUT (Device Under Test) management.
Contains Host class and related functionality.
"""
from __future__ import annotations
from typing import Dict, Any
import copy

from dut_base import DUTBase

# Host dynamic configuration
DEFAULT_HOST_DYN_CONFIG = {
    "power_status": "on"
}


# Host class
class Host(DUTBase):
    """Host DUT representation."""
    # Initialize the host configuration table
    def __init__(self, host_id: str, static_config: Dict[str, Any]):
        super().__init__(host_id, static_config, DEFAULT_HOST_DYN_CONFIG)
        self.type = "host"

    def get_dynamic_config(self) -> Dict[str, Any]:
        """Get dynamic configuration with real-time status check."""
        with self._lock:
            host_ip = self._static_config.get("ip")
            if host_ip:
                is_reachable = self._check_host_connectivity(host_ip)
                self._dynamic_config["power_status"] = "on" if is_reachable else "off"
            return copy.deepcopy(self._dynamic_config)
