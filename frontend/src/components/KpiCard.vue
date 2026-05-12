<script setup lang="ts">
import { computed } from 'vue';
import type { KpiCard } from '../types/domain';

const props = defineProps<{ kpi: KpiCard }>();
const points = computed(() => {
  const values = props.kpi.sparkline;
  const max = Math.max(...values);
  const min = Math.min(...values);
  const span = Math.max(max - min, 1);
  return values.map((value, index) => {
    const x = 8 + index * (104 / Math.max(values.length - 1, 1));
    const y = 36 - ((value - min) / span) * 28;
    return `${x},${y}`;
  }).join(' ');
});
</script>

<template>
  <article class="kpi-card" :class="`tone-${kpi.tone}`">
    <div class="kpi-topline">
      <span>{{ kpi.label }}</span>
      <i aria-hidden="true" />
    </div>
    <strong>{{ kpi.value }}</strong>
    <small>{{ kpi.trend }}</small>
    <svg viewBox="0 0 120 44" role="img" :aria-label="`${kpi.label} trend`">
      <polyline :points="points" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
  </article>
</template>
