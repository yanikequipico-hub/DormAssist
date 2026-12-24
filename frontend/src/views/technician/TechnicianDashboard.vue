<script setup>
import AsyncContent from '@/components/AsyncContent.vue'
import EmptyState from '@/components/EmptyState.vue'
import InspectionSummary from '@/components/InspectionSummary.vue'
import PageHeader from '@/components/PageHeader.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StatCard from '@/components/StatCard.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { api } from '@/services/api'
import { formatDateTime, roomLabel } from '@/services/format'
import { useResource } from '@/services/useResource'

const dashboard = useResource(() => api.get('/dashboard/technician/'))
</script>

<template>
  <div class="stack">
    <PageHeader title="Dashboard" subtitle="Your current repairs and inspections.">
      <RouterLink to="/technician/work-orders" class="button primary">Open work orders</RouterLink>
    </PageHeader>
    <AsyncContent :loading="dashboard.loading" :error="dashboard.error" @retry="dashboard.load">
      <div class="stat-grid">
        <StatCard label="Assigned work orders" :value="dashboard.data.counts.assigned" hint="Not yet completed" to="/technician/work-orders" />
        <StatCard label="Active repairs" :value="dashboard.data.counts.active_repairs" hint="Started" to="/technician/work-orders?status=in_progress" />
        <StatCard label="Urgent assignments" :value="dashboard.data.counts.urgent" :alert="dashboard.data.counts.urgent > 0" to="/technician/work-orders?priority=urgent" />
        <StatCard label="Completed repairs" :value="dashboard.data.counts.completed" to="/technician/history" />
        <StatCard label="Upcoming inspections" :value="dashboard.data.counts.upcoming_inspections" to="/technician/inspections" />
        <StatCard label="Overdue inspections" :value="dashboard.data.counts.overdue_inspections" :alert="dashboard.data.counts.overdue_inspections > 0" to="/technician/inspections?timeframe=overdue" />
      </div>
      <div class="grid-main">
        <section class="card">
          <header class="card-header"><h2>Recently assigned</h2></header>
          <EmptyState v-if="!dashboard.data.recent_work_orders.length" title="No work orders yet" text="New assignments from the administrator will appear here." icon="wrench" />
          <ul v-else class="simple-list">
            <li v-for="order in dashboard.data.recent_work_orders" :key="order.work_order_id">
              <div class="row-between">
                <RouterLink :to="`/technician/work-orders/${order.work_order_id}`">{{ order.request.title }}</RouterLink>
                <StatusBadge :status="order.status" />
              </div>
              <div class="row-between small">
                <span class="muted">{{ roomLabel(order.request.room) }} · Assigned {{ formatDateTime(order.assigned_at) }}</span>
                <PriorityBadge :priority="order.request.priority" />
              </div>
            </li>
          </ul>
        </section>
        <section class="card">
          <header class="card-header"><h2>Next inspections</h2><RouterLink to="/technician/inspections" class="small">All</RouterLink></header>
          <InspectionSummary :items="dashboard.data.inspections" />
        </section>
      </div>
    </AsyncContent>
  </div>
</template>
