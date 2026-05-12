"""Base DUT (Device Under Test) class.
Contains the base class DUTBase shared by both Board and Host.
"""
from __future__ import annotations
from typing import Dict, Any, Tuple, Iterable
from threading import Lock
import copy
import socket
from telnetlib import Telnet
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


class DUTBase:
    """Base class for DUT (Device Under Test) management."""

    CACHE_TTL_SECONDS = 3.0

    # Initialize
    def __init__(self, dut_id: str, static_config: Dict[str, Any], 
                 default_dynamic_config: Dict[str, Any]):
        self.id = dut_id
        self._static_config = static_config
        self._dynamic_config = copy.deepcopy(default_dynamic_config)
        self._lock = Lock()
        self._io_lock = Lock()
        self._dynamic_cache_timestamp = 0.0

    # Get full configuration
    def get_full_config(self) -> Dict[str, Any]:
        """Get merged static and dynamic configuration."""
        # Call get_dynamic_config() to ensure real-time status check for boards/hosts
        dynamic_config = self.get_dynamic_config()
        with self._lock:
            return {
                "id": self.id,
                "static": copy.deepcopy(self._static_config),
                "dynamic": dynamic_config
            }

    # Get json configurations
    def get_static_config(self) -> Dict[str, Any]:
        """Get static configuration."""
        with self._lock:
            return copy.deepcopy(self._static_config)

    # Get dynamic configurations
    def get_dynamic_config(self) -> Dict[str, Any]:
        """Get dynamic configuration."""
        with self._lock:
            return copy.deepcopy(self._dynamic_config)

    # Check host connectivity
    def _check_host_connectivity(self, ip: str, port: int = 22, timeout: float = 2.0) -> bool:
        """Check if host is reachable via socket connection."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except Exception:
            return False

    # Check telnet connectivity
    def _check_telnet_connectivity(
        self,
        ip: str,
        check_power_port: int,
        check_used_ports: Iterable[int],
        on_timeout: float = 1.0,
        used_timeout: float = 1.0,
    ) -> Tuple[bool, bool]:

        is_on = False
        alive_prompt = b"cpu-rt640:~$"
        in_use_text = "Port already in use"

        # Check if the board is powered on
        try:
            with Telnet(ip, int(check_power_port), timeout=float(on_timeout)) as tn:
                try:
                    tn.write(b"\n")
                except Exception:
                    is_on = False
                else:
                    buf = b""
                    end = time.time() + float(on_timeout)
                    while time.time() < end:
                        chunk = tn.read_very_eager()
                        if chunk:
                            buf += chunk
                            if alive_prompt in buf:
                                is_on = True
                                break
                        time.sleep(0.05)

        except Exception:
            is_on = False

        # Check if the board is in use
        if is_on is True:
            in_use_prompt = in_use_text.encode("utf-8")

            ports = [int(p) for p in check_used_ports if p is not None]
            if not ports:
                return is_on, False

            # Thread worker functio to check one port
            def _check_one_port(p: int) -> bool:
                try:
                    with Telnet(ip, p, timeout=float(used_timeout)) as tn:
                        buf = tn.read_until(in_use_prompt, timeout=float(used_timeout))
                        return in_use_prompt in buf
                except Exception:
                    return False

            is_used = False
            with ThreadPoolExecutor(max_workers=len(check_used_ports)) as ex:
                futures = [ex.submit(_check_one_port, p) for p in ports]
                for fut in as_completed(futures):
                    if fut.result():
                        is_used = True
                        for f in futures:
                            f.cancel()
                        break
        else:
            is_used = False

        return is_on, is_used

    # Update static configurations
    def update_static_config(self, new_config: Dict[str, Any]) -> None:
        """Update static configuration."""
        with self._lock:
            self._static_config.update(new_config)
            self._dynamic_cache_timestamp = 0.0

    # Update dynamic configurations
    def update_dynamic_config(self, new_config: Dict[str, Any]) -> None:
        """Update dynamic configuration (for internal use)."""
        with self._lock:
            self._dynamic_config.update(new_config)
