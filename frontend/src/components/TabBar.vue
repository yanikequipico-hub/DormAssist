<script setup>
/** tabs: [{ value, label }]. Left and right arrow keys move between tabs. */
import { ref } from 'vue'

const props = defineProps({
  modelValue: { type: String, required: true },
  tabs: { type: Array, required: true },
  label: { type: String, required: true },
})
const emit = defineEmits(['update:modelValue'])
const element = ref(null)

function move(step) {
  const index = props.tabs.findIndex((tab) => tab.value === props.modelValue)
  const next = (index + step + props.tabs.length) % props.tabs.length
  emit('update:modelValue', props.tabs[next].value)
  element.value.children[next].focus()
}
</script>

<template>
  <div ref="element" class="tabs" role="tablist" :aria-label="label" @keydown.left.prevent="move(-1)" @keydown.right.prevent="move(1)">
    <button
      v-for="tab in tabs" :key="tab.value" type="button" role="tab" class="tab"
      :aria-selected="tab.value === modelValue" :tabindex="tab.value === modelValue ? 0 : -1"
      @click="$emit('update:modelValue', tab.value)"
    >
      {{ tab.label }}
    </button>
  </div>
</template>
