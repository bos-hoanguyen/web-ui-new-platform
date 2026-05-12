"""Codebeamer API client and connector helpers.

Provides low-level REST API access and high-level data helpers for Codebeamer.
Reference: https://bos-semi.atlassian.net/browse/PTTM-183
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
import threading
import time
from typing import Any

import requests

from config import config

logger = logging.getLogger(__name__)

_REQUEST_SEMAPHORE = threading.Semaphore(3)  # Max 3 concurrent HTTP requests
_RETRY_STATUSES = {429, 502, 503, 504}
_MAX_RETRIES = 3


class CodebeamerAPI:
    """Low-level REST client for Codebeamer API endpoints."""

    def __init__(self) -> None:
        self.base_url = config.codebeamer_base_url
        self.headers, self.auth = config.get_auth_headers()
        self.timeout = getattr(config, "codebeamer_timeout", 30)

    @staticmethod
    def _validate_response(response: requests.Response) -> dict[str, Any]:
        try:
            return response.json()
        except ValueError:
            return {}

    def _request(self, method: str, endpoint: str, **kwargs: Any) -> dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        extra_headers = kwargs.pop("headers", None) or {}
        request_kwargs = {"headers": {**self.headers, **extra_headers}, "auth": self.auth, "timeout": self.timeout, **kwargs}

        for attempt in range(1, _MAX_RETRIES + 1):
            with _REQUEST_SEMAPHORE:
                response = requests.request(method, url, **request_kwargs)

            logger.info("[%s] %s status=%s", method, endpoint, response.status_code)

            if response.status_code not in _RETRY_STATUSES or attempt == _MAX_RETRIES:
                return self._validate_response(response)

            retry_after = response.headers.get("Retry-After")
            if retry_after is not None:
                try:
                    delay = float(retry_after)
                except ValueError:
                    delay = float(attempt)
            else:
                delay = float(attempt)

            logger.info("[RETRY] %s %s attempt=%s/%s sleep=%ss", method, endpoint, attempt, _MAX_RETRIES, delay)
            time.sleep(delay)

        return {}

    def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("GET", endpoint, params=params)

    def _post(self, endpoint: str, body: dict[str, Any] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("POST", endpoint, params=params, json=body, headers={**self.headers, "Content-Type": "application/json"})

    def _put(self, endpoint: str, body: dict[str, Any] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("PUT", endpoint, params=params, json=body, headers={**self.headers, "Content-Type": "application/json"})

    def cb_list_all_projects(self) -> dict[str, Any]:
        """List all projects visible to the configured user."""
        return self._get("/projects")

    def cb_list_trackers_in_projects(self, project_id: int) -> dict[str, Any]:
        """Retrieve all trackers in a project."""
        return self._get(f"/projects/{project_id}/trackers")

    def cb_get_children_item_in_item(self, item_id: int, page: int = 1, page_size: int = 500) -> dict[str, Any]:
        """Retrieve child item references of a specific item."""
        return self._get(f"/items/{item_id}/children", params={"page": page, "pageSize": page_size})

    def cb_get_all_fields_item(self, item_id: int) -> dict[str, Any]:
        """Retrieve all fields (including custom fields) for an item."""
        return self._get(f"/items/{item_id}/fields")

    def cb_list_items_in_tracker(self, tracker_id: int, page: int = 1, page_size: int = 500) -> dict[str, Any]:
        """Retrieve items in a tracker."""
        return self._get(f"/trackers/{tracker_id}/items", params={"page": page, "pageSize": page_size})

    def cb_list_child_item_tracker(self, tracker_id: int, page: int = 1, page_size: int = 500) -> list[dict[str, Any]]:
        """Retrieve child items from a tracker."""
        response = self._get(f"/trackers/{tracker_id}/children", params={"page": page, "pageSize": page_size})
        return [{"id": item["id"], "name": item["name"]} for item in response.get("itemRefs", [])]

    def cb_get_item(self, item_id: int) -> dict[str, Any]:
        """Retrieve a specific item by ID."""
        return self._get(f"/items/{item_id}")

    def cb_query_items(self, query_string: str, page: int = 1, page_size: int = 500) -> dict[str, Any]:
        """Execute CbQL query and return matching items.

        GET /api/v3/items/query?queryString=<cbql>
        """
        return self._get("/items/query", params={"page": page, "pageSize": page_size, "queryString": query_string})

    def cb_update_item_fields(self, item_id: int, body: dict[str, Any], quiet_mode: bool = False) -> dict[str, Any]:
        """Update fields of an item.

        PUT /api/v3/items/{item_id}/fields
        """
        return self._put(f"/items/{item_id}/fields", body=body, params={"quietMode": str(quiet_mode).lower()})


class CodebeamerConnector(CodebeamerAPI):
    """High-level data helpers built on top of CodebeamerAPI."""

    @staticmethod
    def _normalize_test_result(result: str) -> str:
        """Normalize user-friendly result strings to Codebeamer status values."""
        normalized = str(result).strip().upper()
        mapping = {
            "PASS": "PASSED",
            "PASSED": "PASSED",
            "FAIL": "FAILED",
            "FAILED": "FAILED",
            "BLOCK": "BLOCKED",
            "BLOCKED": "BLOCKED",
            "SKIP": "NOT_RUN",
            "SKIPPED": "NOT_RUN",
            "NOT_RUN": "NOT_RUN",
            "NOTRUN": "NOT_RUN",
            "ERROR": "ERROR",
            "INCONCLUSIVE": "INCONCLUSIVE",
        }
        # ABORTED = test was interrupted (e.g. SSH session dropped); treat as NOT_RUN
        mapping["ABORTED"] = "NOT_RUN"
        return mapping.get(normalized, "NOT_RUN")

    @staticmethod
    def _extract_automation_status(item: dict[str, Any]) -> str:
        """Extract automation status from item custom fields."""
        values = next(
            (field.get("values", []) for field in item.get("customFields", []) if field.get("name") == "Automation Status"),
            [],
        )
        return values[0].get("name", "") if values and isinstance(values[0], dict) else ""

    def _cc_query_all_pages(self, query_string: str, page_size: int = 500) -> list[dict[str, Any]]:
        """Execute CbQL query across all pages and return all matching items."""
        first = self.cb_query_items(query_string, page=1, page_size=page_size)
        total = first.get("total", 0)
        total_pages = math.ceil(total / page_size) if total > 0 else 1
        logger.info("[CbQL] total=%s pages=%s", total, total_pages)

        all_items = list(first.get("items", []))
        for page in range(2, total_pages + 1):
            page_items = self.cb_query_items(query_string, page=page, page_size=page_size).get("items", [])
            all_items.extend(page_items)

        return all_items

    @staticmethod
    def _cc_shape_item(item: dict[str, Any]) -> dict[str, Any]:
        """Map raw item to {id, name, priority, automationStatus}."""
        priority_field = item.get("priority") or {}
        return {
            "id": item.get("id"),
            "name": item.get("name", ""),
            "priority": priority_field.get("name", "") if isinstance(priority_field, dict) else str(priority_field),
            "automationStatus": CodebeamerConnector._extract_automation_status(item),
        }

    @staticmethod
    def _build_test_case_table_payload(test_cases: list[int] | dict[Any, Any] | str) -> dict[str, Any]:
        """Build payload for the Test Case table field."""
        if isinstance(test_cases, str):
            try:
                test_cases = json.loads(test_cases)
            except json.JSONDecodeError as exc:
                raise ValueError("test_cases must be valid JSON when passed as a string") from exc

        if isinstance(test_cases, dict):
            test_case_ids = list(test_cases.values())
        elif isinstance(test_cases, list):
            test_case_ids = test_cases
        else:
            raise TypeError("test_cases must be list[int], dict, or JSON string")

        normalized_ids = [int(test_case_id) for test_case_id in test_case_ids if test_case_id]
        return {
            "tableValues": [
                {
                    "fieldId": 1000000,
                    "type": "TableFieldValue",
                    "values": [
                        [
                            {
                                "fieldId": 1000001,
                                "name": "Test Case",
                                "type": "ChoiceFieldValue",
                                "values": [{"id": test_case_id, "type": "TrackerItemReference"}],
                            }
                        ]
                        for test_case_id in normalized_ids
                    ],
                }
            ]
        }

    def cc_fetch_automated_cases(
        self,
        tracker_id: int = config.CB_SQA_TRACKER_ID,
        automation_status: str = "Automated",
        page_size: int = 500,
    ) -> list[dict[str, Any]]:
        """Fetch all test cases with a specific automation status from a tracker."""
        query_string = f"tracker.id = {tracker_id} AND '{tracker_id}.choiceList[1]' = '{automation_status}'"
        raw_items = self._cc_query_all_pages(query_string, page_size)
        logger.info("[cc_fetch_automated_cases] tracker=%s found=%s", tracker_id, len(raw_items))
        return [self._cc_shape_item(item) for item in raw_items]

    def cc_fetch_test_sets_id(self, test_set_id: int = config.CB_TEST_SET_TRACKER_ID, page_size: int = 500) -> list[dict[str, Any]]:
        """Fetch all test sets from a tracker."""
        raw_items = self._cc_query_all_pages(f"tracker.id = {test_set_id}", page_size)
        logger.info("[cc_fetch_test_sets_id] test_set_id=%s found=%s", test_set_id, len(raw_items))
        return [
            {
                "id": item["id"],
                "name": f"[SQA_TS-{item['id']}] {item.get('name', '')}",
                # "name": item.get('name', ''),
                "status": ((item.get("status") or {}).get("name", "") if isinstance(item.get("status"), dict) else item.get("status", "")),
            }
            for item in raw_items
        ]

    def cc_fetch_test_set_items(self, test_set_id: int = 200869) -> list[dict[str, Any]]:
        """Fetch all test case items linked within a specific test set."""
        data = self.cb_get_all_fields_item(test_set_id)
        items: list[dict[str, Any]] = []
        table_sections = data.get("editableTableFields", []) + data.get("readOnlyTableFields", [])

        for table_field in table_sections:
            if table_field.get("fieldId") != 1000000:
                continue

            for row in table_field.get("values", []):
                for cell in row:
                    if cell.get("fieldId") != 1000001:
                        continue
                    values = cell.get("values", [])
                    items.extend(
                        {
                            "id": test_case.get("id"),
                            "name": test_case.get("name", ""),
                            "type": "TestCase",
                        }
                        for test_case in values
                        if isinstance(test_case, dict)
                    )

        return items

    def cc_create_item_in_tracker(
        self,
        tracker_id: int,
        test_set_name: str,
        test_set_description: str = "",
        body: dict[str, Any] | None = None,
        parent_item_id: int | None = None,
        reference_item_id: int | None = None,
        position: str | None = None,
    ) -> dict[str, Any]:
        """Create a tracker item using the provided payload."""
        if body is None:
            payload: dict[str, Any] = {"name": test_set_name}
            if test_set_description:
                payload["description"] = test_set_description
        else:
            payload = dict(body)
            if test_set_name:
                payload["name"] = test_set_name
            if test_set_description:
                payload["description"] = test_set_description

        params: dict[str, Any] = {}
        if parent_item_id is not None:
            params["parentItemId"] = parent_item_id
        if reference_item_id is not None:
            params["referenceItemId"] = reference_item_id
        if position is not None:
            params["position"] = position

        return self._post(f"/trackers/{tracker_id}/items", body=payload, params=params or None)

    def cc_create_test_sets_under_tracker(
        self,
        test_set_name: str,
        tracker_id: int = config.CB_TEST_SET_TRACKER_ID,
        test_set_description: str = "",
        test_set_payload: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Create a parent test set and a child item underneath it."""
        test_set_create = self._post(
            f"/trackers/{tracker_id}/items",
            body={"name": test_set_name, "description": test_set_description},
        )
        test_set_id = test_set_create.get("id")
        logger.info("Created Test Set: id=%s name=%r", test_set_id, test_set_name)

        test_set_child = self._post(f"/trackers/{tracker_id}/items", body=test_set_payload, params={"parentItemId": test_set_id})
        return [test_set_create, test_set_child]

    def cc_create_test_case_in_test_set(self, test_set_id: int, test_case_ids_list: list[int]) -> dict[str, Any]:
        """Create test case items under a test set using a list of test case IDs."""
        payload = {
            "name": f"Test Cases for Test Set {test_set_id}",
            "description": f"Linked test cases: {', '.join(map(str, test_case_ids_list))}",
            "customFields": [
                {
                    "fieldId": 1000000,
                    "values": [
                        [
                            {
                                "fieldId": 1000001,
                                "values": [{"id": test_case_id} for test_case_id in test_case_ids_list],
                            }
                        ]
                    ],
                }
            ],
        }
        return self._post(f"/items/{test_set_id}/children", body=payload)

    def cc_update_test_set_test_cases(
        self,
        item_id: int,
        test_case_ids: list[int] | dict[Any, Any] | str,
        quiet_mode: bool = False,
    ) -> dict[str, Any]:
        """Update the Test Case table field of a test set item."""
        payload = self._build_test_case_table_payload(test_case_ids)
        return self.cb_update_item_fields(item_id, payload, quiet_mode=quiet_mode)

    def cc_create_test_run(
        self,
        tracker_id: int,
        testset_id: int,
        name: str,
        description: str,
        run_only_accepted: bool = False,
    ) -> dict[str, Any]:
        """Create a test run from a test set."""
        endpoint = f"/trackers/{tracker_id}/testruns/generatefromtestset"
        payload = {
            "runOnlyAcceptedTestCases": run_only_accepted,
            "testRunModel": {
                "name": name,
                "description": description,
                "tracker": {"id": tracker_id},
            },
            "testSetRefs": [{"id": testset_id}],
        }
        return self._post(endpoint, body=payload)

    def cc_add_test_cases_to_test_run(
        self,
        test_run_id: int,
        test_case_ids: list[int],
        quiet_mode: bool = False,
    ) -> dict[str, Any]:
        """Add multiple test cases to an existing test run."""
        payload = self._build_test_case_table_payload(test_case_ids)
        return self.cb_update_item_fields(test_run_id, payload, quiet_mode=quiet_mode)

    def cc_get_test_run_details(self, test_run_id: int) -> dict[str, Any]:
        """Retrieve the full details of a test run item."""
        return self.cb_get_item(test_run_id)

    def cc_update_test_run_results(
        self,
        test_run_id: int,
        testcase_results: dict[str | int, str],
        parent_result_propagation: bool = True,
    ) -> dict[str, Any]:
        """Update test case execution results for a test run.

        Args:
        - test_run_id: Test run item ID.
        - testcase_results: Mapping of test_case_id -> result (pass/failed/...)
        - parent_result_propagation: Let Codebeamer recalculate the parent test run result.
        """
        if not testcase_results:
            raise ValueError("testcase_results must not be empty")

        update_models: list[dict[str, Any]] = []
        for test_case_id, result in testcase_results.items():
            normalized_result = self._normalize_test_result(result)
            update_models.append(
                {
                    "result": normalized_result,
                    "testCaseReference": {
                        "id": int(test_case_id),
                        "type": "TrackerItemReference",
                    },
                }
            )

        response = self._put(
            f"/testruns/{test_run_id}",
            body={
                "parentResultPropagation": bool(parent_result_propagation),
                "updateRequestModels": update_models,
            },
        )

        success = response.get("id") == test_run_id
        return {
            "code": 200 if success else 500,
            "status": "success" if success else "failed",
            "testRunId": test_run_id,
            "updatedCount": len(update_models),
        }


