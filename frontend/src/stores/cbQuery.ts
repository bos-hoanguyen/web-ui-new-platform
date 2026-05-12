/**
 * Pinia store for Codebeamer Query Step state.
 *
 * Persists to localStorage so state survives:
 *  - wizard step navigation (component unmount/remount)
 *  - full page refresh
 *
 * Ephemeral state (loading, error, connection, dropdown option lists) stays
 * in the component since it reflects live API status.
 */
import { defineStore } from 'pinia';
import { ref, watchEffect } from 'vue';
import type { CbItem } from '../types/domain';
import type { QuerySortColumn, SortDirection } from '../components/codebeamerTableSort';

const STORAGE_KEY = 'cbQuery_v1';

interface PersistedState {
  selectedRoot: string;
  selectMode: 'root' | 'feature';
  selectedFeature: number | null;
  features: CbItem[];
  rows: CbItem[];
  checkedIds: string[];
  sortColumn: QuerySortColumn;
  sortDirection: SortDirection;
  filterColumn: QuerySortColumn | null;
  filterValue: string;
}

function loadFromStorage(): Partial<PersistedState> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Partial<PersistedState>) : {};
  } catch {
    return {};
  }
}

function saveToStorage(state: PersistedState): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Silently ignore quota or security errors.
  }
}

export const useCbQueryStore = defineStore('cbQuery', () => {
  const saved = loadFromStorage();

  const selectedRoot    = ref<string>(saved.selectedRoot ?? '');
  const selectMode      = ref<'root' | 'feature'>(saved.selectMode ?? 'root');
  const selectedFeature = ref<number | null>(saved.selectedFeature ?? null);
  const features        = ref<CbItem[]>(saved.features ?? []);
  const rows            = ref<CbItem[]>(saved.rows ?? []);
  // checkedIds is replaced wholesale (new Set()) on mutations so watchEffect tracks it.
  const checkedIds      = ref<Set<string>>(new Set(saved.checkedIds ?? []));
  const sortColumn      = ref<QuerySortColumn>(saved.sortColumn ?? 'cbId');
  const sortDirection   = ref<SortDirection>(saved.sortDirection ?? 'asc');
  const filterColumn    = ref<QuerySortColumn | null>(saved.filterColumn ?? null);
  const filterValue     = ref<string>(saved.filterValue ?? '');

  // Auto-persist whenever any tracked reactive dependency changes.
  // Vue's scheduler batches synchronous mutations, so rapid sequential changes
  // (e.g. clearing rows + checkedIds together) produce a single save call.
  watchEffect(() => {
    saveToStorage({
      selectedRoot:    selectedRoot.value,
      selectMode:      selectMode.value,
      selectedFeature: selectedFeature.value,
      features:        features.value,
      rows:            rows.value,
      checkedIds:      [...checkedIds.value],
      sortColumn:      sortColumn.value,
      sortDirection:   sortDirection.value,
      filterColumn:    filterColumn.value,
      filterValue:     filterValue.value,
    });
  });

  return {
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
  };
});
