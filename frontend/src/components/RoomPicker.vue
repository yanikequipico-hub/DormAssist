<script setup>
/** Two dependent selects: building, then room. v-model holds the room id (or ''). */
import { onMounted, ref, watch } from 'vue'
import FormField from '@/components/FormField.vue'
import { api } from '@/services/api'
import { notifyError } from '@/services/notifications'

const props = defineProps({
  modelValue: { type: [Number, String], default: '' },
  // The room currently saved on the record, used to preselect its building.
  current: { type: Object, default: null },
  error: { type: String, default: '' },
  required: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue'])

const buildings = ref([])
const rooms = ref([])
const buildingId = ref(props.current?.building_id ?? '')
const loadingRooms = ref(false)

async function loadRooms() {
  rooms.value = []
  const requested = buildingId.value
  if (!requested) return
  loadingRooms.value = true
  try {
    const result = await api.all('/rooms/', { building: requested })
    if (requested === buildingId.value) rooms.value = result
  } catch (error) {
    notifyError(error)
  } finally {
    loadingRooms.value = false
  }
}

onMounted(async () => {
  loadRooms()
  try {
    buildings.value = await api.all('/buildings/')
  } catch (error) {
    notifyError(error)
  }
})
watch(() => props.current, (room) => {
  buildingId.value = room?.building_id ?? ''
  loadRooms()
})

function changeBuilding() {
  emit('update:modelValue', '')
  loadRooms()
}
</script>

<template>
  <FormField label="Building" :required="required" v-slot="field">
    <select v-bind="field" v-model="buildingId" class="input" @change="changeBuilding">
      <option value="">{{ required ? 'Select a building' : 'Not set' }}</option>
      <option v-for="building in buildings" :key="building.building_id" :value="building.building_id">
        {{ building.building_name }}
      </option>
    </select>
  </FormField>
  <FormField label="Room" :required="required" :error="error" v-slot="field">
    <select
      v-bind="field" :value="modelValue ?? ''" class="input" :disabled="!buildingId || loadingRooms"
      @change="emit('update:modelValue', $event.target.value ? Number($event.target.value) : '')"
    >
      <option value="">{{ loadingRooms ? 'Loading rooms…' : buildingId ? 'Select a room' : 'Select a building first' }}</option>
      <option v-for="room in rooms" :key="room.room_id" :value="room.room_id">
        {{ room.room_number }}{{ room.description ? ` – ${room.description}` : '' }}
      </option>
    </select>
  </FormField>
</template>
