<script setup>
/** General error message and the submit/cancel buttons shown at the end of a form. */
import AppIcon from '@/components/AppIcon.vue'

defineProps({
  state: { type: Object, required: true },
  label: { type: String, required: true },
  danger: Boolean,
  cancellable: { type: Boolean, default: true },
})
defineEmits(['cancel'])
</script>

<template>
  <div class="stack-small wide">
    <div v-if="state.generalError" class="notice danger" role="alert"><AppIcon name="alert" />{{ state.generalError }}</div>
    <div class="form-actions">
      <button v-if="cancellable" type="button" class="button" :disabled="state.saving" @click="$emit('cancel')">Cancel</button>
      <button type="submit" class="button" :class="danger ? 'danger' : 'primary'" :disabled="state.saving">
        {{ state.saving ? 'Saving…' : label }}
      </button>
    </div>
  </div>
</template>
