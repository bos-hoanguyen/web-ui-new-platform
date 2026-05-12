import { createRouter, createWebHistory } from 'vue-router'

import DashboardPage from '../pages/DashboardPage.vue'
import TestRunsPage from '../pages/TestRunsPage.vue'
import RunControlPage from '../pages/RunControlPage.vue'
import ReportsPage from '../pages/ReportsPage.vue'
import DevicesPage from '../pages/DevicesPage.vue'
import ConfigurationPage from '../pages/ConfigurationPage.vue'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: DashboardPage,
  },
  {
    path: '/test-runs',
    name: 'TestRuns',
    component: TestRunsPage,
  },
  {
    path: '/run-control',
    name: 'RunControl',
    component: RunControlPage,
  },
  {
    path: '/reports',
    name: 'Reports',
    component: ReportsPage,
  },
  {
    path: '/devices',
    name: 'Devices',
    component: DevicesPage,
  },
  {
    path: '/configuration',
    name: 'Configuration',
    component: ConfigurationPage,
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

export default router
