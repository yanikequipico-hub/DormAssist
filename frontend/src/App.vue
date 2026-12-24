<script setup>
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import ToastList from '@/components/ToastList.vue'
</script>

<template>
  <RouterView />
  <ConfirmDialog />
  <ToastList />
</template>