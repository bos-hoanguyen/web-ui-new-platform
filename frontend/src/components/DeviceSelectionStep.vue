<script setup lang="ts">
import { ref } from 'vue';
import type { DeviceHost } from '../types/domain';
import { api } from '../services/api';
import StatusBadge from './StatusBadge.vue';

const props = defineProps<{ devices: DeviceHost[]; selectedDevice: DeviceHost | null }>();
const emit = defineEmits<{ select: [DeviceHost] }>();

const checking = ref(false);
const availabilityMessage = ref('');
const availabilityError = ref('');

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
    const dynamic = (detail.dynamic ?? detail) as Record<string, unknown>;
    const isUsed = Boolean(dynamic.is_used ?? dynamic.isUsed ?? false);
    const powerStatus = String(dynamic.power_status ?? dynamic.powerStatus ?? 'unknown');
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
    <div class="device-grid">
      <article v-for="device in devices" :key="device.board" :class="{ selected: selectedDevice?.board === device.board }" @click="$emit('select', device)">
        <div><code>{{ device.board }}</code><StatusBadge :status="device.status" /></div>
        <p>{{ device.host }} · Owner: {{ device.owner }} · Last used: {{ device.last_used || '-' }}</p>
        <div class="tag-row"><span v-for="capability in device.capabilities" :key="capability">{{ capability }}</span></div>
      </article>
    </div>
    <footer class="selection-summary">
      Selected: {{ selectedDevice ? `${selectedDevice.board} / ${selectedDevice.host}` : 'None' }}
      <button type="button" :disabled="checking" @click="checkAvailability">{{ checking ? 'Checking...' : 'Check Availability' }}</button>
      <button type="button" :disabled="!selectedDevice" @click="availabilityMessage = selectedDevice ? `Reserved ${selectedDevice.board} in UI context.` : ''">Reserve</button>
    </footer>
    <p v-if="availabilityMessage" class="ok-message">{{ availabilityMessage }}</p>
    <p v-if="availabilityError" class="error-message">{{ availabilityError }}</p>
  </FormSection>
</template>
