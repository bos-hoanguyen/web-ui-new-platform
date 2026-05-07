import { render, screen } from '@testing-library/vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App.vue'

// ---------------------------------------------------------------------------
// Mock responses for each Phase-1 endpoint
// ---------------------------------------------------------------------------

const mockDashboardOverview = {
  source: 'real',
  reason: null,
  environment: 'staging',
  generatedAt: '2026-05-07T09:00:00Z',
  cards: [
    {
      id: 'platform-health',
      title: 'Platform Health',
      status: 'healthy',
      value: 'All systems operational',
      description: 'No critical alerts detected.',
    },
    {
      id: 'build-status',
      title: 'Build Status',
      status: 'passing',
      value: 'v0.1.0 — latest',
      description: 'All make targets pass.',
    },
    {
      id: 'agent-loop',
      title: 'Agent Loop',
      status: 'active',
      value: '3 agents running',
      description: 'Agents are active.',
    },
    {
      id: 'deployment-env',
      title: 'Deployment',
      status: 'deployed',
      value: 'staging',
      description: 'Phase-1 mock data.',
    },
  ],
}

const mockDashboardSummary = {
  source: 'real',
  reason: null,
  metrics: [
    { label: 'Active workspaces', value: '12', trend: '+3 this week' },
    { label: 'Passing validations', value: '27', trend: '94% success rate' },
    { label: 'Open incidents', value: '2', trend: '-1 since yesterday' },
  ],
}

const mockProjects = {
  source: 'real',
  reason: null,
  projects: [
    {
      id: 'platform-core',
      name: 'Platform Core',
      status: 'On track',
      owner: 'Builder Agent',
      completion: 72,
    },
    {
      id: 'browser-validation',
      name: 'Browser Validation',
      status: 'Needs review',
      owner: 'QA Loop',
      completion: 58,
    },
  ],
}

const mockActivities = {
  source: 'real',
  reason: null,
  activities: [
    {
      id: 'evt-001',
      title: 'Backend contract published',
      description: 'Platform overview payload is now available.',
      timestamp: '2h ago',
    },
    {
      id: 'evt-002',
      title: 'Frontend dashboard synced',
      description: 'Vue client renders all sections.',
      timestamp: '45m ago',
    },
  ],
}

const mockIntegrations = {
  source: 'real',
  reason: null,
  integrations: [
    { name: 'database', status: 'ok', source: 'real', reason: null },
    { name: 'result-manager', status: 'fallback', source: 'fallback', reason: 'upstream unavailable' },
  ],
}

function mockFetch() {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockImplementation(async (url: string) => {
      if (String(url).includes('/api/dashboard/overview')) {
        return { ok: true, json: async () => mockDashboardOverview }
      }
      if (String(url).includes('/api/dashboard/summary')) {
        return { ok: true, json: async () => mockDashboardSummary }
      }
      if (String(url).includes('/api/projects')) {
        return { ok: true, json: async () => mockProjects }
      }
      if (String(url).includes('/api/activities')) {
        return { ok: true, json: async () => mockActivities }
      }
      if (String(url).includes('/api/integrations/status')) {
        return { ok: true, json: async () => mockIntegrations }
      }
      return { ok: false, json: async () => ({}) }
    }),
  )
}

// ---------------------------------------------------------------------------
// Component rendering tests
// ---------------------------------------------------------------------------

describe('App', () => {
  beforeEach(() => {
    mockFetch()
  })

  it('renders the hero section', () => {
    render(App)
    expect(screen.getByText('Web UI platform control plane')).toBeInTheDocument()
  })

  it('renders overview cards after load', async () => {
    render(App)
    expect(await screen.findByText('All systems operational')).toBeInTheDocument()
    expect(screen.getByText('v0.1.0 — latest')).toBeInTheDocument()
    expect(screen.getByText('3 agents running')).toBeInTheDocument()
    expect(screen.getByText('staging')).toBeInTheDocument()
  })

  it('renders summary metrics after load', async () => {
    render(App)
    expect(await screen.findByText('Active workspaces')).toBeInTheDocument()
    expect(screen.getByText('12')).toBeInTheDocument()
    expect(screen.getByText('Passing validations')).toBeInTheDocument()
    expect(screen.getByText('Open incidents')).toBeInTheDocument()
  })

  it('renders project list after load', async () => {
    render(App)
    expect(await screen.findByText('Platform Core')).toBeInTheDocument()
    expect(screen.getByText('Browser Validation')).toBeInTheDocument()
    expect(screen.getByText('Delivery watchlist')).toBeInTheDocument()
  })

  it('renders recent activities after load', async () => {
    render(App)
    expect(await screen.findByText('Backend contract published')).toBeInTheDocument()
    expect(screen.getByText('Frontend dashboard synced')).toBeInTheDocument()
    expect(screen.getByText('Recent platform events')).toBeInTheDocument()
  })

  it('shows per-section error when an endpoint fails', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation(async (url: string) => {
        if (String(url).includes('/api/projects')) {
          return { ok: false, json: async () => ({}) }
        }
        if (String(url).includes('/api/dashboard/overview')) {
          return { ok: true, json: async () => mockDashboardOverview }
        }
        if (String(url).includes('/api/dashboard/summary')) {
          return { ok: true, json: async () => mockDashboardSummary }
        }
        if (String(url).includes('/api/activities')) {
          return { ok: true, json: async () => mockActivities }
        }
        if (String(url).includes('/api/integrations/status')) {
          return { ok: true, json: async () => mockIntegrations }
        }
        return { ok: false, json: async () => ({}) }
      }),
    )

    render(App)

    // Other sections should still render
    expect(await screen.findByText('Active workspaces')).toBeInTheDocument()
    expect(await screen.findByText('Backend contract published')).toBeInTheDocument()
    // Projects section should show unavailable message or empty state
    const errorMessages = await screen.findAllByText(/upstream unavailable/i)
    expect(errorMessages.length).toBeGreaterThan(0)
  })
})