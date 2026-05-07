import { rmApi } from "./api.js?v=20260324-1";
import {
  ensureRunFromResultsManager,
  findRunIdBySessionId,
  findRunIdByTitle,
  removeRunningCaseEntry,
  setRunDateId,
  updateRunFromResultsManager,
} from "./runningtestCases.js?v=20260327-12";
import { updateTestStatusChart } from "./testStatus.js?v=20260316-3";

const REFRESH_INTERVAL_MS = 5000;
const LIVE_REFRESH_DEBOUNCE_MS = 300;
const LIVE_RECONNECT_DELAY_MS = 2000;
const PENDING_RUNS_STORAGE_KEY = "tm.pendingRuns.v1";
const RUN_STATUS_RUNNING = "RUNNING";
const RUN_STATUS_COMPLETE = "COMPLETE";
const RUN_STATUS_ABORTED = "ABORTED";

const state = {
  pendingRuns: new Map(),
  refreshTimer: null,
  liveRefreshTimer: null,
  liveReconnectTimer: null,
  liveEventSource: null,
  allSessions: [],
  historyItems: [],
  historySearchQuery: "",
  ignoredRunNames: new Set(),
  ignoredSessionIds: new Set(),
  selectedTrendSessionId: "",
  selectedTrendRunName: "",
};

function savePendingRunsToStorage() {
  try {
    const entries = Array.from(state.pendingRuns.values()).map((item) => ({
      runName: String(item?.runName || "").trim(),
      description: item?.description || "",
      board: item?.board || null,
      host: item?.host || null,
      user: item?.user || null,
      testCaseIds: Array.isArray(item?.testCaseIds) ? item.testCaseIds : [],
      caseNames: Array.isArray(item?.caseNames) ? item.caseNames : [],
      date_id: item?.date_id || null,
    })).filter((item) => item.runName);

    window.localStorage.setItem(PENDING_RUNS_STORAGE_KEY, JSON.stringify(entries));
  } catch (error) {
    console.error(error);
  }
}

function restorePendingRunsFromStorage() {
  try {
    const raw = window.localStorage.getItem(PENDING_RUNS_STORAGE_KEY);
    if (!raw) return;

    const entries = JSON.parse(raw);
    if (!Array.isArray(entries)) return;

    entries.forEach((item) => {
      const runName = String(item?.runName || "").trim();
      if (!runName) return;

      state.pendingRuns.set(runName, {
        runId: findRunIdByTitle(runName),
        runName,
        description: item?.description || "",
        board: item?.board || null,
        host: item?.host || null,
        user: item?.user || null,
        testCaseIds: Array.isArray(item?.testCaseIds) ? item.testCaseIds : [],
        caseNames: Array.isArray(item?.caseNames) ? item.caseNames : [],
        date_id: item?.date_id || null,
      });
    });
  } catch (error) {
    console.error(error);
  }
}

function ensureRowsFromPendingRuns() {
  for (const pending of state.pendingRuns.values()) {
    const runId = pending.runId || ensureRunFromResultsManager(pending);
    pending.runId = runId;
    const dateId = pending.date_id;
    if (dateId) {
      setRunDateId(runId, dateId);
    }
  }
}

export function updatePendingRunDateId(runId, dateId) {
  const normalized = String(dateId || "").trim();
  if (!normalized || !runId) return;
  for (const pending of state.pendingRuns.values()) {
    if (String(pending?.runId || "") === String(runId)) {
      pending.date_id = normalized;
      savePendingRunsToStorage();
      return;
    }
  }
}

