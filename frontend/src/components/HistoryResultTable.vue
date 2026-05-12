<script setup lang="ts">
import { computed, ref } from 'vue';
import type { TestRun } from '../types/domain';
import { formatDateTime } from '../utils/format';
import StatusBadge from './StatusBadge.vue';

const props = defineProps<{ runs: TestRun[] }>();
const emit = defineEmits<{ select: [TestRun] }>();
const query = ref('');
const sortKey = ref<keyof TestRun>('started_at');
const sortDesc = ref(true);

const visibleRuns = computed(() => {
  const needle = query.value.trim().toLowerCase();
  const filtered = props.runs.filter((run) => !needle || [run.id, run.project, run.test_set, run.board, run.owner].some((value) => String(value).toLowerCase().includes(needle)));
  return [...filtered].sort((a, b) => {
    const av = String(a[sortKey.value] ?? '');
    const bv = String(b[sortKey.value] ?? '');
    return sortDesc.value ? bv.localeCompare(av) : av.localeCompare(bv);
  });
});

function sort(key: keyof TestRun) {
  if (sortKey.value === key) sortDesc.value = !sortDesc.value;
  sortKey.value = key;
}
</script>

<template>
  <section class="history-panel reveal delay-4">
    <div class="section-title-row">
      <div><p class="eyebrow">Traceable Results</p><h2>History Result Table</h2></div>
      <div class="toolbar"><input v-model="query" placeholder="Search history..." /><button type="button">Export</button><button type="button">Compare</button></div>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th @click="sort('id')">Run ID</th><th @click="sort('project')">Project</th><th>Test Set</th><th>Board</th><th>Status</th><th>Pass</th><th>Fail</th><th>Skip</th><th>Duration</th><th>Owner</th><th>Started</th><th>Actions</th></tr></thead>
        <tbody>
          <tr v-for="run in visibleRuns" :key="run.id" @click="emit('select', run)">
            <td><code>{{ run.id }}</code></td><td>{{ run.project }}</td><td>{{ run.test_set }}</td><td>{{ run.board }}</td><td><StatusBadge :status="run.status" /></td><td>{{ run.pass_count }}</td><td><button class="count-fail" type="button">{{ run.fail_count }}</button></td><td>{{ run.skip_count }}</td><td>{{ run.duration }}</td><td>{{ run.owner }}</td><td>{{ formatDateTime(run.started_at) }}</td><td><button type="button">Detail</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
