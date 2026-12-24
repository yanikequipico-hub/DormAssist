<script setup>
import { ref } from 'vue'
import AppHeader from '@/components/AppHeader.vue'
import AppSidebar from '@/components/AppSidebar.vue'

const menuOpen = ref(false)
</script>

<template>
  <a href="#main" class="skip">Skip to main content</a>
  <AppSidebar :open="menuOpen" @navigate="menuOpen = false" />
  <div v-if="menuOpen" class="overlay" @click="menuOpen = false" />
  <div class="page" @keydown.esc="menuOpen = false">
    <AppHeader :menu-open="menuOpen" @toggle-menu="menuOpen = !menuOpen" />
    <main id="main" tabindex="-1"><RouterView :key="$route.path" /></main>
  </div>
</template>

<style scoped>
.page { min-height: 100vh; margin-left: var(--sidebar-width); }
main { max-width: 1400px; padding: var(--space); outline: none; }
.overlay { position: fixed; inset: 0; z-index: 15; background: rgb(15 23 42 / 45%); }
.skip { position: fixed; top: -60px; left: 12px; z-index: 60; padding: 8px 14px; background: var(--surface); border: 1px solid var(--border-strong); border-radius: var(--radius-control); }
.skip:focus { top: 12px; }
@media (max-width: 960px) { .page { margin-left: 0; } }
@media (min-width: 961px) { .overlay { display: none; } }
</style>
