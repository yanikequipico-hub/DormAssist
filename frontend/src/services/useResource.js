import { reactive, ref } from 'vue'

/** Loads one record (or several) and keeps the loading and error state. */
export function useResource(loader) {
  const data = ref(null)
  const loading = ref(true)
  const error = ref('')

  async function load() {
    error.value = ''
    // Keep the old content visible while refreshing after an action.
    loading.value = data.value === null
    try {
      data.value = await loader()
    } catch (problem) {
      data.value = null
      error.value = problem.message
    } finally {
      loading.value = false
    }
  }

  load()
  return reactive({ data, loading, error, load })
}