<script setup>
/** Recent status changes on dashboards. "base" is the request path of the current workspace. */
import EmptyState from '@/components/EmptyState.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { formatDateTime } from '@/services/format'

defineProps({ items: { type: Array, required: true }, base: { type: String, required: true } })
</script>

<template>
  <EmptyState v-if="!items.length" title="No activity yet" text="Changes to maintenance requests will appear here." icon="history" />
  <ul v-else class="simple-list">
    <li v-for="item in items" :key="item.history_id">
      <div class="row-between">
        <RouterLink :to="`${base}/${item.request_id}`">#{{ item.request_id }} {{ item.title }}</RouterLink>
        <StatusBadge :status="item.new_status" />
      </div>
      <p class="small">{{ item.remarks }}</p>
      <p class="muted small">{{ item.changed_by }} · {{ formatDateTime(item.changed_at) }}</p>
    </li>
  </ul>
</template>
