<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { api } from '../services/api';
import type { CbItem, CodebeamerComponentRoot, TestCase } from '../types/domain';
import { sortAndFilterRows, type QuerySortColumn, type SortDirection } from './codebeamerTableSort';
import { useCbQueryStore } from '../stores/cbQuery';

const emit = defineEmits<{
  imported: [TestCase[]];
  'selection-changed': [string[]];
}>();

// ── Persisted state (survives step navigation and page refresh via localStorage) ──
const store = useCbQueryStore();
const {
  selectedRoot,
  selectMode,
  selectedFeature,
  features,
  rows,
  checkedIds,
  sortColumn,
  sortDirection,
  filterColumn,
  filterValue,
} = storeToRefs(store);

// ── Ephemeral state (always fresh on mount) ──────────────────────────────────
const testSets       = ref<Array<{ id: number; name: string }>>([]);
const testComponents = ref<CodebeamerComponentRoot[]>([]);
const loadingRoot    = ref(true);
const rootError      = ref('');

const loading    = ref(false);
const error      = ref('');
const connection = ref('not tested');
const activeMenuColumn = ref<QuerySortColumn | null>(null);
const hoveredRowId     = ref<string | null>(null);

const sortableColumns: Array<{ key: QuerySortColumn; label: string }> = [
  { key: 'cbId', label: 'CB ID' },
  { key: 'name', label: 'Test Case Name' },
  { key: 'automationStatus', label: 'Automation Status' },
];

const visibleRows = computed(() =>
  sortAndFilterRows(
    rows.value,
    { column: sortColumn.value, direction: sortDirection.value },
    { column: filterColumn.value, value: filterValue.value },
  ),
);

const allChecked = computed(() =>
  visibleRows.value.length > 0 && visibleRows.value.every((r) => checkedIds.value.has(String(r.id))),
);

function getStepsForRow(row: CbItem): string[] {
  return row.steps ?? [];
}

function hasSteps(row: CbItem): boolean {
  return (row.steps ?? []).length > 0;
}

// ── Init ────────────────────────────────────────────────────────────────────
onMounted(async () => {
  document.addEventListener('click', onDocumentClick);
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

  // Re-emit cached rows so parent (ConfigurationView) gets selection context
  // on remount without a full refetch.
  if (rows.value.length > 0) {
    emitImported(rows.value);
    emit('selection-changed', [...checkedIds.value]);
  }
});

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick);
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

/** Re-fetch rows for the current selection without resetting sort/filter/selection. */
async function refresh() {
  const val = selectedRoot.value;
  if (!val || loading.value) return;

  const colonIdx = val.indexOf(':');
  const type = val.slice(0, colonIdx);
  const id   = Number(val.slice(colonIdx + 1));

  loading.value = true;
  error.value   = '';
  try {
    if (type === 'set') {
      const res = await api.getTestSetItems(id);
      rows.value = res.items;
      emitImported(res.items);
    } else if (type === 'component' && selectedFeature.value) {
      const res = await api.getChildrenItems(selectedFeature.value);
      rows.value = res.items;
      emitImported(res.items);
    }
  } catch {
    error.value = 'Failed to refresh items from Codebeamer';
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
    ? new Set(visibleRows.value.map((r) => String(r.id)))
    : new Set();
  emit('selection-changed', [...checkedIds.value]);
}

function onDocumentClick(event: MouseEvent) {
  const target = event.target as HTMLElement | null;
  if (target?.closest('.sort-header-cell')) return;
  activeMenuColumn.value = null;
}

function toggleSortMenu(column: QuerySortColumn) {
  activeMenuColumn.value = activeMenuColumn.value === column ? null : column;
}

function setSort(column: QuerySortColumn, direction: SortDirection) {
  sortColumn.value    = column;
  sortDirection.value = direction;
}

function sortArrow(column: QuerySortColumn): string {
  if (sortColumn.value !== column) return '↕';
  return sortDirection.value === 'asc' ? '↑' : '↓';
}

function onFilterInput(column: QuerySortColumn, value: string) {
  filterColumn.value = column;
  filterValue.value = value;
}

function filterValueFor(column: QuerySortColumn): string {
  return filterColumn.value === column ? filterValue.value : '';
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
      <button
        type="button"
        class="refresh-btn"
        :disabled="loading || !selectedRoot"
        @click="refresh"
        title="Re-fetch test cases from Codebeamer (keeps sort, filter &amp; selection)"
      >↺ Refresh</button>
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
            <th v-for="column in sortableColumns" :key="column.key" class="sort-header-cell">
              <button type="button" class="sort-trigger" @click.stop="toggleSortMenu(column.key)">
                <span>{{ column.label }}</span>
                <span class="sort-arrow" aria-hidden="true">{{ sortArrow(column.key) }}</span>
              </button>
              <div v-if="activeMenuColumn === column.key" class="sort-menu" @click.stop>
                <button type="button" class="sort-menu-item" @click="setSort(column.key, 'asc')">
                  ↑ Ascending
                </button>
                <button type="button" class="sort-menu-item" @click="setSort(column.key, 'desc')">
                  ↓ Descending
                </button>
                <label class="sort-filter-field">
                  Filter name input
                  <input
                    type="text"
                    :value="filterValueFor(column.key)"
                    @input="onFilterInput(column.key, ($event.target as HTMLInputElement).value)"
                    placeholder="Type to filter"
                  />
                </label>
              </div>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in visibleRows"
            :key="row.id"
            :class="{ 'row-selected': checkedIds.has(String(row.id)) }"
            @click.stop="toggleRow(String(row.id), !checkedIds.has(String(row.id)))"
            @mouseenter="hoveredRowId = String(row.id)"
            @mouseleave="hoveredRowId = null"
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
            <td class="tc-name-cell">
              {{ row.name }}
              <!-- Tooltip container -->
              <div v-if="hoveredRowId === String(row.id)" class="steps-tooltip">
                <div class="steps-tooltip-header">Steps:</div>
                <ul v-if="hasSteps(row)" class="steps-list">
                  <li v-for="(step, idx) in getStepsForRow(row)" :key="idx" class="step-item">
                    {{ step }}
                  </li>
                </ul>
                <div v-else class="no-steps-message">No steps available</div>
              </div>
            </td>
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

<style scoped>
.refresh-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid var(--border, #444);
  border-radius: 8px;
  background: transparent;
  color: var(--cyan, #22d3ee);
  font: 600 12px 'JetBrains Mono', monospace;
  cursor: pointer;
  transition: background 0.15s, opacity 0.15s;
}
.refresh-btn:hover:not(:disabled) {
  background: rgba(34, 211, 238, 0.1);
}
.refresh-btn:disabled {
  opacity: 0.4;
  cursor: default;
}

.tc-name-cell {
  position: relative;
  max-width: 300px;
  word-break: break-word;
  overflow: visible;
}

.steps-tooltip {
  position: absolute;
  z-index: 1000;
  top: 100%;
  left: 0;
  margin-top: 4px;
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  padding: 12px;
  max-width: 400px;
  max-height: 300px;
  overflow-y: auto;
  font-size: 0.875rem;
  line-height: 1.5;
}

.steps-tooltip-header {
  font-weight: 600;
  margin-bottom: 8px;
  color: #1f2937;
}

.steps-list {
  list-style: decimal;
  margin: 0;
  padding-left: 20px;
}

.step-item {
  margin-bottom: 6px;
  color: #374151;
}

.no-steps-message {
  color: #6b7280;
  font-style: italic;
  padding: 4px 0;
}
</style>