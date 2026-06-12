<template>
  <div class="login-page">
    <div class="login-card">
      <h1>{{ appName }}</h1>
      <p class="subtitle">淘云软件/工具中心</p>

      <el-form :model="form" @submit.prevent="handleLogin" label-position="top">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" placeholder="请输入密码" show-password />
        </el-form-item>
        <el-form-item>
          <el-button native-type="submit" :loading="loading" style="width: 100%">
            登录
          </el-button>
        </el-form-item>
      </el-form>

      <el-divider>或</el-divider>

      <el-button type="primary" @click="handleDingTalkLogin" :loading="dingTalkLoading" style="width: 100%">
        钉钉登录
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useAppConfigStore } from '../stores/appConfig'
import { ElMessage } from 'element-plus'

const auth = useAuthStore()
const appConfig = useAppConfigStore()
const appName = computed(() => appConfig.appName)
const router = useRouter()
const route = useRoute()
const loading = ref(false)
const dingTalkLoading = ref(false)

const form = reactive({
  username: '',
  password: '',
})

// 获取 redirect 参数，仅允许相对路径防止开放重定向
const redirectPath = (route.query.redirect && String(route.query.redirect).startsWith('/')) ? route.query.redirect : '/'

async function handleLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    router.replace(redirectPath)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}

async function handleDingTalkLogin() {
  dingTalkLoading.value = true
  try {
    const url = await auth.getDingTalkAuthUrl()
    window.location.href = url
  } finally {
    dingTalkLoading.value = false
  }
}

if (auth.isLoggedIn) {
  router.replace(redirectPath)
}
</script>

<style scoped>
.login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--bg-page);
  transition: background-color var(--transition-base);
}

.login-card {
  width: 360px;
  padding: 40px;
  background: var(--bg-container);
  border-radius: var(--el-border-radius-base);
  box-shadow: var(--shadow-card);
  transition: all var(--transition-base);
}

.login-card h1 {
  font-size: 28px;
  margin-bottom: 8px;
  color: var(--el-color-primary);
  font-weight: 600;
  text-align: center;
}

.subtitle {
  color: var(--text-tertiary);
  margin-bottom: 24px;
  text-align: center;
}
</style>