function isIgnoredSession(session) {
  const sessionId = String(session?.session_id || "").trim();
  const runName = String(session?.test_run_name || "").trim();
  if (sessionId && state.ignoredSessionIds.has(sessionId)) return true;
  if (runName && state.ignoredRunNames.has(runName)) return true;
  return false;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatDate(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString();
}

function isFreshRunningSession(session) {
  const status = normalizeRunStatus(session?.status || session?.session_status);
  return status === RUN_STATUS_RUNNING;
}

function normalizeRunStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  if (normalized === RUN_STATUS_RUNNING) return RUN_STATUS_RUNNING;
  if (normalized === "ABORT" || normalized === "ABORTED" || normalized === "CANCELLED" || normalized === "INTERRUPTED") {
    return RUN_STATUS_ABORTED;
  }
  if (normalized === "COMPLETE" || normalized === "COMPLETED") {
    return RUN_STATUS_COMPLETE;
  }
  return RUN_STATUS_RUNNING;
}

function getHistoryBlock() {
  return document.querySelector(".dashboard > .history");
}

function getHistoryList() {
  return document.getElementById("historyList");
}

function getHistorySearchInput() {
  return document.getElementById("historySearchInput");
}

function getHistorySearchClearButton() {
  return document.getElementById("historySearchClearBtn");
}

function normalizeHistorySearchValue(value) {
  return String(value || "")
    .toLowerCase();
}

function matchesHistorySearch(item, query) {
  if (!query || !query.trim()) return true;
  const runName = normalizeHistorySearchValue(item?.test_run_name);
  return runName.includes(query.trim());
}

function syncHistorySearchUi() {
  const input = getHistorySearchInput();
  const clearButton = getHistorySearchClearButton();
  const query = state.historySearchQuery;

  if (input && input.value !== query) {
    input.value = query;
  }

  if (clearButton) {
    clearButton.hidden = !query;
  }
}

function setHistorySearchQuery(value) {
  state.historySearchQuery = normalizeHistorySearchValue(value);
  syncHistorySearchUi();
  renderHistory();
}

function initHistorySearch() {
  const input = getHistorySearchInput();
  const clearButton = getHistorySearchClearButton();
  if (!input || !clearButton) return;
  if (input.dataset.historySearchBound === "true") return;

  input.dataset.historySearchBound = "true";

  input.addEventListener("input", () => {
    setHistorySearchQuery(input.value);
  });

  clearButton.addEventListener("click", () => {
    setHistorySearchQuery("");
    input.focus();
  });

  syncHistorySearchUi();
}

function getHistoryStatusClass(status) {
  const upperStatus = normalizeRunStatus(status);
  if (upperStatus === RUN_STATUS_RUNNING) return "is-running";
  if (upperStatus === RUN_STATUS_COMPLETE) return "is-passed";
  if (upperStatus === RUN_STATUS_ABORTED) return "is-aborted";
  return "";
}

function normalizeCaseStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  // Result values (outcome of test execution)
  if (normalized === "PASS" || normalized === "PASSES" || normalized === "PASSED") {
    return "PASSED";
  }
  if (normalized === "FAILED" || normalized === "FAIL" || normalized === "ERROR") {
    return "FAILED";
  }
  if (normalized === "ABORT" || normalized === "ABORTED" || normalized === "INTERRUPTED") {
    return "ABORTED";
  }
  // Lifecycle values (state of test execution)
  if (
    normalized === "RUNNING"
    || normalized === "IN_PROGRESS"
    || normalized === "INPROGRESS"
    || normalized === "STARTED"
    || normalized === "EXECUTING"
    || normalized === "PROCESSING"
    || normalized === "QUEUED"
  ) {
    return "RUNNING";
  }
  if (normalized === "COMPLETE" || normalized === "COMPLETED") {
    return "COMPLETE";
  }
  return "PENDING";
}

function summarizeStatuses(cases) {
  return (Array.isArray(cases) ? cases : []).reduce((acc, item) => {
    const status = normalizeCaseStatus(item?.status);
    if (status === "PASSED") acc.pass += 1;
    else if (status === "FAILED") acc.fail += 1;
    else if (status === "RUNNING") acc.running += 1;
    else if (status === "ABORTED") acc.abort += 1;
    else acc.pending += 1;
    return acc;
  }, { pass: 0, fail: 0, running: 0, pending: 0, abort: 0 });
}

