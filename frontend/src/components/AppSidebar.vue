<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { session } from '@/services/session'

defineProps({ open: Boolean })
defineEmits(['navigate'])

const MENU = {
  student: [
    { to: '/student', label: 'Dashboard', icon: 'dashboard', exact: true },
    { to: '/student/requests/new', label: 'New request', icon: 'plus', exact: true },
    { to: '/student/requests', label: 'My requests', icon: 'list' },
  ],
  technician: [
    { to: '/technician', label: 'Dashboard', icon: 'dashboard', exact: true },
    { to: '/technician/work-orders', label: 'Work orders', icon: 'wrench' },
    { to: '/technician/inspections', label: 'Inspections', icon: 'calendar' },
    { to: '/technician/history', label: 'Work history', icon: 'history' },
  ],
  administrator: [
    { to: '/admin', label: 'Dashboard', icon: 'dashboard', exact: true },
    { to: '/admin/requests', label: 'Requests', icon: 'list' },
    { to: '/admin/work-orders', label: 'Work orders', icon: 'wrench' },
    { to: '/admin/facilities', label: 'Facilities', icon: 'building' },
    { to: '/admin/preventive', label: 'Preventive maintenance', icon: 'calendar' },
    { to: '/admin/users', label: 'Users', icon: 'users' },
    { to: '/admin/categories', label: 'Categories', icon: 'tag' },
    { to: '/admin/analytics', label: 'Analytics and feedback', icon: 'chart' },
  ],
}
const items = computed(() => [
  ...(MENU[session.user?.role] || []),
  { to: '/profile', label: 'My profile', icon: 'user' },
])

function isCurrent(item, path) {
  if (item.exact) return path === item.to
  return (path === item.to || path.startsWith(`${item.to}/`)) && path !== '/student/requests/new'
}
</script>

<template>
  <aside id="sidebar" class="sidebar" :class="{ open }">
    <div class="brand">
      <img src="/favicon.svg" alt="" width="32" height="32" />
      <div><strong>DormAssist</strong><span>Better Living. Smarter Maintenance.</span></div>
    </div>
    <nav aria-label="Main navigation">
      <RouterLink
        v-for="item in items" :key="item.to" :to="item.to" class="item"
        :class="{ current: isCurrent(item, $route.path) }" :aria-current="isCurrent(item, $route.path) ? 'page' : undefined"
        @click="$emit('navigate')"
      >
        <AppIcon :name="item.icon" />{{ item.label }}
      </RouterLink>
    </nav>
  </aside>
</template>

<style scoped>
.sidebar { position: fixed; inset: 0 auto 0 0; z-index: 20; width: var(--sidebar-width); overflow-y: auto; background: var(--primary); color: #fff; }
.brand { display: flex; align-items: center; gap: 10px; height: 60px; padding: 0 16px; border-bottom: 1px solid var(--primary-light); }
.brand img { border: 1px solid #475569; border-radius: 6px; }
.brand strong { display: block; font-size: 16px; line-height: 1.2; }
.brand span { font-size: 10.5px; color: #cbd5e1; white-space: nowrap; }
nav { display: grid; gap: 2px; padding: 14px 10px; }
.item { display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: var(--radius-control); color: #cbd5e1; }
.item:hover { background: var(--primary-light); color: #fff; text-decoration: none; }
.item.current { background: var(--accent); color: #fff; font-weight: 500; }
.item:focus-visible { outline-color: #93c5fd; outline-offset: -2px; }
@media (max-width: 960px) {
  .sidebar { visibility: hidden; transform: translateX(-100%); transition: transform 0.15s, visibility 0.15s; }
  .sidebar.open { visibility: visible; transform: none; }
}
</style>
