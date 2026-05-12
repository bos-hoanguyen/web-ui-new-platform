"""Application configuration.

Centralized settings for Codebeamer connection and FastAPI server.
"""

import os
from pathlib import Path
from requests.auth import HTTPBasicAuth


class Config:
    """Static configuration — no external files needed."""

    project_root = Path(__file__).resolve().parent.parent

    # ── Codebeamer ──────────────────────────────────────────
    codebeamer_base_url        = os.environ.get("CODEBEAMER_BASE_URL", "http://192.128.1.100:8080/cb/api/v3")
    codebeamer_username        = os.environ.get("CODEBEAMER_USERNAME", "SQEngineer")
    codebeamer_password        = os.environ.get("CODEBEAMER_PASSWORD", "qwer1234!")
    codebeamer_timeout         = int(os.environ.get("CODEBEAMER_TIMEOUT", "30"))
    codebeamer_retry_attempts  = int(os.environ.get("CODEBEAMER_RETRY_ATTEMPTS", "5"))

    # Default tracker IDs for SQA
    CB_SQA_TRACKER_ID          = int(os.environ.get("CB_SQA_TRACKER_ID", "238730"))
    CB_TEST_SET_TRACKER_ID     = int(os.environ.get("CB_TEST_SET_TRACKER_ID", "238839"))
    CB_TEST_RUN_TRACKER_ID     = int(os.environ.get("CB_TEST_RUN_TRACKER_ID", "238885"))

    # ── DUT (Device Under Test) API ─────────────────────────
    dut_base_url    = os.environ.get("DUT_BASE_URL", "http://192.128.10.230:8899")
    dut_boards_path = os.environ.get("DUT_BOARDS_PATH", "/api/boards")
    dut_hosts_path  = os.environ.get("DUT_HOSTS_PATH", "/api/hosts")
    dut_timeout     = int(os.environ.get("DUT_TIMEOUT", "10"))

    # ── Pollux ─────────────────────────────────────────────
    pollux_path     = os.environ.get(
        "POLLUX_PATH",
        os.environ.get("POLLUX_HOST_PATH", str(project_root / "PolluxTestManager" / "pollux")),
    )
    pollux_username = os.environ.get("POLLUX_USERNAME", os.environ.get("LOCAL_USER", os.environ.get("USER", os.path.basename(os.path.expanduser("~")))))
    pollux_password = os.environ.get("POLLUX_PASSWORD", "qwer1234!")
    pollux_log_dir = os.environ.get("POLLUX_LOG_DIR", "logs")
    pollux_output_dir = os.environ.get("POLLUX_OUTPUT_DIR", "web_ui_output")
    pollux_run_timeout = int(os.environ.get("POLLUX_RUN_TIMEOUT", "40000"))
    pollux_default_command = os.environ.get("POLLUX_DEFAULT_COMMAND", "python -m pytest -v -s test_suites/n1_a0/ --cb-ids={TC_IDS}")
    pollux_placeholders = ("{TC_IDS}", "{TC_ID}", "{TEST_CASE_IDS}", "{TC_ID parsing}")
    pollux_usb_console_keys = ("console_cpu", "console_rt_cpu", "console_m7", "console_rt_m7")

    # ── AI ────────────────────────────────────────────────────
    ai_hugging_face_token  = os.environ.get("HUGGING_FACE_HUB_TOKEN", "********")
    ai_email_api_user      = os.environ.get("EMAIL_API_USER",         "hoanguyen@bos-semi.com")
    ai_confluence_token    = os.environ.get("CONFLUENCE_API_TOKEN",   "****")

    # ── FastAPI ─────────────────────────────────────────────
    api_host        = os.environ.get("API_HOST", "0.0.0.0")
    api_port        = int(os.environ.get("API_PORT", "8082"))
    api_server_ip   = os.environ.get("SERVER_IP", "172.16.11.6")
    api_title       = "Test Manager API"
    api_description = "API for managing Codebeamer test cases"

    def get_auth_headers(self) -> tuple[dict[str, str], HTTPBasicAuth]:
        """Return authentication headers and credentials for Codebeamer requests."""
        headers = {"accept": "application/json"}
        auth = HTTPBasicAuth(self.codebeamer_username, self.codebeamer_password)
        return headers, auth

config = Config()
