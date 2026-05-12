<script setup lang="ts">
import { computed, ref } from 'vue';
import type { TestCase } from '../types/domain';
import StatusBadge from './StatusBadge.vue';

const props = defineProps<{ testCases: TestCase[]; selectedIds: string[] }>();
const emit = defineEmits<{ 'update:selectedIds': [string[]] }>();
const search = ref('');
const priority = ref('All');

const filtered = computed(() => props.testCases.filter((testCase) => {
  const q = search.value.trim().toLowerCase();
  const matchesSearch = !q || [testCase.id, testCase.name, testCase.component, testCase.owner].some((value) => value.toLowerCase().includes(q));
  const matchesPriority = priority.value === 'All' || testCase.priority === priority.value;
  return matchesSearch && matchesPriority;
}));

function isSelectable(tc: TestCase): boolean {
  // Only allow selecting Automated test cases (matches web-ui-develop behaviour)
  if (!tc.automation_status) return true; // no status info → allow
  return tc.automation_status === 'Automated';
}

function toggle(id: string, checked: boolean) {
  const next = new Set(props.selectedIds);
  checked ? next.add(id) : next.delete(id);
  emit('update:selectedIds', [...next]);
}

function selectAllFiltered() {
  const automatedIds = filtered.value.filter(isSelectable).map((item) => item.id);
  emit('update:selectedIds', [...new Set([...props.selectedIds, ...automatedIds])]);
}
</script>

<template>
  <section class="step-panel">
    <div class="step-header">
      <p class="eyebrow">Fast Multi-select</p>
      <h2>Test Case Selection</h2>
      <p class="hero-copy">Search, filter, multi-select, and review selected cases before profile configuration. Only <strong>Automated</strong> test cases can be selected.</p>
    </div>
    <div class="toolbar">
      <input v-model="search" placeholder="Search test cases…" />
      <select v-model="priority">
        <option>All</option><option>Critical</option><option>High</option><option>Medium</option><option>Low</option>
      </select>
      <button type="button" @click="selectAllFiltered">Select all automated</button>
      <button type="button" @click="$emit('update:selectedIds', [])">Clear</button>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Select</th><th>CB ID</th><th>Name</th><th>Priority</th>
            <th>Component</th><th>Automation</th><th>Status</th><th>Estimate</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="tc in filtered" :key="tc.id" :class="{ 'row-disabled': !isSelectable(tc) }">
            <td>
              <input
                type="checkbox"
                :checked="selectedIds.includes(tc.id)"
                :disabled="!isSelectable(tc)"
                @change="toggle(tc.id, ($event.target as HTMLInputElement).checked)"
              />
            </td>
            <td><code>{{ tc.id }}</code></td>
            <td>{{ tc.name }}</td>
            <td>{{ tc.priority }}</td>
            <td>{{ tc.component }}</td>
            <td>{{ tc.automation_status ?? '-' }}</td>
            <td><StatusBadge :status="tc.status" /></td>
            <td>{{ tc.estimate }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <footer class="selection-summary">
      Selected: {{ selectedIds.length }} test cases · Automated only · Estimated duration 42m
    </footer>
  </section>
</template>
