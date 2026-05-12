<script setup lang="ts">
import type { RunningRun, TestCase } from '../types/domain';
import LogViewer from './LogViewer.vue';
import StatusBadge from './StatusBadge.vue';

defineProps<{ run: RunningRun; testCases: TestCase[]; logs: string[] }>();
defineEmits<{ cancel: [] }>();
</script>

<template>
  <FormSection eyebrow="Operational View" :title="`${run.id} | ${run.title}`" description="Realtime progress, case status, logs, and runtime metrics.">
    <template #actions><button type="button" @click="$emit('cancel')">Cancel</button></template>
    <div class="monitor-summary"><StatusBadge :status="run.status" /><span>Elapsed {{ run.elapsed }}</span><span>ETA {{ run.eta }}</span><span>{{ run.phase }}</span></div>
    <div class="big-progress"><i :style="{ width: `${run.progress}%` }" /></div>
    <div class="monitor-grid">
      <article class="case-panel"><h3>Test Case Status</h3><div v-for="(testCase, index) in testCases.slice(0, 5)" :key="testCase.id" class="case-row"><code>{{ testCase.id }}</code><span>{{ testCase.name }}</span><StatusBadge :status="index === 0 ? 'PASS' : index === 1 ? 'RUNNING' : 'SKIPPED'" /></div></article>
      <article class="log-panel"><LogViewer :logs="logs" /></article>
      <article class="metrics-panel"><h3>Runtime Metrics</h3><div class="metric-bars"><label>CPU<i style="width: 62%" /></label><label>Memory<i style="width: 48%" /></label><label>Device Link<i style="width: 92%" /></label><label>Artifact IO<i style="width: 36%" /></label></div></article>
    </div>
  </FormSection>
</template>
