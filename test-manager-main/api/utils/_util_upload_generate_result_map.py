import json
import os
from collections import Counter
from pymongo import MongoClient
from bson import json_util

# ---------------- CONFIG ----------------
# Database configuration (configurable via environment variables)
HOST = os.getenv("MONGODB_HOST", "192.128.10.230")
PORT = int(os.getenv("MONGODB_PORT", "27017"))

DB_NAME = os.getenv("MONGODB_DB_NAME", "test_result_db")
COLLECTION_NAME = os.getenv("MONGODB_COLLECTION_NAME", "test_run")

USERNAME = os.getenv("MONGODB_USERNAME", "root")
PASSWORD = os.getenv("MONGODB_PASSWORD", "bossqe")
URI = f"mongodb://{USERNAME}:{PASSWORD}@{HOST}:{PORT}/?authSource=admin"
OUTPUT_DIR = os.getenv("OUTPUT_DIR", os.path.abspath("."))

TEST_RUN_NAME = os.getenv("TEST_RUN_NAME", "")
RESULT_MAP_FILE = os.path.join(OUTPUT_DIR, os.getenv("RESULT_MAP_FILENAME", "result_map.json"))
SUMMARY_FILE = os.path.join(OUTPUT_DIR, os.getenv("SUMMARY_FILENAME", "summary.json"))


# ======= HELPER FUNCTIONS =======
def _util_save_json(data, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, default=json_util.default, indent=2, ensure_ascii=False)
    print(f"Saved file: {path}")


def _util_normalize_testcase_id(tc_id):
    if isinstance(tc_id, str):
        return tc_id.replace("TC_", "")
    return str(tc_id)


def _util_sort_key(value):
    value_str = str(value)
    return int(value_str) if value_str.isdigit() else value_str


def _util_iter_selected_test_cases(doc):
    selected_test_cases = doc.get("selected_test_cases", {})
    if not isinstance(selected_test_cases, dict):
        return []
    return selected_test_cases.items()

# ==== MAIN LOGIC FUNCTIONS ====
def _util_generate_testcase_result_map(collection, test_run_name, output_file=None):
    print(f"Generating testcase result map for test_run_name='{test_run_name}'")
    docs = list(collection.find({"test_run_name": test_run_name}))
    print(f"Matched documents: {len(docs)}")

    result_map = {}

    for doc in docs:
        for tc_id, tc_data in _util_iter_selected_test_cases(doc):
            if not isinstance(tc_data, dict):
                continue

            result = tc_data.get("result", "UNKNOWN")
            clean_tc_id = _util_normalize_testcase_id(tc_id)
            result_map[clean_tc_id] = result

    sorted_result_map = dict(sorted(result_map.items(), key=lambda x: _util_sort_key(x[0])))
    print(f"Collected {len(sorted_result_map)} testcase results")

    if output_file:
        _util_save_json(sorted_result_map, output_file)

    return sorted_result_map


def _util_generate_summary_report(collection, test_run_name, result_map, output_file=None):
    print(f"Generating summary report for test_run_name='{test_run_name}'")
    docs = list(collection.find({"test_run_name": test_run_name}))

    counter = Counter(result_map.values())
    total = len(result_map)
    passed = counter.get("PASS", 0)
    failed = counter.get("FAIL", 0)
    skipped = counter.get("SKIPPED", 0)
    blocked = counter.get("BLOCKED", 0)
    other = total - passed - failed - skipped - blocked
    pass_rate = round((passed / total) * 100, 2) if total > 0 else 0.0

    failed_testcases = []
    failed_details = []

    for doc in docs:
        for tc_id, tc_data in _util_iter_selected_test_cases(doc):
            if not isinstance(tc_data, dict):
                continue

            clean_tc_id = _util_normalize_testcase_id(tc_id)
            result = tc_data.get("result", "UNKNOWN")

            if result == "FAIL":
                failed_testcases.append(clean_tc_id)
                failed_details.append({
                    "testcase_id": clean_tc_id,
                    "result": result,
                    "status": tc_data.get("status"),
                    "nodeid": tc_data.get("nodeid"),
                    "duration": tc_data.get("duration")
                })

    failed_testcases = sorted(set(failed_testcases), key=_util_sort_key)
    failed_details = sorted(failed_details, key=lambda x: _util_sort_key(x["testcase_id"]))

    summary = {
        "test_run_name": test_run_name,
        "total_testcases": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "blocked": blocked,
        "other": other,
        "pass_rate_percent": pass_rate,
        "failed_testcases": failed_testcases,
        "failed_details": failed_details
    }

    if output_file:
        _util_save_json(summary, output_file)

    return summary
