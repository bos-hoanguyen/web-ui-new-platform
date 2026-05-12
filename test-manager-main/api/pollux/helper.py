"""Helper functions for Pollux run, cancel, and WebUI output data creation."""

import argparse
import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from threading import Thread
from typing import Any
from config import config

# ==== Logging ==== #
import logging
logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
POLLUX_LOG_DIR = Path(os.environ.get("POLLUX_LOG_DIR", str(PROJECT_ROOT / "logs")))


def _resolve_log_dir() -> Path:
    """Resolve log directory, handling both absolute and relative paths."""
    if POLLUX_LOG_DIR.is_absolute():
        return POLLUX_LOG_DIR
    return (PROJECT_ROOT / POLLUX_LOG_DIR).resolve()


def _get_log_file(date_id: str | None) -> Path:
    """Get or create a log file path for the given date_id."""
    log_dir = _resolve_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    suffix = date_id or time.strftime("%Y%m%d_%H%M%S")
    return log_dir / f"pollux_{suffix}.log"


def _forward_stream(stream, level: int, label: str, collector: list[str]) -> None:
    """Forward stream output to logging and collect lines."""
    try:
        for raw_line in iter(stream.readline, ""):
            line = raw_line.rstrip()
            if not line:
                continue
            collector.append(raw_line)
            logging.log(level, "%s%s", label, line)
    finally:
        stream.close()


def _resolve_output_dir(output_dir: str | Path) -> Path:
    """Resolve output dir from env/config, supporting relative paths in local runs."""
    candidate = Path(output_dir)
    if candidate.is_absolute():
        return candidate
    return (PROJECT_ROOT / candidate).resolve()


def _resolve_path(log_dir: str | Path) -> Path:
    candidate = Path(log_dir)
    if candidate.is_absolute():
        return candidate
    return (PROJECT_ROOT / candidate).resolve()


def _pollux_log_file(date_id: str) -> Path:
    return _resolve_path(config.pollux_log_dir) / f"pollux_{date_id}.log"


def _effective_timeout(timeout_seconds: int | None) -> int | None:
    if timeout_seconds is not None:
        return timeout_seconds if timeout_seconds > 0 else None
    return config.pollux_run_timeout if config.pollux_run_timeout > 0 else None


def _clean_id(value: Any) -> str:
    text = str(value or "").strip()
    return text[:-5] if text.endswith(".json") else text


