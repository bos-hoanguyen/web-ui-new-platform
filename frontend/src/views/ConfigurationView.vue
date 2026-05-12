<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import CodebeamerQueryStep from '../components/CodebeamerQueryStep.vue';
import DeviceSelectionStep from '../components/DeviceSelectionStep.vue';
import ExecutionProfileStep from '../components/ExecutionProfileStep.vue';
import RealTimeMonitorStep from '../components/RealTimeMonitorStep.vue';
import RunPreviewStep from '../components/RunPreviewStep.vue';
import Stepper from '../components/Stepper.vue';
import { api } from '../services/api';
import { useDashboardStore } from '../stores/dashboard';
import { useSessionStore } from '../stores/session';
import type { DeviceHost, ExecutionProfile, RunningRun, TestCase } from '../types/domain';
import { validateRunConfiguration } from '../utils/validation';

interface RunPreviewPayload {
  runName: string;
  testCount: number;
  tests: Array<{ id: string; name?: string }>;
  board: string;
  host: string;
  owner: string;
}

const router = useRouter();
const dashboard = useDashboardStore();
const session = useSessionStore();
const activeStep = ref(1);
const steps = ['Codebeamer', 'Profile', 'Device / Host', 'Preview', 'Monitor'];
const importedCases = ref<TestCase[]>([]);
const selectedIds = ref<string[]>([]);
const selectedDevice = ref<DeviceHost | null>(null);
const starting = ref(false);
const activeRun = ref<RunningRun | null>(null);
const logs = ref(['configuration workflow opened', 'waiting for run validation']);

const profile = reactive<ExecutionProfile>({
  name: 'BSP Smoke Default',
  command: 'pytest -m smoke --target ${BOARD}',
  environment: 'lab-staging',
  retries: 1,
  timeout_minutes: 60,
  parallelism: 2,
  artifact_rules: ['console.log', 'report.html', 'trace.zip'],
});

const validation = computed(() => validateRunConfiguration(selectedIds.value, profile, selectedDevice.value));
const invalidSteps = computed(() => validation.value.some((item) => !item.valid) ? [4] : []);
const ownerName = computed(() => session.user?.name ?? session.user?.username ?? 'Unknown User');
const runName = computed(() => `${profile.name}-${selectedIds.value.length}cases`);
const selectedTestSummaries = computed(() => {
  const byId = new Map(importedCases.value.map((item) => [item.id, item.name]));
  return selectedIds.value.map((id) => ({ id, name: byId.get(id) }));
});

onMounted(async () => {
  if (dashboard.devices.length === 0) {
    await dashboard.refresh();
  }
});

function mergeImported(cases: TestCase[]) {
  const byId = new Map(importedCases.value.map((item) => [item.id, item]));
  cases.forEach((item) => byId.set(item.id, item));
  importedCases.value = [...byId.values()];
}

async function runTest(payload: RunPreviewPayload) {
  if (!selectedDevice.value) return;

  starting.value = true;
  try {
    activeRun.value = await api.createRun(selectedIds.value, profile, selectedDevice.value, {
      testRunName: payload.runName,
      description: `Triggered from Configuration page with ${payload.testCount} selected cases`,
      user: payload.owner,
    });

    logs.value = [
      `${activeRun.value.id} created`,
      `reserved ${activeRun.value.board} on ${activeRun.value.host}`,
      'starting runner',
    ];

    activeStep.value = 5;
    const query = activeRun.value.date_id ? `?dateId=${encodeURIComponent(activeRun.value.date_id)}` : '';
    router.replace(`/monitor/${encodeURIComponent(activeRun.value.id)}${query}`);
  } finally {
    starting.value = false;
  }
}
</script>

<template>
  <section class="configuration-page page-grid">
    <div class="hero-panel reveal">
      <div><p class="eyebrow">Guided Execution Workflow</p><h1>Configuration & Test Execution</h1><p class="hero-copy">Query Codebeamer, select cases, configure profile, reserve lab hardware, validate execution, then monitor the live run.</p></div>
      <button class="primary" type="button" @click="activeStep = Math.min(5, activeStep + 1)">Next Step</button>
    </div>

    <Stepper :steps="steps" :active-step="activeStep" :invalid-steps="invalidSteps" @select="activeStep = $event" />

    <CodebeamerQueryStep v-if="activeStep === 1" @imported="mergeImported" @selection-changed="selectedIds = $event" />
    <ExecutionProfileStep v-else-if="activeStep === 2" :model-value="profile" @update:model-value="Object.assign(profile, $event)" />
    <DeviceSelectionStep
      v-else-if="activeStep === 3"
      :devices="dashboard.devices"
      :selected-device="selectedDevice"
      :loading="dashboard.loading"
      :error="dashboard.error"
      @select="selectedDevice = $event"
    />
    <RunPreviewStep
      v-else-if="activeStep === 4"
      :selected-ids="selectedIds"
      :selected-tests="selectedTestSummaries"
      :profile="profile"
      :device="selectedDevice"
      :validation="validation"
      :owner-name="ownerName"
      :run-name="runName"
      :running="starting"
      @run="runTest"
    />
    <RealTimeMonitorStep v-else-if="activeStep === 5 && activeRun" :run="activeRun" :test-cases="importedCases" :logs="logs" @cancel="logs.push('cancel requested')" />
  </section>
</template>
