<script setup>
/** Vertical columns for values over time. rows: [{ label, count }], oldest first. */
import { computed } from 'vue'

const props = defineProps({ rows: { type: Array, required: true }, label: { type: String, required: true } })
const highest = computed(() => Math.max(...props.rows.map((row) => row.count), 1))
</script>

<template>
  <ul class="chart" :aria-label="label">
    <li v-for="row in rows" :key="row.label" :title="`${row.label}: ${row.count}`">
      <span class="plot">
        <span class="value">{{ row.count }}</span>
        <span class="column" aria-hidden="true" :style="{ height: `${(row.count / highest) * 130}px` }" />
      </span>
      <span class="name">{{ row.label }}</span>
    </li>
  </ul>
</template>

<style scoped>
.chart { display: flex; }
li { flex: 1; display: grid; justify-items: center; gap: 6px; }
.plot { display: flex; flex-direction: column; align-items: center; justify-content: flex-end; width: 100%; height: 156px; border-bottom: 1px solid var(--border-strong); }
.column { width: 28px; background: var(--accent); border-radius: 4px 4px 0 0; }
li:hover .column { background: var(--accent-dark); }
.value { font-size: 13px; font-weight: 600; }
.name { font-size: 12px; color: var(--text-secondary); }
</style>
