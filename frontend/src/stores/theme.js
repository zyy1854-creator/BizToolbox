import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

export const useThemeStore = defineStore('theme', () => {
  const THEME_KEY = 'biztoolbox-theme'

  // 初始化：优先 localStorage，默认深色模式
  const savedTheme = localStorage.getItem(THEME_KEY)
  const isDark = ref(savedTheme ? savedTheme === 'dark' : true)
  const isUserSet = ref(!!savedTheme)

  // 应用主题
  function applyTheme(dark) {
    document.documentElement.classList.toggle('dark', dark)
  }

  // 初始化应用
  applyTheme(isDark.value)

  // 切换主题
  function toggleTheme() {
    isDark.value = !isDark.value
    isUserSet.value = true
  }

  // 设置主题
  function setTheme(dark) {
    isDark.value = dark
    isUserSet.value = true
  }

  // 监听变化，持久化并应用
  watch(isDark, (val) => {
    if (isUserSet.value) {
      localStorage.setItem(THEME_KEY, val ? 'dark' : 'light')
    }
    applyTheme(val)
  })

  // 监听系统主题变化（仅当用户未手动设置时）
  const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
  mediaQuery.addEventListener('change', (e) => {
    if (!isUserSet.value) {
      isDark.value = e.matches
    }
  })

  return { isDark, toggleTheme, setTheme }
})
