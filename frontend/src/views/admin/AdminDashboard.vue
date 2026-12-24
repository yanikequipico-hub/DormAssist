<script setup>
import ActivityFeed from '@/components/ActivityFeed.vue'
import AsyncContent from '@/components/AsyncContent.vue'
import BarChart from '@/components/BarChart.vue'
import InspectionSummary from '@/components/InspectionSummary.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import WorkloadTable from '@/components/WorkloadTable.vue'
import { api } from '@/services/api'
import { formatHours } from '@/services/format'
import { useResource } from '@/services/useResource'

const dashboard = useResource(() => api.get('/dashboard/admin/'))
</script>

<template>
  <div class="stack">
    <PageHeader title="Dashboard" subtitle="Maintenance across all dormitory buildings.">
      <RouterLink to="/admin/analytics" class="button">View analytics</RouterLink>
      <RouterLink to="/admin/work-orders" class="button primary">Assign technicians</RouterLink>
    </PageHeader>
    <AsyncContent :loading="dashboard.loading" :error="dashboard.error" @retry="dashboard.load">
      <div class="stat-grid">
        <StatCard label="Total requests" :value="dashboard.data.counts.total" to="/admin/requests" />
        <StatCard label="Open requests" :value="dashboard.data.counts.open" :hint="`${dashboard.data.counts.unassigned} waiting for assignment`" to="/admin/requests?status=pending,assigned,in_progress,awaiting_verification,reopened" />
        <StatCard label="Urgent requests" :value="dashboard.data.counts.urgent" hint="Still open" :alert="dashboard.data.counts.urgent > 0" to="/admin/requests?priority=urgent&status=pending,assigned,in_progress,awaiting_verification,reopened" />
        <StatCard label="Closed requests" :value="dashboard.data.counts.closed" to="/admin/requests?status=closed" />
        <StatCard label="Average resolution" :value="formatHours(dashboard.data.average_resolution_hours)" hint="From report to closure" />
        <StatCard label="Student satisfaction" :value="dashboard.data.satisfaction.average ? `${dashboard.data.satisfaction.average} / 5` : '–'" :hint="`${dashboard.data.satisfaction.total} rating(s)`" to="/admin/analytics?tab=feedback" />
      </div>
      <div class="grid-2">
        <section class="card">
          <header class="card-header"><h2>Requests by status</h2></header>
          <div class="card-body"><BarChart :rows="dashboard.data.by_status" label="Requests by status" /></div>
        </section>
        <section class="card">
          <header class="card-header"><h2>Requests by category</h2></header>
          <div class="card-body"><BarChart :rows="dashboard.data.by_category" label="Requests by category" /></div>
        </section>
      </div>
      <div class="grid-main">
        <div class="stack">
          <section class="card">
            <header class="card-header"><h2>Technician workload</h2></header>
            <WorkloadTable :rows="dashboard.data.technician_workload" />
          </section>
          <section class="card">
            <header class="card-header"><h2>Recent activity</h2></header>
            <ActivityFeed :items="dashboard.data.recent_activity" base="/admin/requests" />
          </section>
        </div>
        <div class="stack">
          <section class="card">
            <header class="card-header">
              <h2>Overdue inspections ({{ dashboard.data.inspections.overdue_count }})</h2>
              <RouterLink to="/admin/preventive?timeframe=overdue" class="small">All</RouterLink>
            </header>
            <InspectionSummary :items="dashboard.data.inspections.overdue" show-technician />
          </section>
          <section class="card">
            <header class="card-header">
              <h2>Upcoming inspections ({{ dashboard.data.inspections.upcoming_count }})</h2>
              <RouterLink to="/admin/preventive?timeframe=upcoming" class="small">All</RouterLink>
            </header>
            <InspectionSummary :items="dashboard.data.inspections.upcoming" show-technician />
          </section>
        </div>
      </div>
    </AsyncContent>
  </div>
</template>
