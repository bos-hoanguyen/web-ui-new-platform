import {
  getComponentFeaturesWithSignal,
  getFeatureTestCasesWithSignal,
  getTestSetItemsWithSignal,
  getTestSets,
  getTestComponentsWithSignal,
  getTestCasesLoadAllStatusWithSignal,
  saveSelectedTestCaseIds,
} from "./api.js?v=20260324-1";
import { getSelectedDevices } from "./devices.js?v=20260318-1";
import {
  addRunningCaseEntry,
  setRunDateId,
  showRunHistoryPage,
  showSelectedCasesPage,
  updateSelectedCasesPreview,
} from "./runningtestCases.js?v=20260327-12";
import { registerPendingResultsManagerRun, updatePendingRunDateId } from "./resultsManagerSync.js?v=20260327-11";

const $ = (id) => document.getElementById(id);

const selectedCases = new Map();
const selectedCaseSources = new Map();
let cachedSets = [];
let cachedComponents = [];
const cachedItemsBySet = new Map();
const cachedFeaturesByComponent = new Map();
const cachedItemsByFeature = new Map();
const automationStatusById = new Map();

let rootLoadController = null;
let setLoadController = null;
let componentLoadController = null;
let automationStatusLoadPromise = null;
let automationStatusLoaded = false;

let selectedTestSetId = null;
let selectedTestSetName = "";
let selectedComponentId = null;
let selectedComponentName = "";
let selectedFeatureId = null;
let selectedFeatureName = "";
let selectedTestDisplayName = "";
let selectMode = "root";
let rootOptionsLoaded = false;
let currentRowsSource = "none";
let activeSelectionSource = "none";
let isPersistingRun = false;

function normalizeTextOrNull(value) {
  const text = String(value ?? "").trim();
  return text || null;
}

function normalizeTestSetName(value) {
  const text = normalizeTextOrNull(value);
  if (!text) return null;
  return text.replace(/^\[[^\]]+\]\s*/, "").trim() || null;
}

function getSelectedTestSetMetadata() {
  const selectedId = selectedTestSetId;
  const selectedName = normalizeTestSetName(selectedTestSetName);
  const hasValidSet = activeSelectionSource === "set" && selectedId !== null && selectedName;
  if (!hasValidSet) {
    return {
      testSetId: null,
      testSetName: null,
    };
  }

  return {
    testSetId: selectedId,
    testSetName: selectedName,
  };
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function pickValue(item, keys, fallback = "-") {
  for (const key of keys) {
    const val = item?.[key];
    if (val !== undefined && val !== null && val !== "") {
      if (Array.isArray(val)) {
        return val.length ? val.join(", ") : fallback;
      }
      if (typeof val === "object") {
        if (val.name) return val.name;
        if (val.title) return val.title;
        continue;
      }
      return String(val);
    }
  }
  return fallback;
}

function extractItems(payload) {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.items)) return payload.items;
  if (Array.isArray(payload?.itemRefs)) return payload.itemRefs;
  if (Array.isArray(payload?.trackerItems)) return payload.trackerItems;
  if (Array.isArray(payload?.testCases)) return payload.testCases;
  if (Array.isArray(payload?.test_cases)) return payload.test_cases;
  if (Array.isArray(payload?.data)) return payload.data;
  if (Array.isArray(payload?.results)) return payload.results;
  return [];
}

function extractAutomationStatus(item) {
  const direct = pickValue(item, ["automation_status", "automationStatus"], "");
  if (direct && direct !== "-") return direct;

  const customFields = Array.isArray(item?.customFields) ? item.customFields : [];
  for (const field of customFields) {
    if (field?.name !== "Automation Status") continue;
    const values = Array.isArray(field?.values) ? field.values : [];
    if (!values.length) return "-";
    const firstValue = values[0];
    if (typeof firstValue === "string") return firstValue;
    if (firstValue && typeof firstValue === "object" && firstValue.name) return String(firstValue.name);
  }

  const status = item?.status;
  if (typeof status === "string" && status.trim()) return status;
  if (status && typeof status === "object" && status.name) return String(status.name);
  return "-";
}

