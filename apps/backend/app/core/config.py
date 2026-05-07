import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    cors_origins: list[str]
    session_cookie_name: str
    session_expire_hours: int
    http_timeout: float
    dut_base_url: str
    dut_boards_path: str
    dut_hosts_path: str
    results_manager_url: str
    results_manager_test_runs_path: str
    app_backend_url: str
    cb_test_sets_path: str
    cb_test_set_items_path: str
    cb_trackers_children_path: str
    cb_items_children_path: str
    web_support_testcases_path: str



def _parse_cors_origins(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


settings = Settings(
    cors_origins=_parse_cors_origins(
        os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:5176")
    ),
    session_cookie_name=os.environ.get("SESSION_COOKIE_NAME", "session_token"),
    session_expire_hours=int(os.environ.get("SESSION_EXPIRE_HOURS", "168")),
    http_timeout=float(os.environ.get("HTTP_TIMEOUT", "30")),
    dut_base_url=os.environ.get("DUT_BASE_URL", "http://192.128.10.230:8899").rstrip("/"),
    dut_boards_path=os.environ.get("DUT_BOARDS_PATH", "/api/boards"),
    dut_hosts_path=os.environ.get("DUT_HOSTS_PATH", "/api/hosts"),
    results_manager_url=os.environ.get("RESULTS_MANAGER_URL", "http://192.128.10.230:11002").rstrip("/"),
    results_manager_test_runs_path=os.environ.get(
        "RESULTS_MANAGER_TEST_RUN_PATH", "/api/v1/result-manager/test-runs"
    ),
    app_backend_url=os.environ.get("APP_BACKEND_URL", "http://172.16.11.6:8082").rstrip("/"),
    cb_test_sets_path=os.environ.get("CB_TEST_SETS_PATH", "/cc/test-sets"),
    cb_test_set_items_path=os.environ.get("CB_TEST_SET_ITEMS_PATH", "/cc/test-sets/items-in-test-set-id"),
    cb_trackers_children_path=os.environ.get("CB_TRACKERS_CHILDREN_PATH", "/cb/trackers/list-children"),
    cb_items_children_path=os.environ.get("CB_ITEMS_CHILDREN_PATH", "/cb/items/children-items-in-item"),
    web_support_testcases_path=os.environ.get("WEB_SUPPORT_TESTCASES_PATH", "/web-support/testcases-load-all-status"),
)
