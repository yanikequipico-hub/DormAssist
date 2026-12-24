<script setup>
defineProps({ text: { type: String, default: 'Loading…' } })
</script>

<template>
  <div class="loading" role="status"><span class="spinner" aria-hidden="true" />{{ text }}</div>
</template>

<style scoped>
.loading { display: flex; align-items: center; justify-content: center; gap: 10px; padding: 40px 20px; color: var(--text-secondary); }
.spinner { width: 18px; height: 18px; border: 2px solid var(--border-strong); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
