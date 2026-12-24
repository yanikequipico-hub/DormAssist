import { reactive } from 'vue'
import { api, onSessionExpired, refreshSession, tokens } from '@/services/api'

/** The signed-in user. Used for navigation only; the backend checks every permission itself. */
export const session = reactive({ user: null })

export const HOME_BY_ROLE = { student: '/student', technician: '/technician', administrator: '/admin' }

let restoring = null

/** Restore the session once after a page reload. */
export function restoreSession() {
  restoring ??= (async () => {
    if (!tokens.refresh) return
    try {
      await refreshSession()
      session.user = await api.get('/auth/profile/')
    } catch (error) {
      if (error.status === 401) tokens.clear()
    }
  })()
  return restoring
}

export async function login(email, password) {
  const data = await api.post('/auth/login/', { email, password }, { auth: false })
  tokens.set(data)
  session.user = data.user
}

export async function logout() {
  try {
    await api.post('/auth/logout/', { refresh: tokens.refresh })
  } catch {
    // The local session is ended even if the server cannot be reached.
  }
  endSession()
}

export function endSession() {
  tokens.clear()
  session.user = null
}

export function handleExpiredSession(callback) {
  onSessionExpired(() => {
    endSession()
    callback()
  })
}
