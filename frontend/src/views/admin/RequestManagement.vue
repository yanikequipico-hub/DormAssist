<script setup>
import { onMounted, ref } from 'vue'
import AssignDialog from '@/components/AssignDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import PageHeader from '@/components/PageHeader.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { api } from '@/services/api'
import { formatDate, PRIORITY, REQUEST_STATUS, roomLabel, toOptions } from '@/services/format'
import { notifyError } from '@/services/notifications'
import { useList } from '@/services/useList'

const list = useList('/requests/', { filters: { status: '', priority: '', category: '', building: '' }, ordering: '-created_at' })
const categories = ref([])
const buildings = ref([])
const selected = ref(null)
const statusOptions = [
  { value: 'pending,assigned,in_progress,awaiting_verification,reopened', label: 'All open' },
  { value: 'pending,reopened', label: 'Waiting for assignment' },
  ...toOptions(REQUEST_STATUS),
]
const columns = [
  { key: 'title', label: 'Request', sort: 'title' },
  { key: 'student', label: 'Student' },
  { key: 'location', label: 'Location' },
  { key: 'priority', label: 'Priority', sort: 'priority_rank' },
  { key: 'status', label: 'Status', sort: 'status' },
  { key: 'technician', label: 'Technician' },
  { key: 'created_at', label: 'Submitted', sort: 'created_at' },
  { key: 'actions', label: 'Actions' },
]

onMounted(async () => {
  try {
    const [allCategories, allBuildings] = await Promise.all([api.all('/categories/'), api.all('/buildings/')])
    categories.value = allCategories.map((c) => ({ value: c.category_id, label: c.category_name }))
    buildings.value = allBuildings.map((b) => ({ value: b.building_id, label: b.building_name }))
  } catch (error) {
    notifyError(error)
  }
})
</script>

<template>
  <div class="stack">
    <PageHeader title="Maintenance requests" subtitle="Review reports, adjust priorities and follow progress." />
    <DataTable :list="list" :columns="columns" row-key="request_id" caption="Maintenance requests" empty-title="No requests yet" empty-text="Requests submitted by students will appear here.">
      <template #toolbar>
        <FilterBar
          :list="list" placeholder="Search title, student, number or room"
          :selects="[
            { key: 'status', label: 'Status', options: statusOptions },
            { key: 'priority', label: 'Priority', options: toOptions(PRIORITY) },
            { key: 'category', label: 'Category', options: categories },
            { key: 'building', label: 'Building', options: buildings },
          ]"
        />
      </template>
      <template #cell-title="{ row }">
        <div>
          <RouterLink :to="`/admin/requests/${row.request_id}`">{{ row.title }}</RouterLink>
          <div class="muted small">#{{ row.request_id }} · {{ row.category.category_name }}</div>
        </div>
      </template>
      <template #cell-student="{ row }">{{ row.student.full_name }}</template>
      <template #cell-location="{ row }">{{ roomLabel(row.room) }}</template>
      <template #cell-priority="{ row }"><PriorityBadge :priority="row.priority" /></template>
      <template #cell-status="{ row }"><StatusBadge :status="row.status" /></template>
      <template #cell-technician="{ row }">{{ row.technician?.full_name || 'Not assigned' }}</template>
      <template #cell-created_at="{ row }"><span class="nowrap">{{ formatDate(row.created_at) }}</span></template>
      <template #cell-actions="{ row }">
        <button v-if="['pending', 'reopened'].includes(row.status)" type="button" class="button compact" :aria-label="`Assign technician to request ${row.request_id}`" @click="selected = row">Assign</button>
        <RouterLink v-else :to="`/admin/requests/${row.request_id}`" class="button compact" :aria-label="`View request ${row.request_id}`">View</RouterLink>
      </template>
    </DataTable>
    <AssignDialog :open="Boolean(selected)" :request-id="selected?.request_id" :title="selected ? `#${selected.request_id} ${selected.title}` : ''" @close="selected = null" @saved="list.load" />
  </div>
</template>
