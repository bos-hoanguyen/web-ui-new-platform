<script setup lang="ts">
import { onMounted, ref } from 'vue'

import {
  fetchActivities,
  fetchDashboardOverview,
  fetchDashboardSummary,
  fetchIntegrationsStatus,
  fetchProjects,
} from './api'
import type {
  ActivityItem,
  IntegrationStatusItem,
  OverviewCard,
  ProjectSummary,
  SummaryMetric,
} from './types'

type SourceType = 'real' | 'fallback' | 'unavailable'

// --- Overview cards ---
const overviewCards = ref<OverviewCard[]>([])
const overviewEnv = ref('')
const overviewGeneratedAt = ref('')
const overviewSource = ref<SourceType>('fallback')
const overviewLoading = ref(true)
const overviewError = ref('')

// --- Summary metrics ---
const summaryMetrics = ref<SummaryMetric[]>([])
const summarySource = ref<SourceType>('fallback')
const summaryLoading = ref(true)
const summaryError = ref('')

// --- Integrations status ---
const integrations = ref<IntegrationStatusItem[]>([])
const integrationsSource = ref<SourceType>('fallback')
const integrationsLoading = ref(true)
const integrationsError = ref('')

// --- Projects ---
const projects = ref<ProjectSummary[]>([])
const projectsSource = ref<SourceType>('fallback')
const projectsLoading = ref(true)
const projectsError = ref('')

// --- Activities ---
const activities = ref<ActivityItem[]>([])
const activitiesSource = ref<SourceType>('fallback')
const activitiesLoading = ref(true)
const activitiesError = ref('')

function sourceLabel(source: SourceType): string {
  if (source === 'real') return 'real'
  if (source === 'unavailable') return 'unavailable'
  return 'fallback'
}

onMounted(async () => {
  const [overviewResult, summaryResult, projectsResult, activitiesResult, integrationsResult] = await Promise.all([
    fetchDashboardOverview(),
    fetchDashboardSummary(),
    fetchProjects(),
    fetchActivities(),
    fetchIntegrationsStatus(),
  ])

  overviewCards.value = overviewResult.cards
  overviewEnv.value = overviewResult.environment
  overviewGeneratedAt.value = overviewResult.generatedAt
  overviewSource.value = overviewResult.source
  overviewError.value = overviewResult.source === 'unavailable' ? overviewResult.reason || '' : ''
  overviewLoading.value = false

  summaryMetrics.value = summaryResult.metrics
  summarySource.value = summaryResult.source
  summaryError.value = summaryResult.source === 'unavailable' ? summaryResult.reason || '' : ''
  summaryLoading.value = false

  projects.value = projectsResult.projects
  projectsSource.value = projectsResult.source
  projectsError.value = projectsResult.source === 'unavailable' ? projectsResult.reason || '' : ''
  projectsLoading.value = false

  activities.value = activitiesResult.activities
  activitiesSource.value = activitiesResult.source
  activitiesError.value = activitiesResult.source === 'unavailable' ? activitiesResult.reason || '' : ''
  activitiesLoading.value = false

  integrations.value = integrationsResult.integrations
  integrationsSource.value = integrationsResult.source
  integrationsError.value = integrationsResult.source === 'unavailable' ? integrationsResult.reason || '' : ''
  integrationsLoading.value = false
})
</script>

