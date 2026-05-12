"""
Codebeamer proxy routes.

Priority order:
  1. SQA_CODEBEAMER_BASE_URL (+ token or username/password) → direct Codebeamer REST v3
  2. SQA_APP_BACKEND_URL → forward to middleware (legacy compatibility)
  3. Neither set → return empty responses

No hardcoded / constant data.
Configure via environment variables (SQA_ prefix):
  SQA_CODEBEAMER_BASE_URL=http://cb.corp.bos-semi.com/cb
  SQA_CODEBEAMER_TOKEN=<bearer-token>
    OR
  SQA_CODEBEAMER_USERNAME=<user>
  SQA_CODEBEAMER_PASSWORD=<pass>
  SQA_CB_TEST_SET_TRACKER_ID=238839   (override if needed)
  SQA_CB_FEATURE_TRACKER_ID=238730    (override if needed)
"""
from __future__ import annotations

import asyncio
import base64
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
import httpx

from ..config import Settings, get_settings

router = APIRouter(tags=["codebeamer-proxy"])

HTTP_TIMEOUT = 30.0


# ── Auth / URL helpers ────────────────────────────────────────────────────────

def _cb_auth_headers(settings: Settings) -> dict[str, str]:
    """Build Authorization header for direct Codebeamer REST v3."""
    headers: dict[str, str] = {"Accept": "application/json"}
    if settings.codebeamer_token:
        headers["Authorization"] = f"Bearer {settings.codebeamer_token}"
    elif settings.codebeamer_username and settings.codebeamer_password:
        creds = base64.b64encode(
            f"{settings.codebeamer_username}:{settings.codebeamer_password}".encode()
        ).decode()
        headers["Authorization"] = f"Basic {creds}"
    return headers


def _cb_base(settings: Settings) -> str | None:
    return settings.codebeamer_base_url.rstrip("/") if settings.codebeamer_base_url else None


def _mw_base(settings: Settings) -> str | None:
    return settings.app_backend_url.rstrip("/") if settings.app_backend_url else None


# ── HTTP helpers ──────────────────────────────────────────────────────────────

async def _cb_get(url: str, headers: dict, *, max_retries: int = 3) -> dict | list:
    """GET from Codebeamer REST v3 with retry on 429 (rate limit)."""
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
                resp = await client.get(url, headers=headers)
            if resp.status_code == 429:
                try:
                    retry_after = int(resp.json().get("retryAfterSecond", 1))
                except Exception:
                    retry_after = 1
                await asyncio.sleep(retry_after + attempt)
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429 and attempt < max_retries - 1:
                await asyncio.sleep(1 + attempt)
                continue
            raise HTTPException(
                status_code=exc.response.status_code,
                detail=f"Codebeamer error {exc.response.status_code}: {exc.response.text[:300]}",
            ) from exc
        except httpx.RequestError as exc:
            raise HTTPException(status_code=502, detail=f"Codebeamer unreachable: {exc}") from exc
    raise HTTPException(status_code=429, detail="Codebeamer rate limit exceeded after retries")


async def _mw_get(url: str) -> dict | list:
    """GET from middleware (APP_BACKEND_URL)."""
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            resp = await client.get(url, headers={"Accept": "application/json"})
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"Middleware error {exc.response.status_code}: {exc.response.text[:300]}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Middleware unreachable: {exc}") from exc


# ── Codebeamer response normalizers ───────────────────────────────────────────

def _custom_field(item: dict, *names: str) -> str:
    """Extract the first matching value from Codebeamer customFields."""
    lower = {n.lower() for n in names}
    for f in item.get("customFields") or []:
        # Match by field name (fieldId is an int, not suitable for string comparison)
        key = str(f.get("name") or "").lower()
        if key in lower:
            # Codebeamer uses either "value" (scalar) or "values" (list of ChoiceOptionReference)
            val = f.get("value")
            if val is not None:
                if isinstance(val, dict):
                    return val.get("name") or ""
                return str(val)
            vals = f.get("values")
            if vals and isinstance(vals, list):
                first = vals[0]
                if isinstance(first, dict):
                    return first.get("name") or ""
                return str(first)
    return ""


