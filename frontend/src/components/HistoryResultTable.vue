<script setup lang="ts">
import { computed, ref } from 'vue';
import type { RunStatus, TestRun } from '../types/domain';
import { formatDateTime } from '../utils/format';
import StatusBadge from './StatusBadge.vue';

const props = defineProps<{ runs: TestRun[] }>();
const emit = defineEmits<{ select: [TestRun] }>();
const query = ref('');
const sortKey = ref<keyof TestRun>('started_at');
const sortDesc = ref(true);

// Parse duration string (HH:MM:SS) to seconds for proper numeric sorting
function parseDuration(duration: string): number {
  if (!duration) return 0;
  const parts = duration.split(':').map(Number);
  if (parts.length !== 3) return 0;
  return parts[0] * 3600 + parts[1] * 60 + parts[2];
}

// Parse ISO date string to timestamp for proper date sorting
function parseDate(dateStr: string | null): number {
  if (!dateStr) return 0;
  const time = new Date(dateStr).getTime();
  return Number.isNaN(time) ? 0 : time;
}

// Custom priority sorting for run status
function getStatusPriority(status: RunStatus): number {
  const priorities: Record<RunStatus, number> = {
    RUNNING: 1,
    FAIL: 2,
    BLOCKED: 3,
    SKIPPED: 4,
    PASS: 5,
    CANCELLED: 6,
  };
  return priorities[status] ?? 99;
}

// Generic comparator for different field types
function compareFields(aRun: TestRun, bRun: TestRun, key: keyof TestRun): number {
  const numericFields = ['pass_count', 'fail_count', 'skip_count'];
  const dateFields = ['started_at', 'finished_at'];
  
  if (numericFields.includes(key)) {
    const av = Number(aRun[key as 'pass_count' | 'fail_count' | 'skip_count']) || 0;
    const bv = Number(bRun[key as 'pass_count' | 'fail_count' | 'skip_count']) || 0;
    return bv - av;
  }
  
  if (dateFields.includes(key)) {
    const av = parseDate(aRun[key as 'started_at' | 'finished_at'] as string);
    const bv = parseDate(bRun[key as 'started_at' | 'finished_at'] as string);
    return bv - av;
  }
  
  if (key === 'duration') {
    const av = parseDuration(aRun.duration);
    const bv = parseDuration(bRun.duration);
    return bv - av;
  }
  
  if (key === 'status') {
    const av = getStatusPriority(aRun.status);
    const bv = getStatusPriority(bRun.status);
    return bv - av;
  }
  
  // Default string comparison for other fields
  const av = String(aRun[key] ?? '').toLowerCase();
  const bv = String(bRun[key] ?? '').toLowerCase();
  return bv.localeCompare(av);
}

const visibleRuns = computed(() => {
  const needle = query.value.trim().toLowerCase();
  const filtered = props.runs.filter((run) =>
    !needle ||
    [run.id, run.project, run.test_set, run.board, run.host, run.owner].some((value) =>
      String(value).toLowerCase().includes(needle)
    )
  );
  
  return [...filtered].sort((a, b) => {
    const cmp = compareFields(a, b, sortKey.value);
    return sortDesc.value ? cmp : -cmp;
  });
});

function sort(key: keyof TestRun) {
  if (sortKey.value === key) {
    sortDesc.value = !sortDesc.value;
  } else {
    sortKey.value = key;
    sortDesc.value = true;
  }
}

function getSortIndicator(key: keyof TestRun): string {
  if (sortKey.value !== key) return '';
  return sortDesc.value ? ' ▼' : ' ▲';
}
</script>

<template>
  <section class="history-panel reveal delay-4">
    <div class="section-title-row">
      <div><p class="eyebrow">Traceable Results</p><h2>Test History</h2></div>
      <div class="toolbar"><input v-model="query" placeholder="Search history..." /><button type="button">Export</button><button type="button">Compare</button></div>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th @click="sort('id')" class="sortable">Run ID{{ getSortIndicator('id') }}</th>
            <th @click="sort('test_set')" class="sortable">Test Set{{ getSortIndicator('test_set') }}</th>
            <th @click="sort('board')" class="sortable">Board{{ getSortIndicator('board') }}</th>
            <th @click="sort('host')" class="sortable">Host{{ getSortIndicator('host') }}</th>
            <th @click="sort('status')" class="sortable">Status{{ getSortIndicator('status') }}</th>
            <th @click="sort('pass_count')" class="sortable">Pass{{ getSortIndicator('pass_count') }}</th>
            <th @click="sort('fail_count')" class="sortable">Fail{{ getSortIndicator('fail_count') }}</th>
            <th @click="sort('skip_count')" class="sortable">Skip{{ getSortIndicator('skip_count') }}</th>
            <th @click="sort('duration')" class="sortable">Duration{{ getSortIndicator('duration') }}</th>
            <th @click="sort('owner')" class="sortable">Owner{{ getSortIndicator('owner') }}</th>
            <th @click="sort('started_at')" class="sortable">Started At{{ getSortIndicator('started_at') }}</th>
            <th @click="sort('finished_at')" class="sortable">Finished At{{ getSortIndicator('finished_at') }}</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="run in visibleRuns" :key="run.id" @click="emit('select', run)">
            <td><code>{{ run.id }}</code></td>
            <td>{{ run.test_set }}</td>
            <td>{{ run.board }}</td>
            <td>{{ run.host }}</td>
            <td><StatusBadge :status="run.status" /></td>
            <td class="numeric">{{ run.pass_count }}</td>
            <td class="numeric"><button class="count-fail" type="button">{{ run.fail_count }}</button></td>
            <td class="numeric">{{ run.skip_count }}</td>
            <td>{{ run.duration }}</td>
            <td>{{ run.owner }}</td>
            <td>{{ formatDateTime(run.started_at) }}</td>
            <td>{{ formatDateTime(run.finished_at) }}</td>
            <td><button type="button">Detail</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
