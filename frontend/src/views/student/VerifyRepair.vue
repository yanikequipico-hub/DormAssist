<script setup>
/** Confirm or reject a completed repair, then rate it. Also used to add feedback to a closed request. */
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AsyncContent from '@/components/AsyncContent.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import PhotoGallery from '@/components/PhotoGallery.vue'
import StarRating from '@/components/StarRating.vue'
import { api } from '@/services/api'
import { formatDateTime, roomLabel } from '@/services/format'
import { notifySuccess } from '@/services/notifications'
import { minLength, useForm } from '@/services/useForm'
import { useResource } from '@/services/useResource'

const route = useRoute()
const router = useRouter()
const id = route.params.id
const page = useResource(() => api.get(`/requests/${id}/`))
const order = computed(() => page.data?.work_orders.find((item) => item.status === 'completed'))
const decision = ref('')

const rejection = useForm({ reason: '' }, { reason: minLength('Reason', 5) })
const feedback = useForm({ rating: 0, comment: '' }, { rating: (value) => (value ? '' : 'Select a rating from 1 to 5 stars.') })
const confirming = useForm({})

async function confirmRepair() {
  const done = await confirming.submit(async () => {
    page.data = await api.post(`/requests/${id}/verify/`, { confirmed: true })
  })
  if (done) notifySuccess('Thank you. The request is now closed.')
}

async function reject() {
  const done = await rejection.submit((form) => api.post(`/requests/${id}/verify/`, { confirmed: false, reason: form.reason }))
  if (!done) return
  notifySuccess('The request has been reopened and will be assigned again.')
  router.push(`/student/requests/${id}`)
}

async function sendFeedback() {
  if (!(await feedback.submit((form) => api.post(`/requests/${id}/feedback/`, form)))) return
  notifySuccess('Feedback submitted. Thank you.')
  router.push(`/student/requests/${id}`)
}
</script>

<template>
  <div class="stack narrow">
    <PageHeader title="Repair verification" :subtitle="page.data ? `#${id} ${page.data.title}` : ''" :back="`/student/requests/${id}`" back-label="Request details" />
    <AsyncContent :loading="page.loading" :error="page.error" @retry="page.load">
      <section v-if="order" class="card">
        <header class="card-header"><h2>Completed work</h2></header>
        <div class="card-body stack-small">
          <dl class="details">
            <div><dt>Technician</dt><dd>{{ order.technician.full_name }}</dd></div>
            <div><dt>Completed</dt><dd>{{ formatDateTime(order.completed_at) }}</dd></div>
            <div><dt>Location</dt><dd>{{ roomLabel(page.data.room) }}</dd></div>
          </dl>
          <div><h3>Repair notes</h3><p class="pre-line">{{ order.repair_notes }}</p></div>
          <PhotoGallery v-if="order.attachments.length" :photos="order.attachments" />
        </div>
      </section>

      <section v-if="page.data.status === 'awaiting_verification'" class="card">
        <header class="card-header"><h2>Is the problem solved?</h2></header>
        <div class="card-body stack-small">
          <p class="muted">Check the repair before you answer. Confirming closes the request permanently.</p>
          <div v-if="decision !== 'reject'" class="row">
            <button type="button" class="button primary" :disabled="confirming.saving" @click="confirmRepair">Yes, confirm the repair</button>
            <button type="button" class="button danger-outline" :disabled="confirming.saving" @click="decision = 'reject'">No, it still needs work</button>
          </div>
          <p v-if="confirming.generalError" class="notice danger" role="alert">{{ confirming.generalError }}</p>
          <form v-if="decision === 'reject'" class="stack-small" novalidate @submit.prevent="reject">
            <FormField label="What is still wrong?" required :error="rejection.errors.reason" hint="The administrator and the next technician will see this." v-slot="field">
              <textarea v-bind="field" v-model="rejection.form.reason" class="input" maxlength="1000" />
            </FormField>
            <FormActions :state="rejection" label="Reject and reopen" danger @cancel="decision = ''" />
          </form>
        </div>
      </section>

      <section v-else-if="page.data.status === 'closed' && !page.data.feedback" class="card">
        <header class="card-header"><h2>Rate this repair</h2></header>
        <form class="card-body stack-small" novalidate @submit.prevent="sendFeedback">
          <div>
            <StarRating v-model="feedback.form.rating" editable />
            <p v-if="feedback.errors.rating" class="error" role="alert">{{ feedback.errors.rating }}</p>
          </div>
          <FormField label="Comment" :error="feedback.errors.comment" hint="Optional. Feedback can be submitted once and is visible to administrators." v-slot="field">
            <textarea v-bind="field" v-model="feedback.form.comment" class="input" maxlength="1000" />
          </FormField>
          <FormActions :state="feedback" label="Submit feedback" @cancel="router.push(`/student/requests/${id}`)" />
        </form>
      </section>

      <div v-else class="notice">
        <p>
          {{ page.data.feedback ? 'You have already verified and rated this repair.' : 'This request is not waiting for verification.' }}
          <RouterLink :to="`/student/requests/${id}`">View the request</RouterLink>
        </p>
      </div>
    </AsyncContent>
  </div>
</template>

<style scoped>
.narrow { max-width: 760px; }
.error { margin-top: 4px; font-size: 12px; color: var(--danger); }
</style>
