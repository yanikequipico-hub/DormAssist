<script setup>
/** Request details and timeline for students and administrators. Buttons depend on role and status. */
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import AssignDialog from '@/components/AssignDialog.vue'
import AsyncContent from '@/components/AsyncContent.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import FileUpload from '@/components/FileUpload.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import PhotoGallery from '@/components/PhotoGallery.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import StarRating from '@/components/StarRating.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import StatusTimeline from '@/components/StatusTimeline.vue'
import { api } from '@/services/api'
import { formatDateTime, PRIORITY, roomLabel, toOptions } from '@/services/format'
import { confirmAction, notifyError, notifySuccess } from '@/services/notifications'
import { session } from '@/services/session'
import { minLength, useForm } from '@/services/useForm'
import { useResource } from '@/services/useResource'

const route = useRoute()
const id = route.params.id
const page = useResource(() => api.get(`/requests/${id}/`))
const item = computed(() => page.data)

const isAdmin = session.user.role === 'administrator'
const listPath = isAdmin ? '/admin/requests' : '/student/requests'
const isWaiting = computed(() => ['pending', 'reopened'].includes(item.value.status))
const isFinished = computed(() => ['closed', 'cancelled'].includes(item.value.status))
const activeOrder = computed(() => item.value?.work_orders.find((order) => ['assigned', 'in_progress'].includes(order.status)))

const dialog = ref('') // '', 'assign', 'priority' or 'cancel'
const priority = useForm({ priority: '' })
const cancellation = useForm({ remarks: '' }, { remarks: minLength('Reason', 5) })

function openPriority() {
  priority.reset({ priority: item.value.priority })
  dialog.value = 'priority'
}

async function savePriority() {
  const done = await priority.submit(async (form) => {
    page.data = await api.patch(`/requests/${id}/`, form)
  })
  if (!done) return
  dialog.value = ''
  notifySuccess('Priority updated.')
}

function openCancel() {
  cancellation.reset()
  dialog.value = 'cancel'
}

async function adminCancel() {
  const done = await cancellation.submit(async (form) => {
    page.data = await api.post(`/requests/${id}/cancel/`, form)
  })
  if (!done) return
  dialog.value = ''
  notifySuccess('Request cancelled.')
}

async function studentCancel() {
  const confirmed = await confirmAction({
    title: 'Cancel this request?', message: 'The request stays in your history but will not be repaired. This cannot be undone.',
    action: 'Cancel request', danger: true,
  })
  if (!confirmed) return
  try {
    page.data = await api.post(`/requests/${id}/cancel/`)
    notifySuccess('Request cancelled.')
  } catch (error) {
    notifyError(error)
    page.load()
  }
}

const photos = ref([])
const uploading = ref(false)

async function uploadPhotos() {
  uploading.value = true
  try {
    while (photos.value.length) {
      await api.upload(`/requests/${id}/attachments/`, photos.value[0])
      photos.value = photos.value.slice(1)
    }
    notifySuccess('Photos added.')
  } catch (error) {
    notifyError(error)
  } finally {
    uploading.value = false
    page.load()
  }
}

async function removePhoto(photo) {
  const confirmed = await confirmAction({
    title: 'Delete photo?', message: `${photo.file_name} will be deleted permanently.`, action: 'Delete photo', danger: true,
  })
  if (!confirmed) return
  try {
    await api.delete(`/attachments/${photo.attachment_id}/`)
    notifySuccess('Photo deleted.')
  } catch (error) {
    notifyError(error)
  }
  page.load()
}
</script>

