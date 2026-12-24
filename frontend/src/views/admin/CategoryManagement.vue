<script setup>
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useEditor } from '@/services/useEditor'
import { required } from '@/services/useForm'
import { useList } from '@/services/useList'

const list = useList('/categories/', { filters: { is_active: '' }, ordering: 'category_name' })
const editor = useEditor({
  path: '/categories/', idField: 'category_id', name: 'Category',
  empty: { category_name: '', description: '', is_active: true },
  rules: { category_name: required('Name') },
  toForm: ({ category_name, description, is_active }) => ({ category_name, description, is_active }),
  onSaved: () => list.load(),
})
const columns = [
  { key: 'category_name', label: 'Category', sort: 'category_name' },
  { key: 'description', label: 'Description' },
  { key: 'request_count', label: 'Requests' },
  { key: 'is_active', label: 'Availability' },
  { key: 'actions', label: 'Actions' },
]
</script>

<template>
  <div class="stack">
    <PageHeader title="Maintenance categories" subtitle="Inactive categories stay on old requests but cannot be chosen for new ones.">
      <button type="button" class="button primary" @click="editor.create()"><AppIcon name="plus" :size="16" />Add category</button>
    </PageHeader>
    <DataTable :list="list" :columns="columns" row-key="category_id" caption="Maintenance categories" empty-title="No categories">
      <template #toolbar><FilterBar :list="list" placeholder="Search categories" :selects="[{ key: 'is_active', label: 'Availability', options: [{ value: 'true', label: 'Active' }, { value: 'false', label: 'Inactive' }] }]" /></template>
      <template #cell-category_name="{ row }"><strong>{{ row.category_name }}</strong></template>
      <template #cell-request_count="{ row }">{{ row.request_count }}</template>
      <template #cell-is_active="{ row }"><StatusBadge :status="row.is_active ? 'active' : 'inactive'" /></template>
      <template #cell-actions="{ row }">
        <button type="button" class="button compact" :aria-label="`Edit ${row.category_name}`" @click="editor.edit(row)">Edit</button>
        <button v-if="!row.request_count" type="button" class="button compact danger-outline" :aria-label="`Delete ${row.category_name}`" @click="editor.remove(row, row.category_name)">Delete</button>
      </template>
    </DataTable>
    <BaseDialog :open="editor.open" :title="editor.title" @close="editor.close()">
      <form class="stack-small" novalidate @submit.prevent="editor.save()">
        <FormField label="Name" required :error="editor.state.errors.category_name" v-slot="field"><input v-bind="field" v-model="editor.state.form.category_name" class="input" maxlength="60" /></FormField>
        <FormField label="Description" :error="editor.state.errors.description" v-slot="field"><textarea v-bind="field" v-model="editor.state.form.description" class="input" maxlength="255" /></FormField>
        <label class="row"><input v-model="editor.state.form.is_active" type="checkbox" />Available for new requests</label>
        <FormActions :state="editor.state" label="Save category" @cancel="editor.close()" />
      </form>
    </BaseDialog>
  </div>
</template>

<style scoped>
strong { font-weight: 500; }
</style>
