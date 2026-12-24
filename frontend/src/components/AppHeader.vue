<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import { ROLE } from '@/services/format'
import { logout, session } from '@/services/session'

defineProps({ menuOpen: Boolean })
defineEmits(['toggle-menu'])
const router = useRouter()
const initials = computed(() =>
  (session.user?.full_name || '').split(/\s+/).map((part) => part[0]).slice(0, 2).join('').toUpperCase(),
)

async function signOut() {
  await logout()
  router.push('/login')
}
</script>

<template>
  <header class="header">
    <button type="button" class="icon-button menu" aria-label="Toggle navigation" aria-controls="sidebar" :aria-expanded="menuOpen" @click="$emit('toggle-menu')">
      <AppIcon name="menu" :size="20" />
    </button>
    <span class="workspace">{{ ROLE[session.user?.role] }} workspace</span>
    <div class="account">
      <RouterLink to="/profile" class="user">
        <span class="avatar" aria-hidden="true">{{ initials }}</span>
        <span class="name">{{ session.user?.full_name }}</span>
      </RouterLink>
      <button type="button" class="button compact" @click="signOut"><AppIcon name="logout" :size="15" />Log out</button>
    </div>
  </header>
</template>

<style scoped>
.header { position: sticky; top: 0; z-index: 10; display: flex; align-items: center; gap: 12px; height: 60px; padding: 0 var(--space); background: var(--surface); border-bottom: 1px solid var(--border); }
.menu { display: none; }
.workspace { font-size: 13px; color: var(--text-secondary); white-space: nowrap; }
.account { display: flex; align-items: center; gap: 14px; margin-left: auto; min-width: 0; }
.user { display: flex; align-items: center; gap: 8px; min-width: 0; color: var(--text); font-weight: 500; }
.name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.avatar { display: grid; place-items: center; flex: none; width: 32px; height: 32px; border-radius: 50%; background: var(--neutral-soft); border: 1px solid var(--border); font-size: 12px; font-weight: 600; }
@media (max-width: 960px) { .menu { display: inline-flex; } }
@media (max-width: 640px) { .name { display: none; } }
</style>
