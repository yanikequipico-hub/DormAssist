<script setup>
import { computed, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import TabBar from '@/components/TabBar.vue'
import { api } from '@/services/api'
import { formatDate, formatDateTime, roomLabel, todayIso } from '@/services/format'
import { notifyError } from '@/services/notifications'
import { useEditor } from '@/services/useEditor'
import { required, useForm } from '@/services/useForm'
import { useList } from '@/services/useList'

const list = useList('/preventive/', { filters: { status: 'scheduled', timeframe: '', technician: '' }, ordering: 'scheduled_date', tabs: ['status', 'timeframe'] })
const TABS = [
  { value: 'open', label: 'All open' }, { value: 'upcoming', label: 'Upcoming' },
  { value: 'overdue', label: 'Overdue' }, { value: 'completed', label: 'Completed history' },
]
const tab = computed({
  get: () => (list.filters.status === 'completed' ? 'completed' : list.filters.timeframe || 'open'),
  set(value) {
    list.filters.status = value === 'completed' ? 'completed' : 'scheduled'
    list.filters.timeframe = ['upcoming', 'overdue'].includes(value) ? value : ''
    list.query.ordering = value === 'completed' ? '-completed_at' : 'scheduled_date'
  },
})
const columns = computed(() => [
  { key: 'activity_name', label: 'Activity', sort: 'activity_name' },
  { key: 'equipment', label: 'Equipment' },
  { key: 'technician', label: 'Technician' },
  { key: 'scheduled_date', label: 'Scheduled', sort: 'scheduled_date' },
  { key: 'interval_days', label: 'Repeats' },
  { key: 'status', label: 'Status' },
  { key: 'actions', label: 'Actions' },
])

const equipment = ref([])
const technicians = ref([])
const selected = ref(null)
onMounted(async () => {
  try {
    const [allEquipment, allTechnicians] = await Promise.all([api.all('/equipment/'), api.all('/users/', { role: 'technician' })])
    equipment.value = allEquipment
    technicians.value = allTechnicians
  } catch (error) {
    notifyError(error)
  }
})

const editor = useEditor({
  path: '/preventive/', idField: 'schedule_id', name: 'Activity',
  empty: { activity_name: '', equipment_id: '', technician_id: '', scheduled_date: '', interval_days: '', description: '' },
  rules: {
    activity_name: required('Activity name'), equipment_id: required('Equipment'), technician_id: required('Technician'),
    scheduled_date: required('Scheduled date'),
    interval_days: (value) => (value === '' || value === null || Number(value) >= 1 ? '' : 'Enter at least 1 day.'),
  },
  toForm: (item) => ({
    activity_name: item.activity_name, equipment_id: item.equipment.equipment_id, technician_id: item.technician.user_id,
    scheduled_date: item.scheduled_date, interval_days: item.interval_days ?? '', description: item.description,
  }),
  toBody(form, record) {
    const body = { ...form, interval_days: form.interval_days === '' ? null : form.interval_days }
    // An unchanged technician may have been suspended since; only send real changes.
    if (record?.technician.user_id === form.technician_id) delete body.technician_id
    return body
  },
  onSaved: () => list.load(),
})
const selectableTechnicians = computed(() =>
  technicians.value.filter((t) => t.is_active || t.user_id === editor.record?.technician.user_id))
</script>

<template>
  <div class="stack">
    <PageHeader title="Preventive maintenance" subtitle="Schedule inspections and routine work before equipment fails.">
      <button type="button" class="button primary" @click="editor.create()"><AppIcon name="plus" :size="16" />Schedule activity</button>
    </PageHeader>
    <TabBar v-model="tab" :tabs="TABS" label="Activity status" />
    <DataTable :list="list" :columns="columns" row-key="schedule_id" caption="Preventive maintenance activities" empty-title="No activities" empty-text="There are no activities in this view.">
      <template #toolbar>
        <FilterBar :list="list" placeholder="Search activity, equipment or room" :selects="[{ key: 'technician', label: 'Technician', options: technicians.map((t) => ({ value: t.user_id, label: t.full_name })) }]" />
      </template>
      <template #cell-equipment="{ row }"><div>{{ row.equipment.equipment_name }}<div class="muted small">{{ row.equipment.asset_code }} · {{ roomLabel(row.room) }}</div></div></template>
      <template #cell-technician="{ row }"><div>{{ row.technician.full_name }}<div v-if="!row.technician.is_active" class="muted small">Account suspended</div></div></template>
      <template #cell-scheduled_date="{ row }"><span class="nowrap">{{ formatDate(row.scheduled_date) }}</span></template>
      <template #cell-interval_days="{ row }">{{ row.interval_days ? `Every ${row.interval_days} day(s)` : 'Once' }}</template>
      <template #cell-status="{ row }"><StatusBadge :status="row.is_overdue ? 'overdue' : row.status" /></template>
      <template #cell-actions="{ row }">
        <template v-if="row.status === 'scheduled'">
          <button type="button" class="button compact" :aria-label="`Edit ${row.activity_name}`" @click="editor.edit(row)">Edit</button>
          <button type="button" class="button compact danger-outline" :aria-label="`Delete ${row.activity_name}`" @click="editor.remove(row, `${row.activity_name} on ${formatDate(row.scheduled_date)}`)">Delete</button>
        </template>
        <button v-else type="button" class="button compact" :aria-label="`View result of ${row.activity_name}`" @click="selected = row">View result</button>
      </template>
    </DataTable>

    <BaseDialog :open="editor.open" :title="editor.record ? 'Edit activity' : 'Schedule activity'" width="600px" @close="editor.close()">
      <form class="form-grid" novalidate @submit.prevent="editor.save()">
        <FormField class="wide" label="Activity name" required :error="editor.state.errors.activity_name" v-slot="field"><input v-bind="field" v-model="editor.state.form.activity_name" class="input" maxlength="120" placeholder="For example: Filter cleaning" /></FormField>
        <FormField class="wide" label="Equipment" required :error="editor.state.errors.equipment_id" v-slot="field">
          <select v-bind="field" v-model="editor.state.form.equipment_id" class="input">
            <option value="">Select equipment</option>
            <option v-for="item in equipment" :key="item.equipment_id" :value="item.equipment_id">{{ item.equipment_name }} ({{ item.asset_code }}), {{ roomLabel(item.room) }}</option>
          </select>
        </FormField>
        <FormField class="wide" label="Technician" required :error="editor.state.errors.technician_id" v-slot="field">
          <select v-bind="field" v-model="editor.state.form.technician_id" class="input">
            <option value="">Select a technician</option>
            <option v-for="person in selectableTechnicians" :key="person.user_id" :value="person.user_id">{{ person.full_name }}{{ person.is_active ? '' : ' (suspended)' }}</option>
          </select>
        </FormField>
        <FormField label="Scheduled date" required :error="editor.state.errors.scheduled_date" v-slot="field"><input v-bind="field" v-model="editor.state.form.scheduled_date" type="date" :min="todayIso()" class="input" /></FormField>
        <FormField label="Repeat every (days)" :error="editor.state.errors.interval_days" hint="Leave empty for a single activity." v-slot="field"><input v-bind="field" v-model="editor.state.form.interval_days" type="number" min="1" max="3650" class="input" /></FormField>
        <FormField class="wide" label="Description" :error="editor.state.errors.description" v-slot="field"><textarea v-bind="field" v-model="editor.state.form.description" class="input" /></FormField>
        <FormActions :state="editor.state" label="Save activity" @cancel="editor.close()" />
      </form>
    </BaseDialog>

    <BaseDialog :open="Boolean(selected)" :title="selected?.activity_name || ''" @close="selected = null">
      <div class="stack-small">
        <dl class="details">
          <div><dt>Equipment</dt><dd>{{ selected.equipment.equipment_name }} ({{ selected.equipment.asset_code }})</dd></div>
          <div><dt>Technician</dt><dd>{{ selected.technician.full_name }}</dd></div>
          <div><dt>Scheduled</dt><dd>{{ formatDate(selected.scheduled_date) }}</dd></div>
          <div><dt>Completed</dt><dd>{{ formatDateTime(selected.completed_at) }}</dd></div>
        </dl>
        <div><h3>Inspection notes</h3><p class="pre-line">{{ selected.inspection_notes }}</p></div>
      </div>
    </BaseDialog>
  </div>
</template>
