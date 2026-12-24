/**
 * The only module that talks to the backend.
 *
 * The access token lives in memory. The refresh token is kept in sessionStorage,
 * so it survives a page reload but is removed when the browser tab is closed.
 */
const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
const REFRESH_KEY = 'dormassist.refresh'

let accessToken = null
let refreshInProgress = null
let sessionExpiredHandler = () => {}

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.detail || 'Something went wrong on the server. Please try again.')
    this.status = status
    this.code = data?.code || 'error'
    this.errors = data?.errors || {}
  }
}

export const tokens = {
  set({ access, refresh }) {
    accessToken = access
    if (refresh) sessionStorage.setItem(REFRESH_KEY, refresh)
  },
  clear() {
    accessToken = null
    sessionStorage.removeItem(REFRESH_KEY)
  },
  get refresh() {
    return sessionStorage.getItem(REFRESH_KEY)
  },
}

export function onSessionExpired(handler) {
  sessionExpiredHandler = handler
}

async function send(method, path, { body, params, auth = true } = {}) {
  const url = new URL(`${BASE_URL}${path}`)
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== '' && value !== null && value !== undefined) url.searchParams.set(key, value)
  }
  const headers = {}
  if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`
  if (body && !(body instanceof FormData)) headers['Content-Type'] = 'application/json'
  try {
    return await fetch(url, {
      method,
      headers,
      body: body instanceof FormData ? body : body && JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, { detail: 'The server cannot be reached. Check that the backend is running.' })
  }
}

async function parseError(response) {
  const data = await response.json().catch(() => null)
  return new ApiError(response.status, data)
}

/** Exchange the refresh token. Parallel callers share a single exchange. */
export function refreshSession() {
  refreshInProgress ??= (async () => {
    const response = await send('POST', '/auth/refresh/', { body: { refresh: tokens.refresh }, auth: false })
    if (!response.ok) throw await parseError(response)
    tokens.set(await response.json())
  })().finally(() => {
    refreshInProgress = null
  })
  return refreshInProgress
}

async function request(method, path, options = {}) {
  let response = await send(method, path, options)
  if (response.status === 401 && options.auth !== false && tokens.refresh) {
    try {
      await refreshSession()
    } catch (error) {
      if (error.status === 401) sessionExpiredHandler()
      throw error
    }
    response = await send(method, path, options)
  }
  if (!response.ok) throw await parseError(response)
  if (response.status === 204) return null
  return options.blob ? response.blob() : response.json()
}

export const api = {
  get: (path, params) => request('GET', path, { params }),
  post: (path, body, options) => request('POST', path, { body: body || {}, ...options }),
  patch: (path, body) => request('PATCH', path, { body }),
  delete: (path) => request('DELETE', path),
  blob: (path) => request('GET', path, { blob: true }),

  upload(path, file) {
    const body = new FormData()
    body.append('file', file)
    return request('POST', path, { body })
  },

  /** Load every page of a list, for select boxes. */
  async all(path, params = {}) {
    const results = []
    for (let page = 1; ; page += 1) {
      const data = await request('GET', path, { params: { ...params, page, page_size: 100 } })
      results.push(...data.results)
      if (!data.next) return results
    }
  },
}
