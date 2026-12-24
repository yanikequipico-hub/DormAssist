<script setup>
import EmptyState from '@/components/EmptyState.vue'
</script>

<template>
  <div class="card">
    <EmptyState title="Page not found" text="The address may be wrong, or the page may have moved." icon="search">
      <RouterLink to="/" class="button">Go to dashboard</RouterLink>
    </EmptyState>
  </div>
</template>