function toOptionInfo(item, index, fallbackPrefix = "Option") {
  const optionId = pickValue(item, ["id", "itemId", "trackerItemId", "testSetId", "test_set_id", "trackerId"], `${index}`);
  const optionName = pickValue(item, ["name", "title", "label"], `${fallbackPrefix} ${index + 1}`);
  const key = String(optionId);

  return {
    key,
    name: optionName,
  };
}

function toNumericId(value) {
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

function renderRootOptions() {
  const select = $("testSetSelect");
  if (!select) return;

  const testSetOptions = cachedSets
    .map(
      (setInfo) =>
        `<option value="set:${escapeHtml(setInfo.key)}">${escapeHtml(setInfo.name)}</option>`
    )
    .join("");

  const componentOptions = cachedComponents
    .map(
      (componentInfo) =>
        `<option value="component:${escapeHtml(componentInfo.key)}">${escapeHtml(componentInfo.name)}</option>`
    )
    .join("");

  const currentLabel = selectedTestDisplayName || "Please choose test...";
  select.innerHTML = `
    <option value="" selected>${escapeHtml(currentLabel)}</option>
    <optgroup label="Test Set">${testSetOptions}</optgroup>
    <optgroup label="Test Component">${componentOptions}</optgroup>
  `;
  selectMode = "root";
}

function renderFeatureOptions(features) {
  const select = $("testSetSelect");
  if (!select) return;

  const options = features
    .map(
      (featureInfo) =>
        `<option value="feature:${escapeHtml(featureInfo.key)}">${escapeHtml(featureInfo.name)}</option>`
    )
    .join("");

  select.innerHTML = `
    <option value="" selected>Please choose test feature...</option>
    ${options}
  `;

  selectMode = "feature";
}

function openSelectPicker(select) {
  if (!select) return;
  select.focus();
  if (typeof select.showPicker === "function") {
    try {
      select.showPicker();
    } catch (error) {
      console.error(error);
    }
  }
}

function getAutomationStatusById(id) {
  const key = String(id ?? "");
  return automationStatusById.get(key) || "-";
}

function applyAutomationStatus(rows) {
  return rows.map((item) => {
    const id = pickValue(item, ["id", "itemId", "trackerItemId"], "");
    const statusFromItem = extractAutomationStatus(item);
    const status = statusFromItem && statusFromItem !== "-" ? statusFromItem : getAutomationStatusById(id);
    return {
      ...item,
      automation_status: status || "-",
    };
  });
}

async function ensureAutomationStatusCache() {
  if (automationStatusLoaded) return;
  if (automationStatusLoadPromise) {
    await automationStatusLoadPromise;
    return;
  }

  automationStatusLoadPromise = (async () => {
    const controller = new AbortController();
    const data = await getTestCasesLoadAllStatusWithSignal(controller.signal);
    const rows = extractItems(data);

    rows.forEach((item) => {
      const id = pickValue(item, ["id", "itemId", "trackerItemId"], "");
      if (!id) return;
      const status = extractAutomationStatus(item);
      automationStatusById.set(String(id), status || "-");
    });

    automationStatusLoaded = true;
  })();

  try {
    await automationStatusLoadPromise;
  } finally {
    automationStatusLoadPromise = null;
  }
}

function renderRows(rows) {
  const body = $("testCasesBody");
  if (!body) return;

  if (!rows.length) {
    body.innerHTML = `
      <tr>
        <td colspan="4">Please choose Test...</td>
      </tr>
    `;
    return;
  }

  body.innerHTML = rows
    .map((item) => {
      const id = pickValue(item, ["id", "itemId", "trackerItemId"]);
      const testCase = pickValue(item, ["name", "testCase", "test_case", "title"], String(id));
      const automationStatus = pickValue(item, ["automation_status", "automationStatus", "status"], "-");
      const idKey = String(id);
      const checkedAttr = selectedCases.has(idKey) ? "checked" : "";
      const isAutomated = automationStatus === "automated" || automationStatus === "Automated";
      const disabledAttr = isAutomated ? "" : "disabled";

      return `
        <tr>
          <td>
            <input type="checkbox" class="testcase-checkbox ui-checkbox" data-case-id="${escapeHtml(id)}" data-case-name="${escapeHtml(testCase)}" ${checkedAttr} ${disabledAttr}>
          </td>
          <td>${escapeHtml(id)}</td>
          <td>${escapeHtml(testCase)}</td>
          <td>${escapeHtml(automationStatus)}</td>
        </tr>
      `;
    })
    .join("");

  syncSelectVisibleCheckbox();
}

function renderRowsMessage(message) {
  const body = $("testCasesBody");
  if (!body) return;
  body.innerHTML = `
    <tr>
      <td colspan="4">${escapeHtml(message)}</td>
    </tr>
  `;
}

function getSortedSelectedEntries() {
  return Array.from(selectedCases.entries())
    .map(([id, name]) => ({ id, name: name || "-" }))
    .sort((a, b) => {
      const numA = Number(a.id);
      const numB = Number(b.id);
      if (Number.isFinite(numA) && Number.isFinite(numB)) return numA - numB;
      return String(a.id).localeCompare(String(b.id));
    });
}

function syncSelectedCasesPreview(switchToSelectedView = true) {
  const entries = getSortedSelectedEntries();
  updateSelectedCasesPreview(entries);
  if (switchToSelectedView) {
    if (entries.length > 0) {
      showSelectedCasesPage();
    } else {
      showRunHistoryPage();
    }
  }
}

function resetSelectionState() {
  selectedTestSetId = null;
  selectedTestSetName = "";
  selectedComponentId = null;
  selectedComponentName = "";
  selectedFeatureId = null;
  selectedFeatureName = "";
  selectedTestDisplayName = "";
  selectMode = "root";
  currentRowsSource = "none";
  activeSelectionSource = "none";

  const uploadCheckbox = $("uploadCodebeamerCheckbox");
  if (uploadCheckbox) uploadCheckbox.checked = false;

  const selectVisibleCheckbox = $("selectVisibleCasesCheckbox");
  if (selectVisibleCheckbox) selectVisibleCheckbox.checked = false;

  selectedCases.clear();
  selectedCaseSources.clear();
  syncSelectedCasesPreview();

  renderRows([]);
  renderRootOptions();
  updateUploadCheckboxState();
}

function openRunDialog() {
  const overlay = $("runDialogOverlay");
  const nameInput = $("runDialogNameInput");
  const descriptionInput = $("runDialogDescriptionInput");
  const userSelect = $("runDialogUserSelect");
  const caseCountLine = $("runDialogCaseCount");
  const targetLine = $("runDialogTarget");

  if (!overlay || !nameInput || !caseCountLine || !targetLine) return false;

  const selectedEntries = getSortedSelectedEntries();
  if (!selectedEntries.length) return false;

  const devices = getSelectedDevices() || {};
  const board = devices.board || "-";
  const host = devices.host || "-";

  if (!devices.board || !devices.host) {
    window.alert("Please select both Board and Host before RUN.");
    return false;
  }

  caseCountLine.textContent = `Total test cases: ${selectedEntries.length}`;
  targetLine.textContent = `Board: ${board} | Host: ${host}`;
  nameInput.value = "";
  if (descriptionInput) descriptionInput.value = "";
  if (userSelect) userSelect.value = "";
  overlay.hidden = false;
  nameInput.focus();
  return true;
}

function closeRunDialog() {
  const overlay = $("runDialogOverlay");
  if (overlay) overlay.hidden = true;
}

async function persistSelectedCaseIds(testRunName = null, description = null, user = null) {
  const selectedEntries = getSortedSelectedEntries();

  if (!selectedEntries.length) {
    return;
  }

  const sortedIds = Array.from(selectedCases.keys()).sort((a, b) => {
    const numA = Number(a);
    const numB = Number(b);
    if (Number.isFinite(numA) && Number.isFinite(numB)) return numA - numB;
    return String(a).localeCompare(String(b));
  });

  const devices = getSelectedDevices();
  if (!devices?.board || !devices?.host) {
    window.alert("Please select both Board and Host before RUN.");
    return;
  }
  const uploadToCodebeamer = $("uploadCodebeamerCheckbox")?.checked === true;
  const runCases = selectedEntries.map((entry) => `${entry.id} - ${entry.name}`);
  const { testSetId, testSetName } = getSelectedTestSetMetadata();

  if (uploadToCodebeamer && (testSetId === null || !testSetName)) {
    window.alert("Please select a valid Test Set before enabling Upload to Codebeamer.");
    return;
  }

  const runId = addRunningCaseEntry({
    runName: testRunName,
    caseNames: runCases,
    testCaseIds: sortedIds,
    description: description || "",
    board: devices?.board || null,
    host: devices?.host || null,
    user: user || null,
    testSetId,
    testSetName,
    uploadToCodebeamer,
    externalSource: "results_manager",
  });

  registerPendingResultsManagerRun({
    runId,
    runName: testRunName,
    description: description || "",
    board: devices?.board || null,
    host: devices?.host || null,
    user: user || null,
    testSetId,
    testSetName,
    uploadToCodebeamer,
    testCaseIds: sortedIds,
    caseNames: runCases,
  });

  showRunHistoryPage();
  resetSelectionState();

  try {
    const savedPayload = await saveSelectedTestCaseIds({
      testCaseIds: sortedIds,
      testSetId,
      testSetName,
      board: devices?.board || null,
      host: devices?.host || null,
      uploadToCodebeamer,
      testRunName,
      description,
      user,
    });
    const dateId = String(savedPayload?.date_id || "").trim();
    setRunDateId(runId, dateId);
    updatePendingRunDateId(runId, dateId);
  } catch (error) {
    console.error(error);
    const detail = String(error?.message || "").trim();
    const message = detail
      ? `Run created on UI, but failed to save run payload to server.\n\n${detail}`
      : "Run created on UI, but failed to save run payload to server.";
    window.alert(message);
  } finally {
    showRunHistoryPage();
  }
}

function updateUploadCheckboxState() {
  const uploadCheckbox = $("uploadCodebeamerCheckbox");
  if (!uploadCheckbox) return;

  const shouldEnable = activeSelectionSource === "set" && !hasComponentSelectedCases();
  uploadCheckbox.disabled = !shouldEnable;
  if (!shouldEnable) uploadCheckbox.checked = false;
}

function hasComponentSelectedCases() {
  for (const source of selectedCaseSources.values()) {
    if (source === "component") return true;
  }
  return false;
}

function syncSelectVisibleCheckbox() {
  const selectVisibleCheckbox = $("selectVisibleCasesCheckbox");
  if (!selectVisibleCheckbox) return;

  const checkboxes = Array.from(document.querySelectorAll("#testCasesBody .testcase-checkbox"));
  const enabledCheckboxes = checkboxes.filter((checkbox) => !checkbox.disabled);
  if (!enabledCheckboxes.length) {
    selectVisibleCheckbox.checked = false;
    return;
  }

  selectVisibleCheckbox.checked = enabledCheckboxes.every((checkbox) => checkbox.checked);
}

function selectAllVisibleCases() {
  const checkboxes = Array.from(document.querySelectorAll("#testCasesBody .testcase-checkbox"));
  const source = currentRowsSource === "set" ? "set" : "component";

  checkboxes.forEach((checkbox) => {
    const caseId = checkbox.dataset.caseId || "-";
    const caseName = checkbox.dataset.caseName || "-";

    if (checkbox.disabled) {
      checkbox.checked = false;
      selectedCases.delete(caseId);
      selectedCaseSources.delete(caseId);
      return;
    }

    checkbox.checked = true;
    selectedCases.set(caseId, caseName);
    selectedCaseSources.set(caseId, source);
  });
  syncSelectedCasesPreview();
  syncSelectVisibleCheckbox();
  updateUploadCheckboxState();
}

function clearAllSelectedCases() {
  selectedCases.clear();
  selectedCaseSources.clear();

  const checkboxes = document.querySelectorAll("#testCasesBody .testcase-checkbox");
  checkboxes.forEach((checkbox) => {
    checkbox.checked = false;
  });
  syncSelectedCasesPreview();
  syncSelectVisibleCheckbox();
  updateUploadCheckboxState();
}

function bindControlCheckboxes() {
  const selectVisibleCheckbox = $("selectVisibleCasesCheckbox");
  if (selectVisibleCheckbox) {
    selectVisibleCheckbox.addEventListener("change", () => {
      if (selectVisibleCheckbox.checked) {
        selectAllVisibleCases();
      } else {
        clearAllSelectedCases();
      }
    });
  }

  updateUploadCheckboxState();
}

function bindActionButtons() {
  const runBtn = $("runButton");
  const resetBtn = $("resetButton");
  const dialogSubmitBtn = $("runDialogSubmitBtn");
  const nameInput = $("runDialogNameInput");
  const descriptionInput = $("runDialogDescriptionInput");
  const userSelect = $("runDialogUserSelect");
  const overlay = $("runDialogOverlay");

  const submitRunFromDialog = async () => {
    if (isPersistingRun) return;

    const runName = String(nameInput?.value || "").trim();
    if (!runName) {
      nameInput?.focus();
      return;
    }

    const description = String(descriptionInput?.value || "").trim();
    const user = String(userSelect?.value || "").trim();

    isPersistingRun = true;
    if (dialogSubmitBtn) dialogSubmitBtn.disabled = true;
    closeRunDialog();

    try {
      await persistSelectedCaseIds(runName, description || null, user || null);
    } finally {
      isPersistingRun = false;
      if (dialogSubmitBtn) dialogSubmitBtn.disabled = false;
    }
  };

  if (runBtn) {
    runBtn.addEventListener("click", () => {
      openRunDialog();
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      clearAllSelectedCases();
    });
  }

  if (dialogSubmitBtn) {
    dialogSubmitBtn.addEventListener("click", submitRunFromDialog);
  }

  if (nameInput) {
    nameInput.addEventListener("keydown", async (event) => {
      if (event.key !== "Enter") return;
      event.preventDefault();
      await submitRunFromDialog();
    });
  }

  if (overlay) {
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) {
        closeRunDialog();
      }
    });
  }
}
function bindSelectionEvents() {
  const checkboxes = document.querySelectorAll("#testCasesBody .testcase-checkbox");
  checkboxes.forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      if (checkbox.disabled) {
        checkbox.checked = false;
        return;
      }
      const caseId = checkbox.dataset.caseId || "-";
      const caseName = checkbox.dataset.caseName || "-";
      if (checkbox.checked) {
        selectedCases.set(caseId, caseName);
        selectedCaseSources.set(caseId, currentRowsSource === "set" ? "set" : "component");
      } else {
        selectedCases.delete(caseId);
        selectedCaseSources.delete(caseId);
      }
      syncSelectedCasesPreview();
      syncSelectVisibleCheckbox();
      updateUploadCheckboxState();
    });
  });

  syncSelectVisibleCheckbox();
}

