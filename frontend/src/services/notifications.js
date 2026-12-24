/** Application-wide notifications and confirmation dialogs. */
import { reactive } from 'vue'

export const toasts = reactive([])
let nextId = 1

function show(type, message) {
  const id = nextId++
  toasts.push({ id, type, message })
  setTimeout(() => dismissToast(id), type === 'error' ? 8000 : 4500)
}

export function dismissToast(id) {
  const index = toasts.findIndex((toast) => toast.id === id)
  if (index !== -1) toasts.splice(index, 1)
}

export const notifySuccess = (message) => show('success', message)
export const notifyError = (error) => show('error', typeof error === 'string' ? error : error.message)

export const confirmation = reactive({ open: false, title: '', message: '', action: 'Confirm', danger: false })
let resolveConfirmation = null

/** Usage: if (await confirmAction({ title, message, action, danger })) ... */
export function confirmAction(options) {
  Object.assign(confirmation, { action: 'Confirm', danger: false }, options, { open: true })
  return new Promise((resolve) => {
    resolveConfirmation = resolve
  })
}

export function answerConfirmation(answer) {
  confirmation.open = false
  resolveConfirmation?.(answer)
  resolveConfirmation = null
}
