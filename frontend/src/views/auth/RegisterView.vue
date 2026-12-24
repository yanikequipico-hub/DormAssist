<script setup>
import { useRouter } from 'vue-router'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import { api } from '@/services/api'
import { notifySuccess } from '@/services/notifications'
import { minLength, required, useForm } from '@/services/useForm'

const router = useRouter()
const state = useForm(
  { full_name: '', student_id: '', email: '', phone: '', password: '', repeat: '' },
  {
    full_name: required('Full name'),
    student_id: required('Student ID'),
    email: (value) => (/^\S+@\S+\.\S+$/.test(value) ? '' : 'Enter a valid email address.'),
    password: minLength('Password', 8),
    repeat: (value, form) => (value === form.password ? '' : 'The passwords do not match.'),
  },
)

async function save() {
  const done = await state.submit(({ repeat, ...account }) => api.post('/auth/register/', account, { auth: false }))
  if (!done) return
  notifySuccess('Account created. Please sign in.')
  router.push({ path: '/login', query: { email: state.form.email } })
}
</script>

<template>
  <div class="stack">
    <div>
      <h1>Create account</h1>
      <p class="muted">Registration is for students. Staff accounts are created by an administrator.</p>
    </div>
    <form class="stack-small" novalidate @submit.prevent="save">
      <FormField label="Full name" required :error="state.errors.full_name" v-slot="field">
        <input v-bind="field" v-model="state.form.full_name" class="input" maxlength="120" autocomplete="name" />
      </FormField>
      <div class="form-grid">
        <FormField label="Student ID" required :error="state.errors.student_id" v-slot="field">
          <input v-bind="field" v-model="state.form.student_id" class="input" maxlength="30" autocomplete="off" />
        </FormField>
        <FormField label="Phone" :error="state.errors.phone" v-slot="field">
          <input v-bind="field" v-model="state.form.phone" type="tel" class="input" maxlength="20" autocomplete="tel" />
        </FormField>
      </div>
      <FormField label="Email address" required :error="state.errors.email" v-slot="field">
        <input v-bind="field" v-model="state.form.email" type="email" class="input" autocomplete="username" />
      </FormField>
      <FormField label="Password" required :error="state.errors.password" hint="At least 8 characters, not only numbers." v-slot="field">
        <input v-bind="field" v-model="state.form.password" type="password" class="input" autocomplete="new-password" />
      </FormField>
      <FormField label="Repeat password" required :error="state.errors.repeat" v-slot="field">
        <input v-bind="field" v-model="state.form.repeat" type="password" class="input" autocomplete="new-password" />
      </FormField>
      <FormActions :state="state" label="Create account" :cancellable="false" />
    </form>
    <p class="muted">Already registered? <RouterLink to="/login">Sign in</RouterLink></p>
  </div>
</template>
