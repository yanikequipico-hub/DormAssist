import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { notifyError } from '@/services/notifications'
import { handleExpiredSession, HOME_BY_ROLE, restoreSession, session } from '@/services/session'

const student = { role: 'student' }
const technician = { role: 'technician' }
const administrator = { role: 'administrator' }

const routes = [
  { path: '/', redirect: () => HOME_BY_ROLE[session.user?.role] || '/login' },
  {
    path: '/',
    component: AuthLayout,
    meta: { public: true },
    children: [
      { path: 'login', meta: { title: 'Sign in' }, component: () => import('@/views/auth/LoginView.vue') },
      { path: 'register', meta: { title: 'Create account' }, component: () => import('@/views/auth/RegisterView.vue') },
    ],
  },
  {
    path: '/',
    component: AppLayout,
    children: [
      { path: 'student', meta: { ...student, title: 'Dashboard' }, component: () => import('@/views/student/StudentDashboard.vue') },
      { path: 'student/requests', meta: { ...student, title: 'My requests' }, component: () => import('@/views/student/MyRequests.vue') },
      { path: 'student/requests/new', meta: { ...student, title: 'New request' }, component: () => import('@/views/student/RequestForm.vue') },
      { path: 'student/requests/:id(\\d+)', meta: { ...student, title: 'Request details' }, component: () => import('@/views/shared/RequestDetails.vue') },
      { path: 'student/requests/:id(\\d+)/edit', meta: { ...student, title: 'Edit request' }, component: () => import('@/views/student/RequestForm.vue') },
      { path: 'student/requests/:id(\\d+)/verify', meta: { ...student, title: 'Verify repair' }, component: () => import('@/views/student/VerifyRepair.vue') },

      { path: 'technician', meta: { ...technician, title: 'Dashboard' }, component: () => import('@/views/technician/TechnicianDashboard.vue') },
      { path: 'technician/work-orders', meta: { ...technician, title: 'Work orders' }, component: () => import('@/views/technician/WorkOrders.vue') },
      { path: 'technician/work-orders/:id(\\d+)', meta: { ...technician, title: 'Work order details' }, component: () => import('@/views/technician/WorkOrderDetails.vue') },
      { path: 'technician/inspections', meta: { ...technician, title: 'Inspections' }, component: () => import('@/views/technician/InspectionList.vue') },
      { path: 'technician/history', meta: { ...technician, title: 'Work history' }, component: () => import('@/views/technician/WorkHistory.vue') },

      { path: 'admin', meta: { ...administrator, title: 'Dashboard' }, component: () => import('@/views/admin/AdminDashboard.vue') },
      { path: 'admin/requests', meta: { ...administrator, title: 'Requests' }, component: () => import('@/views/admin/RequestManagement.vue') },
      { path: 'admin/requests/:id(\\d+)', meta: { ...administrator, title: 'Request details' }, component: () => import('@/views/shared/RequestDetails.vue') },
      { path: 'admin/work-orders', meta: { ...administrator, title: 'Work orders' }, component: () => import('@/views/admin/WorkOrderManagement.vue') },
      { path: 'admin/facilities', meta: { ...administrator, title: 'Facilities' }, component: () => import('@/views/admin/FacilityManagement.vue') },
      { path: 'admin/preventive', meta: { ...administrator, title: 'Preventive maintenance' }, component: () => import('@/views/admin/PreventiveManagement.vue') },
      { path: 'admin/users', meta: { ...administrator, title: 'Users' }, component: () => import('@/views/admin/UserManagement.vue') },
      { path: 'admin/categories', meta: { ...administrator, title: 'Categories' }, component: () => import('@/views/admin/CategoryManagement.vue') },
      { path: 'admin/analytics', meta: { ...administrator, title: 'Analytics and feedback' }, component: () => import('@/views/admin/AnalyticsFeedback.vue') },

      { path: 'profile', meta: { title: 'My profile' }, component: () => import('@/views/shared/ProfileView.vue') },
      { path: ':path(.*)*', meta: { title: 'Page not found' }, component: () => import('@/views/shared/NotFound.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: (to, from, saved) => saved || (to.path === from.path ? undefined : { top: 0 }),
})

/** Guards keep people in their own workspace. The backend enforces the real permissions. */
router.beforeEach(async (to) => {
  await restoreSession()
  const home = HOME_BY_ROLE[session.user?.role]
  if (to.meta.public) return home || true
  if (!home) return { path: '/login', query: to.path === '/' ? {} : { next: to.fullPath } }
  if (to.meta.role && to.meta.role !== session.user.role) return home
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · DormAssist` : 'DormAssist'
})

handleExpiredSession(() => {
  notifyError('Your session has ended. Please sign in again.')
  router.push({ path: '/login', query: { next: router.currentRoute.value.fullPath } })
})

export default router
