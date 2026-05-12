<script setup lang="ts">
import { useRoute } from 'vue-router'
import router from '../router'

const route = useRoute()

function isCurrentPage(routeName: string): boolean {
  return route.name === routeName
}

function navigate(routeName: string): void {
  router.push({ name: routeName })
}
</script>

<template>
  <div class="app-shell">
    <!-- Top bar -->
    <header class="top-bar">
      <div class="top-bar-content">
        <div class="brand">
          <h1>Web UI Platform</h1>
          <p class="subtitle">Control Plane</p>
        </div>
        <div class="top-bar-actions">
          <span class="environment-badge">Staging</span>
          <span class="user-badge">User</span>
        </div>
      </div>
    </header>

    <!-- Sidebar -->
    <aside class="sidebar">
      <nav aria-label="Main" class="sidebar-nav">
        <ul>
          <li>
            <button
              @click="navigate('Dashboard')"
              :class="{ active: isCurrentPage('Dashboard') }"
              class="nav-link"
              aria-current="page"
            >
              Dashboard
            </button>
          </li>
          <li>
            <button
              @click="navigate('RunControl')"
              :class="{ active: isCurrentPage('RunControl') }"
              class="nav-link"
            >
              Run Control
            </button>
          </li>
          <li>
            <button
              @click="navigate('TestRuns')"
              :class="{ active: isCurrentPage('TestRuns') }"
              class="nav-link"
            >
              Test Runs
            </button>
          </li>
          <li>
            <button
              @click="navigate('Reports')"
              :class="{ active: isCurrentPage('Reports') }"
              class="nav-link"
            >
              Reports
            </button>
          </li>
          <li>
            <button
              @click="navigate('Devices')"
              :class="{ active: isCurrentPage('Devices') }"
              class="nav-link"
            >
              Devices
            </button>
          </li>
          <li>
            <button
              @click="navigate('Configuration')"
              :class="{ active: isCurrentPage('Configuration') }"
              class="nav-link"
            >
              Configuration
            </button>
          </li>
        </ul>
      </nav>
    </aside>

    <!-- Main content -->
    <main class="content">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  display: grid;
  grid-template-columns: 200px 1fr;
  grid-template-rows: auto 1fr;
  height: 100vh;
  font-family: system-ui, -apple-system, sans-serif;
}

.top-bar {
  grid-column: 1 / -1;
  grid-row: 1;
  background: #1f2937;
  color: white;
  padding: 1rem 1.5rem;
  border-bottom: 1px solid #374151;
}

.top-bar-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  max-width: 1400px;
  margin: 0 auto;
}

.brand {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.brand h1 {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 600;
}

.subtitle {
  margin: 0;
  font-size: 0.875rem;
  opacity: 0.7;
}

.top-bar-actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.environment-badge,
.user-badge {
  padding: 0.375rem 0.75rem;
  background: #374151;
  border-radius: 0.375rem;
  font-size: 0.875rem;
}

.sidebar {
  grid-column: 1;
  grid-row: 2;
  background: #f3f4f6;
  border-right: 1px solid #e5e7eb;
  overflow-y: auto;
  padding: 1rem 0;
}

.sidebar-nav ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.nav-link {
  display: block;
  width: 100%;
  padding: 0.75rem 1rem;
  background: none;
  border: none;
  text-align: left;
  cursor: pointer;
  color: #374151;
  font-size: 0.9375rem;
  transition: all 0.2s ease;
  font-weight: 500;
}

.nav-link:hover {
  background: #e5e7eb;
  color: #1f2937;
}

.nav-link.active {
  background: #dbeafe;
  color: #1e40af;
  border-left: 3px solid #1e40af;
  padding-left: calc(1rem - 3px);
}

.content {
  grid-column: 2;
  grid-row: 2;
  overflow-y: auto;
  background: white;
  padding: 2rem;
}

@media (max-width: 768px) {
  .app-shell {
    grid-template-columns: 1fr;
    grid-template-rows: auto auto 1fr;
  }

  .sidebar {
    grid-column: 1;
    grid-row: 2;
    max-height: 200px;
    border-right: none;
    border-bottom: 1px solid #e5e7eb;
  }

  .sidebar-nav ul {
    display: flex;
    overflow-x: auto;
  }

  .sidebar-nav li {
    flex-shrink: 0;
  }

  .content {
    grid-column: 1;
    grid-row: 3;
  }
}
</style>
