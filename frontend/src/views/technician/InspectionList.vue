<script setup>
import { computed, ref } from 'vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import TabBar from '@/components/TabBar.vue'
import { api } from '@/services/api'
import { CONDITION, formatDate, formatDateTime, roomLabel, toOptions } from '@/services/format'
import { notifySuccess } from '@/services/notifications'
import { minLength, useForm } from '@/services/useForm'
import { useList } from '@/services/useList'

const list = useList('/preventive/', { filters: { status: 'scheduled', timeframe: '' }, ordering: 'scheduled_date', tabs: ['status', 'timeframe'] })
const columns = computed(() => [
  { key: 'activity_name', label: 'Activity', sort: 'activity_name' },
  { key: 'equipment', label: 'Equipment' },
  { key: 'scheduled_date', label: 'Due', sort: 'scheduled_date' },
  { key: 'status', label: 'Status' },
  ...(list.filters.status === 'completed' ? [{ key: 'completed_at', label: 'Completed', sort: 'completed_at' }] : []),
  { key: 'actions', label: 'Actions' },
])
const tab = computed({
  get: () => (list.filters.status === 'completed' ? 'completed' : list.filters.timeframe || 'open'),
  set(value) {
    list.filters.status = value === 'completed' ? 'completed' : 'scheduled'
    list.filters.timeframe = ['upcoming', 'overdue'].includes(value) ? value : ''
    list.query.ordering = value === 'completed' ? '-completed_at' : 'scheduled_date'
  },
})
const TABS = [
  { value: 'open', label: 'All open' }, { value: 'upcoming', label: 'Upcoming' },
  { value: 'overdue', label: 'Overdue' }, { value: 'completed', label: 'Completed' },
]

const selected = ref(null)
const result = useForm({ inspection_notes: '', equipment_condition: '' }, { inspection_notes: minLength('Inspection notes', 5) })

function open(activity) {
  result.reset({ equipment_condition: activity.equipment.condition })
  selected.value = activity
}

async function save() {
  let saved = null
  const done = await result.submit(async (form) => {
    saved = await api.post(`/preventive/${selected.value.schedule_id}/complete/`, form)
  })
  if (!done) return
  selected.value = null
  notifySuccess(saved.next_activity ? `Inspection recorded. The next one is due on ${formatDate(saved.next_activity.scheduled_date)}.` : 'Inspection recorded.')
  list.load()
}
</script>

<template>
  <div class="stack">
    <PageHeader title="Preventive maintenance" subtitle="Inspections and routine maintenance assigned to you." />
    <TabBar v-model="tab" :tabs="TABS" label="Inspection status" />
    <DataTable :list="list" :columns="columns" row-key="schedule_id" caption="Inspections" empty-title="No inspections" empty-text="There are no activities in this view.">
      <template #toolbar><FilterBar :list="list" placeholder="Search activity, equipment or room" /></template>
      <template #cell-activity_name="{ row }"><div><strong>{{ row.activity_name }}</strong><div class="muted small">{{ row.description }}</div></div></template>
      <template #cell-equipment="{ row }"><div>{{ row.equipment.equipment_name }}<div class="muted small">{{ roomLabel(row.room) }}</div></div></template>
      <template #cell-scheduled_date="{ row }"><span class="nowrap">{{ formatDate(row.scheduled_date) }}</span></template>
      <template #cell-status="{ row }"><StatusBadge :status="row.is_overdue ? 'overdue' : row.status" /></template>
      <template #cell-completed_at="{ row }">{{ formatDate(row.completed_at) }}</template>
      <template #cell-actions="{ row }">
        <button type="button" class="button compact" :aria-label="`${row.status === 'scheduled' ? 'Record result for' : 'View'} ${row.activity_name}`" @click="open(row)">{{ row.status === 'scheduled' ? 'Record result' : 'View' }}</button>
      </template>
    </DataTable>

    <BaseDialog :open="Boolean(selected)" :title="selected?.activity_name || ''" @close="selected = null">
      <div class="stack-small">
        <p class="muted pre-line">{{ selected.description }}</p>
        <dl class="details">
          <div><dt>Equipment</dt><dd>{{ selected.equipment.equipment_name }} ({{ selected.equipment.asset_code }})</dd></div>
          <div><dt>Location</dt><dd>{{ roomLabel(selected.room) }}</dd></div>
          <div><dt>Due</dt><dd>{{ formatDate(selected.scheduled_date) }}</dd></div>
          <div><dt>Repeats</dt><dd>{{ selected.interval_days ? `Every ${selected.interval_days} day(s)` : 'Does not repeat' }}</dd></div>
          <div v-if="selected.completed_at"><dt>Completed</dt><dd>{{ formatDateTime(selected.completed_at) }}</dd></div>
        </dl>
        <div v-if="selected.status === 'completed'"><h3>Inspection notes</h3><p class="pre-line">{{ selected.inspection_notes }}</p></div>
        <form v-else class="stack-small" novalidate @submit.prevent="save">
          <FormField label="Inspection notes" required :error="result.errors.inspection_notes" v-slot="field">
            <textarea v-bind="field" v-model="result.form.inspection_notes" class="input" maxlength="3000" />
          </FormField>
          <FormField label="Equipment condition after inspection" :error="result.errors.equipment_condition" v-slot="field">
            <select v-bind="field" v-model="result.form.equipment_condition" class="input">
              <option v-for="option in toOptions(CONDITION)" :key="option.value" :value="option.value">{{ option.label }}</option>
            </select>
          </FormField>
          <FormActions :state="result" label="Complete inspection" @cancel="selected = null" />
        </form>
      </div>
    </BaseDialog>
  </div>
</template>

<style scoped>
strong { font-weight: 500; }
</style>
