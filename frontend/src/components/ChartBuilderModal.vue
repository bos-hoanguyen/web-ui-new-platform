<script setup lang="ts">
import { reactive } from 'vue';
import type { ChartType, ChartWidget } from '../types/domain';
import ChartCard from './ChartCard.vue';

const emit = defineEmits<{ close: []; add: [ChartWidget] }>();

const draft = reactive({
  title: 'New Reliability Widget',
  type: 'trend' as ChartType,
  source: 'History DB',
  metric: 'pass_rate',
  group_by: 'date',
  size: 'normal' as ChartWidget['size'],
});

function add() {
  emit('add', {
    id: `chart-${Date.now()}`,
    title: draft.title,
    subtitle: `${draft.metric} grouped by ${draft.group_by}`,
    type: draft.type,
    size: draft.size,
    source: draft.source,
    metric: draft.metric,
    group_by: draft.group_by,
    refresh_interval: 60,
  });
}
</script>

<template>
  <Teleport to="body">
    <div class="modal-backdrop" role="presentation" @click.self="$emit('close')">
      <section class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="chart-builder-title">
        <header>
          <div><p class="eyebrow">Chart Builder</p><h2 id="chart-builder-title">Add Chart</h2></div>
          <button type="button" @click="$emit('close')">×</button>
        </header>
        <div class="modal-grid">
          <form class="form-grid" @submit.prevent="add">
            <label>Chart Title<input v-model="draft.title" /></label>
            <label>Chart Type<select v-model="draft.type"><option value="trend">Pass / Fail Trend</option><option value="donut">Result Distribution</option><option value="bar">Failure Category</option><option value="heatmap">Stability Heatmap</option><option value="timeline">Runtime Timeline</option><option value="scatter">Duration vs Failure</option></select></label>
            <label>Data Source<select v-model="draft.source"><option>History DB</option><option>Result DB</option><option>Runner Metrics</option><option>Codebeamer</option></select></label>
            <label>Metric<input v-model="draft.metric" /></label>
            <label>Group By<input v-model="draft.group_by" /></label>
            <label>Size<select v-model="draft.size"><option value="normal">Normal</option><option value="wide">Wide</option><option value="tall">Tall</option></select></label>
            <div class="toolbar"><button type="button" @click="$emit('close')">Cancel</button><button class="primary" type="submit">Add To Dashboard</button></div>
          </form>
          <ChartCard :chart="{ id: 'preview', title: draft.title, subtitle: `${draft.metric} grouped by ${draft.group_by}`, type: draft.type, size: draft.size, source: draft.source, metric: draft.metric, group_by: draft.group_by, refresh_interval: 60 }" />
        </div>
      </section>
    </div>
  </Teleport>
</template>
