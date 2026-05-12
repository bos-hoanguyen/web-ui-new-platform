<script setup lang="ts">
import type { ExecutionProfile } from '../types/domain';

const props = defineProps<{ modelValue: ExecutionProfile }>();
const emit = defineEmits<{ 'update:modelValue': [ExecutionProfile] }>();

function update<K extends keyof ExecutionProfile>(key: K, value: ExecutionProfile[K]) {
  emit('update:modelValue', { ...props.modelValue, [key]: value });
}
</script>

<template>
  <FormSection eyebrow="Reusable Execution Policy" title="Execution Profile" description="Define command, environment, retry, timeout, parallelism, and artifact collection rules.">
    <div class="form-grid">
      <label>Profile Name<input :value="modelValue.name" @input="update('name', ($event.target as HTMLInputElement).value)" /></label>
      <label>Test Command<input :value="modelValue.command" @input="update('command', ($event.target as HTMLInputElement).value)" /></label>
      <label>Environment<select :value="modelValue.environment" @change="update('environment', ($event.target as HTMLSelectElement).value)"><option value="lab-staging">Lab / staging</option><option value="dev">Development</option><option value="production-lab">Production lab</option></select></label>
      <label>Retry Policy<select :value="modelValue.retries" @change="update('retries', Number(($event.target as HTMLSelectElement).value))"><option :value="0">0 retries</option><option :value="1">1 retry</option><option :value="2">2 retries</option></select></label>
      <label>Timeout Minutes<input type="number" min="1" :value="modelValue.timeout_minutes" @input="update('timeout_minutes', Number(($event.target as HTMLInputElement).value))" /></label>
      <label>Parallelism<select :value="modelValue.parallelism" @change="update('parallelism', Number(($event.target as HTMLSelectElement).value))"><option :value="1">1 worker</option><option :value="2">2 workers</option><option :value="4">4 workers</option></select></label>
    </div>
    <pre>{{ JSON.stringify(modelValue, null, 2) }}</pre>
  </FormSection>
</template>
