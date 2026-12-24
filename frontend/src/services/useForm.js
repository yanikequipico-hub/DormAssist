import { nextTick, reactive, ref, watch } from 'vue'

/**
 * Form state with validation.
 *
 * rules – { field: (value, form) => 'error message' or '' }
 * Errors returned by the backend are shown on the matching field.
 */
export function useForm(initial, rules = {}) {
  const form = reactive({ ...initial })
  const errors = reactive({})
  const generalError = ref('')
  const saving = ref(false)

  // Remove a message as soon as its field is corrected.
  for (const field of Object.keys(initial)) {
    watch(() => form[field], () => delete errors[field])
  }

  function clearErrors() {
    Object.keys(errors).forEach((key) => delete errors[key])
    generalError.value = ''
  }

  function reset(values = initial) {
    clearErrors()
    Object.assign(form, initial, values)
  }

  function validate() {
    clearErrors()
    for (const [field, rule] of Object.entries(rules)) {
      const message = rule(form[field], form)
      if (message) errors[field] = message
    }
    return Object.keys(errors).length === 0
  }

  async function focusFirstError() {
    await nextTick()
    document.querySelector('[aria-invalid="true"]')?.focus()
  }

  /** Validate, run the action, and translate backend errors. Returns true on success. */
  async function submit(action) {
    if (saving.value) return false
    if (!validate()) {
      focusFirstError()
      return false
    }
    saving.value = true
    try {
      await action(form)
      return true
    } catch (error) {
      for (const [field, messages] of Object.entries(error.errors || {})) {
        if (field in form) errors[field] = [].concat(messages).join(' ')
      }
      if (Object.keys(errors).length) focusFirstError()
      else generalError.value = error.message
      return false
    } finally {
      saving.value = false
    }
  }

  return reactive({ form, errors, generalError, saving, submit, reset, clearErrors })
}

export const required = (label) => (value) =>
  value === '' || value === null || value === undefined || String(value).trim() === '' ? `${label} is required.` : ''

export const minLength = (label, length) => (value) =>
  String(value || '').trim().length < length ? `${label} must be at least ${length} characters.` : ''