class WebUIHelper(CodebeamerAPI):
    """Web UI helper providing minimal test case information: id, name, automation status."""

    def __init__(self) -> None:
        super().__init__()
        self.latest_testcases_payload: dict[str, Any] = {}

    @staticmethod
    def _extract_item_status(item: dict[str, Any]) -> str | None:
        """Extract automation status from a raw or pre-processed item."""
        auto_status = item.get("automation_status")
        if auto_status is not None:
            return auto_status
        for field in item.get("customFields", []):
            if field.get("name") == "Automation Status":
                values = field.get("values", [])
                if values:
                    return values[0].get("name")
                break
        return None

    @classmethod
    def _merge_page(cls, page_1: dict[str, Any], page_2: dict[str, Any], automation_status: str | None = None) -> dict[str, Any]:
        items_1 = [
            {"id": item.get("id"), "name": item.get("name"), "automation_status": cls._extract_item_status(item)}
            for item in page_1.get("items", [])
        ]
        items_2 = [
            {"id": item.get("id"), "name": item.get("name"), "automation_status": cls._extract_item_status(item)}
            for item in page_2.get("items", [])
        ]
        return {"items": items_1 + items_2, "automation_status": automation_status}

    def fetch_testcases_payload_by_tracker_id(
        self,
        tracker_id: int = config.CB_SQA_TRACKER_ID,
        query_string: str | None = None,
        page_size: int = 500,
        automation_status: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve test cases payload indexed by tracker ID."""
        if query_string is None:
            query_string = f"tracker.id = {tracker_id} AND '{tracker_id}.choiceList[1]' IS NOT NULL"

        page_1 = self.cb_query_items(query_string, page=1, page_size=page_size)
        total = int(page_1.get("total", 0))
        total_pages = math.ceil(total / page_size) if total > 0 else 1

        merged = self._merge_page({"items": []}, page_1, automation_status)
        for page in range(2, total_pages + 1):
            page_i = self.cb_query_items(query_string, page=page, page_size=page_size)
            merged = self._merge_page(merged, page_i, automation_status)

        self.latest_testcases_payload = merged
        return self.latest_testcases_payload


codebeamerconnector = CodebeamerConnector()
webuihelper = WebUIHelper()
