<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import AsyncContent from '@/components/AsyncContent.vue'
import FileUpload from '@/components/FileUpload.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import PhotoGallery from '@/components/PhotoGallery.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import StatusTimeline from '@/components/StatusTimeline.vue'
import { api } from '@/services/api'
import { formatDateTime, PRIORITY, roomLabel } from '@/services/format'
import { confirmAction, notifyError, notifySuccess } from '@/services/notifications'
import { useResource } from '@/services/useResource'
import { useForm } from '@/services/useForm'

const route = useRoute()
const id = route.params.id
const notes = useForm({ repair_notes: '' })
const photos = ref([])
const busy = ref(false)

const page = useResource(async () => {
  const order = await api.get(`/work-orders/${id}/`)
  const request = await api.get(`/requests/${order.request.request_id}/`)
  notes.reset({ repair_notes: order.repair_notes })
  return { order, request }
})
const order = computed(() => page.data?.order)
const request = computed(() => page.data?.request)

/** Run one action, show the result and reload the page data. */
async function perform(action, message) {
  busy.value = true
  try {
    await action()
    notifySuccess(message)
    await page.load()
  } catch (error) {
    notifyError(error)
  } finally {
    busy.value = false
  }
}

const start = () => perform(() => api.patch(`/work-orders/${id}/`, { status: 'in_progress' }), 'Repair started.')

async function saveNotes() {
  const done = await notes.submit((form) => api.patch(`/work-orders/${id}/`, { repair_notes: form.repair_notes }))
  if (done) notifySuccess('Repair notes saved.')
}

async function complete() {
  if (notes.form.repair_notes.trim().length < 10) {
    notes.errors.repair_notes = 'Describe the completed work in at least 10 characters.'
    return
  }
  if (photos.value.length) {
    notifyError('Upload or remove the selected photos before completing the repair.')
    return
  }
  const confirmed = await confirmAction({
    title: 'Mark repair as completed?', message: 'The student will be asked to verify the repair. You cannot change the notes or photos afterwards.',
    action: 'Mark as completed',
  })
  if (confirmed) await perform(() => api.post(`/work-orders/${id}/complete/`, notes.form), 'Repair completed. The student has been asked to verify it.')
}

async function uploadPhotos() {
  // Notes typed but not saved yet must survive the reload.
  const draft = notes.form.repair_notes
  await perform(async () => {
    while (photos.value.length) {
      await api.upload(`/requests/${request.value.request_id}/attachments/`, photos.value[0])
      photos.value = photos.value.slice(1)
    }
  }, 'Evidence uploaded.')
  notes.form.repair_notes = draft
}

async function removePhoto(photo) {
  const confirmed = await confirmAction({ title: 'Delete photo?', message: `${photo.file_name} will be deleted permanently.`, action: 'Delete photo', danger: true })
  if (!confirmed) return
  const draft = notes.form.repair_notes
  await perform(() => api.delete(`/attachments/${photo.attachment_id}/`), 'Photo deleted.')
  notes.form.repair_notes = draft
}
</script>

