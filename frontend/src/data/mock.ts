import type { ChartWidget, DashboardFilter, DashboardHome, DeviceHost, KpiCard, RunningRun, TestCase, TestRun, User } from '../types/domain';

export const currentUser: User = {
  id: '',
  name: '',
  email: '',
  role: '',
  title: '',
  avatar: '',
};

export const defaultFilters: DashboardFilter = {
  date_range: 'Last 14 days',
  project: 'All Projects',
  platform: 'All Platforms',
  board: 'All Boards',
  status: 'All Statuses',
  owner: 'All Owners',
  test_set: 'All Test Sets',
};

export const kpis: KpiCard[] = [
  { label: 'Total Runs', value: '1,284', trend: '+8.4% vs last week', tone: 'neutral', sparkline: [18, 21, 19, 25, 31, 29, 34] },
  { label: 'Pass Rate', value: '94.2%', trend: '+2.1% vs last week', tone: 'pass', sparkline: [82, 86, 84, 89, 91, 93, 94] },
  { label: 'Fail Rate', value: '4.7%', trend: '-1.2% vs last week', tone: 'fail', sparkline: [8, 7, 6, 7, 5, 5, 4] },
  { label: 'Running', value: '3', trend: '2 queued', tone: 'running', sparkline: [1, 2, 2, 3, 3, 2, 3] },
  { label: 'Critical Fail', value: '11', trend: 'CAN, Boot, Memory', tone: 'warning', sparkline: [16, 15, 14, 12, 13, 11, 11] },
  { label: 'Avg Duration', value: '37m', trend: '-5m improvement', tone: 'pass', sparkline: [48, 46, 43, 42, 40, 38, 37] },
];

export const charts: ChartWidget[] = [
  { id: 'chart-pass-fail', title: 'Pass / Fail Trend', subtitle: 'Daily history under active filters', type: 'trend', size: 'wide', source: 'History DB', metric: 'pass_fail', group_by: 'date', refresh_interval: 60, data: [{ day: 'Mon', pass: 91, fail: 9 }, { day: 'Tue', pass: 94, fail: 6 }, { day: 'Wed', pass: 88, fail: 12 }, { day: 'Thu', pass: 96, fail: 4 }, { day: 'Fri', pass: 93, fail: 7 }] },
  { id: 'chart-failure-category', title: 'Failure Category Breakdown', subtitle: 'Top failure classes', type: 'bar', size: 'normal', source: 'Result DB', metric: 'failures', group_by: 'category', refresh_interval: 60, data: [{ label: 'Timeout', value: 42 }, { label: 'CAN Signal', value: 31 }, { label: 'Environment', value: 18 }, { label: 'Assertion', value: 14 }, { label: 'Token', value: 9 }] },
  { id: 'chart-stability', title: 'Test Stability Heatmap', subtitle: 'Flaky behavior across board pool', type: 'heatmap', size: 'normal', source: 'History DB', metric: 'stability', group_by: 'board', refresh_interval: 120 },
  { id: 'chart-device-runtime', title: 'Device Usage / Runtime', subtitle: 'Lab utilization and duration', type: 'timeline', size: 'wide', source: 'Runner Metrics', metric: 'duration', group_by: 'device', refresh_interval: 60 },
  { id: 'chart-distribution', title: 'Result Distribution', subtitle: 'Pass, fail, skipped, blocked', type: 'donut', size: 'normal', source: 'History DB', metric: 'status_distribution', group_by: 'status', refresh_interval: 60 },
  { id: 'chart-scatter', title: 'Duration vs Failure', subtitle: 'Regression risk outliers', type: 'scatter', size: 'normal', source: 'Analytics', metric: 'duration_failure', group_by: 'test_set', refresh_interval: 60 },
];

export const running: RunningRun[] = [
  { id: 'RUN-3001', title: 'BSP Smoke', board: 'BOS-AURIX-01', host: 'lab-host-03', progress: 42, elapsed: '00:18:32', eta: '00:24:10', phase: 'Executing TC-BOOT-019', status: 'RUNNING' },
  { id: 'RUN-3002', title: 'CAN Regression', board: 'BOS-S32G-02', host: 'lab-host-04', progress: 78, elapsed: '00:31:11', eta: '00:08:02', phase: 'Collecting CAN traces', status: 'RUNNING' },
  { id: 'RUN-3003', title: 'AI Runtime', board: 'BOS-J721E-03', host: 'lab-host-05', progress: 16, elapsed: '00:06:45', eta: '00:35:20', phase: 'Preparing model artifacts', status: 'RUNNING' },
];