<template>
  <main class="page-shell">
    <!-- ------------------------------------------------------------------ -->
    <!-- Hero                                                                 -->
    <!-- ------------------------------------------------------------------ -->
    <section class="hero">
      <div>
        <p class="eyebrow">Builder dashboard</p>
        <h1>Web UI platform control plane</h1>
        <p class="hero-copy">
          A mock-first operational view that keeps frontend, backend, and validation work aligned.
        </p>
      </div>
      <nav aria-label="Primary" class="hero-nav">
        <a href="#overview">Overview</a>
        <a href="#summary">Summary</a>
        <a href="#projects">Projects</a>
        <a href="#activity">Activity</a>
      </nav>
    </section>

    <!-- ------------------------------------------------------------------ -->
    <!-- Overview                                                             -->
    <!-- ------------------------------------------------------------------ -->
    <section id="overview" class="panel">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Platform status</p>
          <h2>Overview</h2>
        </div>
        <div class="heading-meta">
          <span class="status-chip" :data-source="overviewSource">{{ sourceLabel(overviewSource) }}</span>
          <p v-if="overviewEnv" class="generated-at">{{ overviewEnv }} · Updated {{ overviewGeneratedAt }}</p>
        </div>
      </div>

      <p v-if="overviewLoading" class="section-status" aria-live="polite">Loading overview…</p>

      <p v-else-if="overviewError" class="section-status section-error" role="alert">
        {{ overviewError }}
      </p>

      <p v-else-if="overviewCards.length === 0" class="section-status section-empty">
        No overview data available.
      </p>

      <div v-else class="overview-grid" aria-label="Platform overview cards">
        <article
          v-for="card in overviewCards"
          :key="card.id"
          class="overview-card"
          :data-status="card.status"
        >
          <p class="card-status-dot" :aria-label="`Status: ${card.status}`"></p>
          <p class="card-title">{{ card.title }}</p>
          <p class="card-value">{{ card.value }}</p>
          <p class="card-description">{{ card.description }}</p>
        </article>
      </div>
    </section>

    <!-- ------------------------------------------------------------------ -->
    <!-- Summary metrics                                                      -->
    <!-- ------------------------------------------------------------------ -->
    <section id="summary" class="panel">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Metrics</p>
          <h2>Summary</h2>
        </div>
        <span class="status-chip" :data-source="summarySource">{{ sourceLabel(summarySource) }}</span>
      </div>

      <p v-if="summaryLoading" class="section-status" aria-live="polite">Loading summary…</p>

      <p v-else-if="summaryError" class="section-status section-error" role="alert">
        {{ summaryError }}
      </p>

      <p v-else-if="summaryMetrics.length === 0" class="section-status section-empty">
        No summary metrics available.
      </p>

      <div v-else class="summary-grid" aria-label="Summary metrics">
        <article v-for="metric in summaryMetrics" :key="metric.label" class="metric-card">
          <p class="metric-label">{{ metric.label }}</p>
          <p class="metric-value">{{ metric.value }}</p>
          <p class="metric-trend">{{ metric.trend }}</p>
        </article>
      </div>
    </section>

    <!-- ------------------------------------------------------------------ -->
    <!-- Projects                                                             -->
    <!-- ------------------------------------------------------------------ -->
    <section id="projects" class="panel">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Projects</p>
          <h2>Delivery watchlist</h2>
        </div>
        <span class="status-chip" :data-source="projectsSource">{{ sourceLabel(projectsSource) }}</span>
      </div>

      <p v-if="projectsLoading" class="section-status" aria-live="polite">Loading projects…</p>

      <p v-else-if="projectsError" class="section-status section-error" role="alert">
        {{ projectsError }}
      </p>

      <p v-else-if="projects.length === 0" class="section-status section-empty">
        No projects found.
      </p>

      <div v-else class="project-list" role="list" aria-label="Project status list">
        <article
          v-for="project in projects"
          :key="project.id"
          class="project-card"
          role="listitem"
        >
          <div class="project-header">
            <div>
              <h3>{{ project.name }}</h3>
              <p>{{ project.owner }}</p>
            </div>
            <span class="status-chip">{{ project.status }}</span>
          </div>
          <div
            class="progress-row"
            :aria-label="`${project.name} completion ${project.completion}%`"
          >
            <div class="progress-track">
              <div class="progress-fill" :style="{ width: `${project.completion}%` }"></div>
            </div>
            <span>{{ project.completion }}%</span>
          </div>
        </article>
      </div>
    </section>

    <!-- ------------------------------------------------------------------ -->
    <!-- Integrations                                                         -->
    <!-- ------------------------------------------------------------------ -->
    <section id="integrations" class="panel">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Integrations</p>
          <h2>External systems status</h2>
        </div>
        <span class="status-chip" :data-source="integrationsSource">{{ sourceLabel(integrationsSource) }}</span>
      </div>

      <p v-if="integrationsLoading" class="section-status" aria-live="polite">Loading integrations…</p>

      <p v-else-if="integrationsError" class="section-status section-error" role="alert">
        {{ integrationsError }}
      </p>

      <p v-else-if="integrations.length === 0" class="section-status section-empty">
        No integration status available.
      </p>

      <ul v-else class="activity-list" aria-label="Integration status list">
        <li v-for="item in integrations" :key="item.name" class="activity-item">
          <div>
            <h3>{{ item.name }}</h3>
            <p>{{ item.reason || 'connected' }}</p>
          </div>
          <span class="status-chip" :data-source="item.source">{{ item.status }}</span>
        </li>
      </ul>
    </section>

    <!-- ------------------------------------------------------------------ -->
    <!-- Activity                                                             -->
    <!-- ------------------------------------------------------------------ -->
    <section id="activity" class="panel">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Activity</p>
          <h2>Recent platform events</h2>
        </div>
        <span class="status-chip" :data-source="activitiesSource">{{ sourceLabel(activitiesSource) }}</span>
      </div>

      <p v-if="activitiesLoading" class="section-status" aria-live="polite">
        Loading activities…
      </p>

      <p v-else-if="activitiesError" class="section-status section-error" role="alert">
        {{ activitiesError }}
      </p>

      <p v-else-if="activities.length === 0" class="section-status section-empty">
        No recent activity.
      </p>

      <ul v-else class="activity-list" aria-label="Recent platform events">
        <li v-for="item in activities" :key="item.id" class="activity-item">
          <div>
            <h3>{{ item.title }}</h3>
            <p>{{ item.description }}</p>
          </div>
          <span>{{ item.timestamp }}</span>
        </li>
      </ul>
    </section>
  </main>
</template>