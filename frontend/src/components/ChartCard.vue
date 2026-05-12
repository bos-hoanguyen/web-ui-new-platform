<script setup lang="ts">
import type { ChartWidget } from '../types/domain';

const props = defineProps<{ chart: ChartWidget; editMode?: boolean }>();
defineEmits<{ remove: [string]; duplicate: [ChartWidget] }>();

function barWidth(value: unknown, fallback: number): string {
  const number = typeof value === 'number' ? value : fallback;
  return `${Math.max(10, Math.min(100, number * 2))}%`;
}
</script>

<template>
  <article class="chart-card" :class="[`size-${chart.size}`, { editable: editMode }]">
    <header>
      <span><b>{{ chart.title }}</b><small>{{ chart.subtitle }}</small></span>
      <span class="chart-actions">
        <button type="button" title="Duplicate" @click="$emit('duplicate', chart)">⧉</button>
        <button type="button" title="Edit chart">Edit</button>
        <button type="button" title="Remove" @click="$emit('remove', chart.id)">×</button>
      </span>
    </header>

    <div class="chart-canvas" :class="`chart-${chart.type}`">
      <svg v-if="chart.type === 'trend'" viewBox="0 0 540 240" role="img" aria-label="Pass fail trend chart">
        <defs>
          <linearGradient :id="`${chart.id}-trend`" x1="0" x2="1"><stop offset="0" stop-color="#39D5FF"/><stop offset="1" stop-color="#19D27C"/></linearGradient>
        </defs>
        <path d="M24,184 C82,128 122,146 168,82 C222,12 274,112 320,74 C382,22 424,158 516,56" fill="none" :stroke="`url(#${chart.id}-trend)`" stroke-width="6" stroke-linecap="round" />
        <path d="M24,208 C104,172 170,168 244,138 C316,106 394,188 516,124" fill="none" stroke="#FF4D5E" stroke-width="4" stroke-dasharray="9 12" stroke-linecap="round" />
        <g fill="#39D5FF"><circle cx="168" cy="82" r="5"/><circle cx="320" cy="74" r="5"/><circle cx="516" cy="56" r="5"/></g>
      </svg>

      <div v-else-if="chart.type === 'bar'" class="bar-chart">
        <div v-for="(item, index) in (chart.data || [])" :key="String(item.label || index)" class="bar-row">
          <span>{{ item.label }}</span>
          <i :style="{ width: barWidth(item.value, 24 + index * 9) }" />
          <b>{{ item.value }}</b>
        </div>
      </div>

      <div v-else-if="chart.type === 'heatmap'" class="heatmap-grid">
        <i v-for="n in 72" :key="n" :style="{ opacity: 0.22 + (n % 9) / 10 }" />
      </div>

      <div v-else-if="chart.type === 'donut'" class="donut-wrap">
        <div class="donut"><span>94%</span></div>
        <ul><li>Pass 94.2%</li><li>Fail 4.7%</li><li>Skipped 1.1%</li></ul>
      </div>

      <div v-else-if="chart.type === 'scatter'" class="scatter-plot">
        <i v-for="n in 24" :key="n" :style="{ left: `${8 + (n * 17) % 84}%`, bottom: `${12 + (n * 23) % 72}%` }" />
      </div>

      <div v-else class="timeline-grid">
        <i v-for="n in 28" :key="n" :style="{ height: `${22 + (n % 7) * 17}px` }" />
      </div>
    </div>

    <footer>
      <span>Last updated now</span>
      <span>{{ chart.source }} · {{ chart.group_by }}</span>
      <button type="button">Drilldown</button>
    </footer>
  </article>
</template>
