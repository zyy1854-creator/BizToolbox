import { defineStore } from 'pinia'
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { authAPI } from '../api'
import { getToken, setToken, removeToken, getUser, setUser, removeUser } from '../utils/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(getToken())
  const user = ref(getUser())
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.is_admin ?? false)

  // 监听 401 事件，同步清除 store 状态
  function handleAuthLogout() {
    token.value = null
    user.value = null
  }

  // 在组件中使用时注册/注销事件监听
  if (typeof window !== 'undefined') {
    window.addEventListener('auth:logout', handleAuthLogout)
  }

  async function login(username, password) {
    const { data } = await authAPI.login(username, password)
    token.value = data.token
    user.value = data.user
    setToken(data.token)
    setUser(data.user)
  }

  async function loginWithDingTalk(code, state) {
    const { data } = await authAPI.callback(code, state)
    token.value = data.token
    user.value = data.user
    setToken(data.token)
    setUser(data.user)
  }

  async function fetchUser() {
    try {
      const { data } = await authAPI.getMe()
      user.value = data
      setUser(data)
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    removeToken()
    removeUser()
  }

  // 从 localStorage 恢复状态（用于页面刷新后恢复）
  function initFromStorage() {
    const storedToken = getToken()
    const storedUser = getUser()
    if (storedToken && storedUser) {
      token.value = storedToken
      user.value = storedUser
    }
  }

  async function getDingTalkAuthUrl() {
    const { data } = await authAPI.getAuthUrl()
    // 保存 state 到 sessionStorage，回调时验证
    if (data.state) {
      sessionStorage.setItem('dingtalk_oauth_state', data.state)
    }
    return data.auth_url
  }

  return { token, user, isLoggedIn, isAdmin, login, loginWithDingTalk, fetchUser, logout, initFromStorage, getDingTalkAuthUrl }
})
