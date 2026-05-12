<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{ status: string }>();
const normalized = computed(() => props.status.toLowerCase().replace(/\s+/g, '-'));
const icon = computed(() => {
  if (['pass', 'approved', 'free'].includes(normalized.value)) return '✓';
  if (['fail', 'failed', 'blocked', 'offline'].includes(normalized.value)) return '!';
  if (['running', 'reserved'].includes(normalized.value)) return '●';
  return '•';
});
</script>

<template>
  <span class="status-badge" :class="`status-${normalized}`">
    <i aria-hidden="true">{{ icon }}</i>
    {{ status }}
  </span>
</template>
