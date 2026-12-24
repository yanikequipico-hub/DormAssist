import { reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/services/api'

const PAGE_SIZE = 10

/**
 * State for a searchable, filterable, paginated table.
 *
 * filters  – default value of each filter, e.g. { status: '' }
 * initial  – filter values to start with when they differ from the default
 * ordering – default ordering, e.g. '-created_at'
 * fixed    – parameters that are always sent
 * tabs     – filters controlled by tabs; "Clear filters" leaves them alone
 * syncUrl  – keep search, filters and page in the address bar (one list per page only)
 */
export function useList(path, { filters = {}, initial = {}, ordering = '', fixed = {}, tabs = [], syncUrl = true } = {}) {
  const route = useRoute()
  const router = useRouter()
  const saved = syncUrl ? route.query : {}

  const query = reactive({ search: saved.search || initial.search || '', ordering: saved.ordering || ordering, page: Number(saved.page) || 1 })
  const values = reactive(Object.fromEntries(
    Object.entries(filters).map(([key, value]) => [key, saved[key] ?? initial[key] ?? value]),
  ))
  const rows = ref([])
  const count = ref(0)
  const loading = ref(true)
  const error = ref('')
  let latest = 0
  const clearable = Object.keys(filters).filter((key) => !tabs.includes(key))

  async function load() {
    const current = ++latest
    loading.value = true
    error.value = ''
    try {
      const data = await api.get(path, { ...fixed, ...values, ...query, page_size: PAGE_SIZE })
      if (current !== latest) return // A newer search has replaced this one.
      rows.value = data.results
      count.value = data.count
    } catch (problem) {
      if (current !== latest) return
      if (problem.status === 404 && query.page > 1) {
        query.page = 1 // The last record of the last page was removed.
        return
      }
      rows.value = []
      count.value = 0
      error.value = problem.message
    } finally {
      if (current === latest) loading.value = false
    }
  }

  function saveToUrl() {
    if (!syncUrl) return
    const next = {}
    for (const [key, value] of Object.entries(values)) if (value !== filters[key]) next[key] = value
    if (query.search) next.search = query.search
    if (query.ordering !== ordering) next.ordering = query.ordering
    if (query.page > 1) next.page = query.page
    router.replace({ query: next })
  }

  let timer = null
  watch(() => query.search, () => {
    clearTimeout(timer)
    timer = setTimeout(restart, 300)
  })
  watch(values, restart)
  watch(() => [query.page, query.ordering], () => {
    saveToUrl()
    load()
  })

  function restart() {
    if (query.page !== 1) {
      query.page = 1 // The page watcher reloads the list.
    } else {
      saveToUrl()
      load()
    }
  }

  function reset() {
    query.search = ''
    clearable.forEach((key) => { values[key] = filters[key] })
  }

  /** Column headers toggle between ascending and descending. */
  function sortBy(field) {
    query.ordering = query.ordering === field ? `-${field}` : field
  }

  const isFiltered = () => Boolean(query.search) || clearable.some((key) => values[key] !== filters[key])

  load()
  return reactive({ query, filters: values, rows, count, loading, error, pageSize: PAGE_SIZE, load, reset, sortBy, isFiltered })
}