function formatHistoryMetaValue(value) {
  const normalized = String(value ?? "").trim();
  return normalized || "-";
}

function renderTrendFromSummary(summary, session) {
  const cases = Array.isArray(summary?.selected_test_cases) ? summary.selected_test_cases : [];
  const counts = summarizeStatuses(cases);
  updateTestStatusChart({
    ...counts,
    runName: summary?.test_run_name || session?.test_run_name || session?.session_id || "",
  });
}

function updateSelectedTrendIfNeeded() {
  const runHistoryView = document.getElementById("runHistoryView");
  if (!runHistoryView || !runHistoryView.classList.contains("active")) {
    return;
  }

  if (!state.selectedTrendSessionId) return;

  const selected = state.allSessions.find(
    (item) => String(item?.session_id || "") === state.selectedTrendSessionId
  ) || null;

  if (!selected) return;

  state.selectedTrendSessionId = String(selected?.session_id || "").trim();
  state.selectedTrendRunName = "";
  renderTrendFromSummary(selected, selected);
}

function renderHistory() {
  const block = getHistoryBlock();
  const list = getHistoryList();
  if (!block || !list) return;

  syncHistorySearchUi();

  const items = state.historyItems
    .filter((item) => String(item.test_run_name || "").trim())
    .filter((item) => matchesHistorySearch(item, state.historySearchQuery))
    .slice(0, 12);
  const rows = items.length
    ? items.map((item) => {
      const caseSummary = summarizeStatuses(item.selected_test_cases);
      const totalCases = caseSummary.pass + caseSummary.fail + caseSummary.running + caseSummary.pending + caseSummary.abort;
      const board = formatHistoryMetaValue(item.board);
      const host = formatHistoryMetaValue(item.host);

      return `
      <div class="history-item">
        <button type="button" data-rm-history-id="${escapeHtml(item.session_id)}" class="history-item-btn">
          <div class="history-item-header">
            <div class="history-item-name">${escapeHtml(item.test_run_name)}</div>
            <a href="/history-detail?sessionId=${escapeHtml(encodeURIComponent(item.session_id))}" target="_blank" rel="noopener noreferrer" class="history-link" data-rm-history-link="${escapeHtml(item.session_id)}">Detailed</a>
          </div>
          <div class="history-item-status ${getHistoryStatusClass(item.status)}">${escapeHtml(item.status || "-")} | ${escapeHtml(formatDate(item.saved_at))}</div>
          <div class="history-item-board-host">Board: ${escapeHtml(board)} | Host: ${escapeHtml(host)}</div>
          <div class="history-item-case-summary">
            <span class="history-item-chip">Total: ${escapeHtml(totalCases)}</span>
            <span class="history-item-chip is-pass">Pass: ${escapeHtml(caseSummary.pass)}</span>
            <span class="history-item-chip is-fail">Fail: ${escapeHtml(caseSummary.fail)}</span>
            <span class="history-item-chip is-abort">Abort: ${escapeHtml(caseSummary.abort)}</span>
          </div>
        </button>
      </div>
    `;
    }).join("")
    : `<div class="history-empty">${state.historySearchQuery ? "No test run matched your search." : "No history yet."}</div>`;

  list.innerHTML = rows;

  list.querySelectorAll("[data-rm-history-id]").forEach((button) => {
    button.addEventListener("click", () => {
      const session = state.allSessions.find((item) => item.session_id === button.dataset.rmHistoryId);
      if (!session) return;
      state.selectedTrendSessionId = String(session?.session_id || "").trim();
      state.selectedTrendRunName = "";
      renderTrendFromSummary(session, session);
    });
  });

  list.querySelectorAll("[data-rm-history-link]").forEach((link) => {
    link.addEventListener("click", (event) => {
      event.stopPropagation();
    });
  });

  block.hidden = items.length === 0;
}