async function initRootOptions() {
  const select = $("testSetSelect");
  if (!select || rootOptionsLoaded) return;

  if (rootLoadController) {
    rootLoadController.abort();
    rootLoadController = null;
  }

  try {
    rootLoadController = new AbortController();
    const signal = rootLoadController.signal;

    const [setsPayload, componentsPayload] = await Promise.all([
      getTestSets(),
      getTestComponentsWithSignal(signal),
    ]);

    const sets = extractItems(setsPayload);
    const components = extractItems(componentsPayload);

    cachedSets = sets.map((setItem, index) => toOptionInfo(setItem, index, "Test Set"));
    cachedComponents = components.map((item, index) => toOptionInfo(item, index, "Component"));

    renderRootOptions();
    rootOptionsLoaded = true;

    ensureAutomationStatusCache().catch((error) => {
      console.error(error);
    });
  } catch (error) {
    if (error?.name === "AbortError") return;
    console.error(error);
    cachedSets = [];
    cachedComponents = [];
    select.innerHTML = '<option value="" selected>Cannot load test options</option>';
  } finally {
    rootLoadController = null;
  }
}

async function loadTestCasesForSet(setValue) {
  if (setLoadController) {
    setLoadController.abort();
    setLoadController = null;
  }

  if (!setValue) {
    renderRows([]);
    return;
  }

  if (cachedItemsBySet.has(setValue)) {
    const cachedRows = cachedItemsBySet.get(setValue) || [];
    currentRowsSource = "set";
    renderRows(cachedRows);
    bindSelectionEvents();
    updateUploadCheckboxState();
    return;
  }

  renderRowsMessage("Loading test cases...");

  try {
    setLoadController = new AbortController();
    
    // Parallelize test cases fetch and automation status cache load
    const [data] = await Promise.all([
      getTestSetItemsWithSignal(setValue, setLoadController.signal),
      ensureAutomationStatusCache().catch((statusError) => {
        console.warn("[automation status] cache unavailable:", statusError);
      }),
    ]);
    
    const rows = extractItems(data);
    const rowsWithStatus = applyAutomationStatus(rows);

    cachedItemsBySet.set(setValue, rowsWithStatus);
    currentRowsSource = "set";
    renderRows(rowsWithStatus);
    bindSelectionEvents();
    updateUploadCheckboxState();
  } catch (error) {
    if (error?.name === "AbortError") return;
    console.error(error);
    renderRowsMessage("Cannot load test cases for selected test set.");
  } finally {
    setLoadController = null;
  }
}

