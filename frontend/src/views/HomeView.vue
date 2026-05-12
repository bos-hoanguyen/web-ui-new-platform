<script setup lang="ts">
import { onMounted, ref } from 'vue';
import ChartBuilderModal from '../components/ChartBuilderModal.vue';
import DashboardGrid from '../components/DashboardGrid.vue';
import GlobalFilterBar from '../components/GlobalFilterBar.vue';
import HistoryResultTable from '../components/HistoryResultTable.vue';
import KpiCard from '../components/KpiCard.vue';
import RunDetailDrawer from '../components/RunDetailDrawer.vue';
import RunningTestPanel from '../components/RunningTestPanel.vue';
import { useDashboardStore } from '../stores/dashboard';
import type { ChartWidget } from '../types/domain';

const dashboard = useDashboardStore();
const showBuilder = ref(false);

onMounted(() => dashboard.refresh());

function addChart(chart: ChartWidget) {
  dashboard.addChart(chart);
  showBuilder.value = false;
}
</script>

<template>
  <section class="page-grid home-page">
    <div class="hero-panel reveal">
      <div>
        <p class="eyebrow">Centralized SQA Intelligence</p>
        <h1>Home Dashboard</h1>
        <p class="hero-copy">Visualize test history, monitor active execution, customize chart layouts, and drill into result evidence from one technical control-room workspace.</p>
        <div class="command-strip"><span>History Analytics</span><span>Realtime Runner</span><span>Codebeamer Ready</span><span>{{ dashboard.activeFilterCount }} active filters</span></div>
      </div>
      <button class="primary" type="button" @click="showBuilder = true">+ Add Chart</button>
    </div>

    <GlobalFilterBar v-model="dashboard.filters" :active-count="dashboard.activeFilterCount" @clear="dashboard.clearFilters" />

    <section class="kpi-grid reveal delay-1" aria-label="Dashboard KPIs">
      <div v-if="dashboard.loading" class="empty-state">Loading dashboard data…</div>
      <div v-else-if="dashboard.error" class="empty-state error-banner">{{ dashboard.error }}</div>
      <KpiCard v-else v-for="kpi in dashboard.kpis" :key="kpi.label" :kpi="kpi" />
    </section>

    <section class="workspace reveal delay-2">
      <div class="section-title-row">
        <div><p class="eyebrow">Visualization Workspace</p><h2>Custom Chart Layout</h2></div>
        <div class="toolbar"><button type="button" @click="dashboard.editMode = !dashboard.editMode">{{ dashboard.editMode ? 'Exit Edit' : 'Edit Layout' }}</button><button type="button" @click="showBuilder = true">Add Chart</button><button class="primary" type="button" :disabled="!dashboard.layoutDirty" @click="dashboard.saveLayout">Save Layout</button><button type="button">Export Layout</button></div>
      </div>
      <DashboardGrid :charts="dashboard.charts" :edit-mode="dashboard.editMode" @move="dashboard.moveChart" @remove="dashboard.removeChart" @duplicate="dashboard.duplicateChart" />
    </section>

    <RunningTestPanel :runs="dashboard.running" />
    <HistoryResultTable :runs="dashboard.filteredHistory" @select="dashboard.selectedRun = $event" />
    <RunDetailDrawer :run="dashboard.selectedRun" @close="dashboard.selectedRun = null" />
    <ChartBuilderModal v-if="showBuilder" @close="showBuilder = false" @add="addChart" />
  </section>
</template>
