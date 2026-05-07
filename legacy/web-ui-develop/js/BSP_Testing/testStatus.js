function readCountFromElement(el, fallback = 0) {
  if (!el) return fallback;
  const value = Number(String(el.textContent || "").trim());
  return Number.isFinite(value) ? value : fallback;
}

const STATUS_COLORS = {
  pass: "var(--status-pass-border)",
  fail: "var(--status-failed-border)",
  running: "var(--status-running-border)",
  pending: "var(--status-pending-border)",
  abort: "var(--status-abort-border)",
};

let chartState = null;
let chartAnimationFrameId = 0;

function setRunName(name = "") {
  const runNameEl = document.getElementById("testStatusRunName");
  const titleEl = document.getElementById("testStatusTitle");
  if (!runNameEl) return;
  const normalizedName = String(name || "").trim();
  runNameEl.textContent = normalizedName || "SELECTED TEST RUN";
  if (titleEl) {
    titleEl.textContent = normalizedName ? "Test Status" : "No selected test run";
  }
}

function setChartVisibility(isVisible) {
  const block = document.querySelector(".test-status-block");
  if (!block) return;
  block.classList.toggle("is-hidden", !isVisible);
}

function renderCircle(circle, counts) {
  if (!circle) return;
  const angles = computeAngles(counts);
  renderCircleFromAngles(circle, angles);
}

function computeAngles(counts) {
  const pass = Number(counts.pass) || 0;
  const fail = Number(counts.fail) || 0;
  const running = Number(counts.running) || 0;
  const pending = Number(counts.pending) || 0;
  const abort = Number(counts.abort) || 0;
  const total = pass + fail + running + pending + abort;

  if (total <= 0) {
    return [0, 0, 0, 0, 0];
  }

  const passDeg = (pass / total) * 360;
  const failDeg = (fail / total) * 360;
  const runningDeg = (running / total) * 360;
  const pendingDeg = (pending / total) * 360;
  const abortDeg = (abort / total) * 360;

  const deg1 = passDeg;
  const deg2 = deg1 + failDeg;
  const deg3 = deg2 + runningDeg;
  const deg4 = deg3 + pendingDeg;
  const deg5 = deg4 + abortDeg;
  return [deg1, deg2, deg3, deg4, deg5];
}

function renderCircleFromAngles(circle, angles) {
  if (!circle) return;

  const deg1 = Math.max(0, Number(angles?.[0]) || 0);
  const deg2 = Math.max(deg1, Number(angles?.[1]) || 0);
  const deg3 = Math.max(deg2, Number(angles?.[2]) || 0);
  const deg4 = Math.max(deg3, Number(angles?.[3]) || 0);
  const deg5 = Math.max(deg4, Number(angles?.[4]) || 0);

  if (deg5 <= 0) {
    circle.style.background = "conic-gradient(#e5e7eb 0deg 360deg)";
    return;
  }

  circle.style.background = `
    conic-gradient(
      ${STATUS_COLORS.pass} 0deg ${deg1}deg,
      ${STATUS_COLORS.fail} ${deg1}deg ${deg2}deg,
      ${STATUS_COLORS.running} ${deg2}deg ${deg3}deg,
      ${STATUS_COLORS.pending} ${deg3}deg ${deg4}deg,
      ${STATUS_COLORS.abort} ${deg4}deg ${deg5}deg,
      #e5e7eb ${deg5}deg 360deg
    )
  `;
}

function renderCounts(elements, counts) {
  const { passEl, failEl, runningEl, pendingEl, abortEl, totalEl } = elements;

  const pass = Math.max(0, Math.round(Number(counts.pass) || 0));
  const fail = Math.max(0, Math.round(Number(counts.fail) || 0));
  const running = Math.max(0, Math.round(Number(counts.running) || 0));
  const pending = Math.max(0, Math.round(Number(counts.pending) || 0));
  const abort = Math.max(0, Math.round(Number(counts.abort) || 0));
  const total = pass + fail + running + pending + abort;

  if (passEl) passEl.textContent = String(pass);
  if (failEl) failEl.textContent = String(fail);
  if (runningEl) runningEl.textContent = String(running);
  if (pendingEl) pendingEl.textContent = String(pending);
  if (abortEl) abortEl.textContent = String(abort);
  if (totalEl) totalEl.textContent = String(total);
}

