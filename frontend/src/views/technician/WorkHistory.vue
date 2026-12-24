<script setup>
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { formatDateTime, PRIORITY, roomLabel, toOptions } from '@/services/format'
import { useList } from '@/services/useList'

const list = useList('/work-orders/', { filters: { priority: '' }, ordering: '-completed_at', fixed: { status: 'completed' } })
const columns = [
  { key: 'title', label: 'Work order' },
  { key: 'location', label: 'Location' },
  { key: 'notes', label: 'Repair notes' },
  { key: 'completed_at', label: 'Completed', sort: 'completed_at' },
  { key: 'status', label: 'Request status' },
]
</script>

<template>
  <div class="stack">
    <PageHeader title="Work history" subtitle="Repairs you have completed." />
    <DataTable :list="list" :columns="columns" row-key="work_order_id" caption="Completed work orders" empty-title="No completed repairs yet" empty-text="Repairs appear here after you mark them as completed.">
      <template #toolbar><FilterBar :list="list" placeholder="Search by title, number or room" :selects="[{ key: 'priority', label: 'Priority', options: toOptions(PRIORITY) }]" /></template>
      <template #cell-title="{ row }">
        <div>
          <RouterLink :to="`/technician/work-orders/${row.work_order_id}`">{{ row.request.title }}</RouterLink>
          <div class="muted small">WO-{{ row.work_order_id }} · {{ row.request.category }}</div>
        </div>
      </template>
      <template #cell-location="{ row }">{{ roomLabel(row.request.room) }}</template>
      <template #cell-notes="{ row }"><span class="notes">{{ row.repair_notes }}</span></template>
      <template #cell-completed_at="{ row }"><span class="nowrap">{{ formatDateTime(row.completed_at) }}</span></template>
      <template #cell-status="{ row }"><StatusBadge :status="row.request.status" /></template>
    </DataTable>
  </div>
</template>

<style scoped>
.notes { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; line-clamp: 2; overflow: hidden; max-width: 340px; }
</style>
