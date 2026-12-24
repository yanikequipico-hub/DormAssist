<script setup>
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import DataTable from '@/components/DataTable.vue'
import FilterBar from '@/components/FilterBar.vue'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import RoomPicker from '@/components/RoomPicker.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { api } from '@/services/api'
import { formatDate, ROLE, roomLabel, toOptions } from '@/services/format'
import { confirmAction, notifyError, notifySuccess } from '@/services/notifications'
import { useEditor } from '@/services/useEditor'
import { minLength, required } from '@/services/useForm'
import { useList } from '@/services/useList'

const list = useList('/users/', { filters: { role: '', is_active: '' }, ordering: 'full_name' })
const editor = useEditor({
  path: '/users/', idField: 'user_id', name: 'Account',
  empty: { role: 'technician', full_name: '', email: '', phone: '', student_id: '', room_id: '', password: '' },
  rules: {
    full_name: required('Full name'),
    email: (value) => (/^\S+@\S+\.\S+$/.test(value) ? '' : 'Enter a valid email address.'),
    student_id: (value, form) => (form.role === 'student' ? required('Student ID')(value) : ''),
    password: (value) => (value || !editor.record ? minLength('Password', 8)(value) : ''),
  },
  toForm: (user) => ({
    role: user.role, full_name: user.full_name, email: user.email, phone: user.phone,
    student_id: user.student_id || '', room_id: user.room?.room_id || '', password: '',
  }),
  toBody({ student_id: studentId, room_id: roomId, password, ...form }) {
    if (password) form.password = password
    return form.role === 'student' ? { ...form, student_id: studentId, room_id: roomId || null } : form
  },
  onSaved: () => list.load(),
})
const columns = [
  { key: 'full_name', label: 'Name', sort: 'full_name' },
  { key: 'role', label: 'Role', sort: 'role' },
  { key: 'student_id', label: 'Student ID' },
  { key: 'room', label: 'Room' },
  { key: 'is_active', label: 'Account' },
  { key: 'created_at', label: 'Created', sort: 'created_at' },
  { key: 'actions', label: 'Actions' },
]

async function toggleActive(user) {
  const suspend = user.is_active
  const confirmed = await confirmAction({
    title: suspend ? 'Suspend account?' : 'Reactivate account?',
    message: suspend
      ? `${user.full_name} will be signed out and cannot sign in until reactivated.${user.role === 'technician' ? ' Open work orders stay assigned, so reassign them on the Work orders page.' : ''}`
      : `${user.full_name} will be able to sign in again.`,
    action: suspend ? 'Suspend' : 'Reactivate',
    danger: suspend,
  })
  if (!confirmed) return
  try {
    await api.patch(`/users/${user.user_id}/`, { is_active: !suspend })
    notifySuccess(suspend ? 'Account suspended.' : 'Account reactivated.')
    list.load()
  } catch (error) {
    notifyError(error)
  }
}
</script>

<template>
  <div class="stack">
    <PageHeader title="Users" subtitle="Student and technician accounts. Administrators are created on the server.">
      <button type="button" class="button primary" @click="editor.create()"><AppIcon name="plus" :size="16" />Add account</button>
    </PageHeader>
    <DataTable :list="list" :columns="columns" row-key="user_id" caption="User accounts" empty-title="No users">
      <template #toolbar>
        <FilterBar
          :list="list" placeholder="Search name, email or student ID"
          :selects="[
            { key: 'role', label: 'Role', options: toOptions(ROLE) },
            { key: 'is_active', label: 'Account', options: [{ value: 'true', label: 'Active' }, { value: 'false', label: 'Suspended' }] },
          ]"
        />
      </template>
      <template #cell-full_name="{ row }"><div><strong>{{ row.full_name }}</strong><div class="muted small">{{ row.email }}</div></div></template>
      <template #cell-role="{ row }">{{ ROLE[row.role] }}</template>
      <template #cell-room="{ row }">{{ roomLabel(row.room) }}</template>
      <template #cell-is_active="{ row }"><StatusBadge :status="row.is_active ? 'active' : 'suspended'" /></template>
      <template #cell-created_at="{ row }"><span class="nowrap">{{ formatDate(row.created_at) }}</span></template>
      <template #cell-actions="{ row }">
        <template v-if="row.role !== 'administrator'">
          <button type="button" class="button compact" :aria-label="`Edit ${row.full_name}`" @click="editor.edit(row)">Edit</button>
          <button type="button" class="button compact" :aria-label="`${row.is_active ? 'Suspend' : 'Reactivate'} ${row.full_name}`" @click="toggleActive(row)">{{ row.is_active ? 'Suspend' : 'Reactivate' }}</button>
          <button type="button" class="button compact danger-outline" :aria-label="`Delete ${row.full_name}`" @click="editor.remove(row, `The account of ${row.full_name}`)">Delete</button>
        </template>
      </template>
    </DataTable>
    <BaseDialog :open="editor.open" :title="editor.title" width="600px" @close="editor.close()">
      <form class="form-grid" novalidate autocomplete="off" @submit.prevent="editor.save()">
        <FormField label="Role" required :error="editor.state.errors.role" v-slot="field">
          <select v-bind="field" v-model="editor.state.form.role" class="input" :disabled="Boolean(editor.record)">
            <option value="technician">Technician</option><option value="student">Student</option>
          </select>
        </FormField>
        <FormField label="Full name" required :error="editor.state.errors.full_name" v-slot="field"><input v-bind="field" v-model="editor.state.form.full_name" class="input" maxlength="120" /></FormField>
        <FormField label="Email address" required :error="editor.state.errors.email" v-slot="field"><input v-bind="field" v-model="editor.state.form.email" type="email" class="input" /></FormField>
        <FormField label="Phone" :error="editor.state.errors.phone" v-slot="field"><input v-bind="field" v-model="editor.state.form.phone" type="tel" class="input" maxlength="20" /></FormField>
        <template v-if="editor.state.form.role === 'student'">
          <RoomPicker v-model="editor.state.form.room_id" :current="editor.record?.room" :error="editor.state.errors.room_id" />
          <FormField label="Student ID" required :error="editor.state.errors.student_id" v-slot="field"><input v-bind="field" v-model="editor.state.form.student_id" class="input" maxlength="30" /></FormField>
        </template>
        <FormField :label="editor.record ? 'New password' : 'Initial password'" :required="!editor.record" :error="editor.state.errors.password" :hint="editor.record ? 'Leave empty to keep the current password.' : 'At least 8 characters. Ask the user to change it.'" v-slot="field">
          <input v-bind="field" v-model="editor.state.form.password" type="password" class="input" autocomplete="new-password" />
        </FormField>
        <FormActions :state="editor.state" label="Save account" @cancel="editor.close()" />
      </form>
    </BaseDialog>
  </div>
</template>

<style scoped>
strong { font-weight: 500; }
</style>
