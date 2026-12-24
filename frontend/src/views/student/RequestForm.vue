<script setup>
/** Submit a new request, or edit one that is still pending. */
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AsyncContent from '@/components/AsyncContent.vue'
import EmergencyNotice from '@/components/EmergencyNotice.vue'
import FileUpload from '@/components/FileUpload.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import PriorityBadge from '@/components/PriorityBadge.vue'
import RoomPicker from '@/components/RoomPicker.vue'
import { api } from '@/services/api'
import { notifyError, notifySuccess } from '@/services/notifications'
import { session } from '@/services/session'
import { minLength, required, useForm } from '@/services/useForm'
import { useResource } from '@/services/useResource'

const route = useRoute()
const router = useRouter()
const id = route.params.id
const photos = ref([])
const equipment = ref([])
const savedRoom = ref(session.user.room)

const state = useForm(
  {
    room_id: session.user.room?.room_id || '', category_id: '', equipment_id: '', title: '',
    description: '', severity: '', safety_hazard: false,
  },
  {
    room_id: required('Room'),
    category_id: required('Category'),
    title: minLength('Title', 5),
    description: minLength('Description', 10),
    severity: required('Severity'),
  },
)

const page = useResource(async () => {
  const [categories, item] = await Promise.all([
    api.all('/categories/', { is_active: true }),
    id ? api.get(`/requests/${id}/`) : null,
  ])
  if (item) {
    savedRoom.value = item.room
    state.reset({
      room_id: item.room.room_id, category_id: item.category.category_id, equipment_id: item.equipment?.equipment_id || '',
      title: item.title, description: item.description, severity: item.severity, safety_hazard: item.safety_hazard,
    })
    // Keep the current category selectable even if it was deactivated later.
    if (!categories.some((c) => c.category_id === item.category.category_id)) categories.push(item.category)
  }
  return { categories, item }
})

watch(() => state.form.room_id, async (room, oldRoom) => {
  equipment.value = []
  if (!room) {
    state.form.equipment_id = ''
    return
  }
  try {
    const result = await api.all('/equipment/', { room })
    if (room !== state.form.room_id) return
    const reported = page.data?.item?.equipment
    // Equipment that has been moved since the report stays selectable for the reported room.
    if (reported && room === page.data.item.room.room_id && !result.some((e) => e.equipment_id === reported.equipment_id)) result.push(reported)
    equipment.value = result
    if (oldRoom && !result.some((e) => e.equipment_id === state.form.equipment_id)) state.form.equipment_id = ''
  } catch (error) {
    notifyError(error)
  }
}, { immediate: true })

/** Preview only. The backend applies the same rule when it saves the request. */
const expectedPriority = computed(() => (state.form.safety_hazard ? 'urgent' : state.form.severity))

const SEVERITIES = [
  { value: 'low', label: 'Low', text: 'Minor inconvenience, still usable' },
  { value: 'medium', label: 'Medium', text: 'Affects daily use of the room' },
  { value: 'high', label: 'High', text: 'Unusable or getting worse quickly' },
]

async function save() {
  let saved = null
  const done = await state.submit(async (form) => {
    const body = { ...form, equipment_id: form.equipment_id || null }
    saved = id ? await api.patch(`/requests/${id}/`, body) : await api.post('/requests/', body)
  })
  if (!done) return
  const failed = []
  for (const photo of photos.value) {
    try {
      await api.upload(`/requests/${saved.request_id}/attachments/`, photo)
    } catch (error) {
      failed.push(`${photo.name}: ${error.message}`)
    }
  }
  notifySuccess(id ? 'Request updated.' : `Request #${saved.request_id} submitted.`)
  if (failed.length) notifyError(`Some photos were not added. ${failed.join(' ')}`)
  router.push(`/student/requests/${saved.request_id}`)
}
</script>

<template>
  <div class="stack">
    <PageHeader
      :title="id ? `Edit request #${id}` : 'New maintenance request'" subtitle="Describe the problem so a technician can prepare for the visit."
      :back="id ? `/student/requests/${id}` : '/student/requests'" :back-label="id ? 'Request details' : 'My requests'"
    />
    <AsyncContent :loading="page.loading" :error="page.error" @retry="page.load">
      <div v-if="page.data.item && page.data.item.status !== 'pending'" class="notice warning">
        <p>This request can no longer be edited because it is not pending. <RouterLink :to="`/student/requests/${id}`">View the request</RouterLink></p>
      </div>
      <form v-else class="grid-main" novalidate @submit.prevent="save">
        <div class="stack">
          <section class="card">
            <header class="card-header"><h2>Location and category</h2></header>
            <div class="card-body form-grid">
              <RoomPicker v-model="state.form.room_id" :current="savedRoom" :error="state.errors.room_id" required />
              <FormField label="Category" required :error="state.errors.category_id" v-slot="field">
                <select v-bind="field" v-model="state.form.category_id" class="input">
                  <option value="">Select a category</option>
                  <option v-for="item in page.data.categories" :key="item.category_id" :value="item.category_id">{{ item.category_name }}</option>
                </select>
              </FormField>
              <FormField label="Equipment" :error="state.errors.equipment_id" :hint="state.form.room_id && !equipment.length ? 'No equipment is registered in this room.' : 'Optional. Choose it if the problem is with a registered device.'" v-slot="field">
                <select v-bind="field" v-model="state.form.equipment_id" class="input" :disabled="!equipment.length">
                  <option value="">Not related to equipment</option>
                  <option v-for="item in equipment" :key="item.equipment_id" :value="item.equipment_id">{{ item.equipment_name }} ({{ item.asset_code }})</option>
                </select>
              </FormField>
            </div>
          </section>
          <section class="card">
            <header class="card-header"><h2>Problem</h2></header>
            <div class="card-body stack-small">
              <FormField label="Title" required :error="state.errors.title" v-slot="field">
                <input v-bind="field" v-model="state.form.title" class="input" maxlength="120" placeholder="For example: Bathroom sink is leaking" />
              </FormField>
              <FormField label="Description" required :error="state.errors.description" hint="What happens, when it started and what you have already tried." v-slot="field">
                <textarea v-bind="field" v-model="state.form.description" class="input" rows="5" maxlength="2000" />
              </FormField>
              <FileUpload v-model="photos" :max="5 - (page.data.item?.attachments.length || 0)" label="Add photos of the problem" />
            </div>
          </section>
        </div>
        <div class="stack">
          <section class="card">
            <header class="card-header"><h2>Severity and safety</h2></header>
            <div class="card-body stack-small">
              <fieldset>
                <legend>Severity <span class="star" aria-hidden="true">*</span></legend>
                <label v-for="item in SEVERITIES" :key="item.value" class="choice">
                  <input v-model="state.form.severity" type="radio" name="severity" :value="item.value" :aria-invalid="state.errors.severity ? 'true' : undefined" />
                  <span>{{ item.label }}<span class="muted small">{{ item.text }}</span></span>
                </label>
                <p v-if="state.errors.severity" class="field-error">{{ state.errors.severity }}</p>
              </fieldset>
              <label class="choice">
                <input v-model="state.form.safety_hazard" type="checkbox" />
                <span>Immediate safety hazard<span class="muted small">Someone could be hurt if this is not dealt with, for example exposed wiring.</span></span>
              </label>
              <p v-if="expectedPriority" class="row"><span class="muted">Expected priority:</span><PriorityBadge :priority="expectedPriority" /></p>
            </div>
          </section>
          <EmergencyNotice :strong="state.form.safety_hazard" />
          <FormActions :state="state" :label="id ? 'Save changes' : 'Submit request'" @cancel="router.back()" />
        </div>
      </form>
    </AsyncContent>
  </div>
</template>

<style scoped>
fieldset { display: grid; gap: 4px; margin: 0; padding: 0; border: 0; }
legend { padding: 0; margin-bottom: 4px; font-weight: 500; }
.star, .field-error { color: var(--danger); }
.field-error { font-size: 12px; }
.choice { display: flex; gap: 10px; align-items: flex-start; padding: 8px 10px; border: 1px solid var(--border); border-radius: var(--radius-control); cursor: pointer; }
.choice:has(input:checked) { border-color: var(--accent); background: var(--accent-soft); }
.choice input { margin: 3px 0 0; accent-color: var(--accent); }
.choice .muted { display: block; }
</style>
