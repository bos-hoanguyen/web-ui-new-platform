import { defineStore } from 'pinia';
import { api } from '../services/api';
import type { ChartWidget, DashboardFilter, DeviceHost, KpiCard, RunningRun, TestCase, TestRun } from '../types/domain';

const EMPTY_FILTERS: DashboardFilter = {
  date_range: 'Last 14 days',
  project: 'All Projects',
  platform: 'All Platforms',
  board: 'All Boards',
  status: 'All Statuses',
  owner: 'All Owners',
  test_set: 'All Test Sets',
};

interface DashboardState {
  filters: DashboardFilter;
  kpis: KpiCard[];
  charts: ChartWidget[];
  history: TestRun[];
  running: RunningRun[];
  testCases: TestCase[];
  devices: DeviceHost[];
  selectedRun: TestRun | null;
  editMode: boolean;
  layoutDirty: boolean;
  loading: boolean;
  error: string | null;
}

const SYSTEM_FALLBACK = 'System not specified';

function toIsoOrNow(value: unknown): string {
  const text = String(value ?? '').trim();
  if (!text) return new Date().toISOString();
  const parsed = new Date(text);
  if (Number.isNaN(parsed.getTime())) return new Date().toISOString();
  return parsed.toISOString();
}

function toDuration(value: unknown): string {
  const text = String(value ?? '').trim();
  return text || '00:00:00';
}

function toRunStatus(value: unknown): TestRun['status'] {
  const status = api.normalizeRunStatus(value);
  return status;
}

function extractArray(payload: unknown): Record<string, unknown>[] {
  if (Array.isArray(payload)) return payload as Record<string, unknown>[];
  const body = (payload ?? {}) as Record<string, unknown>;
  const candidates = ['test_runs', 'runs', 'sessions', 'data', 'items'];
  for (const key of candidates) {
    const item = body[key];
    if (Array.isArray(item)) return item as Record<string, unknown>[];
  }
  return [];
}

function normalizeHistoryRuns(payload: unknown): TestRun[] {
  return extractArray(payload)
    .filter((row) => String(row.test_run_name ?? row.run_name ?? row.id ?? '').trim())
    .map((row, index) => {
      const pass = Number(row.passed ?? row.pass_count ?? 0) || 0;
      const fail = Number(row.failed ?? row.fail_count ?? 0) || 0;
      const skip = Number(row.skipped ?? row.skip_count ?? 0) || 0;
      const runId = String(row.session_id ?? row.id ?? row.date_id ?? `RUN-${index + 1}`);
      return {
        id: runId,
        project: String(row.project ?? 'SQA Platform'),
        test_set: String(row.test_set_name ?? row.test_set ?? row.test_run_name ?? 'Unknown Test Set'),
        platform: String(row.platform ?? 'Linux'),
        board: String(row.board ?? '-'),
        host: String(row.host ?? '-'),
        status: toRunStatus(row.status ?? row.session_status),
        pass_count: pass,
        fail_count: fail,
        skip_count: skip,
        duration: toDuration(row.duration),
        owner: String(row.user ?? row.owner ?? '-'),
        started_at: toIsoOrNow(row.saved_at ?? row.started_at ?? row.created_at),
        finished_at: toIsoOrNow(row.finished_at ?? row.updated_at),
        artifacts: Array.isArray(row.artifacts) ? row.artifacts.map((item) => String(item)) : [],
      } satisfies TestRun;
    });
}

function normalizeRunningRuns(history: TestRun[]): RunningRun[] {
  return history
    .filter((run) => run.status === 'RUNNING')
    .slice(0, 6)
    .map((run) => ({
      id: run.id,
      title: run.test_set,
      board: run.board,
      host: run.host,
      progress: Math.max(5, Math.min(95, run.pass_count + run.fail_count + run.skip_count)),
      elapsed: run.duration,
      eta: 'TBD',
      phase: 'Executing test cases',
      status: run.status,
      session_id: run.id,
    }));
}

function normalizeDevices(payload: unknown): DeviceHost[] {
  const body = (payload ?? {}) as Record<string, unknown>;

  if (Array.isArray(body.items)) {
    return (body.items as Record<string, unknown>[]).map((item) => ({
      system: String(item.system ?? item.system_name ?? item.systemName ?? SYSTEM_FALLBACK),
      board: String(item.board ?? item.id ?? '-'),
      status: String(item.status ?? 'Free') as DeviceHost['status'],
      host: String(item.host ?? '-'),
      owner: String(item.owner ?? 'Lab'),
      last_used: String(item.last_used ?? ''),
      capabilities: Array.isArray(item.capabilities) ? item.capabilities.map((entry) => String(entry)) : [],
    }));
  }

  const boardsRaw = Array.isArray(body.boards) ? body.boards : [];
  const hostsRaw = Array.isArray(body.hosts) ? body.hosts : [];

  return boardsRaw.map((board, index) => {
    const boardObj = typeof board === 'string' ? { id: board, is_used: false } : (board as Record<string, unknown>);
    const boardId = String(boardObj.id ?? boardObj.board ?? `BOARD-${index + 1}`);
    return {
      system: String(boardObj.system ?? boardObj.system_name ?? boardObj.systemName ?? SYSTEM_FALLBACK),
      board: boardId,
      status: Boolean(boardObj.is_used) ? 'Running' : 'Free',
      host: String(hostsRaw[index] ?? hostsRaw[0] ?? '-'),
      owner: 'Lab',
      last_used: '',
      capabilities: [String(boardObj.power_status ?? 'standard')],
    };
  });
}

