<script setup>
import { computed } from 'vue'
import { formatDateTime, REQUEST_STATUS, ROLE } from '@/services/format'

const props = defineProps({ history: { type: Array, required: true } })
const newestFirst = computed(() => [...props.history].reverse())
</script>

<template>
  <ol class="timeline">
    <li v-for="entry in newestFirst" :key="entry.history_id">
      <strong>{{ entry.old_status === entry.new_status ? 'Note' : REQUEST_STATUS[entry.new_status] }}</strong>
      <p v-if="entry.remarks" class="pre-line">{{ entry.remarks }}</p>
      <p class="muted small">{{ entry.changed_by.full_name }} ({{ ROLE[entry.changed_by.role] }}) · {{ formatDateTime(entry.changed_at) }}</p>
    </li>
  </ol>
</template>

<style scoped>
li { position: relative; padding: 0 0 18px 22px; }
li:last-child { padding-bottom: 0; }
li::before { content: ''; position: absolute; left: 2px; top: 6px; width: 9px; height: 9px; border-radius: 50%; background: var(--border-strong); }
li:first-child::before { background: var(--accent); }
li:not(:last-child)::after { content: ''; position: absolute; left: 6px; top: 19px; bottom: -3px; width: 1px; background: var(--border); }
strong { font-weight: 600; }
</style>
