<script setup>
/** Uses the native dialog element, which traps keyboard focus and closes with Escape. */
import { nextTick, onMounted, ref, useId, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

const props = defineProps({
  open: { type: Boolean, required: true },
  title: { type: String, required: true },
  width: { type: String, default: '520px' },
})
const emit = defineEmits(['close'])
const element = ref(null)
const titleId = useId()

async function sync() {
  await nextTick()
  if (props.open && !element.value.open) element.value.showModal()
  if (!props.open && element.value?.open) element.value.close()
}
onMounted(sync)
watch(() => props.open, sync)
</script>

<template>
  <dialog ref="element" class="dialog" :style="{ maxWidth: width }" :aria-labelledby="titleId" @cancel.prevent="emit('close')">
    <template v-if="open">
      <header class="card-header">
        <h2 :id="titleId">{{ title }}</h2>
        <button type="button" class="icon-button" aria-label="Close" @click="emit('close')">
          <AppIcon name="close" />
        </button>
      </header>
      <div class="card-body"><slot /></div>
    </template>
  </dialog>
</template>

<style scoped>
.dialog {
  width: calc(100% - 32px);
  max-height: calc(100dvh - 48px);
  padding: 0;
  border: 1px solid var(--border);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-dialog);
  color: var(--text);
}
.dialog::backdrop { background: rgb(15 23 42 / 45%); }
.dialog .card-header { position: sticky; top: 0; z-index: 1; background: var(--surface); }
</style>