function chooseMatchingSession(runName, sessions) {
  const matches = sessions.filter((item) => String(item.test_run_name || "").trim() === runName && !isIgnoredSession(item));
  if (!matches.length) return null;
  const running = matches.find((item) => isFreshRunningSession(item));
  return running || matches[0];
}

function prunePendingForRun(runId, runName) {
  let changed = false;
  const normalizedRunId = String(runId || "").trim();
  const normalizedRunName = String(runName || "").trim();

  for (const [pendingName, pending] of state.pendingRuns.entries()) {
    const pendingRunId = String(pending?.runId || "").trim();
    const byRunId = normalizedRunId && pendingRunId === normalizedRunId;
    const byRunName = normalizedRunName && pendingName === normalizedRunName;
    if (!byRunId && !byRunName) continue;

    state.pendingRuns.delete(pendingName);
    changed = true;
  }

  if (changed) {
    savePendingRunsToStorage();
  }
}

function applySummaryToRun(runId, summary, sessionMeta) {
  const resolvedDateId = String(
    summary?.date_id
    || summary?.dateId
    || sessionMeta?.date_id
    || sessionMeta?.dateId
    || ""
  ).trim();
  if (resolvedDateId) {
    setRunDateId(runId, resolvedDateId);
  }

  const runStatus = updateRunFromResultsManager(runId, summary, sessionMeta);

  if (String(runStatus || "").toUpperCase() !== RUN_STATUS_RUNNING) {
    removeRunningCaseEntry(runId);

    const matchedRunName = String(summary?.test_run_name || sessionMeta?.test_run_name || "").trim();
    prunePendingForRun(runId, matchedRunName);
  }
}

function resolveRunIdConflictForSession(session, pendingRunId) {
  const sessionId = String(session?.session_id || "").trim();
  const bySession = sessionId ? findRunIdBySessionId(sessionId) : null;
  const byPending = String(pendingRunId || "").trim() || null;

  if (bySession && byPending && bySession !== byPending) {
    // Keep the session-bound row and remove the optimistic duplicate.
    removeRunningCaseEntry(byPending);
    return bySession;
  }

  return bySession || byPending;
}

function pickFirstNonEmptyStatus(...values) {
  for (const value of values) {
    if (value === undefined || value === null) continue;
    const normalized = String(value).trim();
    if (normalized) return normalized;
  }
  return "PENDING";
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

  if (normalizedLifecycle === "RUNNING" || normalizedLifecycle === "PENDING") {
    return lifecycleStatus;
  }

  const resultStatus = pickFirstNonEmptyStatus(item?.result, item?.test_result, "");
  const normalizedResult = normalizeCaseStatus(resultStatus);
  if (
    normalizedLifecycle === "COMPLETE"
    && (normalizedResult === "PASSED" || normalizedResult === "FAILED" || normalizedResult === "ABORTED")
  ) {
    return resultStatus;
  }

  if (normalizedResult === "PASSED" || normalizedResult === "FAILED" || normalizedResult === "ABORTED") {
    return resultStatus;
  }

  return lifecycleStatus || resultStatus || "PENDING";
}

function normalizeSelectedTestCase(raw) {
  const value = raw && typeof raw === "object" ? raw : {};
  return {
    tc_id: value.tc_id ?? value.test_case_id ?? value.id ?? "",
    nodeid: value.nodeid ?? value.name ?? value.test_case_name ?? "",
    status: getCaseStatusValue(value),
    duration: value.duration ?? value.execution_time ?? 0,
    message: value.message ?? value.error ?? "",
    artifacts: value.artifacts ?? {},
  };
}