def _extract_steps(item: dict) -> list[str]:
    """
    Extract test case steps from a Codebeamer item.
    
    Steps can be stored as:
    1. Custom field named "Steps" or "Test Steps" (list or table)
    2. In a nested "steps" or "stepList" field
    3. Parsed from description as numbered items (1. ... 2. ... etc)
    """
    steps = []
    
    # Try to extract from custom field named "Steps" or "Test Steps"
    for f in item.get("customFields") or []:
        field_name = str(f.get("name") or "").lower()
        if "step" in field_name:
            # Handle table/list format (multiple values)
            vals = f.get("values")
            if vals:
                if isinstance(vals, list):
                    for val in vals:
                        if isinstance(val, dict):
                            # Extract step description from dict
                            step_text = val.get("description") or val.get("name") or val.get("value") or ""
                            if step_text and str(step_text).strip() not in ["Step", "Steps"]:
                                steps.append(str(step_text).strip())
                        elif isinstance(val, str):
                            if val.strip() not in ["Step", "Steps"]:
                                steps.append(val.strip())
                        elif isinstance(val, list):
                            # Handle nested list (e.g., table rows with multiple cells)
                            # Each row is a list of cells
                            for cell in val:
                                if isinstance(cell, dict):
                                    cell_name = str(cell.get("name") or "").lower()
                                    # Only process cells that are steps, not expected results
                                    if cell_name == "step" or (cell_name and "step" in cell_name and "expected" not in cell_name and "result" not in cell_name):
                                        # Extract from values array of the cell
                                        cell_values = cell.get("values", [])
                                        if cell_values and isinstance(cell_values, list):
                                            for cv in cell_values:
                                                if isinstance(cv, dict):
                                                    step_text = cv.get("description") or cv.get("name") or cv.get("value") or ""
                                                    if step_text:
                                                        steps.append(str(step_text).strip())
                                                elif isinstance(cv, str):
                                                    steps.append(cv.strip())
                                elif isinstance(cell, str):
                                    steps.append(cell.strip())
                elif isinstance(vals, str):
                    if vals.strip() not in ["Step", "Steps"]:
                        steps.append(vals.strip())
            # Also check "value" field
            val = f.get("value")
            if val and not steps:
                if isinstance(val, str):
                    # Parse numbered list format from string (1. ... 2. ... etc)
                    for line in val.split("\n"):
                        line = line.strip()
                        if line:
                            steps.append(line)
                elif isinstance(val, dict):
                    step_text = val.get("description") or val.get("name") or ""
                    if step_text:
                        steps.append(str(step_text).strip())
    
    # If no steps found in custom fields, try direct fields
    if not steps:
        # Try nested "steps" or "stepList" field
        for key in ["steps", "stepList", "testSteps"]:
            field_val = item.get(key)
            if field_val:
                if isinstance(field_val, list):
                    for step in field_val:
                        if isinstance(step, dict):
                            step_text = step.get("description") or step.get("name") or step.get("value") or ""
                            if step_text:
                                steps.append(str(step_text).strip())
                        elif isinstance(step, str):
                            steps.append(step.strip())
                elif isinstance(field_val, str):
                    # Parse as newline-separated steps
                    for line in field_val.split("\n"):
                        line = line.strip()
                        if line:
                            steps.append(line)
                break
    
    # Remove duplicates while preserving order
    seen = set()
    unique_steps = []
    for step in steps:
        if step not in seen:
            seen.add(step)
            unique_steps.append(step)
    
    return unique_steps


def _is_test_case(item: dict) -> bool:
    """Heuristic: returns True when Codebeamer item type is a 'Test Case'."""
    type_obj = item.get("type")
    if isinstance(type_obj, dict):
        type_name = (type_obj.get("name") or "").lower()
    elif isinstance(type_obj, str):
        type_name = type_obj.lower()
    else:
        type_name = ""
    return "test" in type_name and "case" in type_name


