from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
import logging
import sys
from threading import Thread

from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from config import config
from api.codebeamer.codebeamer import codebeamerconnector
from api.pollux.helper import (
    check_pollux_repo,
    __construct_pollux_command,
    _write_process_id_into_json,
    _write_test_run_id_into_json,
    _read_process_id_from_json,
    _cancel_by_pid,
    build_argument_parser,
    ParsingWebUIJson,
    _resolve_log_dir,
    _get_log_file,
    _forward_stream,
)
from api.utils._util_upload_generate_result_map import (
    _util_generate_testcase_result_map,
    URI as RESULT_DB_URI,
    DB_NAME as RESULT_DB_NAME,
    COLLECTION_NAME as RESULT_COLLECTION_NAME,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
POLLUX_LOG_DIR = Path(os.environ.get("POLLUX_LOG_DIR", str(PROJECT_ROOT / "logs")))


def _extract_test_run_id(response: dict[str, Any]) -> int | None:
    """Extract the created test run ID from Codebeamer responses."""
    test_run_id = response.get("id")
    if isinstance(test_run_id, int):
        return test_run_id

    test_runs = response.get("testRuns")
    if isinstance(test_runs, list) and test_runs:
        first_run = test_runs[0]
        if isinstance(first_run, dict):
            nested_id = first_run.get("id")
            if isinstance(nested_id, int):
                return nested_id

    return None


def configure_logging(date_id: str | None = None) -> Path:
    """Configure logging to file and console."""
    log_file = _get_log_file(date_id)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers.clear()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG)
    stream_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(stream_handler)
    return log_file


def cancel_pollux_command(date_id: str | None = None, latest: bool = False) -> None:
    
    """Cancel running Pollux process by --date-id or --latest JSON process_id."""

    logging.info("Cancel request received: date_id=%s latest=%s", date_id, latest)
    selected_file: Path | None = None

    if date_id is not None:
        selected_file = ParsingWebUIJson.file_by_date_id(date_id)
        if selected_file is None:
            logging.warning("No JSON file found for date id: %s", date_id)
            return
        logging.info("Cancel selected JSON by date_id: %s", selected_file)
    elif latest:
        selected_file = ParsingWebUIJson.latest_file()
        if selected_file is None:
            logging.warning("No JSON files available for --latest")
            return
        logging.info("Cancel selected latest JSON: %s", selected_file)

    if selected_file is None:
        logging.warning("Cancel mode requires --date-id or --latest")
        return

    target_pid = _read_process_id_from_json(selected_file)
    if target_pid is None:
        logging.warning("No process_id found in file: %s", selected_file)
        sys.exit(2)

    logging.info("Cancel target PID resolved: %s", target_pid)
    if _cancel_by_pid(target_pid):
        logging.info("Canceled process with PID: %s", target_pid)
    else:
        logging.warning("Process PID not found or already exited: %s", target_pid)