function normalizeSelectedTestCases(rawCases) {
  if (Array.isArray(rawCases)) {
    return rawCases.map(normalizeSelectedTestCase);
  }

  if (rawCases && typeof rawCases === "object") {
    return Object.entries(rawCases).map(([tcId, value]) => {
      const normalized = normalizeSelectedTestCase(value);
      if (!normalized.tc_id) {
        normalized.tc_id = String(tcId || "").trim();
      }
      return normalized;
    });
  }

  return [];
}

function normalizeRunRecord(rawRun) {
  const run = rawRun && typeof rawRun === "object" ? rawRun : {};
  const summary = run.summary && typeof run.summary === "object" ? run.summary : {};
  const source = { ...run, ...summary };

  const selectedTestCases = normalizeSelectedTestCases(
    source.selected_test_cases
      ?? source.test_cases
      ?? source.cases
  );

  const status = normalizeRunStatus(source.session_status || source.status);
  const sessionId = String(
    source.session_id || source.test_run_id || source.run_id || source.id || ""
  ).trim();

  return {
    ...run,
    ...summary,
    session_id: sessionId,
    test_run_name: source.test_run_name || source.run_name || source.name || sessionId,
    description: source.test_description || source.description || "",
    board: source.board_config || source.board || null,
    host: source.host?.name || source.host || null,
    user: source.user || source.created_by || null,
    created_by: source.created_by || source.user || null,
    status: status || RUN_STATUS_RUNNING,
    session_status: status || RUN_STATUS_RUNNING,
    date_id: source.date_id || source.dateId || source.pollux_date_id || source?.pollux?.date_id || null,
    saved_at: source.saved_at || source.updated_at || source.created_at || null,
    execution_time: source.execution_time || source.duration || 0,
    selected_test_cases: selectedTestCases,
    repositories: Array.isArray(source.repositories) ? source.repositories : [],
    log_html: source.log_html,
  };
}

function normalizeRunList(list) {
  return (Array.isArray(list) ? list : [])
    .map(normalizeRunRecord)
    .filter((item) => item.session_id || item.test_run_name)
    .sort((a, b) => {
      const aTime = new Date(a.saved_at || 0).getTime() || 0;
      const bTime = new Date(b.saved_at || 0).getTime() || 0;
      return bTime - aTime;
    });
}

function syncKnownRunsFromSessions() {
  state.allSessions.forEach((session) => {
    if (isIgnoredSession(session)) return;
    const runId = findRunIdBySessionId(session.session_id);
    if (!runId) return;
    applySummaryToRun(runId, session, session);
  });
}

function ensureRunsFromActiveSessions() {
  const activeSessions = state.allSessions.filter((item) => isFreshRunningSession(item) && !isIgnoredSession(item));

  activeSessions.forEach((session) => {
    const existingBySession = findRunIdBySessionId(session.session_id);
    const runId = existingBySession || ensureRunFromResultsManager({
      runName: session.test_run_name,
      description: session.description,
      board: session.board,
      host: session.host,
      user: session.user || session.created_by || null,
      dateId: session.date_id || session.dateId || null,
      testCaseIds: session.selected_test_cases?.map((item) => String(item?.tc_id || "").trim()).filter(Boolean) || [],
      caseNames: session.selected_test_cases?.map((item) => {
        const tcId = String(item?.tc_id || "").trim();
        const nodeId = String(item?.nodeid || "").trim();
        return [tcId, nodeId].filter(Boolean).join(" - ") || "-";
      }) || [],
      sessionId: session.session_id,
    });
    applySummaryToRun(runId, session, session);
  });
}

function scheduleRefreshFromLive() {
  if (state.liveRefreshTimer) return;
  state.liveRefreshTimer = window.setTimeout(() => {
    state.liveRefreshTimer = null;
    refreshSessions(true);
  }, LIVE_REFRESH_DEBOUNCE_MS);
}

function closeLiveEventSource() {
  if (state.liveEventSource) {
    state.liveEventSource.close();
    state.liveEventSource = null;
  }
}

