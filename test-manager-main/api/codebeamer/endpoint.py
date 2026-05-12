"""Codebeamer API routes: general access, connector, and WebUI support."""

from typing import Any

from fastapi import APIRouter, Body, Query

from api.codebeamer import codebeamerconnector as cb
from api.codebeamer import codebeamerconnector as cc
from api.codebeamer import webuihelper, build_webui_mapping
from config import config
from api.utils import call

# ── General Access ──

cb_router = APIRouter(prefix="/cb", tags=["Codebeamer General Access"])


@cb_router.get("/projects")
async def get_projects():
    """List all Codebeamer projects visible to the configured user."""
    return await call(cb.cb_list_all_projects)


@cb_router.get("/projects/list-trackers")
async def get_trackers(project_id: int = 10):
    """Retrieve all trackers in a given Codebeamer project."""
    return await call(cb.cb_list_trackers_in_projects, project_id)


@cb_router.get("/trackers/list-items")
async def get_items_in_tracker(tracker_id: int = config.CB_SQA_TRACKER_ID, page: int = 1, page_size: int = 100):
    """Retrieve top-level items in the specified tracker."""
    return await call(cb.cb_list_items_in_tracker, tracker_id, page, page_size)


@cb_router.get("/trackers/list-children")
async def get_children_items_in_tracker(tracker_id: int = config.CB_SQA_TRACKER_ID, page: int = 1, page_size: int = 25):
    """Retrieve child items in the specified tracker."""
    return await call(cb.cb_list_child_item_tracker, tracker_id, page, page_size)


@cb_router.get("/items/item-details")
async def get_item_details(item_id: int = 77071):
    """Retrieve the full details of a single Codebeamer item."""
    return await call(cb.cb_get_item, item_id)


@cb_router.get("/items/children-items-in-item")
async def get_item_children(item_id: int = 77071, page: int = 1, page_size: int = 100):
    """Retrieve direct child item references of the specified item."""
    return await call(cb.cb_get_children_item_in_item, item_id, page, page_size)


@cb_router.get("/items/fields")
async def get_item_fields(item_id: int = 77071):
    """Retrieve all fields (including custom and editable-table fields) for an item."""
    return await call(cb.cb_get_all_fields_item, item_id)


# ── Connector ──

cc_router = APIRouter(prefix="/cc", tags=["Codebeamer Connector"])


@cc_router.get("/automated-cases")
async def get_automated_cases(tracker_id: int = config.CB_SQA_TRACKER_ID, automation_status: str = "Automated", page_size: int = 500):
    """Fetch all test cases matching the given automation status from a tracker."""
    return await call(cc.cc_fetch_automated_cases, tracker_id, automation_status=automation_status, page_size=page_size)


@cc_router.get("/test-sets")
async def get_test_sets(test_set_id: int = config.CB_TEST_SET_TRACKER_ID, page_size: int = 500):
    """Fetch all test set items from the specified tracker."""
    return await call(cc.cc_fetch_test_sets_id, test_set_id=test_set_id, page_size=page_size)


@cc_router.get("/test-sets/items-in-test-set-id")
async def get_test_set_items(test_set_id: int = 200869):
    """Fetch all test case items linked within a specific test set."""
    return await call(cc.cc_fetch_test_set_items, test_set_id)


@cc_router.post("/trackers/create/items-in-tracker", include_in_schema=True)
async def create_item_in_tracker(
    tracker_id: int = Query(238839, description="Detail tracker ID"),
    test_set_name: str = Query(..., description="Name of the test set"),
    test_set_description: str = Query("", description="Description of the test set"),
    parent_item_id: int | None = Query(None),
    reference_item_id: int | None = Query(None),
    position: str | None = Query(None, description="BEFORE, AFTER, BELOW"),
    body: dict[str, Any] | None = Body(default=None),
):
    return await call(
        cc.cc_create_item_in_tracker,
        tracker_id=tracker_id,
        test_set_name=test_set_name,
        test_set_description=test_set_description,
        body=body,
        parent_item_id=parent_item_id,
        reference_item_id=reference_item_id,
        position=position,
    )


