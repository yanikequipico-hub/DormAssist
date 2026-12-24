<script setup>
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import { useEditor } from '@/services/useEditor'
import { required } from '@/services/useForm'
import { useList } from '@/services/useList'

defineEmits(['open'])
const list = useList('/buildings/', { ordering: 'building_name', syncUrl: false })
const editor = useEditor({
  path: '/buildings/', idField: 'building_id', name: 'Building',
  empty: { building_name: '', location: '', total_floors: 1, description: '' },
  rules: { building_name: required('Name'), location: required('Location'), total_floors: required('Number of floors') },
  toForm: ({ building_name, location, total_floors, description }) => ({ building_name, location, total_floors, description }),
  onSaved: () => list.load(),
})
const columns = [
  { key: 'building_name', label: 'Building', sort: 'building_name' },
  { key: 'location', label: 'Location', sort: 'location' },
  { key: 'total_floors', label: 'Floors', sort: 'total_floors' },
  { key: 'room_count', label: 'Rooms' },
  { key: 'equipment_count', label: 'Equipment' },
  { key: 'actions', label: 'Actions' },
]
</script>

<template>
  <div class="stack-small">
    <div class="form-actions"><button type="button" class="button primary" @click="editor.create()"><AppIcon name="plus" :size="16" />Add building</button></div>
    <DataTable :list="list" :columns="columns" row-key="building_id" caption="Buildings" empty-title="No buildings yet" empty-text="Add a building before registering rooms.">
      <template #toolbar><FilterBar :list="list" placeholder="Search buildings" /></template>
      <template #cell-building_name="{ row }"><div><button type="button" class="link-button" @click="$emit('open', row)">{{ row.building_name }}</button><div class="muted small">{{ row.description }}</div></div></template>
      <template #cell-room_count="{ row }">{{ row.room_count }}</template>
      <template #cell-equipment_count="{ row }">{{ row.equipment_count }}</template>
      <template #cell-actions="{ row }">
        <button type="button" class="button compact" :aria-label="`Edit ${row.building_name}`" @click="editor.edit(row)">Edit</button>
        <button type="button" class="button compact danger-outline" :aria-label="`Delete ${row.building_name}`" @click="editor.remove(row, row.building_name)">Delete</button>
      </template>
    </DataTable>
    <BaseDialog :open="editor.open" :title="editor.title" @close="editor.close()">
      <form class="form-grid" novalidate @submit.prevent="editor.save()">
        <FormField label="Name" required :error="editor.state.errors.building_name" v-slot="field"><input v-bind="field" v-model="editor.state.form.building_name" class="input" maxlength="100" /></FormField>
        <FormField label="Number of floors" required :error="editor.state.errors.total_floors" v-slot="field"><input v-bind="field" v-model="editor.state.form.total_floors" type="number" min="1" max="100" class="input" /></FormField>
        <FormField class="wide" label="Location" required :error="editor.state.errors.location" v-slot="field"><input v-bind="field" v-model="editor.state.form.location" class="input" maxlength="150" /></FormField>
        <FormField class="wide" label="Description" :error="editor.state.errors.description" v-slot="field"><textarea v-bind="field" v-model="editor.state.form.description" class="input" /></FormField>
        <FormActions :state="editor.state" label="Save building" @cancel="editor.close()" />
      </form>
    </BaseDialog>
  </div>
</template>
