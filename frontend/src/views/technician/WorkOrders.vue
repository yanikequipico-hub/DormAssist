<script setup>
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import PageHeader from '@/components/PageHeader.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { formatDate, PRIORITY, roomLabel, toOptions } from '@/services/format'
import { useList } from '@/services/useList'

const OPEN = 'assigned,in_progress'
const list = useList('/work-orders/', { filters: { status: OPEN, priority: '' }, ordering: '-priority_rank', tabs: ['status'] })
const columns = [
  { key: 'title', label: 'Work order' },
  { key: 'location', label: 'Location' },
  { key: 'priority', label: 'Priority', sort: 'priority_rank' },
  { key: 'status', label: 'Status', sort: 'status' },
  { key: 'assigned_at', label: 'Assigned', sort: 'assigned_at' },
  { key: 'actions', label: 'Actions' },
]
const TABS = [
  { value: OPEN, label: 'All open' },
  { value: 'assigned', label: 'Not started' },
  { value: 'in_progress', label: 'In progress' },
]
</script>

<template>
  <div class="stack">
    <PageHeader title="Work orders" subtitle="Open repairs assigned to you, most urgent first." />
    <DataTable :list="list" :columns="columns" row-key="work_order_id" caption="Assigned work orders" empty-title="No open work orders" empty-text="You have no repairs waiting. New assignments will appear here.">
      <template #toolbar>
        <div class="segments" role="group" aria-label="Work order status">
          <button v-for="tab in TABS" :key="tab.value" type="button" class="button compact" :class="{ chosen: list.filters.status === tab.value }" :aria-pressed="list.filters.status === tab.value" @click="list.filters.status = tab.value">{{ tab.label }}</button>
        </div>
        <FilterBar :list="list" placeholder="Search by title, number or room" :selects="[{ key: 'priority', label: 'Priority', options: toOptions(PRIORITY) }]" />
      </template>
      <template #cell-title="{ row }">
        <div>
          <RouterLink :to="`/technician/work-orders/${row.work_order_id}`">{{ row.request.title }}</RouterLink>
          <div class="muted small">WO-{{ row.work_order_id }} · {{ row.request.category }}</div>
        </div>
      </template>
      <template #cell-location="{ row }">{{ roomLabel(row.request.room) }}</template>
      <template #cell-priority="{ row }"><PriorityBadge :priority="row.request.priority" /></template>
      <template #cell-status="{ row }"><StatusBadge :status="row.status" /></template>
      <template #cell-assigned_at="{ row }"><span class="nowrap">{{ formatDate(row.assigned_at) }}</span></template>
      <template #cell-actions="{ row }">
        <RouterLink :to="`/technician/work-orders/${row.work_order_id}`" class="button compact" :aria-label="`Open work order ${row.work_order_id}`">Open</RouterLink>
      </template>
    </DataTable>
  </div>
</template>

<style scoped>
.segments { display: flex; gap: 6px; padding: 14px 16px 0; }
.chosen { background: var(--accent-soft); border-color: var(--accent); color: var(--accent-dark); }
</style>