@cc_router.put("/test-sets/create-testcases-into-test-set", include_in_schema=True)
async def update_test_set_test_cases(
    item_id: int = Query(..., description="Test set item ID to update"),
    test_case_ids: list[int] | dict[str, Any] | str = Body(..., description="Test case IDs: list, dict, or JSON string"),
    quiet_mode: bool = Query(False, description="If true, API returns minimal response"),
):
    """Update the Test Case table field of a test set item."""
    return await call(
        cc.cc_update_test_set_test_cases,
        item_id=item_id,
        test_case_ids=test_case_ids,
        quiet_mode=quiet_mode,
    )


@cc_router.post("/testruns/create-testrun", include_in_schema=True)
async def create_test_run(
    tracker_id: int = Query(config.CB_TEST_RUN_TRACKER_ID, description="Tracker ID"),
    testset_id: int = Query(..., description="Test Set ID"),
    name: str = Query(..., description="Test run name"),
    description: str = Query("", description="Test run description"),
    run_only_accepted: bool = Query(False, description="Only include accepted test cases"),
):
    """Create a test run from a test set."""
    return await call(
        cc.cc_create_test_run,
        tracker_id=tracker_id,
        testset_id=testset_id,
        name=name,
        description=description,
        run_only_accepted=run_only_accepted,
    )


@cc_router.put("/testruns/add-testcases-to-testrun", include_in_schema=True)
async def add_test_cases_to_test_run(
    test_run_id: int = Query(..., description="Test run item ID"),
    test_case_ids: list[int] = Body(..., description="List of test case IDs"),
    quiet_mode: bool = Query(False, description="If true, API returns minimal response"),
):
    """Add multiple test cases to a test run."""
    return await call(
        cc.cc_add_test_cases_to_test_run,
        test_run_id=test_run_id,
        test_case_ids=test_case_ids,
        quiet_mode=quiet_mode,
    )


@cc_router.get("/testruns/check-details-info-testrun", include_in_schema=True)
async def get_test_run_details(
    test_run_id: int = Query(..., description="Test run item ID"),
):
    """Retrieve the full details of a test run item."""
    return await call(cc.cc_get_test_run_details, test_run_id)


@cc_router.put("/testruns/update-results")
async def update_test_run_results(
    test_run_id: int = Query(..., description="Test run item ID"),
    testcase_results: dict[str, str] = Body(
        ...,
        description="Mapping of testcase ID to result, e.g. {\"79696\": \"PASSED\", \"79697\": \"FAILED\"}",
    ),
    parent_result_propagation: bool = Query(True, description="Propagate child results to parent test run"),
):
    """Update results of test cases under a test run."""
    return await call(
        cc.cc_update_test_run_results,
        test_run_id=test_run_id,
        testcase_results=testcase_results,
        parent_result_propagation=parent_result_propagation,
    )


# ── WebUI Support ──

webui_router = APIRouter(tags=["WebUI Support"])


@webui_router.get("/web-support/testcases-load-all-status")
async def webui_get_testcases_payload(automation_status: str | None = None):
    """Return the same JSON structure as fetch_testcases_payload_by_tracker_id()."""
    tracker_id = config.CB_SQA_TRACKER_ID
    page_size = 500
    query_string = f"tracker.id = {tracker_id} AND '{tracker_id}.choiceList[1]' IS NOT NULL"

    return await call(
        webuihelper.fetch_testcases_payload_by_tracker_id,
        tracker_id,
        query_string=query_string,
        page_size=page_size,
        automation_status=automation_status,
    )


@webui_router.get("/web-support/mapping-by-feature")
async def webui_mapping_by_feature(page_size: int = 500):
    return await call(build_webui_mapping, 238730, page_size)


@webui_router.get("/web-support/mapping-by-testset")
async def webui_mapping_by_testset(page_size: int = 500):
    return await call(build_webui_mapping, 238839, page_size)
