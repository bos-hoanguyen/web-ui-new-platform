import type {
  ActivitiesList,
  DashboardOverview,
  DashboardSummary,
  IntegrationsStatus,
  PlatformOverview,
  ProjectsList,
} from './types'

// Use relative path when VITE_API_BASE_URL is unset so Vite's dev-server
// proxy forwards /api/* to the backend (see vite.config.ts).
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? ''

type SourceType = 'real' | 'fallback' | 'unavailable'

async function fetchJsonOrFallback<T extends Record<string, unknown>>(
  path: string,
  fallbackPayload: T,
): Promise<T> {
  try {
    const response = await fetch(`${apiBaseUrl}${path}`)
    if (!response.ok) {
      return {
        ...fallbackPayload,
        source: 'unavailable' as SourceType,
        reason: `upstream unavailable (HTTP ${response.status})`,
      }
    }
    return (await response.json()) as T
  } catch (error) {
    return {
      ...fallbackPayload,
      source: 'unavailable' as SourceType,
      reason: error instanceof Error ? error.message : 'upstream unavailable',
    }
  }
}

// ---------------------------------------------------------------------------
// Legacy unified endpoint (kept for existing tests and integrations)
// ---------------------------------------------------------------------------

export async function fetchPlatformOverview(): Promise<PlatformOverview> {
  const response = await fetch(`${apiBaseUrl}/api/platform/overview`)

  if (!response.ok) {
    throw new Error('Failed to load platform overview')
  }

  return response.json() as Promise<PlatformOverview>
}

// ---------------------------------------------------------------------------
// Phase-1 dedicated dashboard endpoints
// ---------------------------------------------------------------------------

export async function fetchDashboardOverview(): Promise<DashboardOverview> {
  return fetchJsonOrFallback('/api/dashboard/overview', {
    source: 'fallback',
    reason: 'upstream unavailable',
    environment: 'staging',
    generatedAt: new Date().toISOString(),
    cards: [],
  }) as Promise<DashboardOverview>
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  return fetchJsonOrFallback('/api/dashboard/summary', {
    source: 'fallback',
    reason: 'upstream unavailable',
    metrics: [],
  }) as Promise<DashboardSummary>
}

export async function fetchProjects(): Promise<ProjectsList> {
  return fetchJsonOrFallback('/api/projects', {
    source: 'fallback',
    reason: 'upstream unavailable',
    projects: [],
  }) as Promise<ProjectsList>
}

export async function fetchActivities(): Promise<ActivitiesList> {
  return fetchJsonOrFallback('/api/activities', {
    source: 'fallback',
    reason: 'upstream unavailable',
    activities: [],
  }) as Promise<ActivitiesList>
}

export async function fetchIntegrationsStatus(): Promise<IntegrationsStatus> {
  return fetchJsonOrFallback('/api/integrations/status', {
    source: 'fallback',
    reason: 'upstream unavailable',
    integrations: [],
  }) as Promise<IntegrationsStatus>
}