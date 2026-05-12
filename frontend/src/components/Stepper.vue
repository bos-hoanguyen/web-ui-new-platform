<script setup lang="ts">
defineProps<{ steps: string[]; activeStep: number; invalidSteps?: number[] }>();
defineEmits<{ select: [number] }>();
</script>

<template>
  <nav class="stepper" aria-label="Execution workflow steps">
    <button v-for="(step, index) in steps" :key="step" type="button" :class="{ active: activeStep === index + 1, done: activeStep > index + 1, invalid: invalidSteps?.includes(index + 1) }" @click="$emit('select', index + 1)">
      <span>{{ index + 1 }}</span>{{ step }}
    </button>
  </nav>
</template>
