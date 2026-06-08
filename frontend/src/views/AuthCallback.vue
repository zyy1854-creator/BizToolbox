<template>
  <div class="callback-page">
    <el-result icon="success" title="登录成功" sub-title="正在跳转...">
      <template #extra>
        <el-button type="primary" size="small" @click="$router.push('/')">进入平台</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

onMounted(async () => {
  const code = route.query.code
  const state = route.query.state
  if (!code) {
    ElMessage.error('缺少登录授权码')
    router.replace('/login')
    return
  }

  // 验证 state 参数（CSRF 防护）
  const savedState = sessionStorage.getItem('dingtalk_oauth_state')
  if (!state || state !== savedState) {
    ElMessage.error('授权验证失败，请重新登录')
    sessionStorage.removeItem('dingtalk_oauth_state')
    router.replace('/login')
    return
  }
  sessionStorage.removeItem('dingtalk_oauth_state')

  try {
    await auth.loginWithDingTalk(code, state)
    router.replace('/')
  } catch (e) {
    ElMessage.error('钉钉登录失败: ' + (e.response?.data?.detail || e.message))
    router.replace('/login')
  }
})
</script>

<style scoped>
.callback-page { display: flex; align-items: center; justify-content: center; min-height: 100vh; }
</style>