function clearLiveReconnectTimer() {
  if (state.liveReconnectTimer) {
    window.clearTimeout(state.liveReconnectTimer);
    state.liveReconnectTimer = null;
  }
}

function openLiveEventSource() {
  closeLiveEventSource();
  clearLiveReconnectTimer();

  const source = rmApi.rm_stream_live_results();
  state.liveEventSource = source;

  const onLiveEvent = () => {
    scheduleRefreshFromLive();
  };

  source.addEventListener("message", onLiveEvent);
  source.addEventListener("test_case_started", onLiveEvent);
  source.addEventListener("test_case_finished", onLiveEvent);
  source.addEventListener("test_run_status_changed", onLiveEvent);
  source.addEventListener("test_case_result_changed", onLiveEvent);
  source.addEventListener("session_updated", onLiveEvent);
  source.addEventListener("session_snapshot", onLiveEvent);

  source.onerror = () => {
    closeLiveEventSource();
    clearLiveReconnectTimer();
    state.liveReconnectTimer = window.setTimeout(() => {
      openLiveEventSource();
    }, LIVE_RECONNECT_DELAY_MS);
  };
}

export function registerPendingResultsManagerRun(config = {}) {
  const runName = String(config.runName || "").trim();
  if (!runName) return;
  state.ignoredRunNames.delete(runName);
  if (config.sessionId) {
    state.ignoredSessionIds.delete(String(config.sessionId));
  }
  state.pendingRuns.set(runName, {
    runId: config.runId || findRunIdByTitle(runName),
    runName,
    description: config.description || "",
    board: config.board || null,
    host: config.host || null,
    user: config.user || null,
    testCaseIds: Array.isArray(config.testCaseIds) ? config.testCaseIds : [],
    caseNames: Array.isArray(config.caseNames) ? config.caseNames : [],
  });
  savePendingRunsToStorage();
}

export function unregisterResultsManagerRun(config = {}) {
  const runName = String(config.runName || "").trim();
  const sessionId = String(config.sessionId || "").trim();

  if (runName) {
    state.pendingRuns.delete(runName);
    state.ignoredRunNames.add(runName);
  }

  if (sessionId) {
    state.ignoredSessionIds.add(sessionId);
  }

  savePendingRunsToStorage();
}

async function refreshSessions(silent = false) {
  try {
    const sessions = await rmApi.rm_list_test_runs();
    state.allSessions = normalizeRunList(sessions);
    state.historyItems = state.allSessions;
    renderHistory();
    updateSelectedTrendIfNeeded();
    syncKnownRunsFromSessions();
    ensureRunsFromActiveSessions();

    for (const [runName, pending] of state.pendingRuns.entries()) {
      const session = chooseMatchingSession(runName, state.allSessions);
      if (!session) continue;

      let runId = resolveRunIdConflictForSession(session, pending.runId);
      if (!runId) {
        runId = ensureRunFromResultsManager({ ...pending, sessionId: session.session_id });
      }

      pending.runId = runId;
      applySummaryToRun(runId, session, session);
      prunePendingForRun(runId, runName);
    }
  } catch (error) {
    if (!silent) {
      console.error(error);
    }
  }
}

export function initResultsManagerSync() {
  initHistorySearch();
  restorePendingRunsFromStorage();
  ensureRowsFromPendingRuns();
  renderHistory();
  refreshSessions();
  openLiveEventSource();

  state.refreshTimer = window.setInterval(() => {
    refreshSessions(true);
  }, REFRESH_INTERVAL_MS);

  window.addEventListener("beforeunload", () => {
    if (state.refreshTimer) {
      window.clearInterval(state.refreshTimer);
      state.refreshTimer = null;
    }
    if (state.liveRefreshTimer) {
      window.clearTimeout(state.liveRefreshTimer);
      state.liveRefreshTimer = null;
    }
    clearLiveReconnectTimer();
    closeLiveEventSource();
  });
}
