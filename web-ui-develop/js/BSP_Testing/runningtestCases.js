import { rmApi, resolvePolluxDateIdForRun, saveInterruptedTestRun } from "./api.js?v=20260324-1";
import { unregisterResultsManagerRun } from "./resultsManagerSync.js?v=20260327-11";
import { updateTestStatusChart } from "./testStatus.js?v=20260316-3";
import { lockBoardForRun, unlockBoardForRun } from "./devices.js?v=20260318-1";

const runCaseData = {};
const RUN_STATUS_RUNNING = "RUNNING";
const RUN_STATUS_ABORTED = "ABORTED";
const RUN_STATUS_COMPLETE = "COMPLETE";

const CASE_STATUS_PASSED = "PASSED";
const CASE_STATUS_FAILED = "FAILED";
const CASE_STATUS_PENDING = "PENDING";
const CASE_STATUS_RUNNING = "RUNNING";
const CASE_STATUS_COMPLETE = "COMPLETE";
const CASE_STATUS_ABORTED = "ABORTED";

let selectedCasesView = null;
let runHistoryView = null;
let runCasesView = null;
let activeRunId = null;
const SHOW_RUNNING_CASE_LIST = true;
const EMPTY_RUNNING_TEXT = "No running test run";

function ensureRunningRowsEmptyState() {
  const runRowsContainer = document.getElementById("runRowsContainer");
  if (!runRowsContainer) return;

  const rowCount = runRowsContainer.querySelectorAll(".run-row").length;
  const emptyNode = runRowsContainer.querySelector(".run-rows-empty");

  if (rowCount === 0) {
    if (!emptyNode) {
      const node = document.createElement("div");
      node.className = "run-rows-empty";
      node.textContent = EMPTY_RUNNING_TEXT;
      runRowsContainer.append(node);
    }
    return;
  }

  if (emptyNode) {
    emptyNode.remove();
  }
}

