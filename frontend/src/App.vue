<template>
  <router-view />
</template>

<script setup>
import { useThemeStore } from './stores/theme'

// 初始化主题（store 会在模块加载时立即应用主题）
useThemeStore()
</script>