class ParsingWebUIJson:
    
    """Parse WebUI output JSON files and extract test execution data."""

    DEFAULT_OUTPUT_DIR = config.pollux_output_dir
    PROJECT_ROOT = PROJECT_ROOT

    @classmethod
    def _resolve_output_dir(cls, output_dir: str | Path) -> Path:
        """Resolve output directory path, converting relative to absolute if needed."""
        candidate = Path(output_dir)
        if candidate.is_absolute():
            return candidate
        return (cls.PROJECT_ROOT / candidate).resolve()

    @classmethod
    def all(cls, output_dir: str | Path = DEFAULT_OUTPUT_DIR) -> list[Path]:
        """Return all JSON files in the output directory."""
        resolved_output_dir = cls._resolve_output_dir(output_dir)
        if not resolved_output_dir.exists():
            logger.warning("Output directory %s does not exist.", resolved_output_dir)

        return sorted(resolved_output_dir.glob("*.json"))

    @classmethod
    def latest_file(cls, output_dir: str | Path = DEFAULT_OUTPUT_DIR) -> Path | None:
        """Return the latest JSON file by modification time."""
        json_files = cls.all(output_dir)
        if not json_files:
            return None
        return max(json_files, key=lambda path: path.stat().st_mtime)

    @classmethod
    def parse_file(cls, file_path: str | Path) -> dict[str, Any]:
        """Parse a JSON file into a normalized dictionary."""
        path = Path(file_path)
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        
        test_case_ids = payload.get("test_case_ids", []) or []
        normalized_ids = [str(case_id) for case_id in test_case_ids]

        return {
            "data_id": path.stem,
            "saved_at": payload.get("saved_at"),
            "test_set_id": payload.get("test_set_id"),
            "test_set_name": payload.get("test_set_name", ""),
            "board": payload.get("board"),
            "host": payload.get("host"),
            "upload_to_codebeamer": bool(payload.get("upload_to_codebeamer", False)),
            "test_run_name": payload.get("test_run_name", ""),
            "description": payload.get("description"),
            "count": int(payload.get("count", len(normalized_ids))),
            "test_case_ids": normalized_ids,
        }

    @classmethod
    def parse_all(cls, output_dir: str | Path = DEFAULT_OUTPUT_DIR) -> list[dict[str, Any]]:
        return [cls.parse_file(path) for path in cls.all(output_dir)]

    @classmethod
    def parse_latest(cls, output_dir: str | Path = DEFAULT_OUTPUT_DIR) -> dict[str, Any] | None:
        """Parse the most recent file in the given output directory."""
        latest_path = cls.latest_file(output_dir)
        if latest_path is None:
            return None
        return cls.parse_file(latest_path)

    @classmethod
    def file_by_date_id(cls, date_id: str, output_dir: str | Path = DEFAULT_OUTPUT_DIR) -> Path | None:
        """Return a JSON file matching the given date id or file name."""
        
        resolved_output_dir = cls._resolve_output_dir(output_dir)
        normalized_date_id = date_id.strip()
        candidate_names = [normalized_date_id]
        if not normalized_date_id.endswith(".json"):
            candidate_names.append(f"{normalized_date_id}.json")

        for candidate_name in candidate_names:
            candidate_path = resolved_output_dir / candidate_name
            if candidate_path.is_file():
                return candidate_path

        return None

    @classmethod
    def parse_by_date_id(cls, date_id: str, output_dir: str | Path = DEFAULT_OUTPUT_DIR) -> dict[str, Any] | None:
        """Parse a JSON file selected by date id or file name."""
        selected_file = cls.file_by_date_id(date_id, output_dir)
        if selected_file is None:
            return None
        return cls.parse_file(selected_file)

    @classmethod
    def saved_at(cls, file_path: str | Path) -> str | None:
        """Get the saved_at timestamp from a JSON file."""
        return cls.parse_file(file_path).get("saved_at")

    @classmethod
    def data_id(cls, file_path: str | Path) -> str:
        return str(cls.parse_file(file_path).get("data_id", ""))

    @classmethod
    def test_set_id(cls, file_path: str | Path) -> Any:
        return cls.parse_file(file_path).get("test_set_id")

    @classmethod
    def test_set_name(cls, file_path: str | Path) -> str:
        return str(cls.parse_file(file_path).get("test_set_name", ""))

    @classmethod
    def board(cls, file_path: str | Path) -> str | None:
        value = cls.parse_file(file_path).get("board")
        return str(value) if value is not None else None

    @classmethod
    def host(cls, file_path: str | Path) -> str | None:
        value = cls.parse_file(file_path).get("host")
        return str(value) if value is not None else None

    @classmethod
    def upload_to_codebeamer(cls, file_path: str | Path) -> bool:
        return bool(cls.parse_file(file_path).get("upload_to_codebeamer", False))

    @classmethod
    def test_run_name(cls, file_path: str | Path) -> str:
        return str(cls.parse_file(file_path).get("test_run_name", ""))

    @classmethod
    def description(cls, file_path: str | Path) -> Any:
        return cls.parse_file(file_path).get("description")

    @classmethod
    def count(cls, file_path: str | Path) -> int:
        return int(cls.parse_file(file_path).get("count", 0))

    @classmethod
    def test_case_ids(cls, file_path: str | Path) -> list[str]:
        """Get test case IDs from a JSON file."""
        value = cls.parse_file(file_path).get("test_case_ids", [])
        return [str(case_id) for case_id in value]
    
    @classmethod
    def test_case_interrupted(cls, file_path: str | Path) -> bool:
        """Determine if the test run was interrupted based on the presence of 'interrupted' field."""
        return bool(cls.parse_file(file_path).get("interrupted_signal", False))


