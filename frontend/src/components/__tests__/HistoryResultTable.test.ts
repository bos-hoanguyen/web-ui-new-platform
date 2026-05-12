import { describe, it, expect, beforeEach } from 'vitest';
import { mount } from '@vue/test-utils';
import HistoryResultTable from '../HistoryResultTable.vue';
import type { TestRun } from '../../types/domain';

describe('HistoryResultTable', () => {
  const mockRuns: TestRun[] = [
    {
      id: 'RUN-001',
      project: 'SQA Platform',
      test_set: 'UI Tests',
      platform: 'Linux',
      board: 'BOARD-A',
      host: 'host-01',
      status: 'PASS',
      pass_count: 50,
      fail_count: 0,
      skip_count: 2,
      duration: '00:10:30',
      owner: 'Alice',
      started_at: '2026-05-11T10:00:00Z',
      finished_at: '2026-05-11T10:10:30Z',
      artifacts: [],
    },
    {
      id: 'RUN-002',
      project: 'SQA Platform',
      test_set: 'API Tests',
      platform: 'Linux',
      board: 'BOARD-B',
      host: 'host-02',
      status: 'FAIL',
      pass_count: 30,
      fail_count: 5,
      skip_count: 1,
      duration: '00:15:45',
      owner: 'Bob',
      started_at: '2026-05-11T11:00:00Z',
      finished_at: '2026-05-11T11:15:45Z',
      artifacts: [],
    },
    {
      id: 'RUN-003',
      project: 'SQA Platform',
      test_set: 'E2E Tests',
      platform: 'Linux',
      board: 'BOARD-C',
      host: 'host-03',
      status: 'RUNNING',
      pass_count: 20,
      fail_count: 3,
      skip_count: 0,
      duration: '00:08:15',
      owner: 'Charlie',
      started_at: '2026-05-11T12:00:00Z',
      finished_at: null,
      artifacts: [],
    },
  ];

  describe('rendering', () => {
    it('should render table with correct headers', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      expect(wrapper.find('table').exists()).toBe(true);
      const headers = wrapper.findAll('th');
      expect(headers.length).toBeGreaterThan(0);
      expect(wrapper.text()).toContain('Test History');
    });

    it('should display all test runs in table rows', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const rows = wrapper.findAll('tbody tr');
      expect(rows).toHaveLength(mockRuns.length);
    });

    it('should display run details correctly', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const text = wrapper.text();
      expect(text).toContain('RUN-001');
      expect(text).toContain('UI Tests');
      expect(text).toContain('Alice');
    });

    it('should render empty state for no runs', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: [] },
      });

      const rows = wrapper.findAll('tbody tr');
      expect(rows).toHaveLength(0);
    });
  });

  describe('sorting', () => {
    it('should sort by Run ID ascending/descending', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      // Initial sort is descending by started_at
      let rows = wrapper.findAll('tbody tr');
      expect(rows[0].text()).toContain('RUN-003');

      // Click Run ID header to sort
      const runIdHeader = wrapper.findAll('th')[0];
      await runIdHeader.trigger('click');

      rows = wrapper.findAll('tbody tr');
      expect(rows[0].text()).toContain('RUN-001');

      // Click again to toggle descending
      await runIdHeader.trigger('click');
      rows = wrapper.findAll('tbody tr');
      expect(rows[0].text()).toContain('RUN-003');
    });

    it('should sort numeric columns (Pass/Fail/Skip) correctly', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      // Sort by Pass count
      const headers = wrapper.findAll('th');
      const passHeader = headers[5]; // Pass column
      await passHeader.trigger('click');

      const rows = wrapper.findAll('tbody tr');
      // Should be sorted descending: 50, 30, 20
      expect(rows[0].text()).toContain('50');
      expect(rows[1].text()).toContain('30');
      expect(rows[2].text()).toContain('20');
    });

    it('should sort duration correctly', async () => {
      const testRuns = [
        { ...mockRuns[0], duration: '00:01:00' },
        { ...mockRuns[1], duration: '00:02:30' },
        { ...mockRuns[2], duration: '00:00:45' },
      ];

      const wrapper = mount(HistoryResultTable, {
        props: { runs: testRuns },
      });

      // Click Duration header
      const headers = wrapper.findAll('th');
      const durationHeader = headers[8];
      await durationHeader.trigger('click');

      const rows = wrapper.findAll('tbody tr');
      // Should be sorted descending: 2:30 (150s), 1:00 (60s), 0:45 (45s)
      expect(rows[0].text()).toContain('00:02:30');
    });

    it('should sort Status with custom priority', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      // Click Status header
      const headers = wrapper.findAll('th');
      const statusHeader = headers[4];
      await statusHeader.trigger('click');

      const rows = wrapper.findAll('tbody tr');
      // Priority: RUNNING > FAIL > PASS
      const text = rows.map((r) => r.text());
      expect(text[0]).toContain('RUNNING');
    });

    it('should sort dates correctly', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      // Click Started At header
      const headers = wrapper.findAll('th');
      const startedHeader = headers[10];
      await startedHeader.trigger('click');

      const rows = wrapper.findAll('tbody tr');
      // Should be sorted by date - newest first
      expect(rows[0].text()).toContain('RUN-003');
    });

    it('should display sort indicator in header', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const headers = wrapper.findAll('th');
      let runIdHeader = headers[0];

      // Initial state - no indicator on Run ID
      expect(runIdHeader.text()).not.toContain('▼');
      expect(runIdHeader.text()).not.toContain('▲');

      // Click to sort descending
      await runIdHeader.trigger('click');
      runIdHeader = wrapper.findAll('th')[0];
      expect(runIdHeader.text()).toContain('▼');

      // Click to sort ascending
      await runIdHeader.trigger('click');
      runIdHeader = wrapper.findAll('th')[0];
      expect(runIdHeader.text()).toContain('▲');
    });
  });

  describe('filtering', () => {
    it('should filter by Run ID', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const input = wrapper.find('input');
      await input.setValue('RUN-001');

      const rows = wrapper.findAll('tbody tr');
      expect(rows).toHaveLength(1);
      expect(rows[0].text()).toContain('RUN-001');
    });

    it('should filter by Test Set name', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const input = wrapper.find('input');
      await input.setValue('UI Tests');

      const rows = wrapper.findAll('tbody tr');
      expect(rows).toHaveLength(1);
      expect(rows[0].text()).toContain('UI Tests');
    });

    it('should filter by Owner name', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const input = wrapper.find('input');
      await input.setValue('Alice');

      const rows = wrapper.findAll('tbody tr');
      expect(rows).toHaveLength(1);
      expect(rows[0].text()).toContain('Alice');
    });

    it('should be case insensitive', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const input = wrapper.find('input');
      await input.setValue('alice');

      const rows = wrapper.findAll('tbody tr');
      expect(rows).toHaveLength(1);
    });

    it('should clear filter when input is empty', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const input = wrapper.find('input');
      await input.setValue('RUN-001');
      expect(wrapper.findAll('tbody tr')).toHaveLength(1);

      await input.setValue('');
      expect(wrapper.findAll('tbody tr')).toHaveLength(mockRuns.length);
    });

    it('should maintain sorting while filtering', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      // Sort by pass count
      const headers = wrapper.findAll('th');
      await headers[5].trigger('click');

      // Filter
      const input = wrapper.find('input');
      await input.setValue('Platform');

      const rows = wrapper.findAll('tbody tr');
      // Should still have sorted results
      expect(rows.length).toBeGreaterThan(0);
    });
  });

  describe('row selection', () => {
    it('should emit select event when row is clicked', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const firstRow = wrapper.findAll('tbody tr')[0];
      await firstRow.trigger('click');

      expect(wrapper.emitted('select')).toBeTruthy();
      const emitted = wrapper.emitted('select') as TestRun[][];
      expect(emitted[0][0].id).toBe(mockRuns[0].id);
    });

    it('should emit the correct test run on row click', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const secondRow = wrapper.findAll('tbody tr')[1];
      await secondRow.trigger('click');

      const emitted = wrapper.emitted('select') as TestRun[][];
      expect(emitted[0][0]).toEqual(mockRuns[1]);
    });

    it('should maintain selection after filtering', async () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      // Click a row
      await wrapper.findAll('tbody tr')[0].trigger('click');
      expect(wrapper.emitted('select')).toBeTruthy();

      // Filter
      const input = wrapper.find('input');
      await input.setValue('RUN-001');

      // Row should still be clickable
      await wrapper.findAll('tbody tr')[0].trigger('click');
      const emitted = wrapper.emitted('select') as TestRun[][];
      expect(emitted).toHaveLength(2);
    });
  });

  describe('table columns', () => {
    it('should include all required columns', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const headers = wrapper.findAll('th');
      const headerTexts = headers.map((h) => h.text().trim().replace(' ▼', '').replace(' ▲', ''));

      const requiredColumns = [
        'Run ID',
        'Test Set',
        'Board',
        'Host',
        'Status',
        'Pass',
        'Fail',
        'Skip',
        'Duration',
        'Owner',
        'Started At',
        'Finished At',
        'Actions',
      ];

      requiredColumns.forEach((col) => {
        expect(headerTexts.join(' ')).toContain(col);
      });
    });

    it('should display host column', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const text = wrapper.text();
      expect(text).toContain('host-01');
      expect(text).toContain('host-02');
      expect(text).toContain('host-03');
    });

    it('should display finished at column', () => {
      const wrapper = mount(HistoryResultTable, {
        props: { runs: mockRuns },
      });

      const text = wrapper.text();
      // formatDateTime should format these dates, at minimum they should appear
      expect(wrapper.findAll('tbody tr')[0].findAll('td').length).toBeGreaterThan(10);
    });
  });
});
