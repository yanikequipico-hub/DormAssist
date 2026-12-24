<script setup>
import { onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import PageHeader from '@/components/PageHeader.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { api } from '@/services/api'
import { formatDate, PRIORITY, REQUEST_STATUS, roomLabel, toOptions } from '@/services/format'
import { notifyError } from '@/services/notifications'
import { useList } from '@/services/useList'

const list = useList('/requests/', { filters: { status: '', priority: '', category: '' }, ordering: '-created_at' })
const categories = ref([])
const columns = [
  { key: 'title', label: 'Request', sort: 'title' },
  { key: 'location', label: 'Location' },
  { key: 'priority', label: 'Priority', sort: 'priority_rank' },
  { key: 'status', label: 'Status', sort: 'status' },
  { key: 'technician', label: 'Technician' },
  { key: 'created_at', label: 'Submitted', sort: 'created_at' },
  { key: 'actions', label: 'Actions' },
]
const statusOptions = [
  { value: 'pending,reopened', label: 'Waiting for assignment' },
  { value: 'assigned,in_progress', label: 'Assigned or in progress' },
  ...toOptions(REQUEST_STATUS),
]

onMounted(async () => {
  try {
    categories.value = (await api.all('/categories/')).map((c) => ({ value: c.category_id, label: c.category_name }))
  } catch (error) {
    notifyError(error)
  }
})
</script>

<template>
  <div class="stack">
    <PageHeader title="My maintenance requests" subtitle="Everything you have reported and its current progress.">
      <RouterLink to="/student/requests/new" class="button primary"><AppIcon name="plus" :size="16" />New request</RouterLink>
    </PageHeader>
    <DataTable
      :list="list" :columns="columns" row-key="request_id" caption="My maintenance requests"
      empty-title="No requests yet" empty-text="Report a problem in your room or a shared area."
    >
      <template #toolbar>
        <FilterBar
          :list="list" placeholder="Search by title, number or room"
          :selects="[
            { key: 'status', label: 'Status', options: statusOptions },
            { key: 'priority', label: 'Priority', options: toOptions(PRIORITY) },
            { key: 'category', label: 'Category', options: categories },
          ]"
        />
      </template>
      <template #empty><RouterLink to="/student/requests/new" class="button">Report a problem</RouterLink></template>
      <template #cell-title="{ row }">
        <div>
          <RouterLink :to="`/student/requests/${row.request_id}`">{{ row.title }}</RouterLink>
          <div class="muted small">#{{ row.request_id }} · {{ row.category.category_name }}</div>
        </div>
      </template>
      <template #cell-location="{ row }">{{ roomLabel(row.room) }}</template>
      <template #cell-priority="{ row }"><PriorityBadge :priority="row.priority" /></template>
      <template #cell-status="{ row }"><StatusBadge :status="row.status" /></template>
      <template #cell-technician="{ row }">{{ row.technician?.full_name || 'Not assigned' }}</template>
      <template #cell-created_at="{ row }"><span class="nowrap">{{ formatDate(row.created_at) }}</span></template>
      <template #cell-actions="{ row }">
        <RouterLink v-if="row.status === 'awaiting_verification'" :to="`/student/requests/${row.request_id}/verify`" class="button compact primary">Verify</RouterLink>
        <RouterLink v-else :to="`/student/requests/${row.request_id}`" class="button compact" :aria-label="`View request ${row.request_id}`">View</RouterLink>
      </template>
    </DataTable>
  </div>
</template>
