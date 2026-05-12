<script setup lang="ts">
defineProps<{ open: boolean; title: string; message: string; confirmLabel?: string }>();
defineEmits<{ confirm: []; cancel: [] }>();
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="modal-backdrop" @click.self="$emit('cancel')">
      <section class="confirm-dialog" role="dialog" aria-modal="true">
        <h2>{{ title }}</h2>
        <p>{{ message }}</p>
        <div class="toolbar end"><button type="button" @click="$emit('cancel')">Cancel</button><button class="primary" type="button" @click="$emit('confirm')">{{ confirmLabel || 'Confirm' }}</button></div>
      </section>
    </div>
  </Teleport>
</template>
