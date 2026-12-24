<script setup>
/** Horizontal bars in plain CSS. rows: [{ label, count }]. Every bar shows its value as text. */
import { computed } from 'vue'
import EmptyState from '@/components/EmptyState.vue'

const props = defineProps({
  rows: { type: Array, required: true },
  label: { type: String, required: true },
  emptyText: { type: String, default: 'No data has been recorded yet.' },
})
const total = computed(() => props.rows.reduce((sum, row) => sum + row.count, 0))
const highest = computed(() => Math.max(...props.rows.map((row) => row.count), 1))
const share = (count) => Math.round((count / total.value) * 100)
</script>

<template>
  <EmptyState v-if="!total" title="No data" :text="emptyText" icon="chart" />
  <ul v-else class="chart" :aria-label="label">
    <li v-for="row in rows" :key="row.label" :title="`${row.label}: ${row.count} (${share(row.count)}% of ${total})`">
      <span class="name">{{ row.label }}</span>
      <span class="track" aria-hidden="true"><span class="bar" :style="{ width: `${(row.count / highest) * 100}%` }" /></span>
      <span class="value">{{ row.count }}</span>
    </li>
  </ul>
</template>

<style scoped>
.chart { display: grid; gap: 4px; }
li { display: grid; grid-template-columns: minmax(90px, 150px) minmax(0, 1fr) 28px; align-items: center; gap: 12px; padding: 3px 0; }
li:hover { background: var(--background); }
.name { font-size: 13px; line-height: 1.3; }
.track { height: 12px; border-left: 1px solid var(--border-strong); }
.bar { display: block; height: 100%; background: var(--accent); border-radius: 0 4px 4px 0; }
.value { font-size: 13px; font-weight: 600; text-align: right; }
</style>
