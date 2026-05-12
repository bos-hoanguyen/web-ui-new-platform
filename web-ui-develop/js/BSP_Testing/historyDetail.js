import { rmApi } from "./api.js?v=20260324-1";

const STATUS_COLORS = {
  pass: "var(--status-pass-border)",
  fail: "var(--status-failed-border)",
  running: "var(--status-running-border)",
  pending: "var(--status-pending-border)",
  abort: "var(--status-abort-border)",
};

const JIRA_CONFIG = {
  jira_url: "https://bos-semi.atlassian.net",
  project_name: "SEEM",
  issue_type: "Task",
  status: "purchasing",
};

const historyDetailState = {
  currentCases: [],
  currentDetail: null,
  currentSessionId: "",
  jiraTicketsByCase: {},
};

function qs(id) {
  return document.getElementById(id);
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

function formatDuration(seconds) {
  const safeSeconds = Number.isFinite(Number(seconds)) ? Math.max(0, Number(seconds)) : 0;
  if (safeSeconds < 60) return `${safeSeconds.toFixed(safeSeconds < 10 ? 1 : 0)}s`;
  const totalSeconds = Math.round(safeSeconds);
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const remainSeconds = totalSeconds % 60;
  if (hours > 0) return `${hours} hr ${minutes} min`;
  return `${minutes} min ${remainSeconds}s`;
}

function normalizeCaseStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  if (normalized === "PASS" || normalized === "PASSES" || normalized === "PASSED") return "PASSED";
  if (normalized === "FAILED" || normalized === "FAIL" || normalized === "ERROR") return "FAILED";
  if (
    normalized === "RUNNING"
    || normalized === "IN_PROGRESS"
    || normalized === "INPROGRESS"
    || normalized === "STARTED"
    || normalized === "EXECUTING"
    || normalized === "PROCESSING"
    || normalized === "QUEUED"
  ) return "RUNNING";
  if (normalized === "COMPLETE" || normalized === "COMPLETED") return "COMPLETE";
  if (normalized === "ABORT" || normalized === "ABORTED" || normalized === "INTERRUPTED") return "ABORTED";
  return "PENDING";
}

function getCaseStatusClass(status) {
  if (status === "PASSED") return "status-pass";
  if (status === "ABORTED") return "status-abort";
  return `status-${String(status || "").toLowerCase()}`;
}

function isFailedCase(status) {
  return status === "FAILED";
}

function getCaseTicketStorageKey(caseId, caseName) {
  const normalizedCaseId = String(caseId || "").trim();
  const normalizedCaseName = String(caseName || "").trim();
  return [normalizedCaseId, normalizedCaseName].filter(Boolean).join("::");
}

function getStoredJiraTicket(caseId, caseName) {
  const storageKey = getCaseTicketStorageKey(caseId, caseName);
  if (!storageKey) return null;
  return historyDetailState.jiraTicketsByCase[storageKey] || null;
}

function normalizeCaseTicketLinks(rawEntry) {
  if (!rawEntry || typeof rawEntry !== "object") return [];

  if (Array.isArray(rawEntry.links)) {
    return rawEntry.links
      .map((item) => ({
        issue_key: String(item?.issue_key || "").trim(),
        issue_url: String(item?.issue_url || "").trim(),
      }))
      .filter((item) => item.issue_key && item.issue_url);
  }

  // Backward compatibility with old single-ticket shape.
  const legacyIssueKey = String(rawEntry.issue_key || "").trim();
  const legacyIssueUrl = String(rawEntry.issue_url || "").trim();
  if (legacyIssueKey && legacyIssueUrl) {
    return [{ issue_key: legacyIssueKey, issue_url: legacyIssueUrl }];
  }

  return [];
}

async function loadPersistedJiraTickets(sessionId) {
  const normalizedSessionId = String(sessionId || "").trim();
  if (!normalizedSessionId) {
    historyDetailState.jiraTicketsByCase = {};
    return;
  }

  try {
    const cacheBust = Date.now();
    const response = await fetch(`/jira/tickets?session_id=${encodeURIComponent(normalizedSessionId)}&_t=${cacheBust}`, {
      cache: "no-store",
      headers: {
        "Cache-Control": "no-cache",
      },
    });
    if (response.status === 401) {
      window.location.href = "/login";
      return;
    }

    if (!response.ok) {
      throw new Error(`Failed to load Jira ticket links (${response.status})`);
    }

    const payload = await response.json();
    const tickets = payload?.tickets;
    historyDetailState.jiraTicketsByCase = tickets && typeof tickets === "object" ? tickets : {};
  } catch {
    historyDetailState.jiraTicketsByCase = {};
  }
}

function renderJiraTicketLinkCell(ticket) {
  const links = normalizeCaseTicketLinks(ticket);
  if (!links.length) return "-";

  const renderedLinks = links.map((item) => {
    return `<a class="detail-jira-link-btn" href="${escapeHtml(item.issue_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.issue_key)}</a>`;
  }).join("");

  return `<div class="detail-jira-links">${renderedLinks}</div>`;
}

