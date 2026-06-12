<template>
  <AppLayout>
    <div class="admin-page">
      <h2>审核管理</h2>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column label="上传时间" width="160">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="350">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="download(row)" :loading="row._loading">下载</el-button>
            <el-button type="success" size="small" @click="approve(row.id)">通过</el-button>
            <el-popconfirm title="确定驳回？" @confirm="handleReject(row)">
              <template #reference><el-button type="danger" size="small">驳回</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { sharedToolsAPI, fetchWithToken } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const list = ref([])

onMounted(async () => {
  try {
    const { data } = await sharedToolsAPI.getPending()
    list.value = data.map(item => ({ ...item, _loading: false }))
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  }
})

async function approve(id) {
  try {
    await sharedToolsAPI.approve(id)
    ElMessage.success('已审核通过')
    list.value = list.value.filter((t) => t.id !== id)
  } catch (e) { ElMessage.error('操作失败') }
}

async function handleReject(row) {
  try {
    const { value } = await ElMessageBox.prompt('请输入驳回原因', '驳回', { confirmButtonText: '确定', cancelButtonText: '取消' })
    if (value) {
      await sharedToolsAPI.reject(row.id, value)
      ElMessage.success('已驳回')
      list.value = list.value.filter((t) => t.id !== row.id)
    }
  } catch (e) { if (e !== 'cancel' && e?.message !== 'cancel') ElMessage.error('操作失败') }
}

async function download(row) {
  row._loading = true
  try {
    const response = await fetchWithToken(`/api/shared-tools/${row.id}/pending-download-token`)

    if (!response.ok) {
      row._loading = false
      if (response.status === 401) {
        ElMessage.error('请先登录')
      } else if (response.status === 403) {
        ElMessage.error('只有管理员可以下载待审核工具')
      } else if (response.status === 404) {
        const data = await response.json().catch(() => ({}))
        ElMessage.error(data.detail || '工具不存在')
      } else {
        const data = await response.json().catch(() => ({}))
        ElMessage.error(data.detail || '获取下载链接失败')
      }
      return
    }

    const data = await response.json()
    row._loading = false
    if (data.download_url) {
      window.location.href = data.download_url
      ElMessage.success('下载已开始')
    } else {
      ElMessage.error('下载链接无效')
    }
  } catch (e) {
    row._loading = false
    ElMessage.error('下载失败')
  }
}
</script>