function normalizeAutomationCases(payload: unknown): TestCase[] {
  const body = (payload ?? {}) as Record<string, unknown>;
  const rows = Array.isArray(body.items) ? (body.items as Record<string, unknown>[]) : [];
  return rows
    .filter((item) => String(item.id ?? '').trim())
    .slice(0, 100)
    .map((item) => ({
      id: String(item.id),
      name: String(item.name ?? item.title ?? item.id),
      priority: 'Medium',
      component: String(item.component ?? '-'),
      status: 'Approved',
      owner: String(item.owner ?? '-'),
      estimate: '-',
      automation_status: String(item.automation_status ?? '-'),
      requirement_link: null,
      last_updated: new Date().toISOString(),
    }));
}

function computeKpis(history: TestRun[], runningCount: number): KpiCard[] {
  const total = history.length;
  const passedRuns = history.filter((run) => run.status === 'PASS').length;
  const failedRuns = history.filter((run) => run.status === 'FAIL').length;
  const passRate = total > 0 ? `${Math.round((passedRuns / total) * 100)}%` : '0%';

  return [
    {
      label: 'Total Runs',
      value: String(total),
      trend: `${runningCount} running`,
      tone: 'running',
      sparkline: [Math.max(1, total - 3), Math.max(1, total - 2), Math.max(1, total - 1), total],
    },
    {
      label: 'Pass Rate',
      value: passRate,
      trend: `${passedRuns} pass / ${failedRuns} fail`,
      tone: passedRuns >= failedRuns ? 'pass' : 'fail',
      sparkline: [40, 52, 60, 68, 73, Number(passRate.replace('%', '')) || 0],
    },
    {
      label: 'Active Runs',
      value: String(runningCount),
      trend: runningCount > 0 ? 'Live execution ongoing' : 'No active run',
      tone: runningCount > 0 ? 'running' : 'neutral',
      sparkline: [0, 1, 0, runningCount],
    },
  ];
}

export const useDashboardStore = defineStore('dashboard', {
  state: (): DashboardState => ({
    filters: { ...EMPTY_FILTERS },
    kpis: [],
    charts: [],
    history: [],
    running: [],
    testCases: [],
    devices: [],
    selectedRun: null,
    editMode: false,
    layoutDirty: false,
    loading: false,
    error: null,
  }),
  getters: {
    filteredHistory(state): TestRun[] {
      return state.history.filter((run) => {
        const statusMatch = state.filters.status === 'All Statuses' || run.status === state.filters.status;
        const projectMatch = state.filters.project === 'All Projects' || run.project === state.filters.project;
        const boardMatch = state.filters.board === 'All Boards' || run.board === state.filters.board;
        return statusMatch && projectMatch && boardMatch;
      });
    },
    activeFilterCount(state): number {
      return Object.values(state.filters).filter((value) => !String(value).startsWith('All') && value !== 'Last 14 days').length;
    },
  },
  actions: {
    async refresh() {
      this.loading = true;
      this.error = null;

      try {
        const [homeRes, runsRes, devicesRes, casesRes] = await Promise.allSettled([
          api.getHome(),
          api.listResultManagerRuns(),
          api.getDevices(),
          api.getAutomationStatus(),
        ]);

        const home = homeRes.status === 'fulfilled' ? homeRes.value : null;
        const history = runsRes.status === 'fulfilled' ? normalizeHistoryRuns(runsRes.value) : [];
        const running = normalizeRunningRuns(history);
        const devices = devicesRes.status === 'fulfilled' ? normalizeDevices(devicesRes.value) : [];
        const testCases = casesRes.status === 'fulfilled' ? normalizeAutomationCases(casesRes.value) : [];

        this.filters = home?.filters ?? { ...EMPTY_FILTERS };
        this.charts = home?.charts ?? this.charts;
        this.history = history.length ? history : (home?.history ?? []);
        this.running = running.length ? running : (home?.running ?? []);
        this.devices = devices.length ? devices : (home?.devices ?? []);
        this.testCases = testCases.length ? testCases : (home?.test_cases ?? []);
        this.kpis = computeKpis(this.history, this.running.length);

        if (this.charts.length === 0) {
          this.charts = [
            {
              id: 'chart-pass-rate',
              title: 'Pass / Fail Trend',
              subtitle: 'Derived from Results Manager history',
              type: 'trend',
              size: 'wide',
              source: 'results-manager',
              metric: 'pass_rate',
              group_by: 'run',
              refresh_interval: 60,
            },
          ];
        }
      } catch (err) {
        this.error = err instanceof Error ? err.message : 'Failed to load dashboard data';
      } finally {
        this.loading = false;
      }
    },
    setFilter<K extends keyof DashboardFilter>(key: K, value: DashboardFilter[K]) {
      this.filters[key] = value;
    },
    clearFilters() {
      this.filters = { ...EMPTY_FILTERS };
    },
    addChart(chart: ChartWidget) {
      this.charts.push(chart);
      this.layoutDirty = true;
    },
    removeChart(id: string) {
      this.charts = this.charts.filter((chart) => chart.id !== id);
      this.layoutDirty = true;
    },
    duplicateChart(chart: ChartWidget) {
      this.addChart({ ...chart, id: `${chart.id}-copy-${Date.now()}`, title: `${chart.title} Copy` });
    },
    moveChart(fromIndex: number, toIndex: number) {
      if (fromIndex === toIndex || fromIndex < 0 || toIndex < 0) return;
      const next = [...this.charts];
      const [item] = next.splice(fromIndex, 1);
      next.splice(toIndex, 0, item);
      this.charts = next;
      this.layoutDirty = true;
    },
    saveLayout() {
      this.layoutDirty = false;
    },
  },
});
