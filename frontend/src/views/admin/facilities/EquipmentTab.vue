<script setup>
import { onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import EmptyState from '@/components/EmptyState.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import LoadingState from '@/components/LoadingState.vue'
import RoomPicker from '@/components/RoomPicker.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { api } from '@/services/api'
import { CONDITION, formatDate, roomLabel, todayIso, toOptions } from '@/services/format'
import { notifyError } from '@/services/notifications'
import { useEditor } from '@/services/useEditor'
import { required } from '@/services/useForm'
import { useList } from '@/services/useList'

const props = defineProps({ building: { type: String, default: '' }, search: { type: String, default: '' } })
const buildings = ref([])
const list = useList('/equipment/', {
  filters: { building: '', condition: '' }, initial: { building: props.building, search: props.search }, ordering: 'equipment_name', syncUrl: false,
})
const editor = useEditor({
  path: '/equipment/', idField: 'equipment_id', name: 'Equipment',
  empty: { equipment_name: '', asset_code: '', room_id: '', installation_date: '', condition: 'operational', description: '' },
  rules: { equipment_name: required('Name'), asset_code: required('Asset code'), room_id: required('Room') },
  toForm: (item) => ({
    equipment_name: item.equipment_name, asset_code: item.asset_code, room_id: item.room.room_id,
    installation_date: item.installation_date || '', condition: item.condition, description: item.description,
  }),
  toBody: (form) => ({ ...form, installation_date: form.installation_date || null }),
  onSaved: () => list.load(),
})
const columns = [
  { key: 'equipment_name', label: 'Equipment', sort: 'equipment_name' },
  { key: 'location', label: 'Location' },
  { key: 'condition', label: 'Condition', sort: 'condition' },
  { key: 'installation_date', label: 'Installed', sort: 'installation_date' },
  { key: 'actions', label: 'Actions' },
]

const selected = ref(null)
const history = ref(null)

async function openDetails(item) {
  selected.value = item
  history.value = null
  try {
    history.value = await api.get(`/equipment/${item.equipment_id}/history/`)
  } catch (error) {
    selected.value = null
    notifyError(error)
  }
}

onMounted(async () => {
  try {
    buildings.value = (await api.all('/buildings/')).map((b) => ({ value: b.building_id, label: b.building_name }))
  } catch (error) {
    notifyError(error)
  }
})
</script>

<template>
  <div class="stack-small">
    <div class="form-actions"><button type="button" class="button primary" @click="editor.create()"><AppIcon name="plus" :size="16" />Add equipment</button></div>
    <DataTable :list="list" :columns="columns" row-key="equipment_id" caption="Equipment" empty-title="No equipment yet" empty-text="Register equipment to track its condition and maintenance history.">
      <template #toolbar>
        <FilterBar :list="list" placeholder="Search name, asset code or room" :selects="[{ key: 'building', label: 'Building', options: buildings }, { key: 'condition', label: 'Condition', options: toOptions(CONDITION) }]" />
      </template>
      <template #cell-equipment_name="{ row }"><div><button type="button" class="link-button" @click="openDetails(row)">{{ row.equipment_name }}</button><div class="muted small">{{ row.asset_code }}</div></div></template>
      <template #cell-location="{ row }">{{ roomLabel(row.room) }}</template>
      <template #cell-condition="{ row }"><StatusBadge :status="row.condition" /></template>
      <template #cell-installation_date="{ row }">{{ formatDate(row.installation_date) }}</template>
      <template #cell-actions="{ row }">
        <button type="button" class="button compact" :aria-label="`History of ${row.asset_code}`" @click="openDetails(row)">History</button>
        <button type="button" class="button compact" :aria-label="`Edit ${row.asset_code}`" @click="editor.edit(row)">Edit</button>
        <button type="button" class="button compact danger-outline" :aria-label="`Delete ${row.asset_code}`" @click="editor.remove(row, `${row.equipment_name} (${row.asset_code})`)">Delete</button>
      </template>
    </DataTable>

    <BaseDialog :open="editor.open" :title="editor.title" width="600px" @close="editor.close()">
      <form class="form-grid" novalidate @submit.prevent="editor.save()">
        <FormField label="Name" required :error="editor.state.errors.equipment_name" v-slot="field"><input v-bind="field" v-model="editor.state.form.equipment_name" class="input" maxlength="100" /></FormField>
        <FormField label="Asset code" required :error="editor.state.errors.asset_code" v-slot="field"><input v-bind="field" v-model="editor.state.form.asset_code" class="input" maxlength="40" /></FormField>
        <RoomPicker v-model="editor.state.form.room_id" :current="editor.record?.room" :error="editor.state.errors.room_id" required />
        <FormField label="Installation date" :error="editor.state.errors.installation_date" v-slot="field"><input v-bind="field" v-model="editor.state.form.installation_date" type="date" :max="todayIso()" class="input" /></FormField>
        <FormField label="Condition" required :error="editor.state.errors.condition" v-slot="field">
          <select v-bind="field" v-model="editor.state.form.condition" class="input"><option v-for="option in toOptions(CONDITION)" :key="option.value" :value="option.value">{{ option.label }}</option></select>
        </FormField>
        <FormField class="wide" label="Description" :error="editor.state.errors.description" v-slot="field"><textarea v-bind="field" v-model="editor.state.form.description" class="input" /></FormField>
        <FormActions :state="editor.state" label="Save equipment" @cancel="editor.close()" />
      </form>
    </BaseDialog>

    <BaseDialog :open="Boolean(selected)" :title="selected?.equipment_name || ''" width="680px" @close="selected = null">
      <div class="stack-small">
        <dl class="details">
          <div><dt>Asset code</dt><dd>{{ selected.asset_code }}</dd></div>
          <div><dt>Current location</dt><dd>{{ roomLabel(selected.room) }}</dd></div>
          <div><dt>Condition</dt><dd><StatusBadge :status="selected.condition" /></dd></div>
          <div><dt>Installed</dt><dd>{{ formatDate(selected.installation_date) }}</dd></div>
        </dl>
        <p v-if="selected.description" class="pre-line">{{ selected.description }}</p>
        <LoadingState v-if="!history" />
        <template v-else>
          <h3>Maintenance requests</h3>
          <EmptyState v-if="!history.requests.length" title="No requests recorded" icon="wrench" />
          <ul v-else class="simple-list card">
            <li v-for="item in history.requests" :key="item.request_id">
              <div class="row-between"><RouterLink :to="`/admin/requests/${item.request_id}`">#{{ item.request_id }} {{ item.title }}</RouterLink><StatusBadge :status="item.status" /></div>
              <p class="muted small">{{ item.location }} · {{ formatDate(item.created_at) }}</p>
            </li>
          </ul>
          <h3>Inspections</h3>
          <EmptyState v-if="!history.inspections.length" title="No inspections recorded" icon="calendar" />
          <ul v-else class="simple-list card">
            <li v-for="item in history.inspections" :key="item.schedule_id">
              <div class="row-between"><span>{{ item.activity_name }}</span><StatusBadge :status="item.status" /></div>
              <p v-if="item.inspection_notes" class="small pre-line">{{ item.inspection_notes }}</p>
              <p class="muted small">{{ item.technician }} · {{ item.completed_at ? `Completed ${formatDate(item.completed_at)}` : `Due ${formatDate(item.scheduled_date)}` }}</p>
            </li>
          </ul>
        </template>
      </div>
    </BaseDialog>
  </div>
</template>