async function loadTestCasesForComponent(componentValue) {
  if (componentLoadController) {
    componentLoadController.abort();
    componentLoadController = null;
  }

  if (!componentValue) {
    renderRootOptions();
    currentRowsSource = "none";
    renderRows([]);
    updateUploadCheckboxState();
    return;
  }

  if (cachedFeaturesByComponent.has(componentValue)) {
    renderFeatureOptions(cachedFeaturesByComponent.get(componentValue) || []);
    currentRowsSource = "none";
    renderRows([]);
    updateUploadCheckboxState();
    openSelectPicker($("testSetSelect"));
    return;
  }

  renderRowsMessage("Loading test features...");

  try {
    componentLoadController = new AbortController();
    const data = await getComponentFeaturesWithSignal(componentValue, componentLoadController.signal);
    const features = extractItems(data).map((item, index) => toOptionInfo(item, index, "Feature"));

    cachedFeaturesByComponent.set(componentValue, features);
    renderFeatureOptions(features);
    currentRowsSource = "none";
    renderRows([]);
    updateUploadCheckboxState();
    openSelectPicker($("testSetSelect"));
  } catch (error) {
    if (error?.name === "AbortError") return;
    console.error(error);
    renderRowsMessage("Cannot load features for selected component.");
  } finally {
    componentLoadController = null;
  }
}

