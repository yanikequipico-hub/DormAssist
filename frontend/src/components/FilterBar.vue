<script setup>
/**
 * Search box and select filters for a list created with useList().
 * selects: [{ key, label, options: [{ value, label }] }] where key is a filter name.
 */
import AppIcon from '@/components/AppIcon.vue'

defineProps({
  list: { type: Object, required: true },
  placeholder: { type: String, default: 'Search' },
  selects: { type: Array, default: () => [] },
})
</script>

<template>
  <div class="filters" role="search">
    <div class="search">
      <AppIcon name="search" :size="16" />
      <input v-model="list.query.search" type="search" class="input" :placeholder="placeholder" :aria-label="placeholder" />
    </div>
    <select
      v-for="select in selects" :key="select.key" v-model="list.filters[select.key]"
      class="input select" :aria-label="`Filter by ${select.label.toLowerCase()}`"
    >
      <option value="">{{ select.label }}: all</option>
      <option v-for="option in select.options" :key="option.value" :value="String(option.value)">{{ option.label }}</option>
    </select>
    <button v-if="list.isFiltered()" type="button" class="link-button small" @click="list.reset()">Clear filters</button>
  </div>
</template>

<style scoped>
.filters { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 14px 16px; border-bottom: 1px solid var(--border); }
.search { position: relative; flex: 1 1 230px; max-width: 340px; }
.search svg { position: absolute; left: 10px; top: 10px; color: var(--text-secondary); pointer-events: none; }
.search .input { padding-left: 32px; }
.select { width: auto; max-width: 210px; }
@media (max-width: 640px) {
  .search { flex-basis: 100%; max-width: none; }
  .select { flex: 1 1 40%; min-width: 0; max-width: none; }
}
</style>
