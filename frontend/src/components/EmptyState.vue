<script setup>
import AppIcon from '@/components/AppIcon.vue'

defineProps({
  title: { type: String, required: true },
  text: { type: String, default: '' },
  icon: { type: String, default: 'inbox' },
})
</script>

<template>
  <div class="empty">
    <AppIcon :name="icon" :size="26" />
    <h3>{{ title }}</h3>
    <p v-if="text" class="muted small">{{ text }}</p>
    <slot />
  </div>
</template>

<style scoped>
.empty { display: grid; justify-items: center; gap: 6px; padding: 32px 20px; text-align: center; }
.empty > svg { color: #94a3b8; }
.empty > :deep(.button) { margin-top: 8px; }
</style>
