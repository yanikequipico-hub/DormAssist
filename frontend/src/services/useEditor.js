import { computed, reactive, ref } from 'vue'
import { api } from '@/services/api'
import { confirmAction, notifyError, notifySuccess } from '@/services/notifications'
import { useForm } from '@/services/useForm'

/**
 * Create, edit and delete records of one type in a dialog.
 *
 * path     – API path, e.g. '/buildings/'
 * idField  – primary key, e.g. 'building_id'
 * name     – singular name used in messages, e.g. 'Building'
 * empty    – form values for a new record
 * toForm   – converts a record to form values
 * toBody   – converts form values to the request body
 */
export function useEditor({ path, idField, name, empty, rules, toForm, toBody = (form) => form, onSaved }) {
  const state = useForm(empty, rules)
  const open = ref(false)
  const record = ref(null)

  function create(values = {}) {
    record.value = null
    state.reset(values)
    open.value = true
  }

  function edit(item) {
    record.value = item
    state.reset(toForm(item))
    open.value = true
  }

  async function save() {
    const id = record.value?.[idField]
    const done = await state.submit((form) => {
      const body = toBody({ ...form }, record.value)
      return id ? api.patch(`${path}${id}/`, body) : api.post(path, body)
    })
    if (!done) return
    open.value = false
    notifySuccess(id ? `${name} updated.` : `${name} created.`)
    onSaved()
  }

  async function remove(item, label) {
    const confirmed = await confirmAction({
      title: `Delete ${name.toLowerCase()}?`,
      message: `${label} will be deleted permanently. Records that are still in use cannot be deleted.`,
      action: 'Delete',
      danger: true,
    })
    if (!confirmed) return
    try {
      await api.delete(`${path}${item[idField]}/`)
      notifySuccess(`${name} deleted.`)
      onSaved()
    } catch (error) {
      notifyError(error)
    }
  }

  return reactive({
    state, open, record, create, edit, save, remove,
    title: computed(() => (record.value ? `Edit ${name.toLowerCase()}` : `Add ${name.toLowerCase()}`)),
    close: () => { open.value = false },
  })
}
