<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { useRoute } from 'vue-router';
import RealTimeMonitorStep from '../components/RealTimeMonitorStep.vue';
import { api, createRunEventSource } from '../services/api';
import { useDashboardStore } from '../stores/dashboard';
import type { RunningRun } from '../types/domain';

const route = useRoute();
const dashboard = useDashboardStore();
const routeRunId = computed(() => String(route.params.runId || '').trim());
const routeDateId = computed(() => String(route.query.dateId || '').trim());

const run = ref<RunningRun>({
  ...(dashboard.running.find((item) => item.id === routeRunId.value) ?? {
    id: routeRunId.value || 'RUN-UNKNOWN',
    title: 'Realtime Monitor',
    board: '-',
    host: '-',
    progress: 0,
    elapsed: '00:00:00',
    eta: 'TBD',
    phase: 'Waiting for updates',
    status: 'RUNNING',
    date_id: routeDateId.value || undefined,
  }),
});

const logs = ref<string[]>(['opening run monitor', `subscribing to ${routeRunId.value || 'latest run'}`]);
let source: EventSource | null = null;
let timer: number | undefined;

async function cancelRun() {
  const dateId = String(run.value.date_id || routeDateId.value || '').trim();
  if (!dateId) {
    logs.value.push('cancel skipped: missing date_id');
    return;
  }

  try {
    await api.cancelRun(dateId);
    run.value.status = 'CANCELLED';
    run.value.phase = 'Cancelled by operator';
    logs.value.push(`cancel request submitted for ${dateId}`);
  } catch (error) {
    const message = error instanceof Error ? error.message : 'cancel request failed';
    logs.value.push(`cancel request failed: ${message}`);
  }
}

onMounted(() => {
  source = createRunEventSource(routeRunId.value || run.value.id, run.value.date_id || routeDateId.value);

  if (source) {
    source.addEventListener('run-update', (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as { progress?: number; phase?: string; logs?: string[] };
      run.value.progress = Math.max(0, Math.min(100, Number(payload.progress ?? run.value.progress)));
      run.value.phase = payload.phase || run.value.phase;
      if (Array.isArray(payload.logs) && payload.logs.length > 0) {
        logs.value = payload.logs.slice(-120);
      }
    });

    source.addEventListener('progress', (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as { percentage?: number; status?: string; current?: number; total?: number };
      run.value.progress = Math.max(0, Math.min(100, Number(payload.percentage ?? run.value.progress)));
      if (payload.status) run.value.phase = String(payload.status);
      logs.value.push(`progress ${payload.current ?? 0}/${payload.total ?? 0}`);
      logs.value = logs.value.slice(-120);
    });

    source.addEventListener('complete', () => {
      run.value.progress = 100;
      run.value.phase = 'Complete';
      run.value.status = 'PASS';
      logs.value.push('run completed; artifacts ready');
      logs.value = logs.value.slice(-120);
    });

    source.addEventListener('run-complete', () => {
      run.value.progress = 100;
      run.value.phase = 'Complete';
      run.value.status = 'PASS';
      logs.value.push('run completed; artifacts ready');
      logs.value = logs.value.slice(-120);
    });

    source.onerror = () => source?.close();
  } else {
    timer = window.setInterval(() => {
      run.value.progress = Math.min(100, run.value.progress + 4);
      run.value.phase = run.value.progress >= 90 ? 'Collecting artifacts' : 'Executing test cases';
      logs.value.push(`${new Date().toISOString()} ${run.value.id} ${run.value.phase}; progress=${run.value.progress}%`);
      logs.value = logs.value.slice(-120);
      if (run.value.progress >= 100 && timer) window.clearInterval(timer);
    }, 900);
  }
});

onBeforeUnmount(() => {
  source?.close();
  if (timer) window.clearInterval(timer);
});
</script>

<template>
  <section class="page-grid">
    <div class="hero-panel reveal">
      <div><p class="eyebrow">Realtime Execution Control</p><h1>Run Monitor</h1><p class="hero-copy">Progress-first operational view with live logs, case state, runtime metrics, artifact readiness, and cancel control.</p></div>
    </div>
    <RealTimeMonitorStep :run="run" :test-cases="dashboard.testCases" :logs="logs" @cancel="cancelRun" />
  </section>
</template>