def _normalize(item: dict, force_string_id: bool = False) -> dict:
    """Map a Codebeamer TrackerItem → CbItem format expected by the frontend."""
    item_id = item.get("id")
    if force_string_id or _is_test_case(item):
        item_id = str(item_id)

    priority = (item.get("priority") or {}).get("name") or _custom_field(item, "priority")
    status = (item.get("status") or {}).get("name") or _custom_field(item, "status")

    assigned = item.get("assignedTo") or []
    owner = assigned[0].get("name", "") if assigned else ""

    automation_status = _custom_field(
        item, "automation_status", "Automation Status", "automationstatus"
    )
    estimate = _custom_field(item, "estimate", "Estimated effort", "storypoints")
    if not estimate and item.get("storyPoints") is not None:
        estimate = str(item["storyPoints"])

    steps = _extract_steps(item)

    return {
        "id": item_id,
        "name": item.get("name") or "",
        "automation_status": automation_status,
        "priority": priority,
        "status": status,
        "owner": owner,
        "estimate": estimate,
        "last_updated": item.get("modifiedAt") or item.get("updatedAt") or "",
        "steps": steps if steps else None,
    }


def _parse_page(data: dict | list, force_string_id: bool = False) -> tuple[list, int]:
    """
    Parse Codebeamer API response into (normalized_items, total).
    Handles: list, {"items":[...],"total":N}, {"itemRefs":[...]}
    """
    if isinstance(data, list):
        raw, total = data, len(data)
    elif isinstance(data, dict):
        if "items" in data:
            raw = data["items"]
            total = int(data.get("total") or len(raw))
        elif "itemRefs" in data:
            raw = data["itemRefs"]
            total = len(raw)
        else:
            raw = [data] if data.get("id") else []
            total = len(raw)
    else:
        return [], 0

    normalized = [_normalize(i, force_string_id) for i in raw if isinstance(i, dict)]
    return normalized, total


