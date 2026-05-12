<script setup lang="ts">
defineProps<{ title: string; message: string; action?: string }>();
defineEmits<{ action: [] }>();
</script>

<template>
  <section class="empty-state">
    <div class="empty-icon">◇</div>
    <h2>{{ title }}</h2>
    <p>{{ message }}</p>
    <button v-if="action" type="button" @click="$emit('action')">{{ action }}</button>
  </section>
</template>
