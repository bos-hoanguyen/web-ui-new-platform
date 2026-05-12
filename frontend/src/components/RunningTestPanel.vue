<script setup lang="ts">
import { RouterLink } from 'vue-router';
import type { RunningRun } from '../types/domain';
import StatusBadge from './StatusBadge.vue';

defineProps<{ runs: RunningRun[] }>();
</script>

<template>
  <section class="running-panel reveal delay-3">
    <div class="section-title-row">
      <div><p class="eyebrow">Live Execution</p><h2>Running Tests</h2></div>
      <RouterLink class="text-link" to="/monitor">View All</RouterLink>
    </div>
    <div class="running-list">
      <article v-for="run in runs" :key="run.id" class="running-card">
        <div>
          <code>{{ run.id }}</code>
          <StatusBadge :status="run.status" />
        </div>
        <h3>{{ run.title }}</h3>
        <p>{{ run.board }} / {{ run.host }}<br />{{ run.phase }}</p>
        <div class="progress"><i :style="{ width: `${run.progress}%` }" /></div>
        <footer><span>{{ run.progress }}% · {{ run.elapsed }}</span><RouterLink :to="`/monitor/${run.id}`">Open Monitor</RouterLink></footer>
      </article>
    </div>
  </section>
</template>
