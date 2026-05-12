<script setup lang="ts">
import { computed, ref } from 'vue';
import type { DeviceHost, ExecutionProfile, ValidationItem } from '../types/domain';

interface SelectedTestPreview {
  id: string;
  name?: string;
}

interface RunPreviewPayload {
  runName: string;
  testCount: number;
  tests: SelectedTestPreview[];
  board: string;
  host: string;
  owner: string;
}

const props = defineProps<{
  selectedIds: string[];
  selectedTests?: SelectedTestPreview[];
  profile: ExecutionProfile;
  device: DeviceHost | null;
  validation: ValidationItem[];
  ownerName?: string;
  runName?: string;
  running?: boolean;
}>();

const emit = defineEmits<{ run: [payload: RunPreviewPayload] }>();

const lastSubmitted = ref<RunPreviewPayload | null>(null);

const hasValidationErrors = computed(() => props.validation.some((item) => !item.valid));
const canRun = computed(() => !hasValidationErrors.value && !props.running && !!props.device && props.selectedIds.length > 0);
const ownerLabel = computed(() => props.ownerName || 'Unknown User');
const resolvedRunName = computed(() => props.runName || `${props.profile.name}-manual`);
const selectedTestRows = computed<SelectedTestPreview[]>(() => {
  if (props.selectedTests?.length) {
    return props.selectedTests;
  }
  return props.selectedIds.map((id) => ({ id }));
});

function handleRunClick() {
  if (!canRun.value || !props.device) return;

  const payload: RunPreviewPayload = {
    runName: resolvedRunName.value,
    testCount: props.selectedIds.length,
    tests: selectedTestRows.value,
    board: props.device.board,
    host: props.device.host,
    owner: ownerLabel.value,
  };

  lastSubmitted.value = payload;
  emit('run', payload);
}
</script>

<template>
  <FormSection eyebrow="Validation Gate" title="Run Preview" description="Review the final configuration. The Run button remains blocked until every validation item passes.">
    <div class="preview-grid">
      <article><span>Test Run Name</span><strong>{{ resolvedRunName }}</strong></article>
      <article><span>Selected Tests</span><strong>{{ selectedIds.length }} selected</strong></article>
      <article><span>Selected Board</span><strong>{{ device?.board || 'Not selected' }}</strong></article>
      <article><span>Selected Host</span><strong>{{ device?.host || 'Not selected' }}</strong></article>
      <article><span>Owner (Run Trigger)</span><strong>{{ ownerLabel }}</strong></article>
      <article><span>Profile</span><strong>{{ profile.name }}</strong></article>
      <article><span>Estimated Time</span><strong>42 minutes</strong></article>
    </div>
    <div class="selected-tests" data-testid="selected-tests">
      <h3>Selected Testcases</h3>
      <p v-if="!selectedTestRows.length" class="muted-copy">No testcases selected.</p>
      <ul v-else>
        <li v-for="item in selectedTestRows" :key="item.id">{{ item.id }}<span v-if="item.name"> - {{ item.name }}</span></li>
      </ul>
    </div>
    <div class="validation-list">
      <div v-for="item in validation" :key="item.label" :class="{ valid: item.valid, invalid: !item.valid }"><span>{{ item.valid ? '✓' : '!' }}</span><b>{{ item.label }}</b><small>{{ item.message }}</small></div>
    </div>
    <div class="toolbar" :class="canRun ? 'run-cta-centered' : 'end'" data-testid="run-cta-container">
      <button class="primary danger-run" type="button" :disabled="!canRun" @click="handleRunClick">{{ running ? 'Starting...' : 'Run Test' }}</button>
    </div>
    <div v-if="lastSubmitted" class="run-result" data-testid="run-result">
      <h3>Run Submitted</h3>
      <p><b>Test Run Name:</b> {{ lastSubmitted.runName }}</p>
      <p><b>Number of Tests:</b> {{ lastSubmitted.testCount }}</p>
      <p><b>Owner:</b> {{ lastSubmitted.owner }}</p>
      <p><b>Which Tests:</b> {{ lastSubmitted.tests.map((item) => item.name ? `${item.id} - ${item.name}` : item.id).join(', ') }}</p>
    </div>
  </FormSection>
</template>
