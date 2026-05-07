import { render, screen } from '@testing-library/vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App.vue'

// ---------------------------------------------------------------------------
// Shared mock for all four Phase-1 dashboard endpoints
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
  ],
}

const mockIntegrations = {
  source: 'real',
  reason: null,
  integrations: [
    { name: 'database', status: 'ok', source: 'real', reason: null },
    { name: 'codebeamer', status: 'fallback', source: 'fallback', reason: 'upstream unavailable' },
  ],
}

function stubAllEndpoints() {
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
// Smoke checks — regression detection (blank screen, missing data, errors)
// ---------------------------------------------------------------------------

describe('validation smoke checks', () => {
  beforeEach(() => {
    stubAllEndpoints()
  })

  it('renders navigation and all four sections without console errors', async () => {
    const consoleError = vi.spyOn(console, 'error').mockImplementation(() => undefined)

    render(App)

    // Navigation present
    expect(screen.getByRole('navigation', { name: 'Primary' })).toBeInTheDocument()

    // All four sections load with data — no blank screen
    expect(await screen.findByText('All systems operational')).toBeInTheDocument()
    expect(screen.getByLabelText('Platform overview cards')).toBeInTheDocument()

    expect(await screen.findByText('Active workspaces')).toBeInTheDocument()
    expect(screen.getByLabelText('Summary metrics')).toBeInTheDocument()

    expect(await screen.findByText('Delivery watchlist')).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Project status list' })).toBeInTheDocument()

    expect(await screen.findByText('Recent platform events')).toBeInTheDocument()
    expect(screen.getByRole('list', { name: 'Recent platform events' })).toBeInTheDocument()

    // No silent failures
    expect(consoleError).not.toHaveBeenCalled()

    consoleError.mockRestore()
  })

  it('does not show a blank page when all endpoints succeed', async () => {
    render(App)

    // At least one card value from each section must be visible
    expect(await screen.findByText('Platform Core')).toBeInTheDocument()
    expect(screen.getByText('Backend contract published')).toBeInTheDocument()
    expect(screen.getByText('12')).toBeInTheDocument()
  })

  it('shows per-section error message instead of crashing on partial failure', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation(async (url: string) => {
        // Activities endpoint is down
        if (String(url).includes('/api/activities')) {
          return { ok: false, status: 503, json: async () => ({}) }
        }
        if (String(url).includes('/api/dashboard/overview')) {
          return { ok: true, json: async () => mockDashboardOverview }
        }
        if (String(url).includes('/api/dashboard/summary')) {
          return { ok: true, json: async () => mockDashboardSummary }
        }
        if (String(url).includes('/api/projects')) {
          return { ok: true, json: async () => mockProjects }
        }
        if (String(url).includes('/api/integrations/status')) {
          return { ok: true, json: async () => mockIntegrations }
        }
        return { ok: false, json: async () => ({}) }
      }),
    )

    render(App)

    // Healthy sections still render
    expect(await screen.findByText('Active workspaces')).toBeInTheDocument()
    expect(await screen.findByText('Platform Core')).toBeInTheDocument()

    // Failed section shows inline error — not a blank page
    const errorMessages = await screen.findAllByText(/upstream unavailable/i)
    expect(errorMessages.length).toBeGreaterThan(0)
  })
})