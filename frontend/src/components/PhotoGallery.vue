<script setup>
/** Loads private photos with the access token and shows them as thumbnails. */
import { onBeforeUnmount, reactive, ref, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import BaseDialog from '@/components/BaseDialog.vue'
import { api } from '@/services/api'
import { formatDateTime } from '@/services/format'

const props = defineProps({
  photos: { type: Array, required: true },
  removable: { type: Boolean, default: false },
})
defineEmits(['remove'])
const urls = reactive({})
const failed = reactive({})
const opened = ref(null)
let mounted = true

watch(() => props.photos, (photos) => {
  for (const { attachment_id: id } of photos) {
    if (urls[id]) continue
    failed[id] = false
    api.blob(`/attachments/${id}/`)
      .then((blob) => { if (mounted) urls[id] = URL.createObjectURL(blob) })
      .catch(() => { failed[id] = true })
  }
}, { immediate: true })

onBeforeUnmount(() => {
  mounted = false
  Object.values(urls).forEach((url) => URL.revokeObjectURL(url))
})
</script>

<template>
  <ul class="gallery">
    <li v-for="photo in photos" :key="photo.attachment_id">
      <button v-if="urls[photo.attachment_id]" type="button" class="thumb" :aria-label="`Open photo ${photo.file_name}`" @click="opened = photo">
        <img :src="urls[photo.attachment_id]" :alt="photo.file_name" />
      </button>
      <span v-else class="thumb placeholder muted small">{{ failed[photo.attachment_id] ? 'Unavailable' : 'Loading…' }}</span>
      <button v-if="removable" type="button" class="remove" :aria-label="`Delete photo ${photo.file_name}`" @click="$emit('remove', photo)">
        <AppIcon name="close" :size="14" />
      </button>
    </li>
  </ul>
  <BaseDialog :open="Boolean(opened)" :title="opened?.file_name || 'Photo'" width="860px" @close="opened = null">
    <figure class="full">
      <img :src="urls[opened.attachment_id]" :alt="opened.file_name" />
      <figcaption class="muted small">Added by {{ opened.uploaded_by }}, {{ formatDateTime(opened.uploaded_at) }}</figcaption>
    </figure>
  </BaseDialog>
</template>

<style scoped>
.gallery { display: flex; flex-wrap: wrap; gap: 10px; }
.gallery li { position: relative; }
.thumb { display: grid; place-items: center; width: 104px; height: 78px; padding: 0; overflow: hidden; background: var(--neutral-soft); border: 1px solid var(--border); border-radius: var(--radius-control); }
button.thumb { cursor: zoom-in; }
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.remove { position: absolute; top: 4px; right: 4px; display: grid; padding: 4px; background: var(--surface); border: 1px solid var(--border-strong); border-radius: 4px; cursor: pointer; }
.full { display: grid; gap: 8px; }
.full img { max-width: 100%; max-height: 65vh; margin: 0 auto; }
</style>
