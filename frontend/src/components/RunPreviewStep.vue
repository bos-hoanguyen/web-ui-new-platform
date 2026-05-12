<script setup lang="ts">
import type { DeviceHost, ExecutionProfile, ValidationItem } from '../types/domain';

defineProps<{ selectedIds: string[]; profile: ExecutionProfile; device: DeviceHost | null; validation: ValidationItem[]; running?: boolean }>();
defineEmits<{ run: [] }>();
</script>

<template>
  <FormSection eyebrow="Validation Gate" title="Run Preview" description="Review the final configuration. The Run button remains blocked until every validation item passes.">
    <div class="preview-grid">
      <article><span>Test Cases</span><strong>{{ selectedIds.length }} selected</strong></article>
      <article><span>Profile</span><strong>{{ profile.name }}</strong></article>
      <article><span>Device</span><strong>{{ device ? `${device.board} / ${device.host}` : 'Not selected' }}</strong></article>
      <article><span>Estimated Time</span><strong>42 minutes</strong></article>
    </div>
    <div class="validation-list">
      <div v-for="item in validation" :key="item.label" :class="{ valid: item.valid, invalid: !item.valid }"><span>{{ item.valid ? '✓' : '!' }}</span><b>{{ item.label }}</b><small>{{ item.message }}</small></div>
    </div>
    <div class="toolbar end"><button class="primary danger-run" type="button" :disabled="validation.some((item) => !item.valid) || running" @click="$emit('run')">{{ running ? 'Starting...' : 'Run Test' }}</button></div>
  </FormSection>
</template>