<template>
  <div class="stack">
    <PageHeader
      :title="request?.title || 'Work order'" :subtitle="`Work order WO-${id}`"
      :back="order?.status === 'completed' ? '/technician/history' : '/technician/work-orders'" :back-label="order?.status === 'completed' ? 'Work history' : 'Work orders'"
    >
      <button v-if="order?.status === 'assigned'" type="button" class="button primary" :disabled="busy" @click="start">Start repair</button>
      <button v-if="order?.status === 'in_progress'" type="button" class="button primary" :disabled="busy" @click="complete"><AppIcon name="check" :size="16" />Mark as completed</button>
    </PageHeader>
    <AsyncContent :loading="page.loading" :error="page.error" @retry="page.load">
      <div v-if="request.safety_hazard && order.status !== 'completed'" class="notice danger">
        <AppIcon name="alert" /><p><strong>Reported as an immediate safety hazard.</strong> Isolate the area or supply before starting work.</p>
      </div>
      <div class="grid-main">
        <div class="stack">
          <section class="card">
            <header class="card-header"><h2>Reported problem</h2><PriorityBadge :priority="request.priority" /></header>
            <div class="card-body stack-small">
              <p class="pre-line">{{ request.description }}</p>
              <dl class="details">
                <div><dt>Location</dt><dd>{{ roomLabel(request.room) }}, floor {{ request.room.floor_number }}</dd></div>
                <div><dt>Category</dt><dd>{{ request.category.category_name }}</dd></div>
                <div><dt>Equipment</dt><dd>{{ request.equipment ? `${request.equipment.equipment_name} (${request.equipment.asset_code})` : 'Not specified' }}</dd></div>
                <div><dt>Severity</dt><dd>{{ PRIORITY[request.severity] }}</dd></div>
                <div><dt>Submitted</dt><dd>{{ formatDateTime(request.created_at) }}</dd></div>
              </dl>
              <PhotoGallery v-if="request.attachments.length" :photos="request.attachments" />
            </div>
          </section>

          <section class="card">
            <header class="card-header"><h2>Repair record</h2><StatusBadge :status="order.status" /></header>
            <div class="card-body stack-small">
              <dl class="details">
                <div><dt>Assigned by</dt><dd>{{ order.assigned_by }}</dd></div>
                <div><dt>Assigned</dt><dd>{{ formatDateTime(order.assigned_at) }}</dd></div>
                <div><dt>Started</dt><dd>{{ formatDateTime(order.started_at) }}</dd></div>
                <div><dt>Completed</dt><dd>{{ formatDateTime(order.completed_at) }}</dd></div>
              </dl>
              <p v-if="order.status === 'assigned'" class="muted">Start the repair to add notes and photo evidence.</p>
              <form v-if="order.status === 'in_progress'" class="stack-small" novalidate @submit.prevent="saveNotes">
                <FormField label="Repair notes" :error="notes.errors.repair_notes" hint="Findings, work carried out and parts used. Required to complete the repair." v-slot="field">
                  <textarea v-bind="field" v-model="notes.form.repair_notes" class="input" rows="4" maxlength="3000" />
                </FormField>
                <p v-if="notes.generalError" class="notice danger" role="alert">{{ notes.generalError }}</p>
                <div class="form-actions"><button type="submit" class="button" :disabled="notes.saving">Save notes</button></div>
              </form>
              <div v-if="order.status === 'completed'"><h3>Repair notes</h3><p class="pre-line">{{ order.repair_notes }}</p></div>
              <h3 v-if="order.status === 'in_progress' || order.attachments.length">Repair evidence</h3>
              <PhotoGallery v-if="order.attachments.length" :photos="order.attachments" :removable="order.status === 'in_progress'" @remove="removePhoto" />
              <template v-if="order.status === 'in_progress' && order.attachments.length < 5">
                <FileUpload v-model="photos" :max="5 - order.attachments.length" label="Add photos of the repair" />
                <div v-if="photos.length" class="form-actions"><button type="button" class="button primary" :disabled="busy" @click="uploadPhotos">{{ busy ? 'Uploading…' : 'Upload photos' }}</button></div>
              </template>
            </div>
          </section>
        </div>
        <div class="stack">
          <section class="card">
            <header class="card-header"><h2>Student contact</h2></header>
            <dl class="card-body details single">
              <div><dt>Name</dt><dd>{{ request.student.full_name }}</dd></div>
              <div><dt>Phone</dt><dd>{{ request.student.phone || 'Not provided' }}</dd></div>
              <div><dt>Email</dt><dd>{{ request.student.email }}</dd></div>
            </dl>
          </section>
          <section class="card">
            <header class="card-header"><h2>Request history</h2><StatusBadge :status="request.status" /></header>
            <div class="card-body"><StatusTimeline :history="request.history" /></div>
          </section>
        </div>
      </div>
    </AsyncContent>
  </div>
</template>
