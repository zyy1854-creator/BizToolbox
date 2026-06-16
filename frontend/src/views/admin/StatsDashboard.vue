<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>数据统计</h2>
        <div class="filter-bar">
          <el-radio-group v-model="quickRange" size="small" @change="onQuickRangeChange">
            <el-radio-button value="">全部</el-radio-button>
            <el-radio-button value="today">今日</el-radio-button>
            <el-radio-button value="week">本周</el-radio-button>
            <el-radio-button value="month">本月</el-radio-button>
            <el-radio-button value="year">今年</el-radio-button>
          </el-radio-group>
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            size="small"
            value-format="YYYY-MM-DD"
            :clearable="true"
            @change="onDateRangeChange"
          />
          <el-button size="small" type="primary" :loading="loading" @click="fetchData">查询</el-button>
        </div>
      </div>

      <!-- 概览卡片 -->
      <div class="overview-cards">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" :size="32" color="var(--el-color-primary)"><Operation /></el-icon>
            <div>
              <div class="stat-value">{{ data.online_tools.total_usage }}</div>
              <div class="stat-label">在线工具使用</div>
            </div>
          </div>
          <div class="stat-sub">共 {{ data.online_tools.total }} 个工具</div>
        </el-card>

        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" :size="32" color="var(--el-color-success)"><Download /></el-icon>
            <div>
              <div class="stat-value">{{ data.software.total_downloads }}</div>
              <div class="stat-label">软件下载</div>
            </div>
          </div>
          <div class="stat-sub">共 {{ data.software.total }} 个软件</div>
        </el-card>

        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" :size="32" color="var(--el-color-warning)"><Share /></el-icon>
            <div>
              <div class="stat-value">{{ data.shared_tools.total_downloads }}</div>
              <div class="stat-label">共享工具下载</div>
            </div>
          </div>
          <div class="stat-sub">已审核 {{ data.shared_tools.total_approved }} · 待审核 {{ data.shared_tools.total_pending }}</div>
        </el-card>

        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" :size="32" color="var(--el-color-danger)"><User /></el-icon>
            <div>
              <div class="stat-value">{{ data.users.total }}</div>
              <div class="stat-label">注册用户</div>
            </div>
          </div>
          <div class="stat-sub">活跃 {{ data.users.active }} · 管理员 {{ data.users.admins }}</div>
        </el-card>
      </div>

      <!-- 近期活跃 -->
      <el-card shadow="hover" class="activity-card">
        <template #header><span class="card-title">近期活跃</span></template>
        <div class="activity-bar">
          <div class="activity-item">
            <span class="activity-num">{{ data.recent_activity.today }}</span>
            <span class="activity-label">今日</span>
          </div>
          <div class="activity-item">
            <span class="activity-num">{{ data.recent_activity.this_week }}</span>
            <span class="activity-label">本周</span>
          </div>
          <div class="activity-item">
            <span class="activity-num">{{ data.recent_activity.this_month }}</span>
            <span class="activity-label">本月</span>
          </div>
          <div class="activity-item">
            <span class="activity-num">{{ data.recent_activity.this_year }}</span>
            <span class="activity-label">今年</span>
          </div>
        </div>
      </el-card>

      <!-- 排行表格区域 -->
      <div class="rank-section">
        <el-card shadow="hover" class="rank-card">
          <template #header><span class="card-title">在线工具使用排行</span></template>
          <el-table :data="data.online_tools.by_type" stripe size="small" max-height="400">
            <el-table-column type="index" width="50" label="#" />
            <el-table-column prop="name" label="工具名称" min-width="120" />
            <el-table-column label="类型" width="100">
              <template #default="{ row }">
                <el-tag :type="row.type === 'frontend' ? '' : 'success'" size="small">
                  {{ row.type === 'frontend' ? '前端' : '转换' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="usage_count" label="使用次数" width="100" sortable />
          </el-table>
        </el-card>

        <div class="rank-right">
          <el-card shadow="hover" class="rank-card">
            <template #header><span class="card-title">软件下载排行</span></template>
            <el-table :data="data.software.top_downloaded" stripe size="small" max-height="180">
              <el-table-column type="index" width="50" label="#" />
              <el-table-column prop="name" label="软件名称" min-width="120" />
              <el-table-column prop="category" label="分类" width="100" />
              <el-table-column prop="download_count" label="下载次数" width="100" sortable />
            </el-table>
          </el-card>

          <el-card shadow="hover" class="rank-card">
            <template #header><span class="card-title">共享工具下载排行</span></template>
            <el-table :data="data.shared_tools.top_downloaded" stripe size="small" max-height="180">
              <el-table-column type="index" width="50" label="#" />
              <el-table-column prop="name" label="工具名称" min-width="120" />
              <el-table-column prop="download_count" label="下载次数" width="100" sortable />
            </el-table>
          </el-card>
        </div>
      </div>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { statsAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'
import { Operation, Download, Share, User } from '@element-plus/icons-vue'

const loading = ref(false)
const quickRange = ref('')
const dateRange = ref(null)

// 默认空数据结构
const data = ref({
  online_tools: { total: 0, total_usage: 0, by_type: [] },
  software: { total: 0, total_downloads: 0, top_downloaded: [] },
  shared_tools: { total_approved: 0, total_pending: 0, total_downloads: 0, top_downloaded: [] },
  users: { total: 0, active: 0, admins: 0 },
  recent_activity: { today: 0, this_week: 0, this_month: 0, this_year: 0 },
})

onMounted(() => {
  fetchData()
})

async function fetchData() {
  loading.value = true
  try {
    const params = {}
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const { data: result } = await statsAPI.getOverview(params)
    data.value = result
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载统计数据失败')
  } finally {
    loading.value = false
  }
}

function onQuickRangeChange(val) {
  dateRange.value = null
  const now = new Date()
  const today = formatDate(now)

  if (val === '') {
    // 全部：不设日期范围
    dateRange.value = null
  } else if (val === 'today') {
    dateRange.value = [today, today]
  } else if (val === 'week') {
    const weekStart = new Date(now)
    weekStart.setDate(now.getDate() - now.getDay() + 1) // 周一
    dateRange.value = [formatDate(weekStart), today]
  } else if (val === 'month') {
    const monthStart = new Date(now.getFullYear(), now.getMonth(), 1)
    dateRange.value = [formatDate(monthStart), today]
  } else if (val === 'year') {
    const yearStart = new Date(now.getFullYear(), 0, 1)
    dateRange.value = [formatDate(yearStart), today]
  }
  fetchData()
}

function onDateRangeChange(val) {
  if (val) {
    quickRange.value = '' // 自定义日期时清除快捷选项
  }
}

function formatDate(d) {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}
</script>

<style scoped>
.admin-page h2 { margin-bottom: 0; }
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}
.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

/* 概览卡片 */
.overview-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}
.stat-card {
  text-align: center;
}
.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
}
.stat-icon {
  flex-shrink: 0;
}
.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}
.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 2px;
}
.stat-sub {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-tertiary);
  border-top: 1px solid var(--border-light);
  padding-top: 8px;
}

/* 近期活跃 */
.activity-card { margin-bottom: 20px; }
.card-title { font-weight: 600; }
.activity-bar {
  display: flex;
  justify-content: space-around;
  text-align: center;
}
.activity-item { display: flex; flex-direction: column; align-items: center; }
.activity-num { font-size: 24px; font-weight: 700; color: var(--el-color-primary); }
.activity-label { font-size: 12px; color: var(--text-secondary); margin-top: 4px; }

/* 排行区域 */
.rank-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
.rank-right {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.rank-card { height: 100%; }

/* 响应式 */
@media (max-width: 1024px) {
  .overview-cards { grid-template-columns: repeat(2, 1fr); }
  .rank-section { grid-template-columns: 1fr; }
}
@media (max-width: 600px) {
  .overview-cards { grid-template-columns: 1fr; }
}
</style>
