<script setup>
import { onMounted, ref } from 'vue'
import AssignDialog from '@/components/AssignDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import PageHeader from '@/components/PageHeader.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { api } from '@/services/api'
import { formatDate, PRIORITY, roomLabel, toOptions, WORK_ORDER_STATUS } from '@/services/format'
import { notifyError } from '@/services/notifications'
import { useList } from '@/services/useList'

const waiting = useList('/requests/', { ordering: '-priority_rank', fixed: { status: 'pending,reopened' }, syncUrl: false })
const orders = useList('/work-orders/', { filters: { status: '', priority: '', technician: '' }, ordering: '-assigned_at' })
const technicians = ref([])
const selectedRequest = ref(null)
const selectedOrder = ref(null)

const waitingColumns = [
  { key: 'title', label: 'Request' },
  { key: 'location', label: 'Location' },
  { key: 'priority', label: 'Priority', sort: 'priority_rank' },
  { key: 'status', label: 'Status' },
  { key: 'created_at', label: 'Submitted', sort: 'created_at' },
  { key: 'actions', label: 'Actions' },
]
const orderColumns = [
  { key: 'title', label: 'Work order', sort: 'work_order_id' },
  { key: 'technician', label: 'Technician' },
  { key: 'location', label: 'Location' },
  { key: 'priority', label: 'Priority', sort: 'priority_rank' },
  { key: 'status', label: 'Status', sort: 'status' },
  { key: 'assigned_at', label: 'Assigned', sort: 'assigned_at' },
  { key: 'actions', label: 'Actions' },
]

onMounted(async () => {
  try {
    technicians.value = (await api.all('/users/', { role: 'technician' })).map((t) => ({ value: t.user_id, label: t.full_name }))
  } catch (error) {
    notifyError(error)
  }
})

function reload() {
  waiting.load()
  orders.load()
}
</script>

<template>
  <div class="stack">
    <PageHeader title="Work orders" subtitle="Assign technicians and monitor repair progress." />
    <section class="stack-small">
      <h2>Waiting for assignment</h2>
      <DataTable :list="waiting" :columns="waitingColumns" row-key="request_id" caption="Requests waiting for assignment" empty-title="Everything is assigned" empty-text="New and reopened requests will appear here.">
        <template #cell-title="{ row }"><div><RouterLink :to="`/admin/requests/${row.request_id}`">{{ row.title }}</RouterLink><div class="muted small">#{{ row.request_id }} · {{ row.category.category_name }}</div></div></template>
        <template #cell-location="{ row }">{{ roomLabel(row.room) }}</template>
        <template #cell-priority="{ row }"><PriorityBadge :priority="row.priority" /></template>
        <template #cell-status="{ row }"><StatusBadge :status="row.status" /></template>
        <template #cell-created_at="{ row }"><span class="nowrap">{{ formatDate(row.created_at) }}</span></template>
        <template #cell-actions="{ row }"><button type="button" class="button compact primary" :aria-label="`Assign technician to request ${row.request_id}`" @click="selectedRequest = row">Assign</button></template>
      </DataTable>
    </section>
    <section class="stack-small">
      <h2>All work orders</h2>
      <DataTable :list="orders" :columns="orderColumns" row-key="work_order_id" caption="Work orders" empty-title="No work orders yet" empty-text="A work order is created when you assign a technician.">
        <template #toolbar>
          <FilterBar
            :list="orders" placeholder="Search title, technician or room"
            :selects="[
              { key: 'status', label: 'Status', options: [{ value: 'assigned,in_progress', label: 'All active' }, ...toOptions(WORK_ORDER_STATUS)] },
              { key: 'priority', label: 'Priority', options: toOptions(PRIORITY) },
              { key: 'technician', label: 'Technician', options: technicians },
            ]"
          />
        </template>
        <template #cell-title="{ row }"><div><RouterLink :to="`/admin/requests/${row.request.request_id}`">{{ row.request.title }}</RouterLink><div class="muted small">WO-{{ row.work_order_id }} · Request #{{ row.request.request_id }}</div></div></template>
        <template #cell-technician="{ row }"><div>{{ row.technician.full_name }}<div v-if="!row.technician.is_active" class="muted small">Account suspended</div></div></template>
        <template #cell-location="{ row }">{{ roomLabel(row.request.room) }}</template>
        <template #cell-priority="{ row }"><PriorityBadge :priority="row.request.priority" /></template>
        <template #cell-status="{ row }"><StatusBadge :status="row.status" /></template>
        <template #cell-assigned_at="{ row }"><span class="nowrap">{{ formatDate(row.assigned_at) }}</span></template>
        <template #cell-actions="{ row }">
          <button v-if="['assigned', 'in_progress'].includes(row.status)" type="button" class="button compact" :aria-label="`Reassign work order ${row.work_order_id}`" @click="selectedOrder = row">Reassign</button>
          <RouterLink v-else :to="`/admin/requests/${row.request.request_id}`" class="button compact" :aria-label="`View request ${row.request.request_id}`">View</RouterLink>
        </template>
      </DataTable>
    </section>
    <AssignDialog
      :open="Boolean(selectedRequest || selectedOrder)" :request-id="selectedRequest?.request_id" :work-order="selectedOrder"
      :title="selectedOrder?.request.title || selectedRequest?.title || ''" @close="selectedRequest = selectedOrder = null" @saved="reload"
    />
  </div>
</template>
