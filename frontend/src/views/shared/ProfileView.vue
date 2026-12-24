<script setup>
import { useRouter } from 'vue-router'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import PageHeader from '@/components/PageHeader.vue'
import RoomPicker from '@/components/RoomPicker.vue'
import { api } from '@/services/api'
import { formatDate, ROLE } from '@/services/format'
import { notifySuccess } from '@/services/notifications'
import { endSession, session } from '@/services/session'
import { minLength, required, useForm } from '@/services/useForm'

const router = useRouter()
const { user } = session
const isStudent = user.role === 'student'

const profile = useForm(
  { full_name: user.full_name, phone: user.phone, room_id: user.room?.room_id || '' },
  { full_name: required('Full name') },
)
const password = useForm(
  { current_password: '', new_password: '', repeat: '' },
  {
    current_password: required('Current password'),
    new_password: minLength('New password', 8),
    repeat: (value, form) => (value === form.new_password ? '' : 'The passwords do not match.'),
  },
)

async function saveProfile() {
  const done = await profile.submit(async ({ room_id: roomId, ...form }) => {
    session.user = await api.patch('/auth/profile/', isStudent ? { ...form, room_id: roomId || null } : form)
  })
  if (done) notifySuccess('Profile updated.')
}

async function changePassword() {
  const done = await password.submit(({ current_password, new_password }) =>
    api.post('/auth/change-password/', { current_password, new_password }))
  if (!done) return
  notifySuccess('Password changed. Please sign in with your new password.')
  const { email } = session.user
  endSession()
  router.push({ path: '/login', query: { email } })
}
</script>

<template>
  <div class="stack">
    <PageHeader title="My profile" subtitle="Keep your contact details up to date so staff can reach you." />
    <div class="grid-main">
      <section class="card">
        <header class="card-header"><h2>Personal details</h2></header>
        <form class="card-body form-grid" novalidate @submit.prevent="saveProfile">
          <FormField label="Full name" required :error="profile.errors.full_name" v-slot="field">
            <input v-bind="field" v-model="profile.form.full_name" class="input" maxlength="120" autocomplete="name" />
          </FormField>
          <FormField label="Phone" :error="profile.errors.phone" v-slot="field">
            <input v-bind="field" v-model="profile.form.phone" type="tel" class="input" maxlength="20" autocomplete="tel" />
          </FormField>
          <RoomPicker v-if="isStudent" v-model="profile.form.room_id" :current="user.room" :error="profile.errors.room_id" />
          <FormActions :state="profile" label="Save changes" :cancellable="false" />
        </form>
      </section>
      <section class="card">
        <header class="card-header"><h2>Account</h2></header>
        <dl class="card-body details single">
          <div><dt>Email address</dt><dd>{{ user.email }}</dd></div>
          <div v-if="isStudent"><dt>Student ID</dt><dd>{{ user.student_id }}</dd></div>
          <div><dt>Role</dt><dd>{{ ROLE[user.role] }}</dd></div>
          <div><dt>Member since</dt><dd>{{ formatDate(user.created_at) }}</dd></div>
        </dl>
      </section>
      <section class="card">
        <header class="card-header"><h2>Change password</h2></header>
        <form class="card-body form-grid" novalidate @submit.prevent="changePassword">
          <input type="email" class="sr-only" :value="user.email" autocomplete="username" tabindex="-1" aria-hidden="true" readonly />
          <FormField class="wide" label="Current password" required :error="password.errors.current_password" v-slot="field">
            <input v-bind="field" v-model="password.form.current_password" type="password" class="input" autocomplete="current-password" />
          </FormField>
          <FormField label="New password" required :error="password.errors.new_password" hint="At least 8 characters, not only numbers." v-slot="field">
            <input v-bind="field" v-model="password.form.new_password" type="password" class="input" autocomplete="new-password" />
          </FormField>
          <FormField label="Repeat new password" required :error="password.errors.repeat" v-slot="field">
            <input v-bind="field" v-model="password.form.repeat" type="password" class="input" autocomplete="new-password" />
          </FormField>
          <p class="muted small wide">You will be signed out on all devices.</p>
          <FormActions :state="password" label="Change password" :cancellable="false" />
        </form>
      </section>
    </div>
  </div>
</template>
