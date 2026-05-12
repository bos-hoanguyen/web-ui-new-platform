from __future__ import annotations

import sys
from pathlib import Path as _Path

# Ensure project root is on sys.path when this file is run directly
_PROJECT_ROOT = str(_Path(__file__).resolve().parents[2])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import json
import math
from pathlib import Path
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import requests

from config import config
from api.codebeamer.codebeamer import CodebeamerAPI, CodebeamerConnector


RETRY_STATUSES = {429, 502, 503, 504}
MAX_FETCH_WORKERS = 3
_THREAD_LOCAL = threading.local()
_REQUEST_CACHE: dict[tuple[str, tuple[tuple[str, Any], ...]], dict[str, Any]] = {}
_REQUEST_CACHE_LOCK = threading.Lock()

def _mapping_test_set_name_with_id() -> dict[str, int]:
    connector = CodebeamerConnector()
    test_sets = connector.cc_fetch_test_sets_id()
    return {item["name"].split("] ", 1)[-1]: item["id"] for item in test_sets}


def get_test_set_id_by_name(name: str) -> int | None:
    mapping = _mapping_test_set_name_with_id()
    return mapping.get(name)


def _request_config() -> tuple[dict[str, str], Any, int, int]:
    headers, auth = config.get_auth_headers()
    max_attempts = getattr(config, "codebeamer_retry_attempts", 5)
    return headers, auth, config.codebeamer_timeout, max_attempts


def _get_session() -> requests.Session:
    session = getattr(_THREAD_LOCAL, "session", None)
    if session is None:
        session = requests.Session()
        _THREAD_LOCAL.session = session
    return session


def _cache_key(endpoint: str, params: dict[str, Any] | None) -> tuple[str, tuple[tuple[str, Any], ...]]:
    normalized_params = tuple(sorted((params or {}).items()))
    return endpoint, normalized_params