<template>
  <div class="stack">
    <PageHeader :title="item?.title || `Request #${id}`" :subtitle="`Request #${id}`" :back="listPath" back-label="All requests">
      <template v-if="item && !isAdmin">
        <template v-if="item.status === 'pending'">
          <RouterLink :to="`/student/requests/${id}/edit`" class="button">Edit</RouterLink>
          <button type="button" class="button danger-outline" @click="studentCancel">Cancel request</button>
        </template>
        <RouterLink v-if="item.status === 'awaiting_verification'" :to="`/student/requests/${id}/verify`" class="button primary">Verify repair</RouterLink>
        <RouterLink v-if="item.status === 'closed' && !item.feedback" :to="`/student/requests/${id}/verify`" class="button primary">Rate this repair</RouterLink>
      </template>
      <template v-if="item && isAdmin">
        <button v-if="isWaiting" type="button" class="button danger-outline" @click="openCancel">Cancel request</button>
        <button v-if="!isFinished" type="button" class="button" @click="openPriority">Change priority</button>
        <button v-if="isWaiting" type="button" class="button primary" @click="dialog = 'assign'">Assign technician</button>
        <button v-if="activeOrder" type="button" class="button primary" @click="dialog = 'assign'">Reassign technician</button>
      </template>
    </PageHeader>

    <AsyncContent :loading="page.loading" :error="page.error" @retry="page.load">
      <div v-if="item.safety_hazard && !isFinished" class="notice danger">
        <AppIcon name="alert" /><p><strong>Reported as an immediate safety hazard.</strong> Keep away from the affected area until it has been checked.</p>
      </div>
      <div class="grid-main">
        <div class="stack">
          <section class="card">
            <header class="card-header"><h2>Details</h2><StatusBadge :status="item.status" /></header>
            <div class="card-body stack-small">
              <p class="pre-line">{{ item.description }}</p>
              <dl class="details">
                <div><dt>Location</dt><dd>{{ roomLabel(item.room) }}</dd></div>
                <div><dt>Category</dt><dd>{{ item.category.category_name }}</dd></div>
                <div><dt>Equipment</dt><dd>{{ item.equipment ? `${item.equipment.equipment_name} (${item.equipment.asset_code})` : 'Not specified' }}</dd></div>
                <div>
                  <dt>Priority</dt><dd><PriorityBadge :priority="item.priority" /></dd>
                  <dd v-if="item.priority !== item.calculated_priority" class="muted small">Set by an administrator (calculated: {{ PRIORITY[item.calculated_priority] }})</dd>
                </div>
                <div><dt>Severity</dt><dd>{{ PRIORITY[item.severity] }}</dd></div>
                <div><dt>Submitted</dt><dd>{{ formatDateTime(item.created_at) }}</dd></div>
                <div v-if="item.closed_at"><dt>Closed</dt><dd>{{ formatDateTime(item.closed_at) }}</dd></div>
              </dl>
            </div>
          </section>

          <section v-if="item.attachments.length || (!isAdmin && isWaiting)" class="card">
            <header class="card-header"><h2>Photos of the problem</h2></header>
            <div class="card-body stack-small">
              <PhotoGallery v-if="item.attachments.length" :photos="item.attachments" :removable="!isAdmin && isWaiting" @remove="removePhoto" />
              <template v-if="!isAdmin && isWaiting && item.attachments.length < 5">
                <FileUpload v-model="photos" :max="5 - item.attachments.length" label="Add photos" />
                <div v-if="photos.length" class="form-actions">
                  <button type="button" class="button primary" :disabled="uploading" @click="uploadPhotos">{{ uploading ? 'Uploading…' : 'Upload photos' }}</button>
                </div>
              </template>
            </div>
          </section>

          <section class="card">
            <header class="card-header"><h2>Repair work</h2></header>
            <p v-if="!item.work_orders.length" class="card-body muted">No technician has been assigned yet.</p>
            <ul v-else class="simple-list">
              <li v-for="order in item.work_orders" :key="order.work_order_id" class="stack-small">
                <div class="row-between">
                  <div>
                    <strong>{{ order.technician.full_name }}</strong>
                    <p class="muted small">Work order {{ order.work_order_id }}<template v-if="order.technician.phone"> · {{ order.technician.phone }}</template> · {{ order.technician.email }}</p>
                  </div>
                  <StatusBadge :status="order.status" />
                </div>
                <dl class="details">
                  <div><dt>Assigned</dt><dd>{{ formatDateTime(order.assigned_at) }}</dd></div>
                  <div><dt>Started</dt><dd>{{ formatDateTime(order.started_at) }}</dd></div>
                  <div><dt>Completed</dt><dd>{{ formatDateTime(order.completed_at) }}</dd></div>
                </dl>
                <div v-if="order.repair_notes"><h3>Repair notes</h3><p class="pre-line">{{ order.repair_notes }}</p></div>
                <PhotoGallery v-if="order.attachments.length" :photos="order.attachments" />
              </li>
            </ul>
          </section>
        </div>

        <div class="stack">
          <section v-if="isAdmin" class="card">
            <header class="card-header"><h2>Reported by</h2></header>
            <dl class="card-body details single">
              <div><dt>Student</dt><dd>{{ item.student.full_name }} ({{ item.student.student_id }})</dd></div>
              <div><dt>Email</dt><dd>{{ item.student.email }}</dd></div>
              <div><dt>Phone</dt><dd>{{ item.student.phone || 'Not provided' }}</dd></div>
            </dl>
          </section>
          <section class="card">
            <header class="card-header"><h2>Status history</h2></header>
            <div class="card-body"><StatusTimeline :history="item.history" /></div>
          </section>
          <section v-if="item.feedback" class="card">
            <header class="card-header"><h2>Feedback</h2><StarRating :model-value="item.feedback.rating" /></header>
            <div class="card-body">
              <p class="pre-line">{{ item.feedback.comment || 'No comment was left.' }}</p>
              <p class="muted small">{{ formatDateTime(item.feedback.created_at) }}</p>
            </div>
          </section>
        </div>
      </div>

      <template v-if="isAdmin">
        <AssignDialog
          :open="dialog === 'assign'" :request-id="item.request_id" :work-order="activeOrder" :title="`#${item.request_id} ${item.title}`"
          @close="dialog = ''" @saved="page.load"
        />
        <BaseDialog :open="dialog === 'priority'" title="Change priority" @close="dialog = ''">
          <form class="stack-small" novalidate @submit.prevent="savePriority">
            <p class="muted">Calculated from the report: {{ PRIORITY[item.calculated_priority] }}. The change is recorded in the status history.</p>
            <FormField label="Priority" :error="priority.errors.priority" v-slot="field">
              <select v-bind="field" v-model="priority.form.priority" class="input">
                <option v-for="option in toOptions(PRIORITY)" :key="option.value" :value="option.value">{{ option.label }}</option>
              </select>
            </FormField>
            <FormActions :state="priority" label="Save priority" @cancel="dialog = ''" />
          </form>
        </BaseDialog>
        <BaseDialog :open="dialog === 'cancel'" title="Cancel request" @close="dialog = ''">
          <form class="stack-small" novalidate @submit.prevent="adminCancel">
            <p>The request will not be repaired. This cannot be undone.</p>
            <FormField label="Reason" required :error="cancellation.errors.remarks" hint="The student will see this." v-slot="field">
              <textarea v-bind="field" v-model="cancellation.form.remarks" class="input" maxlength="500" />
            </FormField>
            <FormActions :state="cancellation" label="Cancel request" danger @cancel="dialog = ''" />
          </form>
        </BaseDialog>
      </template>
    </AsyncContent>
  </div>
</template>