def run_pollux_command(command: str = config.pollux_default_command, date_id: str | None = None) -> dict[str | int, str]:
    
    """Execute a Pollux test command using the selected WebUI output JSON."""

    logging.info("Run request received: date_id=%s", date_id)
    selected_file = ParsingWebUIJson.file_by_date_id(date_id) if date_id else ParsingWebUIJson.latest_file()
    if selected_file is None:
        lookup = f"date_id={date_id}" if date_id else "latest JSON"
        raise FileNotFoundError(f"No web_ui_output JSON found for {lookup} in {ParsingWebUIJson._resolve_output_dir(ParsingWebUIJson.DEFAULT_OUTPUT_DIR)}")
    
    logging.info("Selected JSON file for run: %s", selected_file)

    selected_payload = ParsingWebUIJson.parse_file(selected_file)
    logging.info("Run payload summary: test_set_id=%s test_set_name=%s count=%s", selected_payload.get("test_set_id"), selected_payload.get("test_set_name"), selected_payload.get("count"))
    host_value = str(selected_payload.get("host") or "")
    board_value = str(selected_payload.get("board") or "")
    description_value = str(selected_payload.get("description") or "")
    test_run_name_value = str(selected_payload.get("test_run_name") or "")
    hugging_face_token = os.environ.get("HUGGING_FACE_HUB_TOKEN", config.ai_hugging_face_token)
    email_api_user = os.environ.get("EMAIL_API_USER", config.ai_email_api_user)
    confluence_api_token = os.environ.get("CONFLUENCE_API_TOKEN", config.ai_confluence_token)
    test_set_name_value = str(selected_payload.get("test_set_name") or "")
    test_set_id_raw = selected_payload.get("test_set_id")
    test_set_id = int(test_set_id_raw) if test_set_id_raw is not None else None
    repo_path = check_pollux_repo()
    os.chdir(repo_path)

    # --- Pre-run: create Codebeamer test run so TEST_RUN_ID is available to pollux ---
    test_run_id: int | None = None
    test_run_name = test_run_name_value or "Pollux Test Run"
    test_case_ids: list[int] = []
    upload_to_codebeamer = selected_payload.get("upload_to_codebeamer", False)

    def _normalize_test_case_id(tc_id: Any) -> int | None:
        if tc_id is None:
            return None
        if isinstance(tc_id, int):
            return tc_id
        tc_id_text = str(tc_id).strip()
        if not tc_id_text:
            return None
        if tc_id_text.startswith("TC_"):
            tc_id_text = tc_id_text[3:]
        if not tc_id_text.isdigit():
            return None
        return int(tc_id_text)

    if upload_to_codebeamer:
        logging.info("upload_to_codebeamer is enabled, creating test run before pollux...")
        for tc_id in selected_payload.get("test_case_ids", []):
            normalized_tc_id = _normalize_test_case_id(tc_id)
            if normalized_tc_id is None:
                if tc_id:
                    logging.warning("Skipping invalid test case id: %r", tc_id)
                continue
            test_case_ids.append(normalized_tc_id)

        if not test_set_id:
            logging.error("Cannot create Test Run: test_set_id is None (test_set_name=%r not found)", test_set_name_value)
        else:
            logging.info("Using existing Test Set: id=%s name=%r", test_set_id, test_set_name_value)
            prefixed_run_name = f"[AUTO] {test_run_name}"
            test_run_response = codebeamerconnector.cc_create_test_run(
                tracker_id=config.CB_TEST_RUN_TRACKER_ID,
                testset_id=test_set_id,
                name=prefixed_run_name,
                description=description_value or f"Auto-generated test run for {test_run_name}",
            )
            test_run_id = _extract_test_run_id(test_run_response)
            logging.info("Created Test Run: id=%s name=%r response=%s", test_run_id, prefixed_run_name, test_run_response)
            if test_run_id is None:
                logging.error("Failed to create Test Run. Response: %s", test_run_response)
            else:
                _write_test_run_id_into_json(selected_file, test_run_id)
                os.environ["TEST_RUN_ID"] = str(test_run_id)
                logging.info("Exported TEST_RUN_ID=%s", test_run_id)

    export_env = {
        "HOST": host_value,
        "BOARD": board_value,
        "DESCRIPTION": description_value,
        "TEST_RUN_NAME": test_run_name_value,
        "HUGGING_FACE_HUB_TOKEN": hugging_face_token,
        "EMAIL_API_USER": email_api_user,
        "CONFLUENCE_API_TOKEN": confluence_api_token,
        "TEST_SET_ID": str(test_set_id) if test_set_id is not None else "",
        "TEST_RUN_ID": str(test_run_id) if test_run_id is not None else "",
    }

    for key, value in export_env.items():
        os.environ[key] = str(value)

    rendered_command = __construct_pollux_command(selected_payload.get("test_case_ids", []), command_prefix=command)
    export_command = " && ".join(f"export {key}={shlex.quote(str(value))}" for key, value in export_env.items())
    user_local_bin = str(Path.home() / ".local" / "bin")
    path_export_command = f"export PATH={shlex.quote(user_local_bin)}:$PATH"
    execution_command = f"{path_export_command} && source setup_env.sh && {export_command} && {rendered_command}"
    logging.info("========== Pollux Command Start ==========")
    logging.info("HOST: %s", host_value)
    logging.info("BOARD: %s", board_value)
    logging.info("Command: %s", execution_command)
    logging.info("Run in repo: %s", repo_path)
    logging.info("Current working directory: %s", os.getcwd())
    logging.info("Executor Process ID: %s", os.getpid())
    logging.info("========== Environment Variables ==========")
    for key in ("TEST_SET_ID", "TEST_RUN_ID", "TEST_RUN_NAME", "HOST", "BOARD", "DESCRIPTION"):
        logging.info("  %s=%s", key, os.environ.get(key, "<not set>"))
    logging.info("============================================")
    start_time = time.time()

    process = subprocess.Popen(
        execution_command,
        shell=True,
        executable="/bin/bash",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        start_new_session=True,
    )

    _write_process_id_into_json(selected_file, process.pid)
    logging.info("Subprocess PID (written to JSON): %s", process.pid)

    stdout_lines: list[str] = []
    stderr_lines: list[str] = []
    stdout_thread = Thread(target=_forward_stream, args=(process.stdout, logging.INFO, "[pollux stdout] ", stdout_lines))
    stderr_thread = Thread(target=_forward_stream, args=(process.stderr, logging.WARNING, "[pollux stderr] ", stderr_lines))
    stdout_thread.start()
    stderr_thread.start()

    process.wait()
    stdout_thread.join()
    stderr_thread.join()

    stdout = "".join(stdout_lines)
    stderr = "".join(stderr_lines)
    elapsed_seconds = time.time() - start_time

    logging.info("Return code: %s (elapsed=%.2fs)", process.returncode, elapsed_seconds)
    if stdout:
        logging.info("STDOUT:\n%s", stdout)
    if stderr:
        logging.warning("STDERR:\n%s", stderr)

    test_result: dict[str | int, str] = {}

    # --- Post-run: upload results to Codebeamer ---
    if upload_to_codebeamer:
        if test_run_id and test_case_ids:
            # 1. Add test cases to the test run
            add_resp = codebeamerconnector.cc_add_test_cases_to_test_run(test_run_id=test_run_id, test_case_ids=test_case_ids)
            logging.info("Added %d test cases to Test Run %s, response=%s", len(test_case_ids), test_run_id, add_resp)

        # 2. Generate testcase result map and upload
        if test_run_id:
            mongo_client = None
            try:
                pymongo = __import__("pymongo")
                mongo_client = pymongo.MongoClient(RESULT_DB_URI, serverSelectionTimeoutMS=8082)
                mongo_client.admin.command("ping")
                collection = mongo_client[RESULT_DB_NAME][RESULT_COLLECTION_NAME]

                test_result = _util_generate_testcase_result_map(
                    collection=collection,
                    test_run_name=test_run_name,
                    output_file=None,
                )

                if test_result:
                    update_result_resp = codebeamerconnector.cc_update_test_run_results(
                        test_run_id=test_run_id,
                        testcase_results=test_result,
                    )
                    logging.info(
                        "Updated Test Run %s with %d testcase results, response=%s",
                        test_run_id,
                        len(test_result),
                        update_result_resp,
                    )
            except Exception:
                logging.exception("Failed to generate/upload testcase result map for test_run_name=%r", test_run_name)
            finally:
                if mongo_client is not None:
                    mongo_client.close()
    else:
        logging.info("upload_to_codebeamer is disabled, skipping Codebeamer integration")

    return test_result
        
def main() -> None:
    """Main entry point for Pollux executor."""
    parser = build_argument_parser()
    args = parser.parse_args()
    log_file = configure_logging(args.date_id)
    logging.info("Executor arguments: cancel=%s date_id=%s latest=%s", args.cancel, args.date_id, args.latest)
    logging.info("Pollux log file: %s", log_file)

    if args.cancel:
        cancel_pollux_command(date_id=args.date_id, latest=args.latest)
    else:
        result_json = run_pollux_command(date_id=args.date_id)
        print(json.dumps(result_json, indent=2))

if __name__ == "__main__":
    main()