def request_json(endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    headers, auth, timeout, max_attempts = _request_config()
    cache_key = _cache_key(endpoint, params)

    with _REQUEST_CACHE_LOCK:
        cached_response = _REQUEST_CACHE.get(cache_key)

    if cached_response is not None:
        return cached_response

    session = _get_session()

    for attempt in range(1, max_attempts + 1):
        response = session.get(
            endpoint,
            params=params,
            headers=headers,
            auth=auth,
            timeout=timeout,
        )

        if response.status_code not in RETRY_STATUSES or attempt == max_attempts:
            response.raise_for_status()
            response_json = response.json()
            with _REQUEST_CACHE_LOCK:
                _REQUEST_CACHE[cache_key] = response_json
            return response_json

        retry_after = response.headers.get("Retry-After")
        if retry_after is not None:
            try:
                delay = float(retry_after)
            except ValueError:
                delay = float(attempt)
        else:
            delay = float(attempt)

        time.sleep(delay)

    return {}


def fetch_tracker_response(tracker_id: int, page: int = 1, page_size: int = 500) -> dict[str, Any]:
    query_string = f"tracker.id = '{tracker_id}'"
    endpoint = f"{config.codebeamer_base_url}/items/query"
    return request_json(endpoint, params={"page": page, "pageSize": page_size, "queryString": query_string})


def fetch_tracker_pages(tracker_id: int, page_size: int = 500) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    first_page = fetch_tracker_response(tracker_id, page=1, page_size=page_size)
    total = int(first_page.get("total", 0))
    total_pages = max(1, math.ceil(total / page_size)) if total else 1

    pages = [first_page]
    items = list(first_page.get("items", []))

    if total_pages == 1:
        return pages, items

    remaining_pages = list(range(2, total_pages + 1))
    worker_count = min(MAX_FETCH_WORKERS, len(remaining_pages))

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        fetched_pages = list(
            executor.map(
                lambda page: fetch_tracker_response(tracker_id, page=page, page_size=page_size),
                remaining_pages,
            )
        )

    for page_data in sorted(fetched_pages, key=lambda page: int(page.get("page", 0))):
        pages.append(page_data)
        items.extend(page_data.get("items", []))

    return pages, items


def write_page_cache(pages: list[dict[str, Any]], base_dir: Path | None = None, prefix: str = "page") -> list[Path]:
    cache_dir = base_dir or Path(__file__).resolve().parent
    existing_files = list(cache_dir.glob(f"{prefix}_*.json"))
    for existing_file in existing_files:
        existing_file.unlink()

    written_files: list[Path] = []
    for page in pages:
        page_number = int(page.get("page", 0))
        if page_number <= 0:
            continue
        page_path = cache_dir / f"{prefix}_{page_number}.json"
        page_path.write_text(json.dumps(page, indent=2, ensure_ascii=False), encoding="utf-8")
        written_files.append(page_path)

    return written_files


def fetch_and_cache_tracker_pages(
    tracker_id: int,
    page_size: int = 500,
    base_dir: Path | None = None,
    prefix: str = "page",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[Path]]:
    pages, items = fetch_tracker_pages(tracker_id, page_size=page_size)
    written_files = write_page_cache(pages, base_dir=base_dir, prefix=prefix)
    return pages, items, written_files


class WebUIFeatureTreeBuilder:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or Path(__file__).resolve().parent
        self.page_prefix = "page"
        self.tree_output_name = "feature_tree_from_pages.json"

    @staticmethod
    def extract_automation_status(item: dict[str, Any]) -> str | None:
        for field in item.get("customFields", []):
            if field.get("name") != "Automation Status":
                continue
            values = field.get("values", [])
            if values and isinstance(values[0], dict):
                return values[0].get("name")
            break
        return None

    def build_tree(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        nodes: dict[int, dict[str, Any]] = {}
        roots: list[dict[str, Any]] = []

        for item in items:
            item_id = item.get("id")
            if item_id is None:
                continue
            nodes[int(item_id)] = {
                "id": int(item_id),
                "name": item.get("name", ""),
                "automation_status": self.extract_automation_status(item),
                "children": [],
            }

        for item in items:
            item_id = item.get("id")
            if item_id is None:
                continue

            node = nodes[int(item_id)]
            parent = item.get("parent") or {}
            parent_id = parent.get("id") if isinstance(parent, dict) else None

            if parent_id is not None and int(parent_id) in nodes:
                nodes[int(parent_id)]["children"].append(node)
            else:
                roots.append(node)

        return [self.prune_empty_children(root) for root in roots]

    def prune_empty_children(self, node: dict[str, Any]) -> dict[str, Any]:
        children = node.get("children", [])
        if children:
            node["children"] = [self.prune_empty_children(child) for child in children]
        else:
            node.pop("children", None)
        return node

    def load_pages(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        return self.load_pages_by_prefix(self.page_prefix)

    def load_pages_by_prefix(self, prefix: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        page_files = sorted(self.base_dir.glob(f"{prefix}_*.json"), key=lambda path: int(path.stem.split("_")[-1]))
        pages: list[dict[str, Any]] = []
        items: list[dict[str, Any]] = []

        if not page_files:
            raise ValueError(f"No {prefix}_*.json files found. Pull all API pages first, then run this script.")

        for page_file in page_files:
            page_data = json.loads(page_file.read_text(encoding="utf-8"))
            pages.append(page_data)
            items.extend(page_data.get("items", []))

        self.validate_pages(pages)
        return pages, items

    @staticmethod
    def validate_pages(pages: list[dict[str, Any]]) -> None:
        if not pages:
            raise ValueError("No page_*.json files found")

        page_numbers = [int(page.get("page", 0)) for page in pages]
        expected_pages = list(range(1, len(page_numbers) + 1))
        if sorted(page_numbers) != expected_pages:
            raise ValueError(f"Page sequence is incomplete or out of order: found={page_numbers}, expected={expected_pages}")

        totals = {page.get("total") for page in pages}
        if len(totals) > 1:
            raise ValueError(f"Inconsistent total values across pages: {sorted(totals)}")

    def build_merged_output(self, pages: list[dict[str, Any]], items: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "pages": [page.get("page") for page in pages],
            "pageSize": pages[0].get("pageSize") if pages else 0,
            "total": pages[0].get("total") if pages else len(items),
            "mergedItemCount": len(items),
            "items": items,
        }

    def build_outputs(self) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        pages, items = self.load_pages()
        tree = self.build_tree(items)
        merged_output = self.build_merged_output(pages, items)
        return merged_output, tree

    def write_outputs(self) -> tuple[Path, Path, int, int, int]:
        merged_output, tree = self.build_outputs()
        return self.write_output_files(merged_output, tree)

    def write_output_files(self, merged_output: dict[str, Any], tree: list[dict[str, Any]]) -> tuple[Path, Path, int, int, int]:
        
        merged_path = self.base_dir / "merged_pages.json"
        tree_path = self.base_dir / self.tree_output_name

        merged_path.write_text(json.dumps(merged_output, indent=2, ensure_ascii=False), encoding="utf-8")
        tree_path.write_text(json.dumps(tree, indent=2, ensure_ascii=False), encoding="utf-8")
        return merged_path, tree_path, len(merged_output["pages"]), merged_output["mergedItemCount"], len(tree)


class WebUITestSetTreeBuilder(WebUIFeatureTreeBuilder):
    def __init__(self, testcase_items: list[dict[str, Any]] | None = None) -> None:
        super().__init__()
        self.automation_status_by_id: dict[int, str | None] = {}
        self.testcase_items = testcase_items or []
        self.tree_output_name = "test_set_tree_from_pages.json"
        self.testcase_tracker_id = config.CB_SQA_TRACKER_ID
        self.testcase_page_prefix = "testcase_page"

    def build_automation_status_index(self, items: list[dict[str, Any]]) -> dict[int, str | None]:
        testcase_ids: set[int] = set()

        for item in items:
            for test_case in self.extract_test_cases(item):
                testcase_ids.add(int(test_case["id"]))

        if not testcase_ids:
            return {}

        status_index: dict[int, str | None] = {}
        for testcase_item in self.testcase_items:
            testcase_id = testcase_item.get("id")
            if testcase_id is None:
                continue

            testcase_id_int = int(testcase_id)
            if testcase_id_int not in testcase_ids:
                continue

            status_index[testcase_id_int] = self.extract_automation_status(testcase_item)

        return status_index

    def extract_test_cases(self, item: dict[str, Any]) -> list[dict[str, Any]]:
        test_cases: list[dict[str, Any]] = []

        for field in item.get("customFields", []):
            if field.get("name") != "Test Cases":
                continue

            for row in field.get("values", []):
                for cell in row:
                    for test_case in cell.get("values", []):
                        test_case_id = test_case.get("id")
                        if test_case_id is None:
                            continue
                        testcase_id_int = int(test_case_id)
                        test_cases.append(
                            {
                                "id": testcase_id_int,
                                "name": test_case.get("name", ""),
                                "automation_status": self.automation_status_by_id.get(testcase_id_int),
                            }
                        )
            break

        return test_cases

    def build_tree(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        roots: list[dict[str, Any]] = []
        self.automation_status_by_id = self.build_automation_status_index(items)

        for item in items:
            item_id = item.get("id")
            if item_id is None:
                continue

            roots.append(
                self.prune_empty_children(
                    {
                        "id": int(item_id),
                        "name": item.get("name", ""),
                        "children": self.extract_test_cases(item),
                    }
                )
            )

        return roots


def create_builder(items: list[dict[str, Any]], testcase_items: list[dict[str, Any]] | None = None) -> WebUIFeatureTreeBuilder:
    if not items:
        return WebUIFeatureTreeBuilder()

    first_item = items[0]
    tracker_id = (first_item.get("tracker") or {}).get("id")
    has_test_case_table = any(field.get("name") == "Test Cases" for field in first_item.get("customFields", []))

    if tracker_id == config.CB_TEST_SET_TRACKER_ID or has_test_case_table:
        return WebUITestSetTreeBuilder(testcase_items or [])

    return WebUIFeatureTreeBuilder()


def select_builder_from_items(items: list[dict[str, Any]], base_dir: Path | None = None) -> WebUIFeatureTreeBuilder:
    builder = create_builder(items)
    builder.base_dir = base_dir or Path(__file__).resolve().parent
    return builder


def fetch_then_build_locally(
    tracker_id: int,
    page_size: int = 500,
    base_dir: Path | None = None,
) -> tuple[Path, Path, int, int, int]:
    cache_dir = base_dir or Path(__file__).resolve().parent
    _, items, _ = fetch_and_cache_tracker_pages(tracker_id, page_size=page_size, base_dir=cache_dir, prefix="page")
    builder = select_builder_from_items(items, base_dir=cache_dir)

    if isinstance(builder, WebUITestSetTreeBuilder):
        fetch_and_cache_tracker_pages(
            builder.testcase_tracker_id,
            page_size=page_size,
            base_dir=cache_dir,
            prefix=builder.testcase_page_prefix,
        )

    return builder.write_outputs()


def build_tree_in_memory(tracker_id: int, page_size: int = 500) -> dict[str, Any]:
    testcase_pages: list[dict[str, Any]] = []
    testcase_items: list[dict[str, Any]] = []

    if tracker_id == config.CB_TEST_SET_TRACKER_ID:
        with ThreadPoolExecutor(max_workers=2) as executor:
            tracker_future = executor.submit(fetch_tracker_pages, tracker_id, page_size)
            testcase_future = executor.submit(fetch_tracker_pages, config.CB_SQA_TRACKER_ID, page_size)
            tracker_pages, tracker_items = tracker_future.result()
            testcase_pages, testcase_items = testcase_future.result()
    else:
        tracker_pages, tracker_items = fetch_tracker_pages(tracker_id, page_size=page_size)

    builder = create_builder(tracker_items, testcase_items=testcase_items)
    merged_output = builder.build_merged_output(tracker_pages, tracker_items)
    tree_output = builder.build_tree(tracker_items)

    return {
        "tracker_id": tracker_id,
        "page_size": page_size,
        "tracker_pages": tracker_pages,
        "tracker_items": tracker_items,
        "testcase_pages": testcase_pages,
        "testcase_items": testcase_items,
        "merged_output": merged_output,
        "tree_output": tree_output,
    }


def build_webui_mapping(tracker_id: int, page_size: int = 500) -> list[dict[str, Any]]:
    return build_tree_in_memory(tracker_id, page_size=page_size)["tree_output"]


if __name__ == "__main__":
    import json as _json

    print("Fetching test set name → ID mapping...")
    mapping = _mapping_test_set_name_with_id()
    print(f"Total test sets: {len(mapping)}")
    print(_json.dumps(mapping, indent=2, ensure_ascii=False))

    test_name = "Test Run in WebUI"
    result = get_test_set_id_by_name(test_name)
    print(f"\nLookup '{test_name}' → id={result}")
