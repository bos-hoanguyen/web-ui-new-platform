<script setup lang="ts">
import type { TestRun } from '../types/domain';
import { formatDateTime } from '../utils/format';
import StatusBadge from './StatusBadge.vue';

defineProps<{ run: TestRun | null }>();
defineEmits<{ close: [] }>();
</script>

<template>
  <Teleport to="body">
    <Transition name="drawer-slide">
      <aside v-if="run" class="detail-drawer" aria-label="Run details">
        <header>
          <div><code>{{ run.id }}</code><h2>{{ run.test_set }}</h2><p>{{ run.board }} / {{ run.host }}</p></div>
          <button type="button" @click="$emit('close')">Close</button>
        </header>
        <section class="drawer-summary">
          <StatusBadge :status="run.status" />
          <span>Pass <b>{{ run.pass_count }}</b></span>
          <span>Fail <b>{{ run.fail_count }}</b></span>
          <span>Skip <b>{{ run.skip_count }}</b></span>
          <span>{{ run.duration }}</span>
        </section>
        <section><h3>Timeline</h3><p>Started: {{ formatDateTime(run.started_at) }}</p><p>Finished: {{ formatDateTime(run.finished_at) }}</p></section>
        <section><h3>Failed Test Cases</h3><ul><li v-if="run.fail_count === 0">No failed cases for this run.</li><li v-else>TC-BOOT-019 Boot timeout under cold start</li><li v-if="run.fail_count > 1">TC-CAN-042 CAN signal mismatch on bus 2</li></ul></section>
        <section><h3>Logs</h3><pre>{{ run.id }} loading execution profile
{{ run.id }} collecting device metadata
{{ run.id }} final status: {{ run.status }}</pre></section>
        <section><h3>Artifacts</h3><div class="artifact-list"><button v-for="artifact in run.artifacts" :key="artifact" type="button">{{ artifact }}</button></div></section>
      </aside>
    </Transition>
  </Teleport>
</template>
