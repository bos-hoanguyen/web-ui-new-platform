<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { api } from '../services/api';
import type { CbItem, CodebeamerComponentRoot, TestCase } from '../types/domain';

const emit = defineEmits<{
  imported: [TestCase[]];
  'selection-changed': [string[]];
}>();

// Root options loaded once on mount
const testSets       = ref<Array<{ id: number; name: string }>>([]);
const testComponents = ref<CodebeamerComponentRoot[]>([]);
const loadingRoot    = ref(true);
const rootError      = ref('');

// Selection state (mirrors web-ui-develop/js/BSP_Testing/testCases.js)
const selectedRoot    = ref('');        // 'set:<id>' | 'component:<id>'
const selectMode      = ref<'root' | 'feature'>('root');
const features        = ref<CbItem[]>([]);
const selectedFeature = ref<number | null>(null);

// Loaded test cases
const rows    = ref<CbItem[]>([]);
const loading = ref(false);
const error   = ref('');
const connection = ref('not tested');

// Inline selection state
const checkedIds = ref<Set<string>>(new Set());
const allChecked = computed(() =>
  rows.value.length > 0 && rows.value.every((r) => checkedIds.value.has(String(r.id))),
);

// ── Init ────────────────────────────────────────────────────────────────────
onMounted(async () => {
  loadingRoot.value = true;
  rootError.value   = '';
  try {
    const [setsRes, compsRes] = await Promise.all([
      api.getTestSets(),
      api.getComponentRoots(),
    ]);
    testSets.value       = setsRes;
    testComponents.value = compsRes.items;
    connection.value     = 'connected';
  } catch {
    rootError.value  = 'Failed to load Codebeamer sources';
    connection.value = 'error';
  } finally {
    loadingRoot.value = false;
  }
});

// ── Handlers ────────────────────────────────────────────────────────────────
async function onRootChange() {
  selectedFeature.value = null;
  features.value        = [];
  rows.value            = [];
  checkedIds.value      = new Set();
  selectMode.value      = 'root';
  error.value           = '';

  const val = selectedRoot.value;
  if (!val) return;

  const colonIdx = val.indexOf(':');
  const type = val.slice(0, colonIdx);
  const id   = Number(val.slice(colonIdx + 1));

  loading.value = true;
  try {
    if (type === 'set') {
      const res = await api.getTestSetItems(id);
      rows.value = res.items;
      emitImported(res.items);
    } else if (type === 'component') {
      const res = await api.getChildrenItems(id);
      features.value   = res.items;
      selectMode.value = 'feature';
    }
  } catch {
    error.value = 'Failed to load items from Codebeamer';
  } finally {
    loading.value = false;
  }
}

async function onFeatureChange() {
  const fid = selectedFeature.value;
  if (!fid) return;

  rows.value       = [];
  checkedIds.value = new Set();
  error.value      = '';
  loading.value    = true;
  try {
    const res = await api.getChildrenItems(fid);
    rows.value = res.items;
    emitImported(res.items);
  } catch {
    error.value = 'Failed to load test cases for this feature';
  } finally {
    loading.value = false;
  }
}

function toggleRow(id: string, checked: boolean) {
  const next = new Set(checkedIds.value);
  checked ? next.add(id) : next.delete(id);
  checkedIds.value = next;
  emit('selection-changed', [...next]);
}

function toggleAll(checked: boolean) {
  checkedIds.value = checked
    ? new Set(rows.value.map((r) => String(r.id)))
    : new Set();
  emit('selection-changed', [...checkedIds.value]);
}

// ── Helpers ─────────────────────────────────────────────────────────────────
function emitImported(items: CbItem[]) {
  const cases = cbItemsToTestCases(items);
  emit('imported', cases);
}

function cbItemsToTestCases(items: CbItem[]): TestCase[] {
  return items
    .filter((item) => typeof item.id === 'string')
    .map((item) => ({
      id:               String(item.id),
      name:             item.name,
      priority:         (item.priority ?? 'Medium') as TestCase['priority'],
      component:        item.component ?? '-',
      status:           (item.status ?? 'Approved') as TestCase['status'],
      owner:            item.owner ?? '-',
      estimate:         item.estimate ?? '-',
      automation_status: item.automation_status ?? '-',
      last_updated:     item.last_updated ?? '',
    }));
}

