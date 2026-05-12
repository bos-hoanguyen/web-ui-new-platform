const API_BASE_URL = ``;

async function readJson(url, errorMessage, options) {
  const res = await fetch(url, options);
  if (!res.ok) throw new Error(errorMessage);
  return res.json();
}

function pickRunDateId(payload) {
  return String(
    payload?.date_id
    || payload?.dateId
    || payload?.pollux_response?.date_id
    || payload?.pollux_response?.dateId
    || payload?.pollux_response?.run?.date_id
    || payload?.pollux_response?.run?.dateId
    || payload?.pollux_date_id
    || payload?.pollux?.date_id
    || payload?.summary?.date_id
    || payload?.summary?.dateId
    || payload?.summary?.pollux_date_id
    || payload?.summary?.pollux?.date_id
    || ""
  ).trim();
}

function normalizePolluxRunResponse(payload) {
  const normalizedPayload = payload && typeof payload === "object" ? payload : {};
  const normalizedDateId = pickRunDateId(normalizedPayload);
  if (!normalizedDateId) return normalizedPayload;
  return {
    ...normalizedPayload,
    date_id: normalizedDateId,
  };
}

export async function resolvePolluxDateIdForRun(payload) {
  const testRunName = String(payload?.testRunName || "").trim();
  if (!testRunName) return "";

  const params = new URLSearchParams({ test_run_name: testRunName });
  const board = String(payload?.board || "").trim();
  const host = String(payload?.host || "").trim();
  if (board) params.set("board", board);
  if (host) params.set("host", host);

  try {
    const result = await readJson(`${API_BASE_URL}/pollux/date-id?${params.toString()}`, "Failed to resolve Pollux date id");
    return pickRunDateId(result);
  } catch {
    return "";
  }
}

function normalizeRunStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  if (normalized === "RUNNING") return "RUNNING";
  if (normalized === "COMPLETE" || normalized === "COMPLETED") return "COMPLETE";
  if (normalized === "ABORT" || normalized === "ABORTED" || normalized === "CANCELLED" || normalized === "INTERRUPTED") {
    return "ABORTED";
  }
  return normalized;
}

function sleep(ms) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

async function recoverRunFromResultsManager(runName) {
  const target = String(runName || "").trim();
  if (!target) return null;

  const attempts = 6;
  const delayMs = 1500;

  for (let attempt = 0; attempt < attempts; attempt += 1) {
    try {
      const rows = await rmListTestRuns();
      const candidates = (Array.isArray(rows) ? rows : []).filter(
        (item) => String(item?.test_run_name || "").trim() === target
      );
      const matched = candidates[0] || null;
      if (matched) {
        const status = normalizeRunStatus(matched?.session_status || matched?.status || "");
        if (status && status !== "ABORTED") {
          return normalizePolluxRunResponse({
            recovered: true,
            date_id: pickRunDateId(matched),
            session_id: String(matched?.session_id || matched?.id || "").trim() || null,
            status,
          });
        }
      }
    } catch {
      // Keep retrying until attempts are exhausted.
    }

    if (attempt < attempts - 1) {
      await sleep(delayMs);
    }
  }

  return null;
}

export async function getDevices() {
  return readJson(`${API_BASE_URL}/devices`, "Failed to fetch devices");
}

export async function getBoardDetail(boardId) {
  return readJson(
    `${API_BASE_URL}/api/boards/${encodeURIComponent(boardId)}`,
    `Failed to fetch board detail for ${boardId}`
  );
}

export async function getTestCasesLoadAllStatusWithSignal(signal) {
  const res = await fetch(`${API_BASE_URL}/web-support/testcases-load-all-status`, { signal });
  if (!res.ok) throw new Error("Failed to fetch available test cases");
  return res.json();
}

export async function getTestSets() {
  const res = await fetch(`${API_BASE_URL}/cc/test-sets`);
  if (!res.ok) throw new Error("Failed to fetch test sets");
  return res.json();
}

export async function getTestSetItemsWithSignal(testSetId, signal) {
  const url = `${API_BASE_URL}/cc/test-sets/items-in-test-set-id?test_set_id=${encodeURIComponent(testSetId)}`;
  const res = await fetch(url, { signal });

  if (!res.ok) {
    throw new Error("Failed to fetch test set items");
  }

  return res.json();
}

