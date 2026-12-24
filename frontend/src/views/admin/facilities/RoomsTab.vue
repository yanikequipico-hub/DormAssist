<script setup>
import { onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import { api } from '@/services/api'
import { notifyError } from '@/services/notifications'
import { useEditor } from '@/services/useEditor'
import { required } from '@/services/useForm'
import { useList } from '@/services/useList'

const props = defineProps({ building: { type: String, default: '' } })
defineEmits(['open'])
const buildings = ref([])
const list = useList('/rooms/', { filters: { building: '' }, initial: { building: props.building }, syncUrl: false })
const editor = useEditor({
  path: '/rooms/', idField: 'room_id', name: 'Room',
  empty: { building_id: '', room_number: '', floor_number: 1, capacity: 4, description: '' },
  rules: { building_id: required('Building'), room_number: required('Room number'), floor_number: required('Floor'), capacity: required('Capacity') },
  toForm: ({ building_id, room_number, floor_number, capacity, description }) => ({ building_id, room_number, floor_number, capacity, description }),
  onSaved: () => list.load(),
})
const columns = [
  { key: 'room_number', label: 'Room', sort: 'room_number' },
  { key: 'building_name', label: 'Building', sort: 'building__building_name' },
  { key: 'floor_number', label: 'Floor', sort: 'floor_number' },
  { key: 'capacity', label: 'Capacity', sort: 'capacity' },
  { key: 'equipment_count', label: 'Equipment' },
  { key: 'actions', label: 'Actions' },
]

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
    <div class="form-actions">
      <button type="button" class="button primary" @click="editor.create({ building_id: Number(list.filters.building) || '' })"><AppIcon name="plus" :size="16" />Add room</button>
    </div>
    <DataTable :list="list" :columns="columns" row-key="room_id" caption="Rooms" empty-title="No rooms yet" empty-text="Add rooms to a building to register equipment and receive requests.">
      <template #toolbar><FilterBar :list="list" placeholder="Search rooms" :selects="[{ key: 'building', label: 'Building', options: buildings }]" /></template>
      <template #cell-room_number="{ row }"><div><button type="button" class="link-button" @click="$emit('open', row)">{{ row.room_number }}</button><div class="muted small">{{ row.description }}</div></div></template>
      <template #cell-capacity="{ row }">{{ row.capacity || 'Shared space' }}</template>
      <template #cell-equipment_count="{ row }">{{ row.equipment_count }}</template>
      <template #cell-actions="{ row }">
        <button type="button" class="button compact" :aria-label="`Edit room ${row.room_number}`" @click="editor.edit(row)">Edit</button>
        <button type="button" class="button compact danger-outline" :aria-label="`Delete room ${row.room_number}`" @click="editor.remove(row, `Room ${row.room_number} in ${row.building_name}`)">Delete</button>
      </template>
    </DataTable>
    <BaseDialog :open="editor.open" :title="editor.title" @close="editor.close()">
      <form class="form-grid" novalidate @submit.prevent="editor.save()">
        <FormField label="Building" required :error="editor.state.errors.building_id" v-slot="field">
          <select v-bind="field" v-model="editor.state.form.building_id" class="input">
            <option value="">Select a building</option>
            <option v-for="option in buildings" :key="option.value" :value="option.value">{{ option.label }}</option>
          </select>
        </FormField>
        <FormField label="Room number" required :error="editor.state.errors.room_number" v-slot="field"><input v-bind="field" v-model="editor.state.form.room_number" class="input" maxlength="20" /></FormField>
        <FormField label="Floor" required :error="editor.state.errors.floor_number" v-slot="field"><input v-bind="field" v-model="editor.state.form.floor_number" type="number" min="1" class="input" /></FormField>
        <FormField label="Capacity" required :error="editor.state.errors.capacity" hint="Use 0 for shared spaces." v-slot="field"><input v-bind="field" v-model="editor.state.form.capacity" type="number" min="0" max="50" class="input" /></FormField>
        <FormField class="wide" label="Description" :error="editor.state.errors.description" v-slot="field"><textarea v-bind="field" v-model="editor.state.form.description" class="input" /></FormField>
        <FormActions :state="editor.state" label="Save room" @cancel="editor.close()" />
      </form>
    </BaseDialog>
  </div>
</template>
