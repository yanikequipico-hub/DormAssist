<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { dismissToast, toasts } from '@/services/notifications'
</script>

<template>
  <div class="toasts" role="status" aria-live="polite">
    <div v-for="toast in toasts" :key="toast.id" class="toast" :class="toast.type">
      <AppIcon :name="toast.type === 'success' ? 'check' : 'alert'" />
      <span>{{ toast.message }}</span>
      <button type="button" class="icon-button" aria-label="Dismiss notification" @click="dismissToast(toast.id)">
        <AppIcon name="close" :size="14" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.toasts { position: fixed; right: 20px; bottom: 20px; z-index: 50; display: grid; gap: 8px; width: min(380px, calc(100% - 40px)); }
.toast {
  display: grid; grid-template-columns: auto 1fr auto; gap: 10px; align-items: center;
  padding: 10px 12px; background: var(--surface);
  border: 1px solid var(--border); border-left: 3px solid var(--success);
  border-radius: var(--radius-control); box-shadow: 0 4px 12px rgb(15 23 42 / 10%);
}
.toast.success > svg { color: var(--success); }
.toast.error { border-left-color: var(--danger); }
.toast.error > svg { color: var(--danger); }
</style>