function interpolateCounts(fromCounts, toCounts, t) {
  return {
    pass: fromCounts.pass + (toCounts.pass - fromCounts.pass) * t,
    fail: fromCounts.fail + (toCounts.fail - fromCounts.fail) * t,
    running: fromCounts.running + (toCounts.running - fromCounts.running) * t,
    pending: fromCounts.pending + (toCounts.pending - fromCounts.pending) * t,
    abort: fromCounts.abort + (toCounts.abort - fromCounts.abort) * t,
  };
}

function easeOutCubic(t) {
  return 1 - (1 - t) ** 3;
}

function interpolateAngles(fromAngles, toAngles, t) {
  return [
    fromAngles[0] + (toAngles[0] - fromAngles[0]) * t,
    fromAngles[1] + (toAngles[1] - fromAngles[1]) * t,
    fromAngles[2] + (toAngles[2] - fromAngles[2]) * t,
    fromAngles[3] + (toAngles[3] - fromAngles[3]) * t,
    fromAngles[4] + (toAngles[4] - fromAngles[4]) * t,
  ];
}

export function updateTestStatusChart(input = {}) {
  const circle = document.getElementById("trendPassFailCircle");
  const totalEl = document.getElementById("testStatusTotal");

  const passEl = document.getElementById("statusPassCount");
  const failEl = document.getElementById("statusFailCount");
  const runningEl = document.getElementById("statusRunningCount");
  const pendingEl = document.getElementById("statusPendingCount");
  const abortEl = document.getElementById("statusAbortCount");

  const pass = input.pass ?? readCountFromElement(passEl, 0);
  const fail = input.fail ?? readCountFromElement(failEl, 0);
  const running = input.running ?? readCountFromElement(runningEl, 0);
  const pending = input.pending ?? readCountFromElement(pendingEl, 0);
  const abort = input.abort ?? readCountFromElement(abortEl, 0);
  const runName = input.runName ?? "";

  const targetCounts = { pass, fail, running, pending, abort };
  const elements = { passEl, failEl, runningEl, pendingEl, abortEl, totalEl };
  const hasExplicitInput = ["pass", "fail", "running", "pending", "abort"].some(
    (key) => input[key] !== undefined
  );

  setChartVisibility(true);
  setRunName(runName);

  if (!chartState && !hasExplicitInput) {
    chartState = targetCounts;
    renderCounts(elements, targetCounts);
    renderCircle(circle, targetCounts);
    return;
  }

  if (!hasExplicitInput) {
    chartState = targetCounts;
    renderCounts(elements, targetCounts);
    renderCircle(circle, targetCounts);
    return;
  }

  if (chartAnimationFrameId) {
    cancelAnimationFrame(chartAnimationFrameId);
    chartAnimationFrameId = 0;
  }

  const startCounts = chartState || {
    pass: 0,
    fail: 0,
    running: 0,
    pending: 0,
    abort: 0,
  };
  const startAngles = computeAngles(startCounts);
  const targetAngles = computeAngles(targetCounts);
  const durationMs = 1500;
  const startTime = performance.now();

  const animate = (now) => {
    const elapsed = now - startTime;
    const progress = Math.min(1, elapsed / durationMs);
    const easedProgress = easeOutCubic(progress);
    const frameCounts = interpolateCounts(startCounts, targetCounts, easedProgress);
    const frameAngles = interpolateAngles(startAngles, targetAngles, easedProgress);

    renderCounts(elements, frameCounts);
    renderCircleFromAngles(circle, frameAngles);

    if (progress < 1) {
      chartAnimationFrameId = requestAnimationFrame(animate);
      return;
    }

    chartAnimationFrameId = 0;
    chartState = targetCounts;
    renderCounts(elements, targetCounts);
    renderCircleFromAngles(circle, targetAngles);
  };

  chartAnimationFrameId = requestAnimationFrame(animate);
}

export function resetTestStatusChart() {
  if (chartAnimationFrameId) {
    cancelAnimationFrame(chartAnimationFrameId);
    chartAnimationFrameId = 0;
  }
  chartState = null;
  setRunName("");
  setChartVisibility(false);
}