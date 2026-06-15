<template>
  <AppLayout>
    <div class="software-page">
      <h2>软件中心</h2>
      <el-tabs v-model="activeCategory" @tab-change="fetchList">
        <el-tab-pane label="全部" name="" />
        <el-tab-pane v-for="cat in categories" :key="cat" :label="cat" :name="cat" />
      </el-tabs>
      <el-table :data="list" stripe style="width: 100%">
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column label="下载" min-width="200">
          <template #default="{ row }">
            <div class="download-buttons">
              <el-button
                v-for="v in row.versions"
                :key="v.id"
                size="small"
                :type="getPlatformButtonType(v.platform)"
                @click="download(row, v.platform)"
                :loading="row._loadingPlatform === v.platform"
              >
                {{ v.platform }}
              </el-button>
              <span v-if="!row.versions || row.versions.length === 0" class="no-version">
                暂无版本
              </span>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { softwareAPI, categoriesAPI, fetchWithToken } from '../api'
import AppLayout from '../components/AppLayout.vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const list = ref([])
const categories = ref([])
const activeCategory = ref('')

onMounted(async () => {
  const [catRes] = await Promise.allSettled([
    categoriesAPI.getList('software'),
  ])
  if (catRes.status === 'fulfilled') {
    categories.value = catRes.value.data.map((c) => c.name)
  }
  await fetchList()
})

async function fetchList() {
  try {
    const { data } = await softwareAPI.getList(activeCategory.value || undefined)
    list.value = data.map(item => ({ ...item, _loadingPlatform: null }))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  }
}

function getPlatformButtonType(platform) {
  const types = {
    'Windows': 'primary',
    'Mac': 'success',
    'Linux': 'warning',
    'Android': 'info'
  }
  return types[platform] || 'default'
}

async function download(row, platform) {
  row._loadingPlatform = platform
  try {
    const response = await fetchWithToken(`/api/software/${row.id}/download-token?platform=${platform}`)

    if (!response.ok) {
      if (response.status === 401) ElMessage.error('请先登录')
      else if (response.status === 404) {
        const data = await response.json()
        ElMessage.error(data.detail || '版本不存在')
      }
      else ElMessage.error('获取下载链接失败')
      return
    }

    const { download_url, external } = await response.json()

    if (external) {
      // 外部链接，复制到剪贴板
      await copyToClipboard(download_url)
      ElMessageBox.alert(
        `下载链接已复制到剪贴板，请在浏览器地址栏粘贴打开：\n\n${download_url}\n\n⚠️ 注意：此为外部链接，请确认网址安全后再访问`,
        '获取下载链接',
        {
          confirmButtonText: '确定',
          type: 'warning'
        }
      )
    } else {
      // 本地文件，浏览器接管下载
      window.location.href = download_url
      ElMessage.success('下载已开始，请查看浏览器下载列表')
    }
  } catch (e) {
    ElMessage.error('下载失败')
  } finally {
    row._loadingPlatform = null
  }
}

async function copyToClipboard(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text)
  } else {
    const textarea = document.createElement('textarea')
    textarea.value = text
    textarea.style.position = 'fixed'
    textarea.style.left = '-9999px'
    document.body.appendChild(textarea)
    textarea.select()
    document.execCommand('copy')
    document.body.removeChild(textarea)
  }
}
</script>

<style scoped>
.software-page h2 {
  margin-bottom: 16px;
}
.download-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.no-version {
  color: #909399;
  font-size: 12px;
}
</style>
