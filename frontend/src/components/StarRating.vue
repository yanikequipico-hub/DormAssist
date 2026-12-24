<script setup>
/** Shows a rating, or lets the user choose one when "editable" is set (radio buttons, usable with arrow keys). */
import { useId } from 'vue'

defineProps({ modelValue: { type: Number, default: 0 }, editable: Boolean })
defineEmits(['update:modelValue'])
const name = useId()
const LABELS = ['Very poor', 'Poor', 'Acceptable', 'Good', 'Excellent']
const STAR = 'M12 3l2.7 5.8 6.3.7-4.7 4.3 1.3 6.2L12 16.9 6.4 20l1.3-6.2L3 9.5l6.3-.7z'
</script>

<template>
  <fieldset v-if="editable" class="stars">
    <legend>Rating <span class="required" aria-hidden="true">*</span></legend>
    <label v-for="value in 5" :key="value" :title="LABELS[value - 1]">
      <input
        type="radio" class="sr-only" :name="name" :value="value" :checked="modelValue === value"
        @change="$emit('update:modelValue', value)"
      />
      <svg viewBox="0 0 24 24" width="28" height="28" :class="{ on: value <= modelValue }" aria-hidden="true"><path :d="STAR" /></svg>
      <span class="sr-only">{{ value }} star{{ value > 1 ? 's' : '' }}, {{ LABELS[value - 1] }}</span>
    </label>
    <span class="muted">{{ modelValue ? LABELS[modelValue - 1] : 'Select 1 to 5 stars' }}</span>
  </fieldset>
  <span v-else class="stars" role="img" :aria-label="`${modelValue} out of 5 stars`">
    <svg v-for="value in 5" :key="value" viewBox="0 0 24 24" width="16" height="16" :class="{ on: value <= modelValue }"><path :d="STAR" /></svg>
  </span>
</template>

<style scoped>
.stars { display: inline-flex; align-items: center; gap: 2px; margin: 0; padding: 0; border: 0; }
legend { padding: 0; margin-bottom: 4px; font-weight: 500; }
.required { color: var(--danger); }
fieldset .muted { margin-left: 8px; }
label { display: inline-flex; border-radius: 4px; cursor: pointer; }
label:has(input:focus-visible) { outline: 2px solid var(--accent); }
svg { fill: none; stroke: var(--border-strong); stroke-width: 1.6; stroke-linejoin: round; }
svg.on { fill: var(--warning); stroke: var(--warning); }
</style>
