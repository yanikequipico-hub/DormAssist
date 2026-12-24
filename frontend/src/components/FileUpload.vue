<script setup>
/** Select JPEG or PNG photos. v-model holds an array of File objects. The backend validates them again. */
import { onBeforeUnmount, ref, useId, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { formatSize } from '@/services/format'

const props = defineProps({
  modelValue: { type: Array, required: true },
  max: { type: Number, default: 5 },
  label: { type: String, default: 'Photos' },
})
const emit = defineEmits(['update:modelValue'])
const id = useId()
const error = ref('')
const previews = ref([])
const MAX_SIZE = 5 * 1024 * 1024

function clearPreviews() {
  previews.value.forEach((url) => URL.revokeObjectURL(url))
}
watch(() => [...props.modelValue], (files) => {
  clearPreviews()
  previews.value = files.map((file) => URL.createObjectURL(file))
})
onBeforeUnmount(clearPreviews)

function addFiles(event) {
  error.value = ''
  const accepted = []
  for (const file of event.target.files) {
    if (!['image/jpeg', 'image/png'].includes(file.type)) error.value = `${file.name} is not a JPEG or PNG photo.`
    else if (file.size > MAX_SIZE) error.value = `${file.name} is larger than 5 MB.`
    else accepted.push(file)
  }
  const files = [...props.modelValue, ...accepted]
  if (files.length > props.max) error.value = `You can add up to ${props.max} photo(s).`
  emit('update:modelValue', files.slice(0, props.max))
  event.target.value = ''
}

function remove(index) {
  emit('update:modelValue', props.modelValue.filter((_, position) => position !== index))
}
</script>

<template>
  <div class="upload">
    <label :for="id" class="drop">
      <AppIcon name="image" :size="20" />
      <span><strong>{{ label }}</strong><br /><span class="muted small">JPEG or PNG, up to 5 MB each, at most {{ max }}</span></span>
      <span class="button compact" aria-hidden="true">Choose files</span>
    </label>
    <input
      :id="id" type="file" class="sr-only" accept="image/jpeg,image/png" multiple
      :disabled="modelValue.length >= max" :aria-describedby="error ? `${id}-error` : undefined" @change="addFiles"
    />
    <p v-if="error" :id="`${id}-error`" class="error" role="alert">{{ error }}</p>
    <ul v-if="modelValue.length" class="files">
      <li v-for="(file, index) in modelValue" :key="`${file.name}-${index}`">
        <img :src="previews[index]" alt="" />
        <span class="name">{{ file.name }}<br /><span class="muted small">{{ formatSize(file.size) }}</span></span>
        <button type="button" class="icon-button" :aria-label="`Remove ${file.name}`" @click="remove(index)">
          <AppIcon name="close" :size="16" />
        </button>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.upload { display: grid; gap: 8px; }
.drop { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 12px; padding: 12px 14px; border: 1px dashed var(--border-strong); border-radius: var(--radius-control); cursor: pointer; }
.drop:hover { background: var(--background); }
.upload:has(input:focus-visible) .drop { outline: 2px solid var(--accent); outline-offset: 2px; }
.drop strong { font-weight: 500; }
.files { display: grid; gap: 6px; }
.files li { display: grid; grid-template-columns: 44px minmax(0, 1fr) auto; align-items: center; gap: 10px; padding: 6px; border: 1px solid var(--border); border-radius: var(--radius-control); }
.files img { width: 44px; height: 44px; object-fit: cover; border-radius: 4px; }
.name { overflow: hidden; text-overflow: ellipsis; line-height: 1.35; }
.error { font-size: 12px; color: var(--danger); }
</style>
