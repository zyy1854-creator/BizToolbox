<template>
  <AppLayout>
    <div class="shared-page">
      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <el-tab-pane label="工具市场" name="market">
          <div class="page-header">
            <h2>工具分享</h2>
            <el-button type="primary" size="small" @click="$router.push('/upload-tool')">上传工具</el-button>
          </div>
          <el-table :data="marketList" stripe v-loading="marketLoading">
            <el-table-column prop="name" label="名称" min-width="150" />
            <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
            <el-table-column prop="category" label="分类" width="100" />
            <el-table-column prop="os_type" label="系统" width="90" />
            <el-table-column label="文件大小" width="100">
              <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="160">
              <template #default="{ row }">
                <el-button type="primary" size="small" @click="download(row)" :loading="row._loading">下载</el-button>
                <el-popconfirm
                  v-if="isAdmin"
                  title="确定删除此工具？"
                  @confirm="handleDeleteFromMarket(row.id)"
                >
                  <template #reference>
                    <el-button size="small" type="danger">删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!marketLoading && marketList.length === 0" description="暂无工具" />
        </el-tab-pane>

        <el-tab-pane label="我的上传" name="my">
          <div class="page-header">
            <h2>我的上传</h2>
            <el-button type="primary" size="small" @click="$router.push('/upload-tool')">上传新工具</el-button>
          </div>
          <el-table :data="myList" stripe v-loading="myLoading">
            <el-table-column prop="name" label="名称" min-width="150" />
            <el-table-column prop="category" label="分类" width="100" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="statusMap[row.status].type" size="small">
                  {{ statusMap[row.status].label }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="驳回原因" min-width="150">
              <template #default="{ row }">
                <span v-if="row.status === 'rejected'" class="reject-reason">
                  {{ row.reject_reason || '无' }}
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="文件大小" width="100">
              <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
            </el-table-column>
            <el-table-column label="上传时间" width="160">
              <template #default="{ row }">
                {{ new Date(row.created_at).toLocaleString() }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100">
              <template #default="{ row }">
                <el-popconfirm
                  v-if="canDelete(row)"
                  title="确定删除此工具？"
                  @confirm="handleDelete(row.id)"
                >
                  <template #reference>
                    <el-button size="small" type="danger">删除</el-button>
                  </template>
                </el-popconfirm>
                <span v-else class="hint-text">已通过</span>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!myLoading && myList.length === 0" description="暂无上传记录" />
        </el-tab-pane>
      </el-tabs>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { sharedToolsAPI, fetchWithToken } from '../api'
import AppLayout from '../components/AppLayout.vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const activeTab = ref('market')
const marketList = ref([])
const myList = ref([])
const marketLoading = ref(false)
const myLoading = ref(false)

const statusMap = {
  pending: { label: '待审核', type: 'warning' },
  approved: { label: '已通过', type: 'success' },
  rejected: { label: '已驳回', type: 'danger' },
}

const isAdmin = computed(() => auth.isAdmin)

onMounted(async () => {
  await fetchMarketList()
})

function handleTabChange(tab) {
  if (tab === 'my' && myList.value.length === 0) {
    fetchMyList()
  }
}

async function fetchMarketList() {
  marketLoading.value = true
  try {
    const { data } = await sharedToolsAPI.getList()
    marketList.value = data.map(item => ({ ...item, _loading: false }))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  } finally {
    marketLoading.value = false
  }
}

async function fetchMyList() {
  myLoading.value = true
  try {
    const { data } = await sharedToolsAPI.getMy()
    myList.value = data
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  } finally {
    myLoading.value = false
  }
}

async function download(row) {
  row._loading = true
  try {
    const response = await fetchWithToken(`/api/shared-tools/${row.id}/download-token`)

    if (!response.ok) {
      if (response.status === 401) ElMessage.error('请先登录')
      else ElMessage.error('获取下载链接失败')
      return
    }

    const { download_url } = await response.json()
    window.location.href = download_url
    ElMessage.success('下载已开始，请查看浏览器下载列表')
  } catch (e) {
    ElMessage.error('下载失败')
  } finally {
    row._loading = false
  }
}

function canDelete(row) {
  // 管理员可删除任意工具
  if (isAdmin.value) return true
  // 普通用户只能删除待审核或已驳回的工具
  return row.status !== 'approved'
}

async function handleDelete(id) {
  try {
    await sharedToolsAPI.delete(id)
    ElMessage.success('已删除')
    myList.value = myList.value.filter(item => item.id !== id)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}

async function handleDeleteFromMarket(id) {
  try {
    await sharedToolsAPI.delete(id)
    ElMessage.success('已删除')
    marketList.value = marketList.value.filter(item => item.id !== id)
    // 同步更新我的上传列表（如果已加载）
    if (myList.value.length > 0) {
      myList.value = myList.value.filter(item => item.id !== id)
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}

function formatSize(bytes) {
  if (!bytes) return '-'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let size = bytes
  while (size >= 1024 && i < units.length - 1) { size /= 1024; i++ }
  return `${size.toFixed(1)} ${units[i]}`
}
</script>

<style scoped>
.shared-page {
  max-width: 1200px;
  margin: 0 auto;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.page-header h2 {
  margin: 0;
}
.reject-reason {
  color: #f56c6c;
}
.hint-text {
  color: #909399;
  font-size: 12px;
}
</style>