export async function getTestComponentsWithSignal(signal) {
  const res = await fetch(
    `${API_BASE_URL}/cb/trackers/list-children?page=1&page_size=25`,
    { signal }
  );
  if (!res.ok) throw new Error("Failed to fetch test components");
  return res.json();
}

export async function getComponentFeaturesWithSignal(componentId, signal) {
  const res = await fetch(
    `${API_BASE_URL}/cb/items/children-items-in-item?item_id=${encodeURIComponent(componentId)}&page=1&page_size=200`,
    { signal }
  );
  if (!res.ok) throw new Error("Failed to fetch features for selected component");
  return res.json();
}

export async function getFeatureTestCasesWithSignal(featureId, signal) {
  const res = await fetch(
    `${API_BASE_URL}/cb/items/children-items-in-item?item_id=${encodeURIComponent(featureId)}&page=1&page_size=200`,
    { signal }
  );
  if (!res.ok) throw new Error("Failed to fetch test cases for selected feature");
  return res.json();
}

export async function saveSelectedTestCaseIds(payload) {
  const uploadToCodebeamer = payload?.uploadToCodebeamer === true;
  const testSetId = payload?.testSetId === undefined || payload?.testSetId === null
    ? null
    : payload.testSetId;
  const testSetName = String(payload?.testSetName ?? "").trim() || null;

  if (uploadToCodebeamer && (testSetId === null || !testSetName)) {
    throw new Error("Upload to Codebeamer requires both test_set_id and test_set_name.");
  }

  const data = {
    test_case_ids: Array.isArray(payload?.testCaseIds) ? payload.testCaseIds : [],
    test_set_id: testSetId,
    test_set_name: testSetName,
    board: payload?.board ?? null,
    host: payload?.host ?? null,
    upload_to_codebeamer: uploadToCodebeamer,
    test_run_name: payload.testRunName ?? null,
    description: payload.description ?? null,
    user: payload.user ?? null,
  };

  const res = await fetch(`${API_BASE_URL}/pollux/run`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const recovered = await recoverRunFromResultsManager(payload?.testRunName);
    if (recovered) {
      return normalizePolluxRunResponse(recovered);
    }

    let detail = "";
    try {
      const errorPayload = await res.json();
      detail = String(errorPayload?.detail || errorPayload?.message || "").trim();
    } catch {
      try {
        detail = String(await res.text()).trim();
      } catch {
        detail = "";
      }
    }

    const suffix = detail ? `: ${detail}` : "";
    throw new Error(`Failed to execute the test run with selected test cases (HTTP ${res.status})${suffix}`);
  }

  const raw = await res.text();
  if (!raw.trim()) return {};

  try {
    return normalizePolluxRunResponse(JSON.parse(raw));
  } catch {
    return { message: raw };
  }
}

export async function saveInterruptedTestRun(payload) {
  const data = {
    date_id: payload.dateId ?? null,
    dateId: payload.dateId ?? null,
  };

  const res = await fetch(`${API_BASE_URL}/pollux/cancel`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`Failed to cancel the test run`);

  const raw = await res.text();
  if (!raw.trim()) return {};

  try {
    return JSON.parse(raw);
  } catch {
    return { message: raw };
  }
}

export async function rmListTestRuns() {
  const payload = await readJson(
    `${API_BASE_URL}/api/v1/result-manager/test-runs`,
    "Failed to fetch Results Manager test runs"
  );
  let items = [];
  if (Array.isArray(payload)) items = payload;
  else if (Array.isArray(payload?.test_runs)) items = payload.test_runs;
  else if (Array.isArray(payload?.runs)) items = payload.runs;
  else if (Array.isArray(payload?.sessions)) items = payload.sessions;
  else if (Array.isArray(payload?.data)) items = payload.data;
  else if (Array.isArray(payload?.items)) items = payload.items;
  
  // Only return test runs that have a test_run_name
  return items.filter((item) => String(item?.test_run_name || "").trim());
}

export function rmStreamLiveResults() {
  return new EventSource(
    `${API_BASE_URL}/api/v1/result-manager/get-live-result`
  );
}

export const rmApi = {
  rm_list_test_runs: rmListTestRuns,
  rm_stream_live_results: rmStreamLiveResults,
};