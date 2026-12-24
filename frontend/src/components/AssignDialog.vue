<script setup>
/**
 * Assign a request (requestId) or reassign an active work order (workOrder).
 * Technicians are listed with their current workload.
 */
import { ref, watch } from 'vue'
import BaseDialog from '@/components/BaseDialog.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import { api } from '@/services/api'
import { notifyError, notifySuccess } from '@/services/notifications'
import { required, useForm } from '@/services/useForm'

const props = defineProps({
  open: { type: Boolean, required: true },
  requestId: { type: Number, default: null },
  title: { type: String, default: '' },
  workOrder: { type: Object, default: null },
})
const emit = defineEmits(['close', 'saved'])
const technicians = ref([])
const state = useForm({ technician_id: '', reason: '' }, { technician_id: required('Technician') })

watch(() => props.open, async (open) => {
  if (!open) return
  state.reset()
  try {
    const { technician_workload: workload } = await api.get('/dashboard/admin/')
    technicians.value = workload
      .filter((person) => person.is_active && person.user_id !== props.workOrder?.technician.user_id)
      .sort((a, b) => a.assigned + a.in_progress - (b.assigned + b.in_progress))
  } catch (error) {
    notifyError(error)
  }
})

async function save() {
  const done = await state.submit((form) => (
    props.workOrder
      ? api.post(`/work-orders/${props.workOrder.work_order_id}/reassign/`, form)
      : api.post('/work-orders/', { request_id: props.requestId, technician_id: form.technician_id })
  ))
  if (!done) return
  notifySuccess(props.workOrder ? 'Work order reassigned.' : 'Technician assigned.')
  emit('saved')
  emit('close')
}
</script>

<template>
  <BaseDialog :open="open" :title="workOrder ? 'Reassign technician' : 'Assign technician'" @close="emit('close')">
    <form class="stack-small" novalidate @submit.prevent="save">
      <p class="muted">{{ title }}</p>
      <p v-if="workOrder">
        Currently assigned to <strong>{{ workOrder.technician.full_name }}</strong>. The existing work order is kept in the records.
      </p>
      <FormField label="Technician" required :error="state.errors.technician_id" v-slot="field">
        <select v-bind="field" v-model="state.form.technician_id" class="input">
          <option value="">Select a technician</option>
          <option v-for="person in technicians" :key="person.user_id" :value="person.user_id">
            {{ person.full_name }} ({{ person.assigned + person.in_progress }} active)
          </option>
        </select>
      </FormField>
      <FormField v-if="workOrder" label="Reason" :error="state.errors.reason" hint="Optional. Shown in the status history." v-slot="field">
        <textarea v-bind="field" v-model="state.form.reason" class="input" maxlength="500" />
      </FormField>
      <FormActions :state="state" :label="workOrder ? 'Reassign' : 'Assign'" @cancel="emit('close')" />
    </form>
  </BaseDialog>
</template>
