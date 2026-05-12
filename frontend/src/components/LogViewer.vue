<script setup lang="ts">
import { nextTick, ref, watch } from 'vue';

const props = defineProps<{ logs: string[] }>();
const autoScroll = ref(true);
const logBox = ref<HTMLElement | null>(null);

watch(() => props.logs.length, async () => {
  if (!autoScroll.value) return;
  await nextTick();
  if (logBox.value) logBox.value.scrollTop = logBox.value.scrollHeight;
});
</script>

<template>
  <div class="log-viewer">
    <div class="log-toolbar"><span>Live Logs</span><label><input v-model="autoScroll" type="checkbox" /> Auto-scroll</label></div>
    <pre ref="logBox"><code v-for="line in logs" :key="line">{{ line }}
</code></pre>
  </div>
</template>
