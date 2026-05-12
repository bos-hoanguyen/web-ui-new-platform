<script setup lang="ts">
import type { DashboardFilter } from '../types/domain';

const props = defineProps<{ modelValue: DashboardFilter; activeCount: number }>();
const emit = defineEmits<{ 'update:modelValue': [DashboardFilter]; clear: [] }>();

function update(key: keyof DashboardFilter, value: string) {
  emit('update:modelValue', { ...props.modelValue, [key]: value });
}
</script>

<template>
  <section class="filter-bar" aria-label="Global dashboard filters">
    <label>Date Range
      <select :value="modelValue.date_range" @change="update('date_range', ($event.target as HTMLSelectElement).value)">
        <option>Last 24 hours</option><option>Last 7 days</option><option>Last 14 days</option><option>Last 30 days</option>
      </select>
    </label>
    <label>Project
      <select :value="modelValue.project" @change="update('project', ($event.target as HTMLSelectElement).value)">
        <option>All Projects</option><option>ADAS BSP Platform</option><option>Runtime SDK</option>
      </select>
    </label>
    <label>Platform
      <select :value="modelValue.platform" @change="update('platform', ($event.target as HTMLSelectElement).value)">
        <option>All Platforms</option><option>Linux</option><option>Linux/QNX</option>
      </select>
    </label>
    <label>Board
      <select :value="modelValue.board" @change="update('board', ($event.target as HTMLSelectElement).value)">
        <option>All Boards</option><option>BOS-AURIX-01</option><option>BOS-S32G-02</option><option>BOS-J721E-03</option><option>BOS-AURIX-04</option>
      </select>
    </label>
    <label>Status
      <select :value="modelValue.status" @change="update('status', ($event.target as HTMLSelectElement).value)">
        <option>All Statuses</option><option>PASS</option><option>FAIL</option><option>RUNNING</option><option>BLOCKED</option><option>SKIPPED</option>
      </select>
    </label>
    <div class="filter-actions">
      <span>{{ activeCount }} active</span>
      <button type="button" @click="$emit('clear')">Clear all</button>
    </div>
  </section>
</template>
