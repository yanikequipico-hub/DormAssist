<script setup>
/**
 * Table for a list created with useList().
 * columns: [{ key, label, sort: 'field_name' (optional) }]
 * Each cell can be replaced with a slot named "cell-<key>".
 */
import AppIcon from '@/components/AppIcon.vue'
import EmptyState from '@/components/EmptyState.vue'
import LoadingState from '@/components/LoadingState.vue'
import PaginationBar from '@/components/PaginationBar.vue'

const props = defineProps({
  list: { type: Object, required: true },
  columns: { type: Array, required: true },
  rowKey: { type: String, required: true },
  caption: { type: String, required: true },
  emptyTitle: { type: String, default: 'Nothing here yet' },
  emptyText: { type: String, default: '' },
})

function sortState(column) {
  if (props.list.query.ordering === column.sort) return 'ascending'
  if (props.list.query.ordering === `-${column.sort}`) return 'descending'
  return 'none'
}
</script>

<template>
  <div class="card">
    <slot name="toolbar" />
    <div v-if="list.error" role="alert">
      <EmptyState title="The list could not be loaded" :text="list.error" icon="alert">
        <button type="button" class="button" @click="list.load()">Try again</button>
      </EmptyState>
    </div>
    <LoadingState v-else-if="list.loading && !list.rows.length" />
    <EmptyState v-else-if="!list.rows.length && list.isFiltered()" title="No matching records" text="Try a different search or clear the filters." icon="search">
      <button type="button" class="button" @click="list.reset()">Clear filters</button>
    </EmptyState>
    <EmptyState v-else-if="!list.rows.length" :title="emptyTitle" :text="emptyText"><slot name="empty" /></EmptyState>
    <template v-else>
      <div class="scroll" :class="{ busy: list.loading }" :aria-busy="list.loading">
        <table>
          <caption class="sr-only">{{ caption }}</caption>
          <thead>
            <tr>
              <th v-for="column in columns" :key="column.key" scope="col" :aria-sort="column.sort ? sortState(column) : undefined">
                <button v-if="column.sort" type="button" class="sort" @click="list.sortBy(column.sort)">
                  {{ column.label }}
                  <AppIcon v-if="sortState(column) !== 'none'" :name="sortState(column) === 'ascending' ? 'up' : 'down'" :size="12" />
                </button>
                <template v-else-if="column.key === 'actions'"><span class="sr-only">{{ column.label }}</span></template>
                <template v-else>{{ column.label }}</template>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in list.rows" :key="row[rowKey]">
              <td v-for="column in columns" :key="column.key" :data-label="column.label" :class="{ actions: column.key === 'actions' }">
                <slot :name="`cell-${column.key}`" :row="row">{{ row[column.key] || '–' }}</slot>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginationBar :page="list.query.page" :page-size="list.pageSize" :count="list.count" @change="list.query.page = $event" />
    </template>
  </div>
</template>

<style scoped>
.scroll { overflow-x: auto; }
.busy { opacity: 0.6; }
table { width: 100%; border-collapse: collapse; }
th {
  padding: 9px 16px; background: var(--background); border-bottom: 1px solid var(--border);
  font-size: 12px; font-weight: 600; color: var(--text-secondary); text-align: left; white-space: nowrap;
}
.sort { display: inline-flex; align-items: center; gap: 4px; padding: 0; background: none; border: 0; font-weight: inherit; cursor: pointer; }
.sort:hover { color: var(--text); }
td { padding: 11px 16px; border-bottom: 1px solid var(--border); vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover { background: var(--background); }
.actions { text-align: right; white-space: nowrap; }
.actions :deep(.button + .button) { margin-left: 6px; }

/* Small screens: every row becomes a labelled block. */
@media (max-width: 760px) {
  thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  table, tbody, tr, td { display: block; }
  tr { padding: 12px 16px; border-bottom: 1px solid var(--border); }
  tbody tr:last-child { border-bottom: 0; }
  td { display: grid; grid-template-columns: 110px minmax(0, 1fr); gap: 10px; padding: 4px 0; border: 0; }
  td::before { content: attr(data-label); font-size: 12px; color: var(--text-secondary); }
  td > :deep(*) { justify-self: start; }
  td.actions { display: flex; flex-wrap: wrap; gap: 6px; padding-top: 8px; }
  td.actions::before { display: none; }
  .actions :deep(.button + .button) { margin-left: 0; }
}
</style>
