<script setup>
import ActivityFeed from '@/components/ActivityFeed.vue'
import AppIcon from '@/components/AppIcon.vue'
import AsyncContent from '@/components/AsyncContent.vue'
import EmergencyNotice from '@/components/EmergencyNotice.vue'
import EmptyState from '@/components/EmptyState.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import { api } from '@/services/api'
import { formatDateTime, roomLabel } from '@/services/format'
import { session } from '@/services/session'
import { useResource } from '@/services/useResource'

const dashboard = useResource(() => api.get('/dashboard/student/'))
</script>

<template>
  <div class="stack">
    <PageHeader title="Dashboard" :subtitle="session.user.room ? roomLabel(session.user.room) : 'Add your room on the profile page to fill in requests faster.'">
      <RouterLink to="/student/requests/new" class="button primary"><AppIcon name="plus" :size="16" />New maintenance request</RouterLink>
    </PageHeader>
    <AsyncContent :loading="dashboard.loading" :error="dashboard.error" @retry="dashboard.load">
      <div class="stat-grid">
        <StatCard label="Total requests" :value="dashboard.data.counts.total" to="/student/requests" />
        <StatCard label="Pending" :value="dashboard.data.counts.pending" hint="Waiting for assignment" to="/student/requests?status=pending,reopened" />
        <StatCard label="In progress" :value="dashboard.data.counts.in_progress" hint="Assigned or under repair" to="/student/requests?status=assigned,in_progress" />
        <StatCard label="Awaiting verification" :value="dashboard.data.counts.awaiting_verification" hint="Your confirmation needed" to="/student/requests?status=awaiting_verification" />
        <StatCard label="Resolved" :value="dashboard.data.counts.resolved" hint="Confirmed by you" to="/student/requests?status=closed" />
      </div>
      <div class="grid-main">
        <section class="card" aria-labelledby="activity-title">
          <header class="card-header"><h2 id="activity-title">Recent activity</h2><RouterLink to="/student/requests" class="small">All requests</RouterLink></header>
          <ActivityFeed :items="dashboard.data.recent_activity" base="/student/requests" />
        </section>
        <div class="stack">
          <section class="card" aria-labelledby="verify-title">
            <header class="card-header"><h2 id="verify-title">Repairs to verify</h2></header>
            <EmptyState v-if="!dashboard.data.awaiting_verification.length" title="Nothing to verify" text="Completed repairs will appear here for your confirmation." icon="check" />
            <ul v-else class="simple-list">
              <li v-for="item in dashboard.data.awaiting_verification" :key="item.request_id" class="stack-small">
                <div>
                  <strong>{{ item.title }}</strong>
                  <p class="muted small">Completed {{ formatDateTime(item.updated_at) }}</p>
                </div>
                <div><RouterLink :to="`/student/requests/${item.request_id}/verify`" class="button compact">Verify repair</RouterLink></div>
              </li>
            </ul>
          </section>
          <EmergencyNotice />
        </div>
      </div>
    </AsyncContent>
  </div>
</template>

<style scoped>
.simple-list .stack-small { gap: 8px; }
strong { font-weight: 500; }
</style>