function renderJiraTicketCell(status, caseId, caseName, caseIndex) {
  if (!isFailedCase(status)) return "-";

  const normalizedCaseId = String(caseId || "").trim();
  const normalizedCaseName = String(caseName || "").trim();
  return `<button class="detail-post-bug-btn" type="button" data-post-bug-case-id="${escapeHtml(normalizedCaseId)}" data-post-bug-case-name="${escapeHtml(normalizedCaseName)}" data-post-bug-case-index="${escapeHtml(caseIndex)}">POST BUG</button>`;
}

function storeJiraTicket(caseId, caseName, issueKey, issueUrl) {
  const storageKey = getCaseTicketStorageKey(caseId, caseName);
  if (!storageKey) return;

  const normalizedIssueKey = String(issueKey || "").trim();
  const normalizedIssueUrl = String(issueUrl || "").trim();
  if (!normalizedIssueKey || !normalizedIssueUrl) return;

  const existingEntry = historyDetailState.jiraTicketsByCase[storageKey];
  const links = normalizeCaseTicketLinks(existingEntry);
  const isDuplicate = links.some((item) => item.issue_key === normalizedIssueKey);
  if (!isDuplicate) {
    links.push({
      issue_key: normalizedIssueKey,
      issue_url: normalizedIssueUrl,
    });
  }

  historyDetailState.jiraTicketsByCase[storageKey] = {
    case_id: String(caseId || "").trim(),
    case_name: String(caseName || "").trim(),
    links,
  };
}

function inferFilenameFromUrl(url, fallbackName = "artifact.log") {
  const normalizedUrl = String(url || "").trim();
  if (!normalizedUrl) return fallbackName;

  try {
    const parsed = new URL(normalizedUrl, window.location.origin);
    const tail = String(parsed.pathname || "").split("/").filter(Boolean).pop();
    if (tail) return decodeURIComponent(tail);
  } catch {
    return fallbackName;
  }

  return fallbackName;
}

function inferFilenameFromResponse(response, fallbackName = "artifact.log") {
  const disposition = String(response.headers.get("content-disposition") || "").trim();
  const utf8Name = /filename\*=UTF-8''([^;]+)/i.exec(disposition)?.[1];
  if (utf8Name) {
    try {
      return decodeURIComponent(utf8Name);
    } catch {
      return utf8Name;
    }
  }

  const plainName = /filename="?([^";]+)"?/i.exec(disposition)?.[1];
  if (plainName) return plainName;
  return fallbackName;
}

