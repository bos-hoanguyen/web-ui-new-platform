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
    results_manager_test_runs_paths: list[str]
    results_manager_live_result_path: str
    results_manager_artifact_download_path: str
    app_backend_url: str
    cb_test_set_tracker_id: int
    cb_feature_tracker_id: int
    cb_test_sets_paths: list[str]
    cb_test_set_items_paths: list[str]
    cb_trackers_children_paths: list[str]
    cb_items_children_paths: list[str]
    web_support_testcases_paths: list[str]
    pollux_run_paths: list[str]
    pollux_cancel_paths: list[str]
    pollux_date_id_paths: list[str]


def _parse_path_candidates(raw: str, default: str) -> list[str]:
    value = raw.strip() if raw else ""
    if not value:
        return [default]

    paths = [item.strip() for item in value.split(",") if item.strip()]
    return paths or [default]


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
    results_manager_test_runs_paths=_parse_path_candidates(
        os.environ.get("RESULTS_MANAGER_TEST_RUN_PATHS", ""),
        os.environ.get("RESULTS_MANAGER_TEST_RUN_PATH", "/api/v1/result-manager/test-runs"),
    ),
    results_manager_live_result_path=os.environ.get(
        "RESULTS_MANAGER_LIVE_RESULT_PATH", "/api/v1/result-manager/get-live-result"
    ),
    results_manager_artifact_download_path=os.environ.get(
        "RESULTS_MANAGER_ARTIFACT_DOWNLOAD_PATH", "/api/v1/result-manager/artifact/download"
    ),
    app_backend_url=os.environ.get("APP_BACKEND_URL", "http://172.16.11.6:8082").rstrip("/"),
    cb_test_set_tracker_id=int(os.environ.get("CB_TEST_SET_TRACKER_ID", "238839")),
    cb_feature_tracker_id=int(os.environ.get("CB_FEATURE_TRACKER_ID", "238730")),
    cb_test_sets_paths=_parse_path_candidates(
        os.environ.get("CB_TEST_SETS_PATHS", ""),
        os.environ.get("CB_TEST_SETS_PATH", "/cc/test-sets"),
    ),
    cb_test_set_items_paths=_parse_path_candidates(
        os.environ.get("CB_TEST_SET_ITEMS_PATHS", ""),
        os.environ.get("CB_TEST_SET_ITEMS_PATH", "/cc/test-sets/items-in-test-set-id"),
    ),
    cb_trackers_children_paths=_parse_path_candidates(
        os.environ.get("CB_TRACKERS_CHILDREN_PATHS", ""),
        os.environ.get("CB_TRACKERS_CHILDREN_PATH", "/cb/trackers/list-children"),
    ),
    cb_items_children_paths=_parse_path_candidates(
        os.environ.get("CB_ITEMS_CHILDREN_PATHS", ""),
        os.environ.get("CB_ITEMS_CHILDREN_PATH", "/cb/items/children-items-in-item"),
    ),
    web_support_testcases_paths=_parse_path_candidates(
        os.environ.get("WEB_SUPPORT_TESTCASES_PATHS", ""),
        os.environ.get("WEB_SUPPORT_TESTCASES_PATH", "/web-support/testcases-load-all-status"),
    ),
    pollux_run_paths=_parse_path_candidates(
        os.environ.get("POLLUX_RUN_PATHS", ""),
        os.environ.get("POLLUX_RUN_PATH", "/pollux/run"),
    ),
    pollux_cancel_paths=_parse_path_candidates(
        os.environ.get("POLLUX_CANCEL_PATHS", ""),
        os.environ.get("POLLUX_CANCEL_PATH", "/pollux/cancel"),
    ),
    pollux_date_id_paths=_parse_path_candidates(
        os.environ.get("POLLUX_DATE_ID_PATHS", ""),
        os.environ.get("POLLUX_DATE_ID_PATH", "/pollux/date-id"),
    ),
)
