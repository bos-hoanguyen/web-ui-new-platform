import { initDevices } from "./BSP_Testing/devices.js?v=20260320-2";
import { initResultsManagerSync } from "./BSP_Testing/resultsManagerSync.js?v=20260327-11";
import { initTestCases } from "./BSP_Testing/testCases.js?v=20260327-11";
import { resetTestStatusChart } from "./BSP_Testing/testStatus.js?v=20260316-3";
import { initRunningCasesNavigation } from "./BSP_Testing/runningtestCases.js?v=20260327-12";
import { initCardSelection } from "./AI_Model_Testing/aiModelTesting.js?v=20260323-5";

function start() {
  initCardSelection();
  const page = document.body?.dataset?.page || "bsp";
  if (page !== "bsp") return;

  resetTestStatusChart();
  initDevices();
  initTestCases();
  initRunningCasesNavigation();
  initResultsManagerSync();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", start);
} else {
  start();
}