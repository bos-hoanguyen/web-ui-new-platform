import { getDevices } from "./api.js?v=20260326-1";

const $ = (id) => document.getElementById(id);
const STORAGE_KEY = "deviceSelection.v1";
const boardLocksByRun = new Map();

function getCheckedInput(groupName) {
  return document.querySelector(`input[name="${groupName}"]:checked`);
}

function getLockedBoards() {
  return new Set(Array.from(boardLocksByRun.values()).filter(Boolean));
}

function syncSelectionFromDom() {
  const sel = readSelection();
  const checkedBoard = getCheckedInput("boards");
  const checkedHost = getCheckedInput("hosts");

  sel.boards = checkedBoard && !checkedBoard.disabled
    ? String(checkedBoard.value || "").trim() || null
    : null;
  sel.hosts = checkedHost
    ? String(checkedHost.value || "").trim() || null
    : null;

  writeSelection(sel);
}

function applyBoardLocks() {
  const lockedBoards = getLockedBoards();
  const boardInputs = document.querySelectorAll('input[name="boards"]');

  boardInputs.forEach((input) => {
    const boardValue = String(input.value || "").trim();
    const isLocked = lockedBoards.has(boardValue);

    if (isLocked && input.checked) {
      input.checked = false;
    }

    input.disabled = isLocked;

    const option = input.closest(".device-option");
    if (option) {
      option.classList.toggle("is-locked", isLocked);
    }
  });

  syncSelectionFromDom();
}

export function lockBoardForRun(runId, boardValue) {
  const key = String(runId || "").trim();
  const board = String(boardValue || "").trim();
  if (!key || !board) return;

  boardLocksByRun.set(key, board);
  applyBoardLocks();
}

export function unlockBoardForRun(runId) {
  const key = String(runId || "").trim();
  if (!key) return;

  boardLocksByRun.delete(key);
  applyBoardLocks();
}

function readSelection() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
  } catch {
    return {};
  }
}

function writeSelection(next) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
}

function bindSelection(groupName) {
  const inputs = document.querySelectorAll(`input[name="${groupName}"]`);
  inputs.forEach((input) => {
    input.addEventListener("change", () => {
      syncSelectionFromDom();
    });
  });
}

function restoreSelection(groupName) {
  const sel = readSelection();
  const value = sel[groupName];
  if (!value) return;

  // CSS.escape để tránh lỗi nếu value có ký tự đặc biệt
  // Value trong localStorage là string (board id hoặc host name)
  const target = document.querySelector(
    `input[name="${groupName}"][value="${CSS.escape(value)}"]`
  );
  if (target && !target.disabled) target.checked = true;
}

function renderList(id, items) {
  const el = $(id);
  if (!el) return;

  const groupName = id === "boardsList" ? "boards" : "hosts";
  const safeItems = Array.isArray(items) ? items : [];
  const normalizedItems = groupName === "hosts"
    ? ensureRaspHostOption(safeItems)
    : safeItems;

  el.innerHTML = normalizedItems
    .map((item, index) => {
      // Handle both string and object formats.
      const isObject = typeof item === "object" && item !== null;
      const label = isObject ? (item.id || "") : String(item);
      const inputId = `${groupName}-${index}`;
      
      return `
        <li>
          <label class="device-option">
            <input type="radio" class="device-radio" id="${inputId}" name="${groupName}" value="${label}">
            <span>${label}</span>
          </label>
        </li>
      `;
    })
    .join("");

  // Sau khi render xong mới bind/restore
  bindSelection(groupName);
  restoreSelection(groupName);

  if (groupName === "boards") {
    applyBoardLocks();
  }

  syncSelectionFromDom();
}

function ensureRaspHostOption(items) {
  const hosts = items.map(item => typeof item === "object" ? item.id : String(item));
  const hasRasp = hosts.some((item) => String(item || "").trim().toLowerCase() === "rasp");
  if (hasRasp) return items;
  // Append rasp as string since backend doesn't provide it as object
  return [...items, "rasp"];
}

export function getSelectedDevices() {
  syncSelectionFromDom();
  const sel = readSelection();
  return {
    board: sel.boards || null,
    host: sel.hosts || null,
  };
}

export async function initDevices() {
  const btn = $("btnLoadDevices");
  if (btn) btn.addEventListener("click", loadDevices);

  loadDevices();
}

async function loadDevices() {
  const statusEl = $("devicesStatus");
  try {
    if (statusEl) statusEl.textContent = "Loading...";
    const data = await getDevices();

    renderList("boardsList", data?.boards);
    renderList("hostsList", data?.hosts);

    if (statusEl) statusEl.textContent = "OK";
  } catch (err) {
    if (statusEl) statusEl.textContent = "Error";
    console.error(err);
  }
}