<script setup>
import EmptyState from '@/components/EmptyState.vue'

defineProps({ rows: { type: Array, required: true } })
</script>

<template>
  <EmptyState v-if="!rows.length" title="No technicians" text="Create technician accounts on the Users page." icon="users" />
  <table v-else>
    <caption class="sr-only">Technician workload</caption>
    <thead><tr><th scope="col">Technician</th><th scope="col">Assigned</th><th scope="col">In progress</th><th scope="col">Completed</th></tr></thead>
    <tbody>
      <tr v-for="row in rows" :key="row.user_id">
        <th scope="row">
          <RouterLink :to="`/admin/work-orders?technician=${row.user_id}`">{{ row.full_name }}</RouterLink>
          <span v-if="!row.is_active" class="muted small"> (suspended)</span>
        </th>
        <td>{{ row.assigned }}</td><td>{{ row.in_progress }}</td><td>{{ row.completed }}</td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
table { width: 100%; border-collapse: collapse; }
th, td { padding: 10px 20px; border-top: 1px solid var(--border); text-align: right; font-variant-numeric: tabular-nums; }
th:first-child { text-align: left; }
thead th { border-top: 0; font-size: 12px; color: var(--text-secondary); font-weight: 600; }
tbody th { font-weight: 500; }
@media (max-width: 640px) { th, td { padding: 9px 10px; } }
</style>
