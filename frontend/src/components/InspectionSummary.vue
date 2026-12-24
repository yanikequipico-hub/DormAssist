<script setup>
/** Short list of preventive maintenance activities for dashboards. */
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { formatDate, roomLabel } from '@/services/format'

defineProps({ items: { type: Array, required: true }, showTechnician: Boolean })
</script>

<template>
  <EmptyState v-if="!items.length" title="No open inspections" text="There is nothing scheduled at the moment." icon="calendar" />
  <ul v-else class="simple-list">
    <li v-for="item in items" :key="item.schedule_id">
      <div class="row-between">
        <strong>{{ item.activity_name }}</strong>
        <StatusBadge :status="item.is_overdue ? 'overdue' : 'scheduled'" />
      </div>
      <p class="small">{{ item.equipment.equipment_name }}, {{ roomLabel(item.room) }}</p>
      <p class="muted small">
        Due {{ formatDate(item.scheduled_date) }}<template v-if="showTechnician"> · {{ item.technician.full_name }}</template>
      </p>
    </li>
  </ul>
</template>

<style scoped>
strong { font-weight: 500; }
</style>
