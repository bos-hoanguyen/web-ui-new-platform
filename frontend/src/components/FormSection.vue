<script setup lang="ts">
defineProps<{ eyebrow?: string; title: string; description?: string }>();
</script>

<template>
  <section class="config-card reveal delay-2">
    <header class="section-title-row">
      <div><p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p><h2>{{ title }}</h2><p v-if="description" class="muted-copy">{{ description }}</p></div>
      <slot name="actions" />
    </header>
    <slot />
  </section>
</template>