function buildRunSubtitle({ description = "", board = "", host = "", user = "" } = {}) {
  const normalizedDescription = String(description || "").trim();
  const normalizedBoard = String(board || "").trim() || "-";
  const normalizedHost = String(host || "").trim() || "-";
  const normalizedUser = String(user || "").trim() || "-";

  const details = `Board: ${normalizedBoard} | Host: ${normalizedHost} | User: ${normalizedUser}`;
  if (!normalizedDescription) return details;
  return `Description: ${normalizedDescription} | ${details}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function countStatuses(statuses) {
  const summary = {
    pass: 0,
    fail: 0,
    running: 0,
    pending: 0,
    complete: 0,
    abort: 0,
  };

  statuses.forEach((status) => {
    const normalized = normalizeCaseStatus(status);
    if (normalized === CASE_STATUS_PASSED) summary.pass += 1;
    else if (normalized === CASE_STATUS_FAILED) summary.fail += 1;
    else if (normalized === CASE_STATUS_RUNNING) summary.running += 1;
    else if (normalized === CASE_STATUS_PENDING) summary.pending += 1;
    else if (normalized === CASE_STATUS_COMPLETE) summary.complete += 1;
    else if (normalized === CASE_STATUS_ABORTED) summary.abort += 1;
  });

  return summary;
}

function normalizeCaseStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  if (normalized === "PASS" || normalized === "PASSED") {
    return CASE_STATUS_PASSED;
  }
  if (normalized === "FAILED" || normalized === "FAIL") {
    return CASE_STATUS_FAILED;
  }
  if (
    normalized === "RUNNING"
    || normalized === "IN_PROGRESS"
    || normalized === "INPROGRESS"
    || normalized === "STARTED"
    || normalized === "EXECUTING"
    || normalized === "PROCESSING"
    || normalized === "QUEUED"
  ) {
    return CASE_STATUS_RUNNING;
  }
  if (normalized === "COMPLETE" || normalized === "COMPLETED") {
    return CASE_STATUS_COMPLETE;
  }
  if (normalized === "ABORT" || normalized === "ABORTED") {
    return CASE_STATUS_ABORTED;
  }
  return CASE_STATUS_PENDING;
}

function pickFirstNonEmptyStatus(...values) {
  for (const value of values) {
    if (value === undefined || value === null) continue;
    const normalized = String(value).trim();
    if (normalized) return normalized;
  }
  return CASE_STATUS_PENDING;
}

function pickFirstNonEmptyValue(...values) {
  for (const value of values) {
    if (value === undefined || value === null) continue;
    const normalized = String(value).trim();
    if (normalized) return normalized;
  }
  return "";
}

function getCaseStatusValue(item) {
  const lifecycleStatus = pickFirstNonEmptyStatus(
    item?.status,
    item?.execution_status,
    item?.case_status,
    item?.state,
    ""
  );
  const normalizedLifecycle = normalizeCaseStatus(lifecycleStatus);

  if (normalizedLifecycle === CASE_STATUS_RUNNING || normalizedLifecycle === CASE_STATUS_PENDING) {
    return lifecycleStatus;
  }

  const resultStatus = pickFirstNonEmptyStatus(item?.result, item?.test_result, "");
  const normalizedResult = normalizeCaseStatus(resultStatus);
  if (
    normalizedLifecycle === CASE_STATUS_COMPLETE
    && (
      normalizedResult === CASE_STATUS_PASSED
      || normalizedResult === CASE_STATUS_FAILED
      || normalizedResult === CASE_STATUS_ABORTED
    )
  ) {
    return resultStatus;
  }

  if (
    normalizedResult === CASE_STATUS_PASSED
    || normalizedResult === CASE_STATUS_FAILED
    || normalizedResult === CASE_STATUS_ABORTED
  ) {
    return resultStatus;
  }

  return lifecycleStatus || resultStatus || CASE_STATUS_PENDING;
}

function getCaseStatusClass(status) {
  if (status === CASE_STATUS_PASSED) return "status-pass";
  if (status === CASE_STATUS_COMPLETE) return "status-complete";
  if (status === CASE_STATUS_ABORTED) return "status-abort";
  return `status-${String(status || "").toLowerCase()}`;
}

function deriveRunStatusFromCaseStatuses(statuses = []) {
  const counts = countStatuses(statuses);
  const total = counts.pass + counts.fail + counts.running + counts.pending + counts.complete + counts.abort;

  if (counts.running > 0) return RUN_STATUS_RUNNING;
  if (counts.pending > 0) return RUN_STATUS_RUNNING;
  if (counts.abort > 0) return RUN_STATUS_ABORTED;
  if (total > 0) return RUN_STATUS_COMPLETE;
  return RUN_STATUS_RUNNING;
}

function normalizeRunStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  if (normalized === RUN_STATUS_RUNNING) return RUN_STATUS_RUNNING;
  if (normalized === "ABORT" || normalized === "ABORTED") {
    return RUN_STATUS_ABORTED;
  }
  if (normalized === "COMPLETE" || normalized === "COMPLETED") {
    return RUN_STATUS_COMPLETE;
  }
  return "";
}

function deriveRunStatus(sessionStatus, statuses = []) {
  const normalizedSessionStatus = normalizeRunStatus(sessionStatus);
  const counts = countStatuses(statuses);

  if (normalizedSessionStatus === RUN_STATUS_COMPLETE) return RUN_STATUS_COMPLETE;
  if (counts.running > 0 || normalizedSessionStatus === RUN_STATUS_RUNNING) return RUN_STATUS_RUNNING;
  if (counts.pending > 0) return RUN_STATUS_RUNNING;
  if (normalizedSessionStatus === RUN_STATUS_ABORTED || counts.abort > 0) return RUN_STATUS_ABORTED;
  if (counts.pass > 0 || counts.fail > 0 || counts.complete > 0) return RUN_STATUS_COMPLETE;

  return deriveRunStatusFromCaseStatuses(statuses);
}

function getRunStatusClass(status) {
  if (status === RUN_STATUS_COMPLETE) return "status-complete";
  if (status === RUN_STATUS_ABORTED) return "status-abort";
  return "status-running";
}

function getNextRunId() {
  const keys = Object.keys(runCaseData);
  let maxRunNumber = 0;

  keys.forEach((key) => {
    const match = /^run(\d+)$/.exec(key);
    if (!match) return;
    const n = Number(match[1]);
    if (Number.isFinite(n) && n > maxRunNumber) {
      maxRunNumber = n;
    }
  });

  return `run${maxRunNumber + 1}`;
}

export function updateSelectedCasesPreview(selectedEntries = []) {
  const list = document.getElementById("selectedCasesPreviewList");
  if (!list) return;

  const rows = Array.isArray(selectedEntries) ? selectedEntries : [];
  if (!rows.length) {
    list.innerHTML = '<li class="selected-cases-empty" id="selectedCasesEmpty">No selected test case</li>';
    return;
  }

  list.innerHTML = rows
    .map((entry, index) => {
      const id = String(entry?.id ?? "-").trim() || "-";
      const name = String(entry?.name ?? "-").trim() || "-";
      return `<li class="selected-case-item">${index + 1}. ${escapeHtml(id)} - ${escapeHtml(name)}</li>`;
    })
    .join("");
}

export function showSelectedCasesPage() {
  if (!selectedCasesView || !runHistoryView || !runCasesView) return;
  selectedCasesView.classList.add("active");
  runHistoryView.classList.remove("active");
  runCasesView.classList.remove("active");
}

export function showRunHistoryPage() {
  if (!selectedCasesView || !runHistoryView || !runCasesView) return;
  selectedCasesView.classList.remove("active");
  runHistoryView.classList.add("active");
  runCasesView.classList.remove("active");
}

function updateRunRowStatus(runId, status) {
  const row = document.querySelector(`.run-row[data-run-id="${runId}"]`);
  if (!row) return;

  const statusBox = row.querySelector(".run-status-box");
  const statusText = row.querySelector(".run-status-text");

  if (statusBox) {
    statusBox.classList.remove("status-running", "status-complete", "status-failed", "status-pending", "status-abort");
    statusBox.classList.add(getRunStatusClass(status));
  }

  if (statusText) {
    statusText.textContent = status;
  }

  updateRunCancelButtonState(runId);
}

function updateRunCancelButtonState(runId) {
  const row = document.querySelector(`.run-row[data-run-id="${runId}"]`);
  if (!row) return;

  const cancelButton = row.querySelector(".run-cancel-box");
  if (!cancelButton) return;

  const runData = runCaseData[runId];
  const isRunning = runData?.status === RUN_STATUS_RUNNING;
  cancelButton.disabled = !isRunning;
}

function pickRunDateId(payload) {
  return String(
    payload?.date_id
    || payload?.dateId
    || payload?.pollux_date_id
    || payload?.pollux?.date_id
    || payload?.summary?.date_id
    || payload?.summary?.dateId
    || payload?.summary?.pollux_date_id
    || payload?.summary?.pollux?.date_id
    || ""
  ).trim();
}

async function resolveDateIdForCancel(runId) {
  const runData = runCaseData[runId];
  const existingDateId = String(runData?.dateId || "").trim();
  if (existingDateId) return existingDateId;

  const resolvedFromWebUi = await resolvePolluxDateIdForRun({
    testRunName: runData?.title,
    board: runData?.board,
    host: runData?.host,
  });
  if (resolvedFromWebUi) {
    setRunDateId(runId, resolvedFromWebUi);
    return resolvedFromWebUi;
  }

  const sessionId = String(runData?.sessionId || "").trim();
  const runName = String(runData?.title || "").trim();
  if (!sessionId && !runName) return "";

  const sessions = await rmApi.rm_list_test_runs();
  const rows = Array.isArray(sessions) ? sessions : [];
  const matched = rows.find((item) => String(item?.session_id || "").trim() === sessionId)
    || rows.find((item) => String(item?.test_run_name || "").trim() === runName)
    || null;

  const resolvedDateId = pickRunDateId(matched);
  if (resolvedDateId) {
    setRunDateId(runId, resolvedDateId);
  }
  return resolvedDateId;
}

function removeRunEntry(runId, options = {}) {
  const skipUnregister = options?.skipUnregister === true;
  const runData = runCaseData[runId];
  if (!runData) return;

  const row = document.querySelector(`.run-row[data-run-id="${runId}"]`);
  if (row) row.remove();
  ensureRunningRowsEmptyState();

  if (!skipUnregister) {
    unregisterResultsManagerRun({
      runId,
      runName: runData.title,
      sessionId: runData.sessionId,
    });
  }

  unlockBoardForRun(runId);
  delete runCaseData[runId];

  if (activeRunId === runId) {
    showRunHistoryPage();
    const runCasesTitle = document.getElementById("runCasesTitle");
    const runCasesSubtitle = document.getElementById("runCasesSubtitle");
    const runCasesList = document.getElementById("runCasesList");
    if (runCasesTitle) runCasesTitle.textContent = "";
    if (runCasesSubtitle) runCasesSubtitle.textContent = "";
    if (runCasesList) runCasesList.innerHTML = "";
    activeRunId = null;
  }
}

export function removeRunningCaseEntry(runId) {
  removeRunEntry(runId, { skipUnregister: true });
}

async function markRunAsStopped(runId) {
  let dateId = String(runCaseData[runId]?.dateId || "").trim();
  if (!dateId) {
    dateId = await resolveDateIdForCancel(runId);
  }
  if (!dateId) {
    // Fallback for stuck rows that cannot resolve date id yet: remove from UI/state only.
    removeRunEntry(runId);
    return;
  }

  await saveInterruptedTestRun({ dateId });
  removeRunEntry(runId);
}

function renderRunCasesDetail(runId) {
  const runCasesTitle = document.getElementById("runCasesTitle");
  const runCasesSubtitle = document.getElementById("runCasesSubtitle");
  const runCasesList = document.getElementById("runCasesList");

  const runData = runCaseData[runId];
  if (!runData || !selectedCasesView || !runHistoryView || !runCasesView || !runCasesTitle || !runCasesSubtitle || !runCasesList) {
    return;
  }

  runCasesTitle.textContent = runData.title;
  runCasesSubtitle.textContent = runData.subtitle;
  const caseDetails = Array.isArray(runData.caseDetails) && runData.caseDetails.length
    ? runData.caseDetails
    : runData.cases.map((testCase, index) => ({
      title: testCase,
      status: Array.isArray(runData.statuses) ? normalizeCaseStatus(runData.statuses[index]) : CASE_STATUS_PENDING,
      duration: 0,
    }));
  const statuses = caseDetails.map((item) => normalizeCaseStatus(item.status));

  runCasesList.innerHTML = caseDetails
    .map((item, index) => {
      const status = normalizeCaseStatus(item.status);
      const statusClass = getCaseStatusClass(status);
      const duration = Number.isFinite(Number(item.duration)) ? Number(item.duration) : 0;
      const durationText = duration > 0 ? `${duration.toFixed(duration < 10 ? 1 : 0)}s` : "0.0s";
      return `
        <li class="run-case-item">
          <span class="run-case-name">${index + 1}. ${escapeHtml(item.title)}</span>
          <span style="font-size:12px;color:#6b7280;white-space:nowrap;">${escapeHtml(durationText)}</span>
          <div class="run-case-status-box ${statusClass}">
            <span class="run-case-status-text">${status}</span>
          </div>
        </li>
      `;
    })
    .join("");

  updateTestStatusChart({
    ...countStatuses(statuses),
    runName: runData.title,
    board: runData.board,
    host: runData.host,
  });
}

export function addRunningCaseEntry(runInput, caseNames = [], description = "") {
  const runRowsContainer = document.getElementById("runRowsContainer");

  const config = (runInput && typeof runInput === "object")
    ? runInput
    : {
      runName: runInput,
      caseNames,
      description,
      board: null,
      host: null,
    };

  const existingRunId = config.runId && runCaseData[config.runId] ? config.runId : null;
  if (existingRunId) {
    return existingRunId;
  }

  const normalizedRunName = String(config.runName || "").trim();
  if (normalizedRunName) {
    const duplicateActiveRunId = Object.keys(runCaseData).find((id) => {
      const item = runCaseData[id];
      if (!item) return false;
      return String(item.title || "").trim() === normalizedRunName && item.status === RUN_STATUS_RUNNING;
    });
    if (duplicateActiveRunId) {
      return duplicateActiveRunId;
    }
  }

  const runId = getNextRunId();
  const title = String(config.runName || "").trim() || runId.toUpperCase();
  const normalizedDescription = String(config.description || "").trim();
  const normalizedBoard = String(config.board || "").trim();
  const normalizedHost = String(config.host || "").trim();
  const normalizedUser = String(config.user || "").trim();
  const normalizedCases = Array.isArray(config.caseNames)
    ? config.caseNames.map((item) => String(item || "").trim()).filter(Boolean)
    : [];
  const runStatuses = normalizedCases.map(() => CASE_STATUS_PENDING);
  const initialStatus = RUN_STATUS_RUNNING;

  runCaseData[runId] = {
    title,
    subtitle: buildRunSubtitle({
      description: normalizedDescription,
      board: normalizedBoard,
      host: normalizedHost,
      user: normalizedUser,
    }),
    description: normalizedDescription,
    board: normalizedBoard,
    host: normalizedHost,
    user: normalizedUser,
    testSetId: config.testSetId ?? null,
    testSetName: config.testSetName ?? null,
    uploadToCodebeamer: config.uploadToCodebeamer === true,
    testCaseIds: Array.isArray(config.testCaseIds)
      ? config.testCaseIds.map((item) => String(item || "").trim()).filter(Boolean)
      : [],
    status: initialStatus,
    cases: normalizedCases,
    statuses: runStatuses,
    externalSource: config.externalSource || null,
    testRunName: title,
    dateId: config.dateId || null,
    sessionId: config.sessionId || null,
  };

  if (normalizedBoard) {
    lockBoardForRun(runId, normalizedBoard);
  }

  if (SHOW_RUNNING_CASE_LIST && runRowsContainer) {
    const normalizedTitle = String(config.runName || "").trim();
    if (normalizedTitle) {
      const row = document.createElement("div");
      row.className = "run-row";
      row.dataset.runId = runId;
      row.innerHTML = `
        <div class="run-box" data-run-id="${escapeHtml(runId)}">
          <button class="run-box-btn" type="button">
            <div class="run-title">${escapeHtml(title)}</div>
          </button>
        </div>
        <div class="run-right-actions">
          <div class="run-status-box ${getRunStatusClass(initialStatus)}">
            <span class="run-status-text">${initialStatus}</span>
          </div>
          <button class="run-cancel-box" type="button" disabled>CANCEL</button>
        </div>
      `;

      runRowsContainer.prepend(row);
      ensureRunningRowsEmptyState();
      updateRunRowStatus(runId, initialStatus);
      updateRunCancelButtonState(runId);
    }
  }
  return runId;
}

export function showRunCases(runId) {
  const runData = runCaseData[runId];
  if (!runData || !selectedCasesView || !runHistoryView || !runCasesView) {
    return;
  }

  activeRunId = runId;
  renderRunCasesDetail(runId);

  selectedCasesView.classList.remove("active");
  runHistoryView.classList.remove("active");
  runCasesView.classList.add("active");
}

function showRunList() {
  const runCasesTitle = document.getElementById("runCasesTitle");
  const runCasesSubtitle = document.getElementById("runCasesSubtitle");
  const runCasesList = document.getElementById("runCasesList");

  if (!selectedCasesView || !runHistoryView || !runCasesView) {
    return;
  }

  runCasesView.classList.remove("active");
  runHistoryView.classList.add("active");
  selectedCasesView.classList.remove("active");

  if (runCasesTitle) runCasesTitle.textContent = "";
  if (runCasesSubtitle) runCasesSubtitle.textContent = "";
  if (runCasesList) runCasesList.innerHTML = "";
  activeRunId = null;
  updateTestStatusChart({
    pass: 0,
    fail: 0,
    running: 0,
    pending: 0,
    abort: 0,
    runName: "",
  });
}

export function findRunIdByTitle(title) {
  const target = String(title || "").trim();
  if (!target) return null;
  return Object.keys(runCaseData).find((runId) => runCaseData[runId]?.title === target) || null;
}

export function findRunIdBySessionId(sessionId) {
  const target = String(sessionId || "").trim();
  if (!target) return null;
  return Object.keys(runCaseData).find((runId) => String(runCaseData[runId]?.sessionId || "") === target) || null;
}

export function updateRunFromResultsManager(runId, summary, sessionMeta = {}) {
  const runData = runCaseData[runId];
  if (!runData || !summary) return null;

  const cases = Array.isArray(summary.selected_test_cases) ? summary.selected_test_cases : [];
  runData.title = String(summary.test_run_name || runData.title || runId).trim() || runData.title;
  runData.description = summary.test_description || runData.description || "";
  runData.board = summary.board_config || runData.board;
  runData.host = summary.host?.name || summary.host || runData.host;
  runData.user = summary.user || summary.created_by || sessionMeta.user || runData.user;
  runData.subtitle = buildRunSubtitle({
    description: runData.description,
    board: runData.board,
    host: runData.host,
    user: runData.user,
  });
  runData.sessionId = sessionMeta.session_id || summary.session_id || runData.sessionId;
  runData.dateId = pickFirstNonEmptyValue(
    summary?.date_id,
    summary?.dateId,
    sessionMeta?.date_id,
    sessionMeta?.dateId,
    runData?.dateId
  ) || runData.dateId;
  runData.cases = cases.map((item) => {
    const tcId = String(item?.tc_id || "").trim();
    const nodeId = String(item?.nodeid || "").trim();
    return [tcId, nodeId].filter(Boolean).join(" - ") || "-";
  });
  runData.testCaseIds = cases.map((item) => String(item?.tc_id || "").trim()).filter(Boolean);
  runData.caseDetails = cases.map((item) => ({
    title: [String(item?.tc_id || "").trim(), String(item?.nodeid || "").trim()].filter(Boolean).join(" - ") || "-",
    status: normalizeCaseStatus(getCaseStatusValue(item)),
    duration: Number(item?.duration || 0),
  }));
  runData.statuses = cases.map((item) => normalizeCaseStatus(getCaseStatusValue(item)));
  runData.status = deriveRunStatus(summary.session_status, runData.statuses);

  if (runData.status === RUN_STATUS_RUNNING && runData.board) {
    lockBoardForRun(runId, runData.board);
  } else {
    unlockBoardForRun(runId);
  }

  updateRunRowStatus(runId, runData.status);

  const row = document.querySelector(`.run-row[data-run-id="${runId}"] .run-title`);
  if (row) row.textContent = runData.title;

  if (activeRunId === runId && runCasesView && runCasesView.classList.contains("active")) {
    renderRunCasesDetail(runId);
  }

  return runData.status;
}

export function setRunDateId(runId, dateId) {
  const runData = runCaseData[runId];
  if (!runData) return;
  const normalized = String(dateId || "").trim();
  if (!normalized) return;
  runData.dateId = normalized;
  updateRunRowStatus(runId, runData.status);
  updateRunCancelButtonState(runId);
}

export function ensureRunFromResultsManager(config = {}) {
  const sessionId = String(config.sessionId || config.session_id || "").trim();
  if (sessionId) {
    const bySession = findRunIdBySessionId(sessionId);
    if (bySession) return bySession;
  }

  const runName = String(config.runName || config.test_run_name || "").trim();
  if (sessionId && runName) {
    // Reuse the optimistic UI row created before Results Manager assigned session_id.
    const pendingRunId = Object.keys(runCaseData).find((runId) => {
      const runData = runCaseData[runId];
      if (!runData) return false;
      const title = String(runData.title || "").trim();
      const existingSessionId = String(runData.sessionId || "").trim();
      return (
        runData.externalSource === "results_manager" &&
        title === runName &&
        !existingSessionId
      );
    });

    if (pendingRunId) {
      runCaseData[pendingRunId].sessionId = sessionId;
      return pendingRunId;
    }
  }

  if (!sessionId) {
    const existingRunId = findRunIdByTitle(runName);
    if (existingRunId) return existingRunId;
  }

  return addRunningCaseEntry({
    runName,
    caseNames: Array.isArray(config.caseNames) ? config.caseNames : [],
    testCaseIds: Array.isArray(config.testCaseIds) ? config.testCaseIds : [],
    description: config.description || config.test_description || "",
    board: config.board || null,
    host: config.host || null,
    user: config.user || null,
    sessionId: sessionId || null,
    externalSource: "results_manager",
  });
}

export function initRunningCasesNavigation() {
  selectedCasesView = document.getElementById("runListView");
  runHistoryView = document.getElementById("runHistoryView");
  runCasesView = document.getElementById("runCasesView");
  const runRowsContainer = document.getElementById("runRowsContainer");
  const backBtn = document.getElementById("runBackBtn");

  if (!selectedCasesView || !runHistoryView || !runCasesView || !runRowsContainer) {
    return;
  }

  if (!SHOW_RUNNING_CASE_LIST) {
    runRowsContainer.innerHTML = "";
    runRowsContainer.hidden = true;
  }

  selectedCasesView.classList.remove("active");
  runHistoryView.classList.add("active");
  runCasesView.classList.remove("active");
  updateSelectedCasesPreview([]);
  ensureRunningRowsEmptyState();

  if (SHOW_RUNNING_CASE_LIST) {
    runRowsContainer.addEventListener("click", (event) => {
      const cancelButton = event.target.closest(".run-cancel-box");
      if (cancelButton) {
        const row = cancelButton.closest(".run-row");
        const runId = row?.dataset.runId;
        if (runId) {
          cancelButton.disabled = true;
          markRunAsStopped(runId).catch((error) => {
            console.error(error);
            cancelButton.disabled = false;
            window.alert(error?.message || "Failed to call cancel API.");
          });
        }
        return;
      }

      const row = event.target.closest(".run-row");
      if (!row) return;

      const runId = row.dataset.runId;
      if (runId) {
        showRunCases(runId);
      }
    });
  }

  if (backBtn) {
    backBtn.addEventListener("click", showRunList);
  }
}