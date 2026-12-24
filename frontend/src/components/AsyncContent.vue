<script setup>
/** Shows a loading indicator, an error with a retry button, or the content. */
import EmptyState from '@/components/EmptyState.vue'
import LoadingState from '@/components/LoadingState.vue'

defineProps({ loading: Boolean, error: { type: String, default: '' } })
defineEmits(['retry'])
</script>

<template>
  <LoadingState v-if="loading" />
  <div v-else-if="error" class="card" role="alert">
    <EmptyState title="This page could not be loaded" :text="error" icon="alert">
      <button type="button" class="button" @click="$emit('retry')">Try again</button>
    </EmptyState>
  </div>
  <slot v-else />
</template>
