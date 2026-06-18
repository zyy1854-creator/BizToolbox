<template>
  <AppLayout>
    <div class="home-page">
      <h2>欢迎使用 {{ appName }}</h2>
      <p class="desc">企业内部工具平台，提供在线工具、软件下载和工具分享</p>
      <el-row :gutter="20" style="margin-top: 30px">
        <el-col :span="8">
          <el-card @click="$router.push('/tools')" class="nav-card">
            <el-icon :size="40" class="icon-primary"><Tools /></el-icon>
            <h3>在线工具</h3>
            <p>JSON格式化、密码生成、PDF转换等实用工具</p>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card @click="$router.push('/software')" class="nav-card">
            <el-icon :size="40" class="icon-success"><Download /></el-icon>
            <h3>软件中心</h3>
            <p>公司授权软件、专业工具、开源软件库</p>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card @click="$router.push('/shared-tools')" class="nav-card">
            <el-icon :size="40" class="icon-warning"><Share /></el-icon>
            <h3>工具分享</h3>
            <p>员工自制工具分享，管理员审核后上架</p>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </AppLayout>
</template>

<script setup>
import { computed } from 'vue'
import AppLayout from '../components/AppLayout.vue'
import { useAppConfigStore } from '../stores/appConfig'

const appConfig = useAppConfigStore()
const appName = computed(() => appConfig.appName)
</script>

<style scoped>
.home-page { max-width: 900px; margin: 0 auto; }
.home-page h2 { font-size: 24px; margin-bottom: 8px; }
.desc { color: var(--text-tertiary); font-size: 14px; }
.nav-card { cursor: pointer; text-align: center; padding: 20px; }
.nav-card h3 { margin: 16px 0 8px; }
.nav-card p { color: var(--text-tertiary); font-size: 13px; }
.icon-primary { color: var(--el-color-primary); }
.icon-success { color: var(--el-color-success); }
.icon-warning { color: var(--el-color-warning); }
</style>
