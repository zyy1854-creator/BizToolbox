<template>
  <router-view />
</template>

<script setup>
import { useThemeStore } from './stores/theme'
import { useAppConfigStore } from './stores/appConfig'

// 初始化主题（store 会在模块加载时立即应用主题）
useThemeStore()

// 加载应用配置
const appConfig = useAppConfigStore()
appConfig.loadConfig()
</script>
