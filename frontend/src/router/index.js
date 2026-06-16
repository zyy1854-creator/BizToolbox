import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { getToken, isTokenExpired, clearAuth } from '../utils/auth'

const routes = [
  {
    path: '/',
    component: () => import('../views/Home.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/login',
    component: () => import('../views/Login.vue'),
  },
  {
    path: '/auth/callback',
    component: () => import('../views/AuthCallback.vue'),
  },
  {
    path: '/tools',
    component: () => import('../views/Tools.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/software',
    component: () => import('../views/Software.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/shared-tools',
    component: () => import('../views/SharedTools.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/software-compliance',
    component: () => import('../views/SoftwareCompliance.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/upload-tool',
    component: () => import('../views/UploadTool.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/admin/stats',
    component: () => import('../views/admin/StatsDashboard.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/software',
    component: () => import('../views/admin/SoftwareManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/review',
    component: () => import('../views/admin/ReviewTools.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/categories',
    component: () => import('../views/admin/CategoryManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/users',
    component: () => import('../views/admin/UserManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/software-compliance',
    component: () => import('../views/admin/SoftwareComplianceManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/bank-codes',
    component: () => import('../views/admin/BankCodeManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  const token = getToken()

  // 需要认证的页面
  if (to.meta.requiresAuth) {
    // 没有 token 或 token 已过期
    if (!token || isTokenExpired(token)) {
      clearAuth()
      auth.logout()
      return next(`/login?redirect=${encodeURIComponent(to.fullPath)}`)
    }
    // 有 token 但 store 状态丢失（如页面刷新）
    if (!auth.isLoggedIn) {
      auth.initFromStorage()
    }
  }

  // 管理员权限检查
  if (to.meta.requiresAdmin && !auth.isAdmin) {
    return next('/')
  }

  next()
})

export default router
