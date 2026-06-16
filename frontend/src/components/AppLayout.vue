<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-left">
        <h2 class="app-title" @click="$router.push('/')">{{ appName }}</h2>
        <el-menu
          mode="horizontal"
          :default-active="activeMenu"
          :ellipsis="false"
          router
        >
          <el-menu-item index="/">首页</el-menu-item>
          <el-menu-item index="/tools">在线工具</el-menu-item>
          <el-menu-item index="/software">软件中心</el-menu-item>
          <el-menu-item index="/shared-tools">工具分享</el-menu-item>
          <el-menu-item index="/software-compliance">软件合规</el-menu-item>
          <el-sub-menu v-if="auth.isAdmin" index="admin">
            <template #title>后台管理</template>
            <el-menu-item index="/admin/stats">数据统计</el-menu-item>
            <el-menu-item index="/admin/software">软件管理</el-menu-item>
            <el-menu-item index="/admin/software-compliance">合规管理</el-menu-item>
            <el-menu-item index="/admin/bank-codes">联行号管理</el-menu-item>
            <el-menu-item index="/admin/review">审核管理</el-menu-item>
            <el-menu-item index="/admin/categories">分类管理</el-menu-item>
            <el-menu-item index="/admin/users">用户管理</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </div>
      <div class="header-right">
        <ThemeToggle />
        <el-avatar :src="auth.user?.avatar" :size="32" />
        <span class="username">{{ auth.user?.username }}</span>
        <el-button link @click="handleLogout">退出</el-button>
      </div>
    </el-header>
    <el-main class="app-main">
      <slot />
    </el-main>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useAppConfigStore } from '../stores/appConfig'
import ThemeToggle from './ThemeToggle.vue'

const auth = useAuthStore()
const appConfig = useAppConfigStore()
const router = useRouter()
const route = useRoute()

const appName = computed(() => appConfig.appName)

const activeMenu = computed(() => {
  const path = route.path
  if (path.startsWith('/admin')) return 'admin'
  return path
})

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  background-color: var(--bg-page);
  transition: background-color var(--transition-base);
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  background: var(--bg-container);
  border-bottom: 1px solid var(--border-light);
  box-shadow: var(--shadow-header);
  transition: all var(--transition-base);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.app-title {
  cursor: pointer;
  margin: 0;
  white-space: nowrap;
  color: var(--el-color-primary);
  font-weight: 600;
  transition: color var(--transition-fast);
}

.app-title:hover {
  color: var(--el-color-primary-light-3);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.username {
  font-size: 14px;
  color: var(--text-secondary);
  transition: color var(--transition-fast);
}

.app-main {
  background: var(--bg-page);
  min-height: calc(100vh - 60px);
  padding: 20px;
  transition: background-color var(--transition-base);
}
</style>