def create_data(payload: dict[str, Any], date_id: str | None = None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")

    provided_date_id = _clean_id(date_id)
    payload_date_id = _clean_id(payload.get("date_id"))
    normalized = next((candidate for candidate in (provided_date_id, payload_date_id) if candidate), "")
    date_id_source = "request" if provided_date_id else "payload" if payload_date_id else "derived"

    if not normalized:
        saved_at = str(payload.get("saved_at") or "").strip().replace("Z", "+00:00")
        try:
            normalized = datetime.fromisoformat(saved_at).strftime("%Y%m%d_%H") if saved_at else ""
            if normalized:
                date_id_source = "saved_at"
        except ValueError:
            logger.warning("Invalid saved_at format: %s", saved_at)
            normalized = ""

    if not normalized:
        normalized = datetime.now().strftime("%Y%m%d_%H")
        date_id_source = "now"

    webui_output_dir = _resolve_output_dir(config.pollux_output_dir)
    webui_output_dir.mkdir(parents=True, exist_ok=True)
    payload_to_write = dict(payload)
    output_file = webui_output_dir / f"{normalized}.json"

    logger.info(
        "Creating Pollux data file: date_id=%s source=%s output=%s",
        normalized,
        date_id_source,
        output_file,
    )
    if output_file.exists():
        logger.warning("Output file already exists and will be replaced: %s", output_file)

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=webui_output_dir, delete=False, suffix=".tmp") as tmp_file:
        json.dump(payload_to_write, tmp_file, indent=2, ensure_ascii=False)
        temp_path = Path(tmp_file.name)
    logger.debug("Temporary file created: %s", temp_path)

    temp_path.replace(output_file)
    output_file.chmod(0o644)
    logger.info("Pollux data file ready: %s", output_file)

    return {
        "date_id": normalized,
        "output_file": str(output_file),
        "payload": payload_to_write,
    }


