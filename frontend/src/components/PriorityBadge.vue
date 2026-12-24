<script setup>
import { computed } from 'vue'
import { PRIORITY } from '@/services/format'

const props = defineProps({ priority: { type: String, required: true } })
const level = computed(() => Object.keys(PRIORITY).indexOf(props.priority) + 1)
</script>

<template>
  <!-- The number of filled bars repeats the level, so it does not depend on colour. -->
  <span class="priority" :class="priority">
    <span class="bars" aria-hidden="true"><i v-for="bar in 4" :key="bar" :class="{ on: bar <= level }" /></span>
    {{ PRIORITY[priority] }}
  </span>
</template>

<style scoped>
.priority { display: inline-flex; align-items: center; gap: 7px; font-size: 13px; font-weight: 500; white-space: nowrap; }
.bars { display: inline-flex; align-items: flex-end; gap: 2px; color: var(--text-secondary); }
.bars i { width: 3px; border-radius: 1px; background: var(--border-strong); }
.bars i:nth-child(1) { height: 5px; }
.bars i:nth-child(2) { height: 7px; }
.bars i:nth-child(3) { height: 9px; }
.bars i:nth-child(4) { height: 11px; }
.bars i.on { background: currentColor; }
.medium .bars { color: var(--accent); }
.high .bars { color: var(--warning); }
.urgent, .urgent .bars { color: var(--danger); }
</style>