async function loadTestCasesForFeature(featureValue) {
  if (!featureValue) {
    currentRowsSource = "none";
    renderRows([]);
    updateUploadCheckboxState();
    return;
  }

  if (cachedItemsByFeature.has(featureValue)) {
    const cachedRows = cachedItemsByFeature.get(featureValue) || [];
    currentRowsSource = "component";
    renderRows(cachedRows);
    bindSelectionEvents();
    selectedTestDisplayName = selectedComponentName && selectedFeatureName
      ? `${selectedComponentName} - ${selectedFeatureName}`
      : (selectedFeatureName || selectedComponentName || selectedTestDisplayName);
    renderRootOptions();
    selectedComponentId = null;
    selectedComponentName = "";
    selectedFeatureId = null;
    selectedFeatureName = "";
    updateUploadCheckboxState();
    return;
  }

  renderRowsMessage("Loading test cases...");

  try {
    componentLoadController = new AbortController();
    
    // Parallelize test cases fetch and automation status cache load
    const [data] = await Promise.all([
      getFeatureTestCasesWithSignal(featureValue, componentLoadController.signal),
      ensureAutomationStatusCache().catch((statusError) => {
        console.warn("[automation status] cache unavailable:", statusError);
      }),
    ]);
    
    const rows = extractItems(data);
    const rowsWithStatus = applyAutomationStatus(rows);

    cachedItemsByFeature.set(featureValue, rowsWithStatus);
    currentRowsSource = "component";
    renderRows(rowsWithStatus);
    bindSelectionEvents();

    selectedTestDisplayName = selectedComponentName && selectedFeatureName
      ? `${selectedComponentName} - ${selectedFeatureName}`
      : (selectedFeatureName || selectedComponentName || selectedTestDisplayName);
    renderRootOptions();
    selectedComponentId = null;
    selectedComponentName = "";
    selectedFeatureId = null;
    selectedFeatureName = "";
    updateUploadCheckboxState();
  } catch (error) {
    if (error?.name === "AbortError") return;
    console.error(error);
    renderRowsMessage("Cannot load test cases for selected feature.");
  } finally {
    componentLoadController = null;
  }
}

