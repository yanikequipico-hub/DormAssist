<script setup>
defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], required: true },
  hint: { type: String, default: '' },
  to: { type: [String, Object], default: null },
  alert: { type: Boolean, default: false },
})
</script>

<template>
  <component :is="to ? 'RouterLink' : 'div'" class="card stat" :class="{ alert }" v-bind="to ? { to } : {}">
    <span class="label">{{ label }}</span>
    <strong>{{ value }}</strong>
    <span v-if="hint" class="hint">{{ hint }}</span>
  </component>
</template>

<style scoped>
.stat { display: grid; align-content: start; gap: 2px; padding: 14px 16px; color: var(--text); }
a.stat:hover { border-color: var(--border-strong); background: var(--background); text-decoration: none; }
.label { font-size: 13px; color: var(--text-secondary); }
strong { font-size: 24px; line-height: 1.3; font-weight: 600; }
.alert strong { color: var(--danger); }
.hint { font-size: 12px; color: var(--text-secondary); }
</style>
