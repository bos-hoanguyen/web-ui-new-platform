"""DUT management.
Provide interfaces to manage DUTs (Devices Under Test).
Main entry point for DUT Manager API.
"""
#!/usr/bin/env python3
from __future__ import annotations
from typing import Dict, Any, Optional, List
from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from enum import Enum
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import uvicorn

from dut_board import Board
from dut_host import Host

BASE_DIR = Path(__file__).resolve().parent
HOSTS_DIR = (BASE_DIR / "dut_configs/hosts/").resolve()
BOARDS_DIR = (BASE_DIR / "dut_configs/boards/").resolve()


class PowerStatus(str, Enum):
    """Supported dynamic power status filter values."""

    ON = "on"
    OFF = "off"


# Main class for all of the DUTs
class DUTManager:
    """Manager for all DUTs (boards and hosts)."""

    # Initialize
    def __init__(self):
        self.boards: Dict[str, Board] = {}
        self.hosts: Dict[str, Host] = {}
        self._lock = Lock()
        self._load_configurations()

    @staticmethod
    def _matches_filters(config: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Return True when a flat config matches all requested filters."""
        for key, value in filters.items():
            if key not in config:
                return False

            config_value = config[key]

            if isinstance(config_value, bool):
                if str(value).lower() not in ["true", "false"]:
                    return False
                if config_value != (str(value).lower() == "true"):
                    return False
            elif isinstance(config_value, (int, float)):
                try:
                    if float(config_value) != float(value):
                        return False
                except (ValueError, TypeError):
                    return False
            else:
                if str(config_value) != str(value):
                    return False

        return True

    # Read from JSON file
    def _read_json(self, path: Path, default: Any = None) -> Any:
        """Read JSON file."""
        if not path.exists():
            return default if default is not None else []
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"Error reading {path}: {e}")
            return default if default is not None else []
    # Write to JSON file
    def _write_json(self, path: Path, data: Any) -> None:
        """Write JSON file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # Load configuration and write into the tables
    def _load_configurations(self) -> None:
        """Load all board and host configurations."""
        with self._lock:
            # Load hosts from individual JSON files
            if HOSTS_DIR.exists():
                for host_file in HOSTS_DIR.glob("*.json"):
                    host_data = self._read_json(host_file, {})
                    if host_data:
                        # Support both 'host_id' and 'id' fields, fallback to filename
                        host_id = host_data.get("host_id") or host_data.get("id") or host_file.stem
                        # Ensure both id fields are set for consistency
                        host_data["id"] = host_id
                        host_data["host_id"] = host_id
                        self.hosts[host_id] = Host(host_id, host_data)

            # Load boards from individual JSON files
            if BOARDS_DIR.exists():
                for board_file in BOARDS_DIR.glob("*.json"):
                    board_data = self._read_json(board_file, {})
                    if board_data:
                        # Support both 'board_id' and 'id' fields, fallback to filename
                        board_id = board_data.get("board_id") or board_data.get("id") or board_file.stem
                        # Ensure both id fields are set for consistency
                        board_data["id"] = board_id
                        board_data["board_id"] = board_id
                        self.boards[board_id] = Board(board_id, board_data)

    # Get board by ID
    def get_board(self, board_id: str) -> Optional[Board]:
        """Get board by ID."""
        with self._lock:
            return self.boards.get(board_id)

    # Get host by ID
    def get_host(self, host_id: str) -> Optional[Host]:
        """Get host by ID."""
        with self._lock:
            return self.hosts.get(host_id)

    # List all boards
    def list_boards(self) -> List[str]:
        """List all board IDs."""
        with self._lock:
            return list(self.boards.keys())

    # List all hosts
    def list_hosts(self) -> List[str]:
        """List all host IDs."""
        with self._lock:
            return list(self.hosts.keys())

    # Update board static configuration
    def update_board_static_config(self, board_id: str, new_config: Dict[str, Any]) -> bool:
        """Update board static configuration and persist to file."""
        board = self.get_board(board_id)
        if not board:
            return False

        board.update_static_config(new_config)

        # Persist to file
        board_file = BOARDS_DIR / f"{board_id}.json"
        self._write_json(board_file, board.get_static_config())
        return True

    # Update host static configuration
    def update_host_static_config(self, host_id: str, new_config: Dict[str, Any]) -> bool:
        """Update host static configuration and persist to file."""
        host = self.get_host(host_id)
        if not host:
            return False

        host.update_static_config(new_config)

        # Persist to individual host file
        host_file = HOSTS_DIR / f"{host_id}.json"
        self._write_json(host_file, host.get_static_config())
        return True

    # Query boards by filters
    def query_boards(self, filters: Dict[str, Any]) -> List[str]:
        """Query boards by configuration filters.
        Returns list of board IDs matching all specified filters.
        Filters can match static or dynamic configuration fields.
        """
        dynamic_filter_keys = {"power_status", "is_used"}
        static_filters = {key: value for key, value in filters.items() if key not in dynamic_filter_keys}
        dynamic_filters = {key: value for key, value in filters.items() if key in dynamic_filter_keys}

        with self._lock:
            boards_snapshot = list(self.boards.items())

        if not dynamic_filters:
            matching_boards = []
            for board_id, board in boards_snapshot:
                if self._matches_filters(board.get_static_config(), static_filters):
                    matching_boards.append(board_id)
            return matching_boards

        def _matches_board(item: tuple[str, Board]) -> Optional[str]:
            board_id, board = item
            static_config = board.get_static_config()
            if not self._matches_filters(static_config, static_filters):
                return None

            dynamic_config = board.get_dynamic_config()
            if self._matches_filters(dynamic_config, dynamic_filters):
                return board_id
            return None

        if not boards_snapshot:
            return []

        max_workers = min(8, len(boards_snapshot))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            matched_board_ids = executor.map(_matches_board, boards_snapshot)
            return [board_id for board_id in matched_board_ids if board_id is not None]

    # Query hosts by filters
    def query_hosts(self, filters: Dict[str, Any]) -> List[str]:
        """Query hosts by configuration filters.
        Returns list of host IDs matching all specified filters.
        Filters can match static or dynamic configuration fields.
        """
        matching_hosts = []
        with self._lock:
            for host_id, host in self.hosts.items():
                full_config = host.get_full_config()
                flat_config = {**full_config.get("static", {}), **full_config.get("dynamic", {})}

                if self._matches_filters(flat_config, filters):
                    matching_hosts.append(host_id)
        
        return matching_hosts

    # Add new board configuration
    def add_board(self, config: Dict[str, Any]) -> tuple[bool, str]:
        """Add a new board configuration and persist to file.
        Config must include 'board_id' field.
        Returns (success, board_id or error_message).
        """
        with self._lock:
            # Extract board_id from config
            board_id = config.get("board_id")
            if not board_id:
                return False, "board_id is required in config"

            # Check if board already exists
            if board_id in self.boards:
                return False, f"Board '{board_id}' already exists"

            # Ensure both 'id' and 'board_id' fields are set for consistency
            config["id"] = board_id
            config["board_id"] = board_id

            # Create Board instance
            self.boards[board_id] = Board(board_id, config)

            # Persist to file
            board_file = BOARDS_DIR / f"{board_id}.json"
            self._write_json(board_file, config)

            return True, board_id

    # Add new host configuration
    def add_host(self, config: Dict[str, Any]) -> tuple[bool, str]:
        """Add a new host configuration and persist to file.
        Config must include 'host_id' field.
        Returns (success, host_id or error_message).
        """
        with self._lock:
            # Extract host_id from config
            host_id = config.get("host_id")
            if not host_id:
                return False, "host_id is required in config"

            # Check if host already exists
            if host_id in self.hosts:
                return False, f"Host '{host_id}' already exists"

            # Ensure both 'id' and 'host_id' fields are set for consistency
            config["id"] = host_id
            config["host_id"] = host_id

            # Create Host instance
            self.hosts[host_id] = Host(host_id, config)

            # Persist to file
            host_file = HOSTS_DIR / f"{host_id}.json"
            self._write_json(host_file, config)

            return True, host_id

    # Delete board configuration
    def delete_board(self, board_id: str) -> bool:
        """Delete a board configuration from memory and file system."""
        with self._lock:
            # Check if board exists
            if board_id not in self.boards:
                return False

            # Remove from memory
            del self.boards[board_id]

            # Delete file
            board_file = BOARDS_DIR / f"{board_id}.json"
            if board_file.exists():
                board_file.unlink()

            return True

    # Delete host configuration
    def delete_host(self, host_id: str) -> bool:
        """Delete a host configuration from memory and file system."""
        with self._lock:
            # Check if host exists
            if host_id not in self.hosts:
                return False

            # Remove from memory
            del self.hosts[host_id]

            # Delete file
            host_file = HOSTS_DIR / f"{host_id}.json"
            if host_file.exists():
                host_file.unlink()

            return True


# Create DUTManager object
dut_manager = DUTManager()

# FastAPI application
app = FastAPI(
    title="DUT Manager API",
    version="1.0.0",
    description="RESTful API for managing DUT (Device Under Test) boards and hosts",
    redoc_url="/redoc",
    docs_url="/docs"
)


# Pydantic models for API
class ConfigUpdate(BaseModel):
    """Model for configuration updates. Accepts a dictionary of config key-value pairs."""
    model_config = {"extra": "allow"}  # Pydantic v2 syntax for allowing extra fields

    config: Optional[Dict[str, Any]] = None

    def get_config(self) -> Dict[str, Any]:
        """Get the config, handling both nested and direct formats."""
        # If config is provided, use it (nested format)
        if self.config is not None:
            return self.config
        # Otherwise, use all fields except 'config' as the config (direct format)
        all_fields = self.model_dump(exclude_unset=False)
        return {k: v for k, v in all_fields.items() if k != 'config' and v is not None}


class BoardCreate(BaseModel):
    """Model for creating new board configuration.
    Accepts a flat dictionary with board_id and all config fields.
    """
    model_config = {"extra": "allow"}  # Allow any extra fields
    board_id: str

    def get_config(self) -> Dict[str, Any]:
        """Get the full config including the board_id."""
        return self.model_dump()


class HostCreate(BaseModel):
    """Model for creating new host configuration.
    Accepts a flat dictionary with host_id and all config fields.
    """
    model_config = {"extra": "allow"}  # Allow any extra fields
    host_id: str

    def get_config(self) -> Dict[str, Any]:
        """Get the full config including the host_id."""
        return self.model_dump()

# Board API
@app.get("/api/boards", tags=["Boards"])
async def list_boards():
    """List all boards."""
    board_ids = dut_manager.list_boards()
    return {"boards": board_ids, "count": len(board_ids)}


@app.get("/api/boards/query", tags=["Boards"])
async def query_boards(
    request: Request,
    power_status: Optional[PowerStatus] = None,
    is_used: Optional[bool] = None,
    pdu_port: Optional[str] = None,
    rasp_ip: Optional[str] = None,
    protocol: Optional[str] = None,
    console_cpu: Optional[str] = None,
    rasp_user: Optional[str] = None,
    rasp_port_cpu: Optional[int] = None
):
    """Query boards by ANY configuration fields. Supports any combination of filters from both static and dynamic config.

    Common parameters are shown below, but you can use ANY field from board configuration.

    Examples:
    - /api/boards/query?power_status=off
    - /api/boards/query?power_status=off&pdu_port=8
    - /api/boards/query?is_used=false&rasp_ip=172.16.20.11
    - /api/boards/query?protocol=usb&console_cpu=yic41_cpu
    - /api/boards/query?rasp_port_cpu=7000
    - /api/boards/query?rasp_port_m7=7002&console_rt_cpu=yic41_cpu_rt640

    You can use ANY field from board static or dynamic configuration, not just the ones shown.
    """
    # Get all query parameters dynamically (includes both explicit and any extra params)
    filters = dict(request.query_params)

    matching_boards = dut_manager.query_boards(filters)
    return {
        "boards": matching_boards,
        "count": len(matching_boards),
        "filters": filters
    }


@app.get("/api/boards/{board_id}", tags=["Boards"])
async def get_board(board_id: str):
    """Get full board configuration (static + dynamic)."""
    board = dut_manager.get_board(board_id)
    if not board:
        raise HTTPException(status_code=404, detail=f"Board '{board_id}' not found")
    return board.get_full_config()


@app.get("/api/boards/{board_id}/static", tags=["Boards"])
async def get_board_static_config(board_id: str):
    """Get board static configuration."""
    board = dut_manager.get_board(board_id)
    if not board:
        raise HTTPException(status_code=404, detail=f"Board '{board_id}' not found")
    return board.get_static_config()


@app.get("/api/boards/{board_id}/dynamic", tags=["Boards"])
async def get_board_dynamic_config(board_id: str):
    """Get board dynamic configuration."""
    board = dut_manager.get_board(board_id)
    if not board:
        raise HTTPException(status_code=404, detail=f"Board '{board_id}' not found")
    return board.get_dynamic_config()


@app.put("/api/boards/{board_id}/static", tags=["Boards"])
async def update_board_static_config(board_id: str, config_update: ConfigUpdate):
    """Update board static configuration."""
    success = dut_manager.update_board_static_config(board_id, config_update.get_config())
    if not success:
        raise HTTPException(status_code=404, detail=f"Board '{board_id}' not found")
    return {"message": f"Board '{board_id}' static config updated successfully"}


@app.post("/api/boards", tags=["Boards"], status_code=201)
async def create_board(board_create: BoardCreate):
    """Create a new board configuration.
    
    Example request body (flat dictionary with board_id included):
    {
        "board_id": "evk_50",
        "pdu_port": "10",
        "dram": "3200",
        "console_cpu": "new_console",
        "console_rt_cpu": "new_console_rt640",
        "console_m7": "new_safe_m7",
        "console_rt_m7": "new_safe_rt640",
        "protocol": "usb",
        "rasp_ip": "172.16.20.100",
        "rasp_user": "pi",
        "rasp_password": "password",
        "rasp_power_port": 8000,
        "rasp_port_cpu": 7010,
        "rasp_port_rt_cpu": 7011,
        "rasp_port_m7": 7012,
        "rasp_port_rt_m7": 7013
    }
    """
    success, result = dut_manager.add_board(board_create.get_config())
    if not success:
        raise HTTPException(status_code=409, detail=result)
    return {
        "message": f"Board '{result}' created successfully",
        "board_id": result
    }


@app.delete("/api/boards/{board_id}", tags=["Boards"])
async def delete_board(board_id: str):
    """Delete a board configuration."""
    success = dut_manager.delete_board(board_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Board '{board_id}' not found")
    return {"message": f"Board '{board_id}' deleted successfully"}


# Host API
@app.get("/api/hosts", tags=["Hosts"])
async def list_hosts():
    """List all hosts."""
    host_ids = dut_manager.list_hosts()
    return {"hosts": host_ids, "count": len(host_ids)}


@app.get("/api/hosts/query", tags=["Hosts"])
async def query_hosts(
    request: Request,
    power_status: Optional[PowerStatus] = None,
    ip: Optional[str] = None,
    user: Optional[str] = None,
    pdu_port: Optional[str] = None,
    password: Optional[str] = None
):
    """Query hosts by ANY configuration fields. Supports any combination of filters from both static and dynamic config.

    Common parameters are shown below, but you can use ANY field from host configuration.

    Examples:
    - /api/hosts/query?power_status=on
    - /api/hosts/query?power_status=off&pdu_port=2
    - /api/hosts/query?user=sqa&ip=172.16.10.6
    - /api/hosts/query?password=qwer1234!

    You can use ANY field from host static or dynamic configuration, not just the ones shown.
    """
    # Get all query parameters dynamically (includes both explicit and any extra params)
    filters = dict(request.query_params)

    matching_hosts = dut_manager.query_hosts(filters)
    return {
        "hosts": matching_hosts,
        "count": len(matching_hosts),
        "filters": filters
    }


@app.get("/api/hosts/{host_id}", tags=["Hosts"])
async def get_host(host_id: str):
    """Get full host configuration (static + dynamic)."""
    host = dut_manager.get_host(host_id)
    if not host:
        raise HTTPException(status_code=404, detail=f"Host '{host_id}' not found")
    return host.get_full_config()


@app.get("/api/hosts/{host_id}/static", tags=["Hosts"])
async def get_host_static_config(host_id: str):
    """Get host static configuration."""
    host = dut_manager.get_host(host_id)
    if not host:
        raise HTTPException(status_code=404, detail=f"Host '{host_id}' not found")
    return host.get_static_config()


@app.get("/api/hosts/{host_id}/dynamic", tags=["Hosts"])
async def get_host_dynamic_config(host_id: str):
    """Get host dynamic configuration."""
    host = dut_manager.get_host(host_id)
    if not host:
        raise HTTPException(status_code=404, detail=f"Host '{host_id}' not found")
    return host.get_dynamic_config()


@app.put("/api/hosts/{host_id}/static", tags=["Hosts"])
async def update_host_static_config(host_id: str, config_update: ConfigUpdate):
    """Update host static configuration."""
    success = dut_manager.update_host_static_config(host_id, config_update.get_config())
    if not success:
        raise HTTPException(status_code=404, detail=f"Host '{host_id}' not found")
    return {"message": f"Host '{host_id}' static config updated successfully"}


@app.post("/api/hosts", tags=["Hosts"], status_code=201)
async def create_host(host_create: HostCreate):
    """Create a new host configuration.
    
    Example request body (flat dictionary with host_id included):
    {
        "host_id": "host_10",
        "ip": "172.16.10.10",
        "user": "admin",
        "password": "admin123",
        "pdu_port": "5"
    }
    """
    success, result = dut_manager.add_host(host_create.get_config())
    if not success:
        raise HTTPException(status_code=409, detail=result)
    return {
        "message": f"Host '{result}' created successfully",
        "host_id": result
    }


@app.delete("/api/hosts/{host_id}", tags=["Hosts"])
async def delete_host(host_id: str):
    """Delete a host configuration."""
    success = dut_manager.delete_host(host_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Host '{host_id}' not found")
    return {"message": f"Host '{host_id}' deleted successfully"}


def start_server(host: str = "172.16.10.6", port: int = 8899):
    """Start the FastAPI server."""
    print(f"Starting DUT Manager API server on {host}:{port}")
    print(f"Boards loaded: {len(dut_manager.list_boards())}")
    print(f"Hosts loaded: {len(dut_manager.list_hosts())}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()
