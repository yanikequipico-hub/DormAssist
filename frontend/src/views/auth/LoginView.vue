<script setup>
import { useRoute, useRouter } from 'vue-router'
import FormActions from '@/components/FormActions.vue'
import FormField from '@/components/FormField.vue'
import { HOME_BY_ROLE, login, session } from '@/services/session'
import { required, useForm } from '@/services/useForm'

const route = useRoute()
const router = useRouter()
const state = useForm(
  { email: route.query.email || '', password: '' },
  { email: required('Email address'), password: required('Password') },
)

async function save() {
  if (await state.submit((form) => login(form.email, form.password))) {
    router.push(route.query.next || HOME_BY_ROLE[session.user.role])
  }
}
</script>

<template>
  <div class="stack">
    <div>
      <h1>Sign in</h1>
      <p class="muted">Use your DormAssist account to continue.</p>
    </div>
    <form class="stack-small" novalidate @submit.prevent="save">
      <FormField label="Email address" required :error="state.errors.email" v-slot="field">
        <input v-bind="field" v-model="state.form.email" type="email" class="input" autocomplete="username" autofocus />
      </FormField>
      <FormField label="Password" required :error="state.errors.password" v-slot="field">
        <input v-bind="field" v-model="state.form.password" type="password" class="input" autocomplete="current-password" />
      </FormField>
      <FormActions :state="state" label="Sign in" :cancellable="false" />
    </form>
    <p class="muted">New student? <RouterLink to="/register">Create an account</RouterLink></p>
  </div>
</template>
