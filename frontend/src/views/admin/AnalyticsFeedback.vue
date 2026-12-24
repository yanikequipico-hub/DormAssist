<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AsyncContent from '@/components/AsyncContent.vue'
import BarChart from '@/components/BarChart.vue'
import ColumnChart from '@/components/ColumnChart.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import PageHeader from '@/components/PageHeader.vue'
import StarRating from '@/components/StarRating.vue'
import StatCard from '@/components/StatCard.vue'
import TabBar from '@/components/TabBar.vue'
import WorkloadTable from '@/components/WorkloadTable.vue'
import { api } from '@/services/api'
import { formatDate, formatHours, formatMonth } from '@/services/format'
import { useList } from '@/services/useList'
import { useResource } from '@/services/useResource'

const route = useRoute()
const tab = ref(route.query.tab === 'feedback' ? 'feedback' : 'analytics')
const days = ref('')
const report = useResource(() => api.get('/dashboard/admin/', { days: days.value }))
watch(days, () => report.load())

const months = computed(() => report.data.by_month.map((row) => ({ label: formatMonth(row.month), count: row.count })))
const ratings = computed(() => report.data.satisfaction.distribution.map((row) => ({ label: `${row.rating} star${row.rating > 1 ? 's' : ''}`, count: row.count })))

const feedback = useList('/feedback/', { filters: { rating: '' }, ordering: '-created_at', syncUrl: false })
const columns = [
  { key: 'rating', label: 'Rating', sort: 'rating' },
  { key: 'comment', label: 'Comment' },
  { key: 'request', label: 'Request' },
  { key: 'technician', label: 'Technician' },
  { key: 'created_at', label: 'Submitted', sort: 'created_at' },
]
</script>

<template>
  <div class="stack">
    <PageHeader title="Analytics and feedback" subtitle="Calculated from the recorded requests, repairs and ratings." />
    <TabBar v-model="tab" :tabs="[{ value: 'analytics', label: 'Analytics' }, { value: 'feedback', label: 'Student feedback' }]" label="Report type" />

    <template v-if="tab === 'analytics'">
      <div class="row">
        <label for="period">Requests submitted in</label>
        <select id="period" v-model="days" class="input period">
          <option value="">All time</option><option value="30">The last 30 days</option>
          <option value="90">The last 90 days</option><option value="365">The last 12 months</option>
        </select>
      </div>
      <AsyncContent :loading="report.loading" :error="report.error" @retry="report.load">
        <div class="stat-grid">
          <StatCard label="Requests" :value="report.data.counts.total" />
          <StatCard label="Open" :value="report.data.counts.open" />
          <StatCard label="Closed" :value="report.data.counts.closed" />
          <StatCard label="Average resolution" :value="formatHours(report.data.average_resolution_hours)" hint="From report to closure" />
          <StatCard label="Average rating" :value="report.data.satisfaction.average ? `${report.data.satisfaction.average} / 5` : '–'" :hint="`${report.data.satisfaction.total} rating(s)`" />
        </div>
        <div class="grid-2">
          <section class="card"><header class="card-header"><h2>Requests per month</h2><span class="muted small">Last six months</span></header><div class="card-body"><ColumnChart :rows="months" label="Requests submitted per month" /></div></section>
          <section class="card"><header class="card-header"><h2>Requests by category</h2></header><div class="card-body"><BarChart :rows="report.data.by_category" label="Requests by category" /></div></section>
          <section class="card"><header class="card-header"><h2>Requests by building</h2></header><div class="card-body"><BarChart :rows="report.data.by_building" label="Requests by building" /></div></section>
          <section class="card"><header class="card-header"><h2>Requests by priority</h2></header><div class="card-body"><BarChart :rows="report.data.by_priority" label="Requests by priority" /></div></section>
          <section class="card"><header class="card-header"><h2>Requests by status</h2></header><div class="card-body"><BarChart :rows="report.data.by_status" label="Requests by status" /></div></section>
          <section class="card"><header class="card-header"><h2>Student ratings</h2></header><div class="card-body"><BarChart :rows="ratings" label="Number of ratings by stars" empty-text="No ratings have been submitted for this period." /></div></section>
        </div>
        <section class="card"><header class="card-header"><h2>Technician workload</h2><span class="muted small">All time</span></header><WorkloadTable :rows="report.data.technician_workload" /></section>
      </AsyncContent>
    </template>

    <DataTable v-else :list="feedback" :columns="columns" row-key="feedback_id" caption="Student feedback" empty-title="No feedback yet" empty-text="Ratings appear here after students confirm a repair.">
      <template #toolbar><FilterBar :list="feedback" placeholder="Search comment, request or student" :selects="[{ key: 'rating', label: 'Rating', options: [5, 4, 3, 2, 1].map((n) => ({ value: n, label: `${n} star${n > 1 ? 's' : ''}` })) }]" /></template>
      <template #cell-rating="{ row }"><StarRating :model-value="row.rating" /></template>
      <template #cell-comment="{ row }"><span class="pre-line">{{ row.comment || 'No comment' }}</span></template>
      <template #cell-request="{ row }"><div><RouterLink :to="`/admin/requests/${row.request.request_id}`">{{ row.request.title }}</RouterLink><div class="muted small">{{ row.request.student }} · {{ row.request.location }}</div></div></template>
      <template #cell-technician="{ row }">{{ row.request.technician || '–' }}</template>
      <template #cell-created_at="{ row }"><span class="nowrap">{{ formatDate(row.created_at) }}</span></template>
    </DataTable>
  </div>
</template>

<style scoped>
.period { width: auto; }
</style>
