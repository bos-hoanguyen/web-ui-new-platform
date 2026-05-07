export interface SummaryMetric {
  label: string
  value: string
  trend: string
}

export interface ProjectSummary {
  id: string
  name: string
  status: string
  owner: string
  completion: number
}

export interface ActivityItem {
  id: string
  title: string
  description: string
  timestamp: string
}

export interface PlatformOverview {
  environment: string
  generatedAt: string
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  summary: SummaryMetric[]
  projects: ProjectSummary[]
  activity: ActivityItem[]
}

// ---------------------------------------------------------------------------
// Phase-1 dedicated dashboard types
// ---------------------------------------------------------------------------

export interface OverviewCard {
  id: string
  title: string
  status: string
  value: string
  description: string
}

export interface DashboardOverview {
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  environment: string
  generatedAt: string
  cards: OverviewCard[]
}

export interface DashboardSummary {
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  metrics: SummaryMetric[]
}

export interface ProjectsList {
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  projects: ProjectSummary[]
}

export interface ActivitiesList {
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  activities: ActivityItem[]
}

export interface IntegrationStatusItem {
  name: string
  status: 'ok' | 'fallback' | 'unavailable'
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  upstreamUrl?: string | null
  upstreamStatusCode?: number | null
}

export interface IntegrationsStatus {
  source: 'real' | 'fallback' | 'unavailable'
  reason?: string | null
  integrations: IntegrationStatusItem[]
}