<script setup>
import AppIcon from '@/components/AppIcon.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  back: { type: [String, Object], default: null },
  backLabel: { type: String, default: 'Back' },
})
</script>

<template>
  <div class="page-header">
    <RouterLink v-if="back" :to="back" class="back"><AppIcon name="left" :size="14" />{{ backLabel }}</RouterLink>
    <div class="row-between">
      <div class="titles">
        <h1>{{ title }}</h1>
        <p v-if="subtitle" class="muted">{{ subtitle }}</p>
      </div>
      <div class="row"><slot /></div>
    </div>
  </div>
</template>

<style scoped>
.page-header { display: grid; gap: 6px; }
.titles { min-width: 0; overflow-wrap: anywhere; }
.back { display: inline-flex; align-items: center; gap: 4px; justify-self: start; font-size: 13px; }
</style>
