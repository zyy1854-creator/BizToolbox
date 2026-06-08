<template>
  <el-tooltip :content="theme.isDark ? '切换到浅色模式' : '切换到深色模式'" placement="bottom">
    <el-button :icon="theme.isDark ? Sunny : Moon" circle size="small" @click="theme.toggleTheme()" />
  </el-tooltip>
</template>

<script setup>
import { Sunny, Moon } from '@element-plus/icons-vue'
import { useThemeStore } from '../stores/theme'

const theme = useThemeStore()
</script>
