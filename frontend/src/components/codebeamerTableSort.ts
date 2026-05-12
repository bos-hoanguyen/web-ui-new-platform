import type { CbItem } from '../types/domain';

export type QuerySortColumn = 'cbId' | 'name' | 'automationStatus';
export type SortDirection = 'asc' | 'desc';

export interface QuerySortState {
  column: QuerySortColumn;
  direction: SortDirection;
}

export interface QueryFilterState {
  column: QuerySortColumn | null;
  value: string;
}

const nameCollator = new Intl.Collator(undefined, {
  numeric: true,
  sensitivity: 'base',
});

const automationPriority: Record<string, number> = {
  automated: 0,
  'non-automatable': 1,
};

export function sortAndFilterRows(
  rows: CbItem[],
  sort: QuerySortState,
  filter: QueryFilterState,
): CbItem[] {
  const filtered = applyColumnFilter(rows, filter);
  return stableSort(filtered, (left, right) => compareByColumn(left, right, sort));
}

function applyColumnFilter(rows: CbItem[], filter: QueryFilterState): CbItem[] {
  const keyword = filter.value.trim().toLowerCase();
  if (!keyword) return rows;
  if (filter.column === null) return rows;

  const column: QuerySortColumn = filter.column;
  return rows.filter((row) => columnText(row, column).toLowerCase().includes(keyword));
}

function compareByColumn(left: CbItem, right: CbItem, sort: QuerySortState): number {
  const direction = sort.direction === 'asc' ? 1 : -1;

  if (sort.column === 'cbId') {
    return compareNumericId(left.id, right.id) * direction;
  }

  if (sort.column === 'automationStatus') {
    return compareAutomationStatus(left.automation_status, right.automation_status) * direction;
  }

  return compareNaturalName(left.name, right.name, sort.direction);
}

function compareNumericId(left: CbItem['id'], right: CbItem['id']): number {
  const leftNum = toNumber(left);
  const rightNum = toNumber(right);

  if (leftNum === null && rightNum === null) return 0;
  if (leftNum === null) return 1;
  if (rightNum === null) return -1;
  return leftNum - rightNum;
}

function compareNaturalName(
  left: CbItem['name'] | null | undefined,
  right: CbItem['name'] | null | undefined,
  direction: SortDirection,
): number {
  const leftText = normalizeText(left);
  const rightText = normalizeText(right);

  const leftEmpty = leftText.length === 0;
  const rightEmpty = rightText.length === 0;
  if (leftEmpty && rightEmpty) return 0;
  if (leftEmpty) return 1;
  if (rightEmpty) return -1;

  const compared = nameCollator.compare(leftText, rightText);
  return direction === 'asc' ? compared : -compared;
}

function compareAutomationStatus(left: string | undefined, right: string | undefined): number {
  return automationRank(left) - automationRank(right);
}

function automationRank(status: string | undefined): number {
  const normalized = normalizeText(status);
  if (normalized === 'non automatable') return automationPriority['non-automatable'];
  return automationPriority[normalized] ?? 2;
}

function columnText(row: CbItem, column: QuerySortColumn): string {
  if (column === 'cbId') return String(row.id ?? '');
  if (column === 'automationStatus') return normalizeText(row.automation_status);
  return normalizeText(row.name);
}

function normalizeText(value: unknown): string {
  return String(value ?? '').trim().toLowerCase();
}

function toNumber(value: CbItem['id']): number | null {
  const parsed = Number(String(value ?? '').trim());
  return Number.isFinite(parsed) ? parsed : null;
}

function stableSort(rows: CbItem[], compareFn: (left: CbItem, right: CbItem) => number): CbItem[] {
  return rows
    .map((row, index) => ({ row, index }))
    .sort((left, right) => {
      const compared = compareFn(left.row, right.row);
      return compared !== 0 ? compared : left.index - right.index;
    })
    .map(({ row }) => row);
}
