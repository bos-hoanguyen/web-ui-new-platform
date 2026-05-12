export type RunStatus = 'PASS' | 'FAIL' | 'RUNNING' | 'BLOCKED' | 'SKIPPED' | 'CANCELLED';
export type CaseStatus = 'Approved' | 'Draft' | 'Blocked';
export type DeviceStatus = 'Free' | 'Running' | 'Offline' | 'Reserved';
export type ChartType = 'trend' | 'bar' | 'heatmap' | 'donut' | 'timeline' | 'scatter';
export type ChartSize = 'wide' | 'normal' | 'tall';

export interface User {
  id: string;
  name: string;
  email: string;
  role: string;
  title: string;
  avatar: string;
  username?: string;
  jira_token?: string;
}

export interface DashboardFilter {
  date_range: string;
  project: string;
  platform: string;
  board: string;
  status: string;
  owner: string;
  test_set: string;
}

export interface KpiCard {
  label: string;
  value: string;
  trend: string;
  tone: 'pass' | 'fail' | 'running' | 'neutral' | 'warning' | 'positive' | 'negative';
  sparkline: number[];
}

export interface ChartWidget {
  id: string;
  title: string;
  subtitle: string;
  type: ChartType;
  size: ChartSize;
  source: string;
  metric: string;
  group_by: string;
  refresh_interval: number;
  data?: Array<Record<string, string | number>>;
}

export interface TestRun {
  id: string;
  project: string;
  test_set: string;
  platform: string;
  board: string;
  host: string;
  status: RunStatus;
  pass_count: number;
  fail_count: number;
  skip_count: number;
  duration: string;
  owner: string;
  started_at: string;
  finished_at: string | null;
  artifacts: string[];
}

export interface RunningRun {
  id: string;
  title: string;
  board: string;
  host: string;
  progress: number;
  elapsed: string;
  eta: string;
  phase: string;
  status: RunStatus;
  date_id?: string;
  session_id?: string;
}

export interface TestCase {
  id: string;
  name: string;
  priority: 'Critical' | 'High' | 'Medium' | 'Low';
  component: string;
  status: CaseStatus;
  owner: string;
  estimate: string;
  automation_status?: string;
  requirement_link?: string | null;
  last_updated: string;
}

/** Generic Codebeamer item — used for features (numeric id) and test set items */
export interface CbItem {
  id: number | string;
  name: string;
  automation_status?: string;
  priority?: string;
  component?: string;
  status?: string;
  owner?: string;
  estimate?: string;
  last_updated?: string;
  steps?: string[];
}

export interface CodebeamerComponentRoot {
  id: number;
  name: string;
  child_count?: number;
}

export interface DeviceHost {
  system?: string;
  board: string;
  status: DeviceStatus;
  host: string;
  owner: string;
  last_used: string;
  capabilities: string[];
}

export interface ExecutionProfile {
  name: string;
  command: string;
  environment: string;
  retries: number;
  timeout_minutes: number;
  parallelism: number;
  artifact_rules: string[];
}

export interface DashboardHome {
  filters: DashboardFilter;
  kpis: KpiCard[];
  charts: ChartWidget[];
  history: TestRun[];
  running: RunningRun[];
  test_cases: TestCase[];
  devices: DeviceHost[];
}

export interface ValidationItem {
  label: string;
  valid: boolean;
  message: string;
}

export interface CodebeamerQuery {
  project: string;
  tracker: string;
  fields: string[];
  condition: string;
  page: number;
  page_size: number;
}

export interface CodebeamerQueryResponse {
  total: number;
  items: TestCase[];
  connection_status: string;
}
