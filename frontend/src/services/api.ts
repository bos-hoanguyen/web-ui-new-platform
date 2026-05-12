import type { CbItem, CodebeamerComponentRoot, CodebeamerQuery, CodebeamerQueryResponse, DashboardHome, DeviceHost, ExecutionProfile, RunningRun, User, ValidationItem } from '../types/domain';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const isFormData = typeof FormData !== 'undefined' && init?.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...((init?.headers as Record<string, string> | undefined) ?? {}),
  };

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    credentials: 'include',
    headers,
  });

  if (!response.ok) {
    let detail = `HTTP ${response.status}: ${response.statusText}`;
    try {
      const body = (await response.json()) as { detail?: unknown; message?: unknown; error?: unknown };
      detail = String(body.detail ?? body.message ?? body.error ?? detail);
    } catch {
      // Keep fallback.
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

function authHeader(token: string): Record<string, string> {
  if (!token || token === 'cookie-session') return {};
  return { Authorization: `Bearer ${token}` };
}

function normalizeUser(payload: unknown): User {
  const user = (payload ?? {}) as Record<string, unknown>;
  const username = String(user.username ?? user.name ?? user.email ?? 'User');
  return {
    id: String(user.id ?? username),
    name: String(user.name ?? username),
    email: String(user.email ?? `${username}@local`),
    role: String(user.role ?? 'QA Engineer'),
    title: String(user.title ?? 'SQA Operator'),
    avatar: username.slice(0, 1).toUpperCase(),
    username,
    jira_token: String(user.jira_token ?? ''),
  };
}

function pickDateId(payload: unknown): string {
  const body = (payload ?? {}) as Record<string, unknown>;
  return String(body.date_id ?? body.dateId ?? '').trim();
}

async function tryRequest<T>(paths: string[], init?: RequestInit): Promise<T> {
  let lastError: unknown;
  for (const path of paths) {
    try {
      return await request<T>(path, init);
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError instanceof Error ? lastError : new Error('Request failed');
}

function normalizeRunStatus(status: unknown): RunningRun['status'] {
  const value = String(status ?? '').toUpperCase();
  if (value === 'PASS' || value === 'PASSED' || value === 'COMPLETE' || value === 'COMPLETED') return 'PASS';
  if (value === 'FAIL' || value === 'FAILED') return 'FAIL';
  if (value === 'CANCELLED' || value === 'ABORTED' || value === 'ABORT') return 'CANCELLED';
  return 'RUNNING';
}

export const api = {
  async login(username: string, password: string) {
    try {
      return await request<{ token: string; user: User }>('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
    } catch {
      await request<{ ok: boolean }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      const user = await request<unknown>('/auth/me');
      return { token: 'cookie-session', user: normalizeUser(user) };
    }
  },

  async register(payload: { username: string; name: string; email: string; password: string }) {
    try {
      return await request<{ token: string; user: User; message: string }>('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
    } catch {
      const result = await request<{ message: string; username: string }>('/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          username: payload.username,
          password: payload.password,
          confirm_password: payload.password,
          jira_token: '',
        }),
      });
      return {
        token: 'cookie-session',
        user: normalizeUser({ username: result.username, name: payload.name, email: payload.email }),
        message: result.message,
      };
    }
  },

  forgotPassword(usernameOrEmail: string) {
    return request<{ ok: boolean; message: string; temporary_password?: string | null }>('/api/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ username_or_email: usernameOrEmail }),
    });
  },

  async logout(token: string) {
    try {
      return await request<{ ok: boolean }>('/api/auth/logout', { method: 'POST', headers: authHeader(token) });
    } catch {
      return request<{ ok: boolean }>('/auth/logout', { method: 'POST' });
    }
  },

  async me(token: string) {
    try {
      return await request<User>('/api/auth/me', { headers: authHeader(token) });
    } catch {
      const user = await request<unknown>('/auth/me');
      return normalizeUser(user);
    }
  },

  async updateJiraToken(token: string, jiraToken: string) {
    try {
      return await request<{ ok: boolean; message: string }>('/api/auth/jira-token', {
        method: 'POST', headers: authHeader(token), body: JSON.stringify({ jira_token: jiraToken }),
      });
    } catch {
      return request<{ ok: boolean; message: string }>('/auth/update-jira-token', {
        method: 'POST', body: JSON.stringify({ jira_token: jiraToken }),
      });
    }
  },

  getHome() { return request<DashboardHome>('/api/dashboard/home'); },
  queryCodebeamer(payload: CodebeamerQuery) { return request<CodebeamerQueryResponse>('/api/codebeamer/query-test-cases', { method: 'POST', body: JSON.stringify(payload) }); },
  getTestSets() { return request<Array<{ id: number; name: string }>>('/cc/test-sets'); },
  getTestSetItems(testSetId: number) { return request<{ items: CbItem[]; total: number }>(`/cc/test-sets/items-in-test-set-id?test_set_id=${testSetId}`); },
  getTestComponents(trackerId?: number, pageSize = 200) { const t = trackerId ? `&tracker_id=${trackerId}` : ''; return request<{ items: Array<{ id: number; name: string }>; total: number }>(`/cb/trackers/list-children?page=1&page_size=${pageSize}${t}`); },
  getComponentRoots(trackerId?: number, pageSize = 500) { const t = trackerId ? `&tracker_id=${trackerId}` : ''; return request<{ items: CodebeamerComponentRoot[]; total: number }>(`/cb/trackers/component-roots?page_size=${pageSize}${t}`); },
  getChildrenItems(itemId: number) { return request<{ items: CbItem[]; total: number }>(`/cb/items/children-items-in-item?item_id=${itemId}&page=1&page_size=200`); },

  getDevices() { return tryRequest<unknown>(['/devices', '/api/devices']); },
  getBoardDetail(boardId: string) { return tryRequest<Record<string, unknown>>([`/api/boards/${encodeURIComponent(boardId)}`, `/api/devices/${encodeURIComponent(boardId)}`]); },
  getAutomationStatus() { return tryRequest<{ items: CbItem[]; total: number }>(['/web-support/testcases-load-all-status', '/api/codebeamer/automation-status']); },
  listResultManagerRuns() { return tryRequest<unknown>(['/api/v1/result-manager/test-runs', '/api/results/test-runs']); },

  validateRun(testCaseIds: string[], profile: ExecutionProfile, device: DeviceHost) {
    return tryRequest<ValidationItem[]>(['/api/test-runs/validate', '/api/execution/validate'], {
      method: 'POST', body: JSON.stringify({ test_case_ids: testCaseIds, profile, device, owner: 'Hoa Nguyen' }),
    });
  },

  async createRun(testCaseIds: string[], profile: ExecutionProfile, device: DeviceHost, options?: { testRunName?: string; description?: string; user?: string | null; testSetId?: number | null; testSetName?: string | null; uploadToCodebeamer?: boolean; }) {
    const runName = options?.testRunName?.trim() || `${profile.name} (${testCaseIds.length} cases)`;

    try {
      const payload = await request<Record<string, unknown>>('/pollux/run', {
        method: 'POST',
        body: JSON.stringify({
          test_case_ids: testCaseIds,
          board: device.board,
          host: device.host,
          user: options?.user ?? null,
          test_run_name: runName,
          description: options?.description ?? null,
          test_set_id: options?.testSetId ?? null,
          test_set_name: options?.testSetName ?? null,
          upload_to_codebeamer: options?.uploadToCodebeamer ?? false,
        }),
      });

      const dateId = pickDateId(payload);
      return {
        id: String(payload.session_id ?? dateId ?? runName),
        title: runName,
        board: device.board,
        host: device.host,
        progress: 1,
        elapsed: '00:00:01',
        eta: `${profile.timeout_minutes}m`,
        phase: 'Queued',
        status: 'RUNNING' as const,
        date_id: dateId || undefined,
        session_id: String(payload.session_id ?? ''),
      };
    } catch {
      const payload = await request<{ date_id?: string; session_id?: string; id?: string }>('/api/execution/run', {
        method: 'POST',
        body: JSON.stringify({ test_case_ids: testCaseIds, profile, device, owner: options?.user ?? 'Hoa Nguyen' }),
      });
      return {
        id: String(payload.session_id ?? payload.id ?? payload.date_id ?? runName),
        title: runName,
        board: device.board,
        host: device.host,
        progress: 1,
        elapsed: '00:00:01',
        eta: `${profile.timeout_minutes}m`,
        phase: 'Queued',
        status: 'RUNNING' as const,
        date_id: payload.date_id,
        session_id: payload.session_id,
      };
    }
  },

  cancelRun(dateId: string) {
    const id = dateId.trim();
    return tryRequest<{ ok: boolean }>(['/pollux/cancel', `/api/execution/cancel/${encodeURIComponent(id)}`], {
      method: 'POST',
      body: JSON.stringify({ date_id: id, dateId: id }),
    });
  },

  normalizeRunStatus,
};

export function createRunEventSource(runId: string, dateId?: string): EventSource | null {
  if (typeof EventSource === 'undefined') return null;

  const candidates = String(dateId || '').trim()
    ? [`${API_BASE_URL}/api/v1/result-manager/get-live-result`, `${API_BASE_URL}/api/results/live-stream/${encodeURIComponent(String(dateId))}`]
    : [`${API_BASE_URL}/api/test-runs/${encodeURIComponent(runId)}/events`, `${API_BASE_URL}/api/v1/result-manager/get-live-result`];

  for (const url of candidates) {
    try {
      return new EventSource(url, { withCredentials: true });
    } catch {
      // Try next source.
    }
  }
  return null;
}