export const history: TestRun[] = Array.from({ length: 18 }, (_, idx) => {
  const statuses: TestRun['status'][] = ['PASS', 'FAIL', 'PASS', 'BLOCKED', 'PASS', 'FAIL', 'SKIPPED', 'PASS'];
  const boards = ['BOS-AURIX-01', 'BOS-S32G-02', 'BOS-J721E-03', 'BOS-AURIX-04'];
  const sets = ['BSP Smoke', 'CAN Regression', 'AI Runtime', 'Boot Validation', 'Memory Stress'];
  const status = statuses[idx % statuses.length];
  return {
    id: `RUN-${2048 + idx}`,
    project: idx % 2 ? 'ADAS BSP Platform' : 'Runtime SDK',
    test_set: sets[idx % sets.length],
    platform: idx % 3 ? 'Linux/QNX' : 'Linux',
    board: boards[idx % boards.length],
    host: `lab-host-${(idx % 6) + 1}`.padStart(11, '0'),
    status,
    pass_count: 110 + idx * 3,
    fail_count: status === 'PASS' ? 0 : (idx % 5) + 1,
    skip_count: idx % 4,
    duration: `${28 + (idx % 12)}m ${10 + idx}s`,
    owner: idx % 3 === 0 ? 'Hoa Nguyen' : 'SQA Automation',
    started_at: new Date(Date.now() - (idx * 8 + 2) * 3600_000).toISOString(),
    finished_at: status === 'BLOCKED' ? null : new Date(Date.now() - idx * 8 * 3600_000).toISOString(),
    artifacts: status === 'PASS' || status === 'FAIL' ? ['console.log', 'report.html', 'trace.zip'] : [],
  };
});

export const testCases: TestCase[] = [
  { id: 'CB-9012', name: 'Boot time smoke validation', priority: 'Critical', component: 'Boot', status: 'Approved', owner: 'Hoa Nguyen', estimate: '12m', requirement_link: 'https://codebeamer.local/item/CB-9012', last_updated: '2026-05-08' },
  { id: 'CB-9020', name: 'CAN signal integrity regression', priority: 'High', component: 'CAN', status: 'Approved', owner: 'Automation Team', estimate: '9m', requirement_link: 'https://codebeamer.local/item/CB-9020', last_updated: '2026-05-07' },
  { id: 'CB-9044', name: 'Memory pressure long-run', priority: 'High', component: 'Memory', status: 'Approved', owner: 'Hoa Nguyen', estimate: '18m', requirement_link: 'https://codebeamer.local/item/CB-9044', last_updated: '2026-05-06' },
  { id: 'CB-9051', name: 'Diagnostic token refresh', priority: 'Medium', component: 'Security', status: 'Draft', owner: 'Automation Team', estimate: '7m', requirement_link: 'https://codebeamer.local/item/CB-9051', last_updated: '2026-05-05' },
  { id: 'CB-9068', name: 'Device recovery after brownout', priority: 'Critical', component: 'Power', status: 'Approved', owner: 'Hoa Nguyen', estimate: '15m', requirement_link: 'https://codebeamer.local/item/CB-9068', last_updated: '2026-05-04' },
  { id: 'CB-9077', name: 'Runtime model cold start', priority: 'High', component: 'AI Runtime', status: 'Approved', owner: 'Automation Team', estimate: '11m', requirement_link: 'https://codebeamer.local/item/CB-9077', last_updated: '2026-05-03' },
  { id: 'CB-9089', name: 'QNX network stack smoke', priority: 'Medium', component: 'Networking', status: 'Blocked', owner: 'Hoa Nguyen', estimate: '10m', requirement_link: 'https://codebeamer.local/item/CB-9089', last_updated: '2026-05-02' },
  { id: 'CB-9094', name: 'Artifact upload pipeline', priority: 'Low', component: 'Infrastructure', status: 'Approved', owner: 'Automation Team', estimate: '5m', requirement_link: 'https://codebeamer.local/item/CB-9094', last_updated: '2026-05-01' },
];

export const devices: DeviceHost[] = [
  { system: 'BSP Validation Cluster', board: 'BOS-AURIX-01', status: 'Free', host: 'lab-host-03', owner: '-', last_used: '12m ago', capabilities: ['CAN', 'Boot', 'Power'] },
  { system: 'Powertrain Rig', board: 'BOS-S32G-02', status: 'Running', host: 'lab-host-04', owner: 'Hoa Nguyen', last_used: 'now', capabilities: ['CAN', 'Ethernet', 'QNX'] },
  { system: 'AI Runtime Bench', board: 'BOS-J721E-03', status: 'Reserved', host: 'lab-host-05', owner: 'Automation', last_used: '5m ago', capabilities: ['AI Runtime', 'GPU'] },
  { board: 'BOS-AURIX-04', status: 'Offline', host: 'lab-host-02', owner: '-', last_used: '2d ago', capabilities: ['CAN', 'Memory'] },
  { system: 'Networking Regression Pod', board: 'BOS-S32G-05', status: 'Free', host: 'lab-host-06', owner: '-', last_used: '44m ago', capabilities: ['Networking', 'QNX'] },
];

export const mockHome: DashboardHome = {
  filters: defaultFilters,
  kpis,
  charts,
  history,
  running,
  test_cases: testCases,
  devices,
};
