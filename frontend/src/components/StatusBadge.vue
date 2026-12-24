<script setup>
import { STATUS_LABELS } from '@/services/format'

defineProps({ status: { type: String, required: true } })

const TONES = {
  pending: 'warning',
  assigned: 'info',
  in_progress: 'info',
  awaiting_verification: 'warning',
  closed: 'success',
  completed: 'success',
  reopened: 'danger',
  operational: 'success',
  needs_maintenance: 'warning',
  under_repair: 'info',
  out_of_service: 'danger',
  scheduled: 'info',
  overdue: 'danger',
  active: 'success',
  suspended: 'danger',
}
</script>

<template>
  <span class="badge" :class="TONES[status] || 'neutral'">{{ STATUS_LABELS[status] || status }}</span>
</template>

<style scoped>
.badge {
  display: inline-flex; align-items: center; gap: 6px; padding: 2px 8px;
  border-radius: 4px; font-size: 12px; font-weight: 500; line-height: 1.5; white-space: nowrap;
  background: var(--neutral-soft); color: #475569;
}
.badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.info { background: var(--accent-soft); color: var(--accent-dark); }
.success { background: var(--success-soft); color: var(--success-dark); }
.warning { background: var(--warning-soft); color: var(--warning-dark); }
.danger { background: var(--danger-soft); color: var(--danger-dark); }
</style>