export async function initTestCases() {
  await initRootOptions();

  const selectTest = $("testSetSelect");
  if (selectTest) {
    const ensureRootLoaded = async () => {
      await initRootOptions();
    };

    selectTest.addEventListener("focus", ensureRootLoaded);
    selectTest.addEventListener("click", ensureRootLoaded);

    const onSelectTestChange = async () => {
      const value = String(selectTest.value || "").trim();
      if (!value) {
        selectedTestSetId = null;
        selectedTestSetName = "";
        activeSelectionSource = "none";
        updateUploadCheckboxState();
        renderRows([]);
        return;
      }

      if (selectMode === "feature") {
        const featureId = value.replace(/^feature:/, "");
        selectedFeatureId = toNumericId(featureId);
        selectedFeatureName = selectTest.options?.[selectTest.selectedIndex]?.textContent?.trim() || "";
        selectedTestSetId = null;
        selectedTestSetName = "";
        activeSelectionSource = "component";
        updateUploadCheckboxState();
        await loadTestCasesForFeature(featureId);
        return;
      }

      if (value.startsWith("set:")) {
        const setId = value.replace(/^set:/, "");
        selectedTestSetId = normalizeTextOrNull(setId);
        selectedTestSetName = normalizeTestSetName(selectTest.options?.[selectTest.selectedIndex]?.textContent) || "";
        selectedTestDisplayName = selectedTestSetName;
        activeSelectionSource = "set";
        updateUploadCheckboxState();
        await loadTestCasesForSet(setId);
        return;
      }

      if (value.startsWith("component:")) {
        const componentId = value.replace(/^component:/, "");
        selectedComponentId = toNumericId(componentId);
        selectedComponentName = selectTest.options?.[selectTest.selectedIndex]?.textContent?.trim() || "";
        selectedTestSetId = null;
        selectedTestSetName = "";
        selectedTestDisplayName = selectedComponentName;
        selectedFeatureId = null;
        selectedFeatureName = "";
        activeSelectionSource = "component";
        updateUploadCheckboxState();
        await loadTestCasesForComponent(componentId);
      }
    };

    selectTest.addEventListener("change", onSelectTestChange);
  }

  bindActionButtons();

  bindControlCheckboxes();

  syncSelectedCasesPreview(false);
  renderRows([]);
  renderRootOptions();
  updateUploadCheckboxState();
}
