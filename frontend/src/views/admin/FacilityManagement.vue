<script setup>
/** Buildings → Rooms → Equipment. Opening a record moves to the next tab with a filter applied. */
import { ref } from 'vue'
import PageHeader from '@/components/PageHeader.vue'
import TabBar from '@/components/TabBar.vue'
import BuildingsTab from '@/views/admin/facilities/BuildingsTab.vue'
import EquipmentTab from '@/views/admin/facilities/EquipmentTab.vue'
import RoomsTab from '@/views/admin/facilities/RoomsTab.vue'

const TABS = [
  { value: 'buildings', label: 'Buildings' },
  { value: 'rooms', label: 'Rooms' },
  { value: 'equipment', label: 'Equipment' },
]
const tab = ref('buildings')
const building = ref('')
const search = ref('')

function openTab(value) {
  building.value = ''
  search.value = ''
  tab.value = value
}
function openRooms(item) {
  building.value = String(item.building_id)
  tab.value = 'rooms'
}
function openEquipment(room) {
  building.value = String(room.building_id)
  search.value = room.room_number
  tab.value = 'equipment'
}
</script>

<template>
  <div class="stack">
    <PageHeader title="Facilities" subtitle="Buildings, rooms and registered equipment." />
    <TabBar :model-value="tab" :tabs="TABS" label="Facility type" @update:model-value="openTab" />
    <BuildingsTab v-if="tab === 'buildings'" @open="openRooms" />
    <RoomsTab v-else-if="tab === 'rooms'" :building="building" @open="openEquipment" />
    <EquipmentTab v-else :building="building" :search="search" />
  </div>
</template>