function normalizeArtifactPathToUrl(pathValue) {
  const raw = String(pathValue || "").trim();
  if (!raw) return "";
  if (/^https?:\/\//i.test(raw)) return raw;
  if (raw.startsWith("/")) return raw;
  return `/${raw.replace(/^\.\/?/, "")}`;
}

function isLikelyArtifactPath(lineValue) {
  const value = String(lineValue || "").trim();
  if (!value) return false;
  if (/^logs\s+for\s+/i.test(value)) return false;
  if (/^https?:\/\//i.test(value)) return true;
  if (!value.includes("/")) return false;
  return /\.[a-z0-9]{2,8}(\?.*)?$/i.test(value);
}

function extractArtifactPathsFromString(value) {
  const text = String(value || "").trim();
  if (!text) return [];

  const lines = text.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
  console.log("[EXTRACT PATHS] Input text length:", text.length, "Lines:", lines.length);
  console.log("[EXTRACT PATHS] Sample lines:", lines.slice(0, 3));
  
  const candidates = lines.filter(isLikelyArtifactPath);
  console.log("[EXTRACT PATHS] Found candidate paths:", candidates.length);
  console.log("[EXTRACT PATHS] Candidates:", candidates);
  
  if (candidates.length > 0) return candidates;

  return isLikelyArtifactPath(text) ? [text] : [];
}

function normalizeCaseArtifactEntries(caseItem = {}) {
  console.log("[NORMALIZE ENTRIES] Processing case item");
  const artifacts = caseItem?.artifacts;
  console.log("[NORMALIZE ENTRIES] Artifacts value type:", typeof artifacts, "is null/undefined:", !artifacts);
  
  if (!artifacts) {
    console.log("[NORMALIZE ENTRIES] No artifacts found, returning empty");
    return [];
  }

  console.log("[NORMALIZE ENTRIES] Artifacts content:", artifacts);

  const entries = [];

  function pushEntry(url, filename, contentType) {
    const normalizedUrl = normalizeArtifactPathToUrl(url);
    console.log("[PUSH ENTRY] Input URL:", url, "Normalized:", normalizedUrl);
    if (!normalizedUrl) return;
    entries.push({
      url: normalizedUrl,
      filename,
      contentType: String(contentType || "application/octet-stream").trim() || "application/octet-stream",
    });
  }

  function appendFromValue(value, key = "artifact") {
    console.log("[APPEND VALUE] Type:", typeof value, "Key:", key);
    if (typeof value === "string") {
      const paths = extractArtifactPathsFromString(value);
      console.log("[APPEND VALUE] Extracted paths:", paths.length);
      paths.forEach((itemPath) => {
        pushEntry(itemPath, inferFilenameFromUrl(itemPath, `${key || "artifact"}.log`), "application/octet-stream");
      });
      return;
    }

    if (Array.isArray(value)) {
      console.log("[APPEND VALUE] Array with length:", value.length);
      value.forEach((item, index) => {
        appendFromValue(item, `${key}_${index + 1}`);
      });
      return;
    }

    if (!value || typeof value !== "object") {
      console.log('[APPEND VALUE] Skipping non-object/null value');
      return;
    }
    
    const url = resolveArtifactUrl(value);
    console.log('[APPEND VALUE] Resolved URL from object:', url);
    if (url) {
      const filename = String(value?.filename || value?.name || key || "artifact").trim() || "artifact";
      pushEntry(url, filename, value?.content_type || value?.mime_type || "application/octet-stream");
      return;
    }

    // Some payloads may nest artifact paths under arbitrary keys.
    console.log('[APPEND VALUE] No URL found, exploring object keys');
    Object.entries(value).forEach(([subKey, subValue]) => {
      appendFromValue(subValue, subKey || key);
    });
  }

  if (typeof artifacts === "string" || Array.isArray(artifacts)) {
    console.log("[NORMALIZE ENTRIES] Processing string or array artifacts");
    appendFromValue(artifacts, "artifact");
  } else if (typeof artifacts === "object") {
    console.log("[NORMALIZE ENTRIES] Processing object artifacts with keys:", Object.keys(artifacts));
    Object.entries(artifacts).forEach(([key, value]) => {
      appendFromValue(value, key);
    });
  }


  return entries;
}

async function downloadArtifactsAsFiles(entries = []) {
  const files = [];
  let failedCount = 0;

  console.log("[DOWNLOAD ARTIFACTS] Total entries to download:", entries.length);

  for (const entry of entries) {
    const artifactUrl = String(entry?.url || "").trim();
    if (!artifactUrl) {
      console.log("[DOWNLOAD ARTIFACTS] Skipping entry with empty URL");
      continue;
    }

    try {
      console.log("[DOWNLOAD ARTIFACTS] Fetching:", artifactUrl);
      const response = await fetch(artifactUrl, { method: "GET" });
      console.log("[DOWNLOAD ARTIFACTS] Response status:", response.status, "ok:", response.ok);
      
      if (!response.ok) {
        console.log("[DOWNLOAD ARTIFACTS] Failed fetch status:", response.status);
        failedCount += 1;
        continue;
      }

      const blob = await response.blob();
      console.log("[DOWNLOAD ARTIFACTS] Blob size:", blob.size, "type:", blob.type);
      
      const fallbackFilename = inferFilenameFromUrl(artifactUrl, entry?.filename || "artifact.log");
      const filename = inferFilenameFromResponse(response, fallbackFilename);
      const type = blob.type || String(entry?.contentType || "application/octet-stream").trim() || "application/octet-stream";
      
      console.log("[DOWNLOAD ARTIFACTS] Created file:", filename, "size:", blob.size);
      files.push(new File([blob], filename, { type }));
    } catch (error) {
      console.error("[DOWNLOAD ARTIFACTS] Error fetching/processing:", artifactUrl, error);
      failedCount += 1;
    }
  }

  console.log("[DOWNLOAD ARTIFACTS] Done. Downloaded:", files.length, "Failed:", failedCount);
  return { files, failedCount };
}

function renderJiraAttachmentList(modal) {
  const list = modal?.querySelector("#jiraAttachmentList");
  if (!list) return;

  const files = Array.isArray(modal.__jiraAttachments) ? modal.__jiraAttachments : [];
  if (!files.length) {
    list.innerHTML = '<div class="jira-attachment-empty">No log file attached.</div>';
    return;
  }

  list.innerHTML = files.map((file, index) => {
    const name = String(file?.name || `attachment_${index + 1}`).trim();
    const sizeKb = `${(Number(file?.size || 0) / 1024).toFixed(1)} KB`;
    return `
      <div class="jira-attachment-item">
        <div class="jira-attachment-meta">
          <div class="jira-attachment-name" title="${escapeHtml(name)}">${escapeHtml(name)}</div>
          <div class="jira-attachment-size">${escapeHtml(sizeKb)}</div>
        </div>
        <button type="button" class="jira-attachment-remove" data-remove-jira-attachment="${index}" aria-label="Remove attachment">×</button>
      </div>
    `;
  }).join("");
}

function setJiraAttachmentHint(modal, failedCount = 0) {
  const hint = modal?.querySelector("#jiraAttachmentHint");
  if (!hint) return;

  const files = Array.isArray(modal.__jiraAttachments) ? modal.__jiraAttachments : [];
  const text = files.length
    ? `${files.length} file(s) attached from selected test case.`
    : "No log file attached from selected test case.";

  if (failedCount > 0) {
    hint.textContent = `${text} ${failedCount} file(s) could not be downloaded.`;
    hint.classList.add("is-warning");
    return;
  }

  hint.textContent = text;
  hint.classList.remove("is-warning");
}

function setJiraModalAttachments(modal, files = [], failedCount = 0) {
  if (!modal) return;
  modal.__jiraAttachments = Array.isArray(files) ? files.slice() : [];
  renderJiraAttachmentList(modal);
  setJiraAttachmentHint(modal, failedCount);
}

function openJiraFileBugModal(options = {}) {
  let modal = qs("jiraFileBugModal");
  if (!modal) {
    modal = document.createElement("div");
    modal.id = "jiraFileBugModal";
    modal.className = "jira-file-bug-modal";
    modal.innerHTML = `
      <div class="jira-modal-overlay"></div>
      <div class="jira-modal-content">
        <div class="jira-modal-header">
          <h2>File a Bug in Jira</h2>
          <button class="jira-modal-close" type="button">×</button>
        </div>
        <form id="jiraFileBugForm" class="jira-file-bug-form">
          <div class="form-group">
            <label for="jiraEmail">Email <span class="required">*</span></label>
            <input type="email" id="jiraEmail" name="email" required placeholder="your@email.com" />
          </div>
          <div class="form-group">
            <label for="jiraSummary">Summary <span class="required">*</span></label>
            <input type="text" id="jiraSummary" name="summary" required placeholder="Brief description of the bug" />
          </div>
          <div class="form-group">
            <label for="jiraDescription">Description</label>
            <textarea id="jiraDescription" name="description" placeholder="Detailed description of the bug" rows="4"></textarea>
          </div>
          <div class="form-group form-group-readonly">
            <label>Issue Type</label>
            <input type="text" value="Task" disabled />
          </div>
          <div class="form-group form-group-readonly">
            <label>Project</label>\n            <input type="text" value="${JIRA_CONFIG.project_name}" disabled />
          </div>
          <div class="form-actions">
            <button type="submit" class="btn-submit">File Bug</button>
            <button type="button" class="btn-cancel">Cancel</button>
          </div>
        </form>
      </div>
    `;
    document.body.appendChild(modal);
    
    const closeBtn = modal.querySelector(".jira-modal-close");
    const cancelBtn = modal.querySelector(".btn-cancel");
    const overlay = modal.querySelector(".jira-modal-overlay");
    const form = modal.querySelector("#jiraFileBugForm");
    const submitBtn = modal.querySelector(".btn-submit");

    const closeModal = () => {
      modal.classList.remove("show");
    };

    closeBtn?.addEventListener("click", closeModal);
    cancelBtn?.addEventListener("click", closeModal);
    overlay?.addEventListener("click", closeModal);

    form?.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (submitBtn.disabled) return;
      submitBtn.disabled = true;

      try {
        const apiToken = String(modal.__jiraToken || "").trim();
        if (!apiToken) {
          window.alert("API Token not found in account settings. Please update it in Account settings.");
          submitBtn.disabled = false;
          return;
        }

        const formData = new FormData(form);
        const payload = new FormData();
        const mappedPayload = {
          email: String(formData.get("email") || "").trim(),
          api_token: apiToken,
          jira_url: JIRA_CONFIG.jira_url,
          project_name: JIRA_CONFIG.project_name,
          summary: String(formData.get("summary") || "").trim(),
          description: String(formData.get("description") || "").trim(),
          issue_type: JIRA_CONFIG.issue_type,
          status: JIRA_CONFIG.status,
          session_id: String(options?.sessionId || historyDetailState.currentSessionId || "").trim(),
          case_id: String(options?.caseId || "").trim(),
          case_name: String(options?.caseName || "").trim(),
        };

        payload.append("email", mappedPayload.email);
        payload.append("api_token", mappedPayload.api_token);
        payload.append("jira_url", mappedPayload.jira_url);
        payload.append("project_name", mappedPayload.project_name);
        payload.append("summary", mappedPayload.summary);
        payload.append("description", mappedPayload.description);
        payload.append("issue_type", mappedPayload.issue_type);
        payload.append("status", mappedPayload.status);
        payload.append("session_id", mappedPayload.session_id);
        payload.append("case_id", mappedPayload.case_id);
        payload.append("case_name", mappedPayload.case_name);

        const files = Array.isArray(modal.__jiraAttachments) ? modal.__jiraAttachments : [];
        files.forEach((file) => {
          payload.append("attachments", file, file.name);
        });

        if (!mappedPayload.email || !mappedPayload.summary) {
          window.alert("Please fill in all required fields (Email and Summary)");
          submitBtn.disabled = false;
          return;
        }

        const res = await fetch("/jira/file-bug", {
          method: "POST",
          body: payload,
        });

        if (!res.ok) {
          let errorDetail = "";
          const rawBody = await res.text();
          try {
            const errorData = JSON.parse(rawBody);
            errorDetail = normalizeJiraErrorMessage(errorData?.detail || errorData?.message || rawBody);
          } catch {
            errorDetail = normalizeJiraErrorMessage(rawBody);
          }
          throw new Error(errorDetail || `HTTP ${res.status}`);
        }

        const result = await res.json();
        const issueKey = String(result?.issue_key || "").trim();
        const issueUrl = String(result?.issue_url || "").trim();
        if (result?.ticket_persisted !== false) {
          storeJiraTicket(options?.caseId, options?.caseName, issueKey, issueUrl);
          if (historyDetailState.currentDetail) {
            renderResults(historyDetailState.currentDetail);
          }
        }
        closeModal();
        form.reset();
        modal.__jiraAttachments = [];
        const attached = Number(result?.attachments_uploaded || 0);
        const failed = Number(result?.attachments_failed || 0);
        const attachmentSummary = attached > 0 ? `\\nAttachments uploaded: ${attached}` : "";
        const failedSummary = failed > 0 ? `\\nAttachment upload failed: ${failed}` : "";
        const persistenceWarning = result?.ticket_persisted === false && result?.persistence_error
          ? `\nWarning: ${String(result.persistence_error).trim()}`
          : "";
        window.alert(`Bug filed successfully!\nIssue: ${result.issue_key}\nURL: ${result.issue_url}${attachmentSummary}${failedSummary}${persistenceWarning}`);
      } catch (error) {
        console.error(error);
        window.alert(`Failed to file bug: ${error?.message || "Unknown error"}`);
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  setJiraModalAttachments(modal, options?.attachments || [], Number(options?.failedCount || 0));
  modal.classList.add("show");

  const tokenValue = String(options?.jiraToken || "").trim();
  modal.__jiraToken = tokenValue;
}

function normalizeJiraErrorMessage(rawValue) {
  const rawText = String(rawValue || "").trim();
  if (!rawText) return "";

  try {
    const payload = JSON.parse(rawText);
    const parts = [];

    if (Array.isArray(payload?.errorMessages)) {
      payload.errorMessages.forEach((item) => {
        const value = String(item || "").trim();
        if (value) parts.push(value);
      });
    }

    if (payload?.errors && typeof payload.errors === "object") {
      Object.entries(payload.errors).forEach(([field, message]) => {
        const normalizedMessage = String(message || "").trim();
        if (!normalizedMessage) return;
        const normalizedField = String(field || "").trim();
        parts.push(normalizedField ? `${normalizedField}: ${normalizedMessage}` : normalizedMessage);
      });
    }

    if (parts.length > 0) return parts.join("\n");
  } catch {
    // Keep the original text when the server already returned a readable message.
  }

  return rawText;
}

function bindJiraTicketActions() {
  const body = qs("detailResultsBody");
  if (!body) return;

  body.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-post-bug-case-id]");
    if (!button) return;

    const caseId = String(button.dataset.postBugCaseId || "").trim();
    const caseName = String(button.dataset.postBugCaseName || "").trim();
    const caseIndex = Number(button.dataset.postBugCaseIndex);
    const selectedCase = Number.isFinite(caseIndex) ? historyDetailState.currentCases[caseIndex] : null;

    button.disabled = true;
    try {
      console.log("[POST BUG DEBUG] Case index:", caseIndex);
      console.log("[POST BUG DEBUG] Selected case:", selectedCase);
      console.log("[POST BUG DEBUG] Case artifacts structure:", selectedCase?.artifacts);
      
      const artifactEntries = normalizeCaseArtifactEntries(selectedCase || {});
      console.log("[POST BUG DEBUG] Extracted artifact entries:", artifactEntries);
      
      const { files, failedCount } = await downloadArtifactsAsFiles(artifactEntries);
      console.log("[POST BUG DEBUG] Downloaded files:", files.length, "Failed:", failedCount);
      
      // Fetch current user to get Jira token
      const currentUser = typeof fetchCurrentUser === "function" ? await fetchCurrentUser().catch(() => null) : null;
      const jiraToken = String(currentUser?.jira_token || "").trim();
      
      openJiraFileBugModal({
        caseId,
        caseName,
        sessionId: historyDetailState.currentSessionId,
        attachments: files,
        failedCount,
        jiraToken,
      });
    } catch (error) {
      console.error("[POST BUG ERROR]", error);
      window.alert(`Error loading logs: ${error?.message || "Unknown error"}`);
    } finally {
      button.disabled = false;
    }
  });
}

function normalizeRunStatus(status) {
  const normalized = String(status || "").trim().toUpperCase();
  if (normalized === "RUNNING") return "RUNNING";
  if (normalized === "ABORT" || normalized === "ABORTED" || normalized === "CANCELLED" || normalized === "INTERRUPTED") return "ABORT";
  if (normalized === "COMPLETE" || normalized === "COMPLETED") return "COMPLETE";
  return normalized || "-";
}

function isRunFinished(detail) {
  const summary = detail?.summary || {};
  const session = detail?.session || {};
  const runStatus = normalizeRunStatus(summary.session_status || session.status || "");
  return runStatus === "COMPLETE" || runStatus === "ABORT";
}

function resolveArtifactUrl(artifact = {}) {
  const directUrl = String(
    artifact?.url
    || artifact?.http_url
    || artifact?.download_url
    || artifact?.artifact_url
    || ""
  ).trim();
  if (directUrl) return directUrl;

  const pathUrl = String(
    artifact?.path
    || artifact?.http_path
    || artifact?.download_path
    || ""
  ).trim();
  if (pathUrl) {
    if (/^https?:\/\//i.test(pathUrl)) return pathUrl;
    if (pathUrl.startsWith("/")) return pathUrl;
    return `/${pathUrl}`;
  }

  const fileId = String(artifact?.file_id || artifact?.id || "").trim();
  if (!fileId) return "";
  return `/api/v1/result-manager/artifact/download/${encodeURIComponent(fileId)}`;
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

function normalizeSelectedCases(rawCases) {
  if (Array.isArray(rawCases)) return rawCases;
  if (!rawCases || typeof rawCases !== "object") return [];

  return Object.entries(rawCases).map(([tcId, value]) => {
    const item = value && typeof value === "object" ? value : {};
    const lifecycleStatus = [item.status, item.execution_status, item.case_status, item.state]
      .map((entry) => String(entry ?? "").trim())
      .find(Boolean) || "";
    const normalizedLifecycle = normalizeCaseStatus(lifecycleStatus);
    const resultStatus = [item.result, item.test_result]
      .map((entry) => String(entry ?? "").trim())
      .find(Boolean) || "";
    const normalizedResult = normalizeCaseStatus(resultStatus);

    let status = lifecycleStatus || resultStatus || "PENDING";
    if (normalizedLifecycle === "COMPLETE") {
      if (normalizedResult === "PASSED" || normalizedResult === "FAILED" || normalizedResult === "ABORTED") {
        status = resultStatus;
      } else {
        status = lifecycleStatus || "COMPLETE";
      }
    } else if (normalizedLifecycle === "RUNNING" || normalizedLifecycle === "PENDING") {
      status = lifecycleStatus;
    } else if (normalizedResult === "PASSED" || normalizedResult === "FAILED" || normalizedResult === "ABORTED") {
      status = resultStatus;
    }

    return {
      ...item,
      tc_id: item.tc_id || item.test_case_id || item.id || tcId,
      status,
      artifacts: item.artifacts || {},
    };
  });
}

function parseDurationSeconds(value) {
  const numeric = Number(value);
  return Number.isFinite(numeric) ? Math.max(0, numeric) : 0;
}

function getTotalCasesDurationSeconds(summary) {
  const cases = normalizeSelectedCases(summary?.selected_test_cases);
  return cases.reduce((total, item) => total + parseDurationSeconds(item?.duration), 0);
}

function renderTrendCircle(circle, counts) {
  const pass = counts.pass || 0;
  const fail = counts.fail || 0;
  const running = counts.running || 0;
  const pending = counts.pending || 0;
  const abort = counts.abort || 0;
  const total = pass + fail + running + pending + abort;

  qs("detailTrendTotal").textContent = String(total);

  if (!total) {
    circle.style.background = "conic-gradient(#d9e2ec 0deg 360deg)";
    return;
  }

  const passDeg = (pass / total) * 360;
  const failDeg = passDeg + (fail / total) * 360;
  const runningDeg = failDeg + (running / total) * 360;
  const pendingDeg = runningDeg + (pending / total) * 360;
  const abortDeg = pendingDeg + (abort / total) * 360;

  circle.style.background = `conic-gradient(
    ${STATUS_COLORS.pass} 0deg ${passDeg}deg,
    ${STATUS_COLORS.fail} ${passDeg}deg ${failDeg}deg,
    ${STATUS_COLORS.running} ${failDeg}deg ${runningDeg}deg,
    ${STATUS_COLORS.pending} ${runningDeg}deg ${pendingDeg}deg,
    ${STATUS_COLORS.abort} ${pendingDeg}deg ${abortDeg}deg,
    #d9e2ec ${abortDeg}deg 360deg
  )`;
}

function renderTrendLegend(counts) {
  const legend = qs("detailTrendLegend");
  if (!legend) return;
  const items = [
    ["PASSED", counts.pass, "var(--status-pass-border)"],
    ["FAILED", counts.fail, "var(--status-failed-border)"],
    ["RUNNING", counts.running, "var(--status-running-border)"],
    ["PENDING", counts.pending, "var(--status-pending-border)"],
    ["ABORTED", counts.abort, "var(--status-abort-border)"],
  ];
  legend.innerHTML = items.map(([label, value, color]) => `
    <div class="detail-legend-item">
      <span class="detail-legend-dot" style="background:${color};"></span>
      <span>${escapeHtml(label)} (${escapeHtml(value)})</span>
    </div>
  `).join("");
}

function renderSummary(session, summary, currentUser) {
  const list = qs("detailSummaryList");
  const totalDurationSeconds = getTotalCasesDurationSeconds(summary);
  const dateValue = session?.created_at || session?.start_time || session?.started_at
    || session?.saved_at || summary?.saved_at;
  const userValue = currentUser?.username
    || summary?.user || summary?.created_by || session?.user || session?.created_by || "-";
  const items = [
    ["Board", summary?.board_config || session?.board || "-"],
    ["Host", summary?.host?.name || summary?.host || session?.host || "-"],
    ["Date", formatDate(dateValue)],
    ["Status", normalizeRunStatus(summary?.session_status || session?.status || "-")],
    ["User", userValue],
    ["Duration", formatDuration(totalDurationSeconds)],
  ];

  list.innerHTML = items.map(([label, value]) => `
    <div class="detail-summary-item">
      <div class="detail-summary-label">${escapeHtml(label)}</div>
      <div class="detail-summary-value">${escapeHtml(value)}</div>
    </div>
  `).join("");
}

function findRepositoryEntries(detail) {
  const candidates = [
    detail?.summary?.repositories,
    detail?.summary?.repos,
    detail?.summary?.source_revisions,
    detail?.session?.repositories,
    detail?.session?.repos,
  ];
  return candidates.find((item) => Array.isArray(item) && item.length) || [];
}

function renderSources(detail) {
  const container = qs("detailSourceList");
  const repos = findRepositoryEntries(detail);
  const description = detail?.summary?.test_description || detail?.session?.description || "";
  const startedBy = detail?.summary?.created_by || detail?.summary?.user || detail?.session?.created_by || detail?.session?.user || "timer";

  const cards = [];
  if (description) {
    cards.push(`
      <div class="detail-source-item">
        <div class="detail-source-label">Description</div>
        <div class="detail-source-value">${escapeHtml(description)}</div>
      </div>
    `);
  }

  cards.push(`
    <div class="detail-source-item">
      <div class="detail-source-label">Started By</div>
      <div class="detail-source-value">${escapeHtml(startedBy)}</div>
    </div>
  `);

  if (repos.length) {
    repos.forEach((repo) => {
      cards.push(`
        <div class="detail-source-item">
          <div class="detail-source-label">${escapeHtml(repo.name || repo.repo || "Repository")}</div>
          <div class="detail-source-value">${escapeHtml(repo.branch || repo.ref || "-")} @ ${escapeHtml(repo.commit || repo.sha || repo.revision || "-")}</div>
        </div>
      `);
    });
  }

  if (!cards.length) {
    cards.push('<div class="detail-empty">No source metadata available.</div>');
  }

  container.innerHTML = cards.join("");
}

function collectArtifacts(detail) {
  if (!isRunFinished(detail)) {
    return [];
  }

  const entries = [];
  const seen = new Set();

  function pushEntry({ label, url = "", key = "", meta = "" }) {
    const dedupKey = key || url || label;
    if (!dedupKey || seen.has(dedupKey)) return;
    seen.add(dedupKey);
    entries.push({ label, url, meta });
  }

  const summary = detail?.summary || {};
  if (typeof summary.log_html === "string") {
    pushEntry({ label: "HTML Log", url: summary.log_html, key: summary.log_html });
  } else if (summary.log_html?.url) {
    pushEntry({ label: "HTML Log", url: summary.log_html.url, key: summary.log_html.url });
  }

  const runArtifacts = Array.isArray(summary.artifacts)
    ? summary.artifacts
    : (Array.isArray(detail?.session?.artifacts) ? detail.session.artifacts : []);

  runArtifacts.forEach((artifact, index) => {
    const filename = String(artifact?.filename || artifact?.name || `Artifact ${index + 1}`).trim();
    const contentType = String(artifact?.content_type || artifact?.mime_type || "").trim();
    const size = Number.isFinite(Number(artifact?.size)) ? `${Number(artifact.size)} bytes` : "";
    const uploadedAt = artifact?.uploaded_at ? formatDate(artifact.uploaded_at) : "";
    const meta = [contentType, size, uploadedAt].filter(Boolean).join(" | ");
    const downloadUrl = resolveArtifactUrl(artifact);
    const dedupKey = String(artifact?.file_id || artifact?.id || "").trim() || downloadUrl || filename;

    pushEntry({
      label: filename || `Artifact ${index + 1}`,
      url: downloadUrl,
      key: dedupKey,
      meta,
    });
  });

  const cases = normalizeSelectedCases(summary.selected_test_cases);
  cases.forEach((item) => {
    const labelBase = [item?.tc_id, item?.nodeid].filter(Boolean).join(" / ") || "Artifact";
    if (item?.artifacts && typeof item.artifacts === "object") {
      Object.entries(item.artifacts).forEach(([key, value]) => {
        if (value?.url) {
          pushEntry({
            label: `${labelBase} / ${key}`,
            url: value.url,
            key: value.url,
          });
        } else if (typeof value === "string") {
          pushEntry({
            label: `${labelBase} / ${key}`,
            url: value,
            key: value,
          });
        }
      });
    }
  });

  return entries;
}

function renderArtifacts(detail) {
  const container = qs("detailArtifacts");
  if (!isRunFinished(detail)) {
    container.innerHTML = '<div class="detail-empty">Artifacts will be available after the test run is completed.</div>';
    return;
  }

  const artifacts = collectArtifacts(detail);
  if (!artifacts.length) {
    container.innerHTML = '<div class="detail-empty">No build artifacts available.</div>';
    return;
  }

  container.innerHTML = artifacts.map((item) => `
    <div class="detail-artifact-item">
      <div>
        <div class="detail-source-label">Artifact</div>
        <div class="detail-source-value">${escapeHtml(item.label)}</div>
        ${item.meta ? `<div class="detail-source-label">${escapeHtml(item.meta)}</div>` : ""}
      </div>
      ${item.url
    ? `<a class="detail-artifact-link" href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">view</a>`
    : '<span class="detail-artifact-link" style="opacity:.6;pointer-events:none;">stored</span>'}
    </div>
  `).join("");
}

function renderResults(detail) {
  const body = qs("detailResultsBody");
  const summary = detail?.summary || {};
  const cases = normalizeSelectedCases(summary.selected_test_cases);
  historyDetailState.currentCases = cases;
  const counts = summarizeStatuses(cases);
  const failures = counts.fail + counts.abort;
  qs("detailResultsSummary").textContent = `Test Result (${failures} failures)`;

  if (!cases.length) {
    body.innerHTML = '<tr><td colspan="6" class="detail-empty">No detailed test case results available.</td></tr>';
    return counts;
  }

  body.innerHTML = cases.map((item, index) => {
    const status = normalizeCaseStatus(item?.status);
    const statusClass = getCaseStatusClass(status);
    const caseId = String(item?.tc_id || item?.test_case_id || item?.id || "").trim();
    const name = [caseId, String(item?.nodeid || "").trim()].filter(Boolean).join(" / ") || "-";
    const duration = formatDuration(item?.duration || 0);
    const jiraCell = renderJiraTicketCell(status, caseId, name, index);
    const jiraLinkCell = renderJiraTicketLinkCell(getStoredJiraTicket(caseId, name));
    return `
      <tr>
        <td>${index + 1}</td>
        <td>${escapeHtml(name)}</td>
        <td><span class="detail-status-chip ${statusClass}">${escapeHtml(status)}</span></td>
        <td>${escapeHtml(duration)}</td>
        <td>${jiraCell}</td>
        <td>${jiraLinkCell}</td>
      </tr>
    `;
  }).join("");

  return counts;
}

function setHeader(detail, counts) {
  const session = detail?.session || {};
  const summary = detail?.summary || {};
  const title = summary.test_run_name || session.test_run_name || session.session_id || "History Detail";
  const status = normalizeRunStatus(summary.session_status || session.status || "-");
  const statusEl = qs("detailStatus");

  document.title = `${title} | History Detail`;
  qs("detailTitle").textContent = title;
  statusEl.textContent = status;
  statusEl.classList.remove("is-running", "is-failed", "is-passed", "is-aborted");
  if (status === "RUNNING") statusEl.classList.add("is-running");
  else if (status === "COMPLETE") statusEl.classList.add("is-passed");
  else if (status === "ABORT" || counts.abort > 0) statusEl.classList.add("is-aborted");
}

async function fetchDetail(sessionId) {
  const runs = await rmApi.rm_list_test_runs();
  const selected = (Array.isArray(runs) ? runs : []).find(
    (item) => String(item?.session_id || item?.id || "") === String(sessionId)
  );
  if (!selected) throw new Error("Session not found");
  
  console.log("[FETCH DETAIL] Raw selected data:", selected);
  if (selected?.selected_test_cases && Array.isArray(selected.selected_test_cases)) {
    console.log("[FETCH DETAIL] First test case:", selected.selected_test_cases[0]);
  } else if (selected?.selected_test_cases && typeof selected.selected_test_cases === "object") {
    const keys = Object.keys(selected.selected_test_cases);
    console.log("[FETCH DETAIL] First test case key:", keys[0]);
    console.log("[FETCH DETAIL] First test case value:", selected.selected_test_cases[keys[0]]);
  }
  
  return {
    session: selected,
    summary: selected,
  };
}

async function init() {
  const sessionId = new URLSearchParams(window.location.search).get("sessionId");
  if (!sessionId) {
    qs("detailTitle").textContent = "Missing session id";
    return;
  }

  historyDetailState.currentSessionId = String(sessionId || "").trim();

  try {
    const [detail, currentUser] = await Promise.all([
      fetchDetail(sessionId),
      typeof fetchCurrentUser === "function" ? fetchCurrentUser().catch(() => null) : Promise.resolve(null),
    ]);
    await loadPersistedJiraTickets(historyDetailState.currentSessionId);
    historyDetailState.currentDetail = detail;
    const counts = renderResults(detail);
    bindJiraTicketActions();
    setHeader(detail, counts);
    renderSummary(detail.session, detail.summary, currentUser);
    renderSources(detail);
    renderArtifacts(detail);
    renderTrendCircle(qs("detailTrendCircle"), counts);
    renderTrendLegend(counts);
  } catch (error) {
    console.error(error);
    qs("detailTitle").textContent = "Failed to load history detail";
  }
}

init();