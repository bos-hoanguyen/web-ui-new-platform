import { describe, expect, it } from 'vitest';
import type { CbItem } from '../src/types/domain';
import { sortAndFilterRows } from '../src/components/codebeamerTableSort';

function ids(rows: CbItem[]): Array<string | number> {
  return rows.map((row) => row.id);
}

describe('codebeamerTableSort', () => {
  it('sorts CB ID numerically for asc and desc', () => {
    const rows: CbItem[] = [
      { id: '10', name: 'Case 10' },
      { id: 2, name: 'Case 2' },
      { id: '1', name: 'Case 1' },
    ];

    const asc = sortAndFilterRows(rows, { column: 'cbId', direction: 'asc' }, { column: null, value: '' });
    const desc = sortAndFilterRows(rows, { column: 'cbId', direction: 'desc' }, { column: null, value: '' });

    expect(ids(asc)).toEqual(['1', 2, '10']);
    expect(ids(desc)).toEqual(['10', 2, '1']);
  });

  it('sorts test case names naturally, case-insensitively, and stably', () => {
    const rows: CbItem[] = [
      { id: 'A', name: 'Test 2' },
      { id: 'B', name: 'test 10' },
      { id: 'C', name: 'Test 2' },
      { id: 'D', name: 'test 1' },
    ];

    const sorted = sortAndFilterRows(rows, { column: 'name', direction: 'asc' }, { column: null, value: '' });

    expect(ids(sorted)).toEqual(['D', 'A', 'C', 'B']);
  });

  it('sorts automation status by custom priority', () => {
    const rows: CbItem[] = [
      { id: '1', name: 'A', automation_status: 'unknown' },
      { id: '2', name: 'B', automation_status: 'Non-Automatable' },
      { id: '3', name: 'C', automation_status: 'Automated' },
      { id: '4', name: 'D', automation_status: '' },
    ];

    const asc = sortAndFilterRows(rows, { column: 'automationStatus', direction: 'asc' }, { column: null, value: '' });
    const desc = sortAndFilterRows(rows, { column: 'automationStatus', direction: 'desc' }, { column: null, value: '' });

    expect(ids(asc)).toEqual(['3', '2', '1', '4']);
    expect(ids(desc)).toEqual(['1', '4', '2', '3']);
  });

  it('filters rows by selected column only', () => {
    const rows: CbItem[] = [
      { id: '11', name: 'Alpha Suite', automation_status: 'Automated' },
      { id: '12', name: 'Beta Suite', automation_status: 'Non-Automatable' },
      { id: '21', name: 'Gamma', automation_status: 'Automated' },
    ];

    const filteredById = sortAndFilterRows(
      rows,
      { column: 'cbId', direction: 'asc' },
      { column: 'cbId', value: '1' },
    );

    const filteredByStatus = sortAndFilterRows(
      rows,
      { column: 'cbId', direction: 'asc' },
      { column: 'automationStatus', value: 'non-auto' },
    );

    expect(ids(filteredById)).toEqual(['11', '12', '21']);
    expect(ids(filteredByStatus)).toEqual(['12']);
  });

  it('keeps empty and null names last in both sort directions', () => {
    const rows = [
      { id: '1', name: 'Case 2' },
      { id: '2', name: '' },
      { id: '3', name: 'Case 10' },
      { id: '4', name: null },
    ] as unknown as CbItem[];

    const asc = sortAndFilterRows(rows, { column: 'name', direction: 'asc' }, { column: null, value: '' });
    const desc = sortAndFilterRows(rows, { column: 'name', direction: 'desc' }, { column: null, value: '' });

    expect(ids(asc)).toEqual(['1', '3', '2', '4']);
    expect(ids(desc)).toEqual(['3', '1', '2', '4']);
  });
});