async def _cb_query_tracker_items(
    tracker_id: int,
    settings: Settings,
    page_size: int = 500,
) -> list[dict]:
    """Fetch full tracker items via Codebeamer query API so parent links are available."""
    cb = _cb_base(settings)
    if not cb:
        return []

    query_path = settings.codebeamer_query_path.lstrip("/")
    params = {"page": 1, "pageSize": page_size, "queryString": f"tracker.id = '{tracker_id}'"}
    first_page = await _cb_get(f"{cb}/{query_path}?{urlencode(params)}", _cb_auth_headers(settings))

    items = list(first_page.get("items") or []) if isinstance(first_page, dict) else []
    total = int(first_page.get("total") or len(items)) if isinstance(first_page, dict) else len(items)
    total_pages = max(1, (total + page_size - 1) // page_size)
    if total_pages == 1:
        return items

    # Fetch remaining pages sequentially to avoid Codebeamer 429 rate limits.
    for page in range(2, total_pages + 1):
        page_params = {"page": page, "pageSize": page_size, "queryString": f"tracker.id = '{tracker_id}'"}
        page_data = await _cb_get(f"{cb}/{query_path}?{urlencode(page_params)}", _cb_auth_headers(settings))
        if isinstance(page_data, dict):
            items.extend(page_data.get("items") or [])

    return items


def _build_component_roots(items: list[dict]) -> list[dict[str, int | str]]:
    """Build top-level component nodes from a tracker item hierarchy."""
    nodes: dict[int, dict[str, int | str]] = {}
    child_counts: dict[int, int] = {}
    root_ids: list[int] = []

    for item in items:
        item_id = item.get("id")
        if item_id is None:
            continue
        item_id = int(item_id)
        nodes[item_id] = {"id": item_id, "name": item.get("name") or "", "child_count": 0}
        child_counts.setdefault(item_id, 0)

    for item in items:
        item_id = item.get("id")
        if item_id is None:
            continue

        parent = item.get("parent") or {}
        parent_id = parent.get("id") if isinstance(parent, dict) else None
        if parent_id is not None and int(parent_id) in nodes:
            child_counts[int(parent_id)] = child_counts.get(int(parent_id), 0) + 1
            continue

        root_ids.append(int(item_id))

    roots: list[dict[str, int | str]] = []
    for root_id in root_ids:
        node = nodes[root_id]
        node["child_count"] = child_counts.get(root_id, 0)
        roots.append(node)

    return sorted(roots, key=lambda item: str(item["name"]).lower())


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("/cc/test-sets")
async def get_test_sets(settings: Settings = Depends(get_settings)) -> list:
    """
    List all test sets.  Returns Array<{id: number, name: string}>.
    Codebeamer REST v3: GET /api/v3/trackers/{TEST_SET_TRACKER_ID}/items
    """
    cb = _cb_base(settings)
    if cb:
        tid = settings.cb_test_set_tracker_id
        data = await _cb_get(
            f"{cb}/api/v3/trackers/{tid}/items?page=1&pageSize=500",
            _cb_auth_headers(settings),
        )
        items, _ = _parse_page(data)
        return [{"id": i["id"], "name": i["name"]} for i in items]

    mw = _mw_base(settings)
    if mw:
        data = await _mw_get(
            f"{mw}/cc/test-sets?test_set_id={settings.cb_test_set_tracker_id}&page_size=500"
        )
        return data if isinstance(data, list) else data.get("items", [])  # type: ignore[union-attr]

    return []


@router.get("/cc/test-sets/items-in-test-set-id")
async def get_test_set_items(
    test_set_id: int,
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    Test cases inside a test set.  Returns {items: CbItem[], total}.

    Codebeamer stores test case references in the "Test Cases" custom field of the
    test set item (nested table: row → cell → TrackerItemReference list).
    Automation status is enriched by querying the feature tracker (cb_feature_tracker_id)
    for all test cases and building an in-memory index, so we avoid N+1 requests.

    IDs are returned as strings so the frontend can identify them as test cases.
    """
    cb = _cb_base(settings)
    if cb:
        headers = _cb_auth_headers(settings)

        # Fetch the test set item and all feature-tracker items concurrently.
        test_set_raw, all_tc_items = await asyncio.gather(
            _cb_get(f"{cb}/api/v3/items/{test_set_id}", headers),
            _cb_query_tracker_items(settings.cb_feature_tracker_id, settings),
        )

        # Build automation_status and steps indices keyed by numeric item ID.
        status_index: dict[int, str] = {}
        steps_index: dict[int, list[str]] = {}
        for tc_item in all_tc_items:
            tc_id = tc_item.get("id")
            if tc_id is not None:
                status = _custom_field(tc_item, "Automation Status", "automation_status")
                status_index[int(tc_id)] = status
                steps = _extract_steps(tc_item)
                if steps:
                    steps_index[int(tc_id)] = steps

        # Extract test case references from the "Test Cases" custom field.
        # Structure: customFields[name=="Test Cases"].values = list of rows,
        # each row is a list of cells, each cell has a "values" list of TrackerItemReference.
        items: list[dict] = []
        for field in (test_set_raw.get("customFields") or []):
            if field.get("name") != "Test Cases":
                continue
            for row in (field.get("values") or []):
                for cell in row:
                    for tc_ref in (cell.get("values") or []):
                        tc_id = tc_ref.get("id")
                        if tc_id is None:
                            continue
                        tc_id_int = int(tc_id)
                        item: dict = {
                            "id": str(tc_id_int),
                            "name": tc_ref.get("name") or "",
                            "automation_status": status_index.get(tc_id_int, ""),
                            "priority": "",
                            "status": "",
                            "owner": "",
                            "estimate": "",
                            "last_updated": "",
                        }
                        if tc_id_int in steps_index:
                            item["steps"] = steps_index[tc_id_int]
                        items.append(item)
            break

        return {"items": items, "total": len(items)}

    mw = _mw_base(settings)
    if mw:
        data = await _mw_get(f"{mw}/cc/test-sets/items-in-test-set-id?test_set_id={test_set_id}")
        if isinstance(data, list):
            return {"items": data, "total": len(data)}
        return {"items": data.get("items", []), "total": data.get("total", 0)}  # type: ignore[union-attr]

    return {"items": [], "total": 0}


@router.get("/cb/trackers/list-children")
async def get_test_components(
    tracker_id: int | None = None,
    page: int = 1,
    page_size: int = 25,
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    Top-level components in the feature tracker.  Returns {items, total}.
    Codebeamer REST v3: GET /api/v3/trackers/{FEATURE_TRACKER_ID}/items
    IDs are numeric so the frontend can use them to navigate children.
    """
    tid = tracker_id if tracker_id is not None else settings.cb_feature_tracker_id

    cb = _cb_base(settings)
    if cb:
        data = await _cb_get(
            f"{cb}/api/v3/trackers/{tid}/items?page={page}&pageSize={page_size}",
            _cb_auth_headers(settings),
        )
        items, total = _parse_page(data)
        return {"items": [{"id": i["id"], "name": i["name"]} for i in items], "total": total}

    mw = _mw_base(settings)
    if mw:
        data = await _mw_get(
            f"{mw}/cb/trackers/list-children?tracker_id={tid}&page={page}&page_size={page_size}"
        )
        if isinstance(data, list):
            return {"items": data, "total": len(data)}
        return {"items": data.get("items", []), "total": data.get("total", 0)}  # type: ignore[union-attr]

    return {"items": [], "total": 0}


@router.get("/cb/trackers/component-roots")
async def get_component_roots(
    tracker_id: int | None = None,
    page_size: int = 500,
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    Dynamic top-level component roots from the configured feature tracker.
    Uses Codebeamer query results so parent relationships are preserved.
    """
    tid = tracker_id if tracker_id is not None else settings.cb_feature_tracker_id

    cb = _cb_base(settings)
    if cb:
        items = await _cb_query_tracker_items(tid, settings, page_size=page_size)
        roots = _build_component_roots(items)
        return {"items": roots, "total": len(roots)}

    mw = _mw_base(settings)
    if mw:
        data = await _mw_get(
            f"{mw}/cb/trackers/list-children?tracker_id={tid}&page=1&page_size={page_size}"
        )
        if isinstance(data, list):
            items = data
        else:
            items = data.get("items", [])  # type: ignore[union-attr]
        return {"items": items, "total": len(items)}

    return {"items": [], "total": 0}


@router.get("/cb/items/children-items-in-item")
async def get_children_items(
    item_id: int,
    page: int = 1,
    page_size: int = 200,
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    Children of an item.
    - component ID → returns features (numeric IDs, used in feature dropdown)
    - feature ID   → returns test cases (string IDs when type=Test Case)
    Codebeamer REST v3: GET /api/v3/items/{item_id}/children
    """
    cb = _cb_base(settings)
    if cb:
        data = await _cb_get(
            f"{cb}/api/v3/items/{item_id}/children?page={page}&pageSize={page_size}",
            _cb_auth_headers(settings),
        )
        items, total = _parse_page(data)
        return {"items": items, "total": total}

    mw = _mw_base(settings)
    if mw:
        data = await _mw_get(
            f"{mw}/cb/items/children-items-in-item?item_id={item_id}&page={page}&page_size={page_size}"
        )
        if isinstance(data, list):
            return {"items": data, "total": len(data)}
        return {"items": data.get("items", []), "total": data.get("total", 0)}  # type: ignore[union-attr]

    return {"items": [], "total": 0}


@router.get("/web-support/testcases-load-all-status")
async def get_all_automation_statuses(
    automation_status: str | None = None,
    settings: Settings = Depends(get_settings),
) -> dict:
    """
    Automation status summary.
    - Direct Codebeamer: not applicable (no equivalent endpoint) → returns empty.
    - Middleware: forwards to APP_BACKEND_URL/web-support/testcases-load-all-status.
    """
    cb = _cb_base(settings)
    if cb:
        # Codebeamer REST v3 has no single "all automation statuses" endpoint.
        # Status is a field on each item; callers should use item-level data.
        return {"items": [], "total": 0}

    mw = _mw_base(settings)
    if mw:
        url = f"{mw}/web-support/testcases-load-all-status"
        if automation_status:
            url += f"?automation_status={automation_status}"
        data = await _mw_get(url)
        if isinstance(data, list):
            return {"items": data, "total": len(data)}
        return {"items": data.get("items", []), "total": data.get("total", 0)}  # type: ignore[union-attr]

    return {"items": [], "total": 0}
