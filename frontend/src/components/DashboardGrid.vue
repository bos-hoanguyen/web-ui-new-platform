<script setup lang="ts">
import { ref } from 'vue';
import type { ChartWidget } from '../types/domain';
import ChartCard from './ChartCard.vue';

const props = defineProps<{ charts: ChartWidget[]; editMode: boolean }>();
const emit = defineEmits<{ move: [number, number]; remove: [string]; duplicate: [ChartWidget] }>();
const draggingIndex = ref<number | null>(null);

function onDrop(index: number) {
  if (draggingIndex.value === null) return;
  emit('move', draggingIndex.value, index);
  draggingIndex.value = null;
}
</script>

<template>
  <div class="chart-grid">
    <div v-for="(chart, index) in props.charts" :key="chart.id" class="chart-drop-zone" :class="{ dragTarget: editMode, dragging: draggingIndex === index }" :draggable="editMode" @dragstart="draggingIndex = index" @dragover.prevent @drop="onDrop(index)">
      <ChartCard :chart="chart" :edit-mode="editMode" @remove="$emit('remove', $event)" @duplicate="$emit('duplicate', $event)" />
    </div>
  </div>
</template>
