<script setup lang="ts">
import { onMounted, ref } from 'vue'

import {
  fetchActivities,
  fetchDashboardOverview,
  fetchDashboardSummary,
  fetchProjects,
} from '../api'
import type { ActivityItem, OverviewCard, ProjectSummary, SummaryMetric } from '../types'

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
  const [overviewResult, summaryResult, projectsResult, activitiesResult] = await Promise.all([
    fetchDashboardOverview(),
    fetchDashboardSummary(),
    fetchProjects(),
    fetchActivities(),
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
})
</script>

<template>
  <div class="dashboard-page">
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
      <nav aria-label="Page sections" class="hero-nav">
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
  </div>
</template>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 3rem;
}

/* Hero section */
.hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 2rem;
}

.hero > div {
  flex: 1;
}

.hero p.eyebrow {
  margin: 0 0 0.5rem 0;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #6b7280;
}

.hero h1 {
  margin: 0 0 1rem 0;
  font-size: 2rem;
  font-weight: 700;
  color: #1f2937;
}

.hero-copy {
  margin: 0;
  color: #6b7280;
  font-size: 1rem;
  line-height: 1.6;
}

.hero-nav {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.hero-nav a {
  display: inline-block;
  padding: 0.5rem 1rem;
  background: #f3f4f6;
  border-radius: 0.375rem;
  text-decoration: none;
  color: #374151;
  font-size: 0.9rem;
  transition: all 0.2s ease;
}

.hero-nav a:hover {
  background: #e5e7eb;
  color: #1f2937;
}

/* Panel sections */
.panel {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.section-heading {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 2rem;
}

.section-heading > div:first-child {
  flex: 1;
}

.section-heading p.eyebrow {
  margin: 0 0 0.25rem 0;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #6b7280;
}

.section-heading h2 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 600;
  color: #1f2937;
}

.heading-meta {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  align-items: flex-end;
}

.generated-at {
  margin: 0;
  font-size: 0.875rem;
  color: #6b7280;
}

/* Status chips */
.status-chip {
  display: inline-block;
  padding: 0.375rem 0.75rem;
  background: #f3f4f6;
  border-radius: 0.375rem;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #374151;
}

.status-chip[data-source='real'] {
  background: #d1fae5;
  color: #065f46;
}

.status-chip[data-source='fallback'] {
  background: #fef3c7;
  color: #92400e;
}

.status-chip[data-source='unavailable'] {
  background: #fee2e2;
  color: #991b1b;
}

/* Section status */
.section-status {
  margin: 0;
  padding: 1rem;
  text-align: center;
  color: #6b7280;
}

.section-error {
  background: #fee2e2;
  color: #991b1b;
  border-radius: 0.375rem;
}

.section-empty {
  background: #f0fdf4;
  color: #166534;
  border-radius: 0.375rem;
}

/* Overview grid */
.overview-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1rem;
}

.overview-card {
  padding: 1.5rem;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
  transition: all 0.2s ease;
}

.overview-card:hover {
  border-color: #d1d5db;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.overview-card[data-status='healthy'] {
  border-left: 4px solid #10b981;
}

.overview-card[data-status='passing'] {
  border-left: 4px solid #3b82f6;
}

.overview-card[data-status='active'] {
  border-left: 4px solid #f59e0b;
}

.overview-card[data-status='deployed'] {
  border-left: 4px solid #8b5cf6;
}

.card-status-dot {
  width: 0.5rem;
  height: 0.5rem;
  margin: 0 0 0.75rem 0;
  border-radius: 50%;
  background: #10b981;
}

.card-title {
  margin: 0 0 0.5rem 0;
  font-size: 0.875rem;
  font-weight: 600;
  color: #6b7280;
  text-transform: uppercase;
}

.card-value {
  margin: 0 0 0.5rem 0;
  font-size: 1.5rem;
  font-weight: 700;
  color: #1f2937;
}

.card-description {
  margin: 0;
  font-size: 0.875rem;
  color: #6b7280;
}

/* Summary grid */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.metric-card {
  padding: 1rem;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
  text-align: center;
}

.metric-label {
  margin: 0 0 0.5rem 0;
  font-size: 0.875rem;
  font-weight: 600;
  color: #6b7280;
}

.metric-value {
  margin: 0 0 0.25rem 0;
  font-size: 2rem;
  font-weight: 700;
  color: #1f2937;
}

.metric-trend {
  margin: 0;
  font-size: 0.875rem;
  color: #9ca3af;
}

/* Project list */
.project-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.project-card {
  padding: 1.5rem;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
}

.project-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
  gap: 1rem;
}

.project-card h3 {
  margin: 0 0 0.25rem 0;
  font-size: 1rem;
  font-weight: 600;
  color: #1f2937;
}

.project-card > div:first-child p {
  margin: 0;
  font-size: 0.875rem;
  color: #6b7280;
}

.progress-row {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.progress-track {
  flex: 1;
  height: 0.5rem;
  background: #e5e7eb;
  border-radius: 0.25rem;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: #3b82f6;
  transition: width 0.3s ease;
}

/* Activity list */
.activity-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.activity-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 1rem;
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
}

.activity-item h3 {
  margin: 0 0 0.25rem 0;
  font-size: 0.9rem;
  font-weight: 600;
  color: #1f2937;
}

.activity-item p {
  margin: 0;
  font-size: 0.875rem;
  color: #6b7280;
}

.activity-item span {
  flex-shrink: 0;
  font-size: 0.875rem;
  color: #9ca3af;
  white-space: nowrap;
  margin-left: 1rem;
}

@media (max-width: 768px) {
  .hero {
    flex-direction: column;
  }

  .hero-nav {
    flex-direction: row;
    flex-wrap: wrap;
  }

  .section-heading {
    flex-direction: column;
  }

  .heading-meta {
    align-items: flex-start;
  }

  .overview-grid,
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
