<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

const props = defineProps({
  page: { type: Number, required: true },
  pageSize: { type: Number, required: true },
  count: { type: Number, required: true },
})
defineEmits(['change'])
const pages = computed(() => Math.max(1, Math.ceil(props.count / props.pageSize)))
const first = computed(() => (props.page - 1) * props.pageSize + 1)
const last = computed(() => Math.min(props.page * props.pageSize, props.count))
</script>

<template>
  <nav class="pagination" aria-label="Pagination">
    <span class="muted small">Showing {{ first }}–{{ last }} of {{ count }}</span>
    <div v-if="pages > 1" class="row">
      <button type="button" class="button compact" :disabled="page <= 1" @click="$emit('change', page - 1)">
        <AppIcon name="left" :size="14" />Previous
      </button>
      <span class="small">Page {{ page }} of {{ pages }}</span>
      <button type="button" class="button compact" :disabled="page >= pages" @click="$emit('change', page + 1)">
        Next<AppIcon name="right" :size="14" />
      </button>
    </div>
  </nav>
</template>

<style scoped>
.pagination { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; min-height: 50px; padding: 9px 16px; border-top: 1px solid var(--border); }
</style>