function automationBadge(status: string | undefined): string {
  const s = (status ?? '').toLowerCase();
  if (s === 'automated') return 'badge-automated';
  if (s === 'manual') return 'badge-manual';
  return 'badge-neutral';
}
</script>

<template>
  <section class="step-panel">
    <div class="step-header">
      <p class="eyebrow">Structured Data Console</p>
      <h2>Codebeamer Test Source</h2>
      <p class="hero-copy">
        Select a <strong>Test Set</strong> or <strong>Test Component</strong> — test cases will
        appear below for inline review and selection.
      </p>
    </div>

    <!-- Root loading skeleton -->
    <div v-if="loadingRoot" class="loading-state">Loading Codebeamer sources…</div>
    <div v-else-if="rootError" class="error-banner">{{ rootError }}</div>

    <div v-else class="form-grid">
      <!-- Primary dropdown: Test Set / Test Component -->
      <label class="form-field">
        Test Source
        <select v-model="selectedRoot" @change="onRootChange" :disabled="loading">
          <option value="">Please choose test…</option>
          <optgroup label="Test Set">
            <option v-for="s in testSets" :key="s.id" :value="`set:${s.id}`">{{ s.name }}</option>
          </optgroup>
          <optgroup label="Test Component">
            <option v-for="c in testComponents" :key="c.id" :value="`component:${c.id}`">
              {{ c.name }}{{ c.child_count ? ` (${c.child_count})` : '' }}
            </option>
          </optgroup>
        </select>
      </label>

      <!-- Feature dropdown (shown only when a component is selected) -->
      <label v-if="selectMode === 'feature'" class="form-field">
        Test Feature
        <select v-model="selectedFeature" @change="onFeatureChange" :disabled="loading">
          <option :value="null">Please choose test feature…</option>
          <option v-for="f in features" :key="f.id" :value="f.id">{{ f.name }}</option>
        </select>
      </label>
    </div>

    <!-- Status bar -->
    <div class="toolbar">
      <span class="connection-chip">Connection: {{ connection }}</span>
      <span v-if="loading" class="loading-inline">Loading…</span>
      <template v-else-if="rows.length">
        <span>{{ rows.length }} test case(s) loaded</span>
        <span v-if="checkedIds.size">· {{ checkedIds.size }} selected</span>
      </template>
      <span v-if="error" class="error-inline">{{ error }}</span>
    </div>

    <!-- Inline test case table with selection -->
    <div v-if="rows.length" class="table-wrap compact tc-inline-table">
      <table>
        <thead>
          <tr>
            <th>
              <input
                type="checkbox"
                :checked="allChecked"
                :indeterminate="checkedIds.size > 0 && !allChecked"
                @change="toggleAll(($event.target as HTMLInputElement).checked)"
                title="Select / deselect all"
              />
            </th>
            <th>CB ID</th>
            <th>Test Case Name</th>
            <th>Automation Status</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in rows"
            :key="row.id"
            :class="{ 'row-selected': checkedIds.has(String(row.id)) }"
            @click.stop="toggleRow(String(row.id), !checkedIds.has(String(row.id)))"
          >
            <td>
              <input
                type="checkbox"
                :checked="checkedIds.has(String(row.id))"
                @change.stop="toggleRow(String(row.id), ($event.target as HTMLInputElement).checked)"
                @click.stop
              />
            </td>
            <td><code>{{ row.id }}</code></td>
            <td>{{ row.name }}</td>
            <td>
              <span :class="['auto-badge', automationBadge(row.automation_status)]">
                {{ row.automation_status || '—' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <footer v-if="rows.length" class="selection-summary">
      {{ checkedIds.size }} / {{ rows.length }} selected
      <button
        v-if="checkedIds.size < rows.length"
        type="button"
        class="link-btn"
        @click="toggleAll(true)"
      >Select all</button>
      <button
        v-if="checkedIds.size > 0"
        type="button"
        class="link-btn"
        @click="toggleAll(false)"
      >Clear</button>
    </footer>
  </section>
</template>