def run_test(date_id: str | None = None, timeout_seconds: int | None = None) -> dict[str, Any]:
    """Run test and wait for completion (blocking)."""
    if not date_id:
        raise ValueError("date_id is required to run test")

    command = [sys.executable, "-m", "api.pollux.pollux_executor", "--date-id", date_id]
    effective_timeout = _effective_timeout(timeout_seconds)
    logger.info("Starting Pollux run-test: date_id=%s cwd=%s", date_id, PROJECT_ROOT)
    logger.debug("Run-test command: %s", command)
    process = subprocess.Popen(command, cwd=PROJECT_ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    try:
        stdout, stderr = process.communicate(timeout=effective_timeout)
    except subprocess.TimeoutExpired as error:
        logger.warning(
            "Pollux run-test is still running after %s seconds: date_id=%s executor_pid=%s",
            effective_timeout,
            date_id,
            process.pid,
        )
        return {
            "date_id": date_id,
            "log_file": str(_pollux_log_file(date_id)),
            "status": "running",
            "return_code": None,
            "timeout_seconds": effective_timeout,
            "executor_pid": process.pid,
            "stdout": error.stdout or "",
            "stderr": error.stderr or "",
            "message": "Pollux run is still running; request timeout reached. Check the log file or cancel the run.",
        }

    # 0 = completed, 130 = SIGINT / stopped by cancel, anything else = failed
    if process.returncode == 0:
        status = "completed"
    elif process.returncode == 130:
        status = "stopped"
    else:
        status = "failed"

    logger.info("Pollux run-test %s (date_id=%s, return_code=%s)", status, date_id, process.returncode)
    if stdout:
        logger.debug("Run-test stdout:\n%s", stdout)
    if stderr:
        logger.warning("STDERR: %s", stderr)

    return {
        "date_id": date_id,
        "log_file": str(_pollux_log_file(date_id)),
        "status": status,
        "return_code": process.returncode,
        "timeout_seconds": effective_timeout,
        "stdout": stdout,
        "stderr": stderr,
    }


def start_test(date_id: str | None = None) -> dict[str, Any]:
    """Start Pollux test in the background and return immediately."""
    if not date_id:
        raise ValueError("date_id is required to run test")

    command = [sys.executable, "-m", "api.pollux.pollux_executor", "--date-id", date_id]
    logger.info("Starting Pollux run-test in background: date_id=%s cwd=%s", date_id, PROJECT_ROOT)
    logger.debug("Run-test command: %s", command)

    process = subprocess.Popen(
        command,
        cwd=PROJECT_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

    return {
        "date_id": date_id,
        "log_file": str(_pollux_log_file(date_id)),
        "status": "started",
        "return_code": None,
        "executor_pid": process.pid,
        "message": "Pollux run started in background. Check the log file for live progress.",
    }

def cancel_test(date_id: str | None = None) -> dict[str, Any]:
    
    if not date_id:
        raise ValueError("date_id is required to cancel test")

    command = [sys.executable, "-m", "api.pollux.pollux_executor", "--cancel", "--date-id", date_id]
    logger.info("Starting Pollux cancel-test: date_id=%s cwd=%s", date_id, PROJECT_ROOT)
    logger.debug("Cancel-test command: %s", command)
    result = subprocess.run(command, cwd=PROJECT_ROOT, capture_output=True, text=True)

    if result.returncode == 2:
        logger.warning("Cancel requested before process_id was ready: date_id=%s", date_id)
        raise ValueError("Date ID is not ready yet. Please try Cancel again in a few seconds")

    if result.returncode != 0:
        logger.error("Pollux cancel-test failed: %s", result.stderr)
        raise RuntimeError(f"Pollux cancel-test failed: {result.stderr}")

    logger.info("Pollux cancel-test completed: date_id=%s return_code=%s", date_id, result.returncode)
    if result.stdout:
        logger.debug("Cancel-test stdout:\n%s", result.stdout)
    return {
        "message": "Pollux test cancellation initiated successfully",
        "log_file": str(_pollux_log_file(date_id)),
        "output": result.stdout,
    }


def execute_pollux_repo_command(command: str) -> dict[str, Any]:
    """Run a command inside the configured Pollux repository."""
    command = str(command or "").strip()
    if not command:
        raise ValueError("command is required")
    logger.info("Executing Pollux repo command: %s", command)

    repo_path = Path(config.pollux_path).expanduser().resolve()
    if not (repo_path / ".git").is_dir():
        if repo_path.exists() and any(repo_path.iterdir()):
            raise FileNotFoundError(
                f"Pollux path exists but is not a git repository: {repo_path}. "
                "Run ./set-up-test-manager.sh to initialize the Pollux checkout."
            )
        raise FileNotFoundError(
            f"Pollux repository not found at {repo_path}. "
            "Run ./set-up-test-manager.sh to clone it first."
        )

    if not os.access(repo_path, os.W_OK):
        raise PermissionError(
            f"Pollux path is not writable: {repo_path}. "
            "Check the host mount ownership and POLLUX_HOST_PATH configuration."
        )

    try:
        command_args = shlex.split(command)
    except ValueError as exc:
        raise ValueError(f"invalid command: {exc}") from exc

    if not command_args:
        raise ValueError("command is required")

    logger.debug("Repo command working directory: %s", repo_path)
    result = subprocess.run(command_args, cwd=repo_path, capture_output=True, text=True)
    logger.info("Repo command completed with return_code=%s", result.returncode)
    if result.stdout:
        logger.debug("Repo command stdout:\n%s", result.stdout)
    if result.stderr:
        logger.warning("Repo command stderr:\n%s", result.stderr)

    return {
        "command": command,
        "cwd": str(repo_path),
        "return_code": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "status": "completed" if result.returncode == 0 else "failed",
    }


def check_pollux_repo() -> Path:
    """Verify Pollux repository exists and is initialized."""
    repo_path = Path(config.pollux_path).expanduser().resolve()
    if (repo_path / ".git").is_dir():
        return repo_path

    if repo_path.exists() and any(repo_path.iterdir()):
        raise FileNotFoundError(f"Pollux path exists but is not a git repository: {repo_path}. " "Run ./set-up-test-manager.sh to initialize the Pollux checkout")

    raise FileNotFoundError(f"Pollux repository not found at {repo_path}. " "Run ./set-up-test-manager.sh to clone it first")


def __construct_pollux_command(test_case_ids: list[str], command_prefix: str = config.pollux_default_command) -> str:
    """Construct a Pollux command with normalized test case IDs appended."""
    
    normalized_ids: list[str] = []
    for case_id in test_case_ids:
        tc_id = str(case_id).strip()
        if not tc_id:
            continue
        if not tc_id.upper().startswith("TC_"):
            tc_id = f"TC_{tc_id}"
        normalized_ids.append(tc_id)
    test_case_ids_csv = ",".join(normalized_ids)
    command = str(command_prefix).strip()

    for token in config.pollux_placeholders:
        if token in command:
            return command.replace(token, test_case_ids_csv)

    return f"{command}{test_case_ids_csv}"


def _write_process_id_into_json(file_path: Path, process_id: int) -> None:
    """Write process_id into selected WebUI output JSON."""
    
    logger.debug("Writing process_id=%s into JSON file %s", process_id, file_path)
    with file_path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    if not isinstance(payload, dict):
        logger.warning("Cannot write process_id to non-dict JSON: %s", file_path)
        return
    payload["process_id"] = process_id

    with file_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    
    logger.info("Updated JSON with process_id: file=%s pid=%s", file_path, process_id)

def _write_test_run_id_into_json(file_path: Path, test_run_id: int) -> None:
    """Write test_run_id into selected WebUI output JSON."""
    
    logger.debug("Writing test_run_id=%s into JSON file %s", test_run_id, file_path)
    with file_path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    if not isinstance(payload, dict):
        logger.warning("Cannot write test_run_id to non-dict JSON: %s", file_path)
        return
    payload["test_run_id"] = test_run_id

    with file_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    
    logger.info("Updated JSON with test_run_id: file=%s test_run_id=%s", file_path, test_run_id)
    
def _read_process_id_from_json(file_path: Path) -> int | None:
    """Read process_id from a selected WebUI output JSON file."""
    logger.debug("Reading process_id from JSON file %s", file_path)
    with file_path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    value = payload.get("process_id")
    if value is None:
        return None
    return int(value)


def _cancel_by_pid(process_id: int) -> bool:
    """Cancel a running Pollux process with SIGINT (Ctrl+C / kill -2)."""
    logger.info("Sending SIGINT to process: %s", process_id)
    try:
        os.killpg(process_id, signal.SIGINT)
    except ProcessLookupError:
        logger.warning("No process found for PID: %s", process_id)
        return False
    except OSError:
        os.kill(process_id, signal.SIGINT)
    return True


def build_argument_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for Pollux executor."""
    
    parser = argparse.ArgumentParser(description="Run Pollux from WebUI output JSON.")
    selection_group = parser.add_mutually_exclusive_group()
    selection_group.add_argument("--date-id", help="Run using a specific file name or date id from web_ui_output")
    selection_group.add_argument("--latest", action="store_true", help="Run using the latest file from web_ui_output")
    parser.add_argument("--cancel", action="store_true", help="Cancel a running Pollux process")
    return parser


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

