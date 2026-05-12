<script setup lang="ts">
import { computed, ref } from 'vue';
import type { DeviceHost } from '../types/domain';
import { api } from '../services/api';
import StatusBadge from './StatusBadge.vue';

interface DeviceOption extends DeviceHost {
  systemLabel: string;
  ownerLabel: string;
  lastUsedLabel: string;
  capabilitiesLabel: string[];
}

const SYSTEM_FALLBACK = 'System not specified';

const props = withDefaults(defineProps<{
  devices: DeviceHost[];
  selectedDevice: DeviceHost | null;
  loading?: boolean;
  error?: string | null;
}>(), {
  loading: false,
  error: null,
});
const emit = defineEmits<{ select: [DeviceHost] }>();

const checking = ref(false);
const availabilityMessage = ref('');
const availabilityError = ref('');

const deviceOptions = computed<DeviceOption[]>(() => props.devices.map((device) => ({
  ...device,
  systemLabel: normalizeSystem(device.system),
  ownerLabel: normalizeOwner(device.owner),
  lastUsedLabel: normalizeLastUsed(device.last_used),
  capabilitiesLabel: normalizeCapabilities(device.capabilities),
})));

function normalizeSystem(system: string | undefined): string {
  const text = String(system ?? '').trim();
  return text || SYSTEM_FALLBACK;
}

function normalizeOwner(owner: string | undefined): string {
  const text = String(owner ?? '').trim();
  return text || 'Unassigned';
}

function normalizeLastUsed(lastUsed: string | undefined): string {
  const text = String(lastUsed ?? '').trim();
  return text || 'Unknown';
}

function normalizeCapabilities(capabilities: string[] | undefined): string[] {
  if (!Array.isArray(capabilities) || capabilities.length === 0) return ['No capability metadata'];
  return capabilities;
}

function selectedSystemLabel(): string {
  if (!props.selectedDevice) return SYSTEM_FALLBACK;
  return normalizeSystem(props.selectedDevice.system);
}

function parseAvailability(detail: Record<string, unknown>): { isUsed: boolean; powerStatus: string } {
  const dynamic = (detail.dynamic ?? detail) as Record<string, unknown>;
  return {
    isUsed: Boolean(dynamic.is_used ?? dynamic.isUsed ?? false),
    powerStatus: String(dynamic.power_status ?? dynamic.powerStatus ?? 'unknown'),
  };
}

async function checkAvailability() {
  if (!props.selectedDevice) {
    availabilityError.value = 'Select a board before checking availability.';
    availabilityMessage.value = '';
    return;
  }

  checking.value = true;
  availabilityMessage.value = '';
  availabilityError.value = '';
  try {
    const detail = await api.getBoardDetail(props.selectedDevice.board);
    const { isUsed, powerStatus } = parseAvailability(detail);
    availabilityMessage.value = isUsed
      ? `${props.selectedDevice.board} is currently in use (power: ${powerStatus}).`
      : `${props.selectedDevice.board} is available (power: ${powerStatus}).`;
  } catch (error) {
    availabilityError.value = error instanceof Error ? error.message : 'Failed to fetch board availability.';
  } finally {
    checking.value = false;
  }
}
</script>

<template>
  <FormSection eyebrow="Lab Resource Control" title="Device / Host Selection" description="Reserve an available board, DUT, or lab host before running tests.">
    <p v-if="loading" class="state-message">Loading board and host inventory...</p>
    <p v-else-if="error" class="state-message error-message">{{ error }}</p>
    <p v-else-if="deviceOptions.length === 0" class="state-message">No systems are currently available in the selected environment.</p>
    <div v-else class="device-grid">
      <article
        v-for="device in deviceOptions"
        :key="`${device.systemLabel}-${device.board}-${device.host}`"
        :class="{ selected: selectedDevice?.board === device.board && selectedDevice?.host === device.host }"
        @click="emit('select', device)"
      >
        <div class="device-header">
          <p class="system-name">System: {{ device.systemLabel }}</p>
          <StatusBadge :status="device.status" />
        </div>
        <p>Board: {{ device.board }}</p>
        <p>Host: {{ device.host }}</p>
        <p>Owner: {{ device.ownerLabel }}</p>
        <p>Last used: {{ device.lastUsedLabel }}</p>
        <div class="tag-row"><span v-for="capability in device.capabilitiesLabel" :key="capability">{{ capability }}</span></div>
      </article>
    </div>
    <footer class="selection-summary">
      Selected:
      {{ selectedDevice ? `${selectedSystemLabel()} · ${selectedDevice.board} / ${selectedDevice.host}` : 'None' }}
      <button type="button" :disabled="checking" @click="checkAvailability">{{ checking ? 'Checking...' : 'Check Availability' }}</button>
      <button type="button" :disabled="!selectedDevice" @click="availabilityMessage = selectedDevice ? `Reserved ${selectedDevice.board} in UI context.` : ''">Reserve</button>
    </footer>
    <p v-if="availabilityMessage" class="ok-message">{{ availabilityMessage }}</p>
    <p v-if="availabilityError" class="error-message">{{ availabilityError }}</p>
  </FormSection>
</template>

<style scoped>
.state-message {
  margin: 0;
  padding: 0.75rem 0;
}

.device-grid {
  display: grid;
  gap: 0.75rem;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.device-grid article {
  border: 1px solid var(--line-soft, #d1d5db);
  border-radius: 0.75rem;
  padding: 0.875rem;
  cursor: pointer;
  background: var(--surface-elevated, #ffffff);
}

.device-grid article.selected {
  border-color: var(--accent, #166534);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent, #166534) 20%, transparent);
}

.device-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.system-name {
  margin: 0;
  font-weight: 600;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-top: 0.5rem;
}

.tag-row span {
  border: 1px solid var(--line-soft, #d1d5db);
  border-radius: 999px;
  padding: 0.1rem 0.5rem;
  font-size: 0.8rem;
}

.selection-summary {
  margin-top: 0.75rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}
</style>
