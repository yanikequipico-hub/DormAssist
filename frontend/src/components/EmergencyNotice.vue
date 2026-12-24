<script setup>
import AppIcon from '@/components/AppIcon.vue'

defineProps({ strong: Boolean })
</script>

<template>
  <div class="notice" :class="strong ? 'danger' : 'warning'" :role="strong ? 'alert' : undefined">
    <AppIcon name="alert" />
    <p>
      <strong>DormAssist is not an emergency service.</strong>
      In case of fire, gas smell, flooding near electricity or injury, leave the area and call your local
      emergency number and dormitory security first. Reports here are handled by maintenance staff, not emergency responders.
    </p>
  </div>
</template>
