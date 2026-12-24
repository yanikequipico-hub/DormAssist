<script setup>
/**
 * Label, hint and error message around one control.
 *   <FormField label="Title" :error="errors.title" required v-slot="field">
 *     <input v-bind="field" v-model="form.title" class="input" />
 *   </FormField>
 */
import { computed, useId } from 'vue'

const props = defineProps({
  label: { type: String, required: true },
  error: { type: String, default: '' },
  hint: { type: String, default: '' },
  required: { type: Boolean, default: false },
})
const id = useId()
const field = computed(() => ({
  id,
  'aria-required': props.required || undefined,
  'aria-invalid': props.error ? 'true' : undefined,
  'aria-describedby': props.error || props.hint ? `${id}-help` : undefined,
}))
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}<span v-if="required" class="star" aria-hidden="true"> *</span></label>
    <slot v-bind="field" />
    <p v-if="error" :id="`${id}-help`" class="error">{{ error }}</p>
    <p v-else-if="hint" :id="`${id}-help`" class="hint">{{ hint }}</p>
  </div>
</template>

<style scoped>
.field { display: grid; gap: 5px; min-width: 0; align-content: start; }
label { font-weight: 500; }
.star { color: var(--danger); }
.hint, .error { font-size: 12px; color: var(--text-secondary); }
.error { color: var(--danger); }
</style>
