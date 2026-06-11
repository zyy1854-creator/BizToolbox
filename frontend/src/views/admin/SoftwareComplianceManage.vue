<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>软件合规管理</h2>
        <div class="header-actions">
          <el-button type="warning" size="small" @click="showImportDialog = true">批量导入</el-button>
          <el-button type="primary" size="small" @click="openAddDialog">新增记录</el-button>
        </div>
      </div>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="合规清单" name="list">
          <el-input
            v-model="keyword"
            placeholder="搜索..."
            clearable
            @input="handleSearch"
            style="margin-bottom: 16px; max-width: 300px"
          />
          <el-table :data="list" stripe v-loading="loading">
            <el-table-column prop="name" label="软件名称" min-width="120" />
            <el-table-column prop="version" label="版本" width="80" />
            <el-table-column prop="publisher" label="发行者" min-width="100" />
            <el-table-column label="是否开源" width="80">
              <template #default="{ row }">
                <el-tag :type="openSourceTagMap[row.is_open_source]" size="small">
                  {{ openSourceTextMap[row.is_open_source] }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="country" label="国籍" width="70" />
            <el-table-column prop="category" label="分类" width="80" />
            <el-table-column label="操作" width="120" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="openEditDialog(row)">编辑</el-button>
                <el-popconfirm title="确定删除？" @confirm="deleteItem(row.id)">
                  <template #reference>
                    <el-button type="danger" link size="small">删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="待审核申请" name="pending">
          <el-table :data="pendingApplications" stripe v-loading="loadingPending">
            <el-table-column type="expand">
              <template #default="{ row }">
                <div class="expand-content">
                  <p><strong>软件用途：</strong>{{ row.usage || '-' }}</p>
                  <p><strong>可替代软件：</strong>{{ row.alternatives || '-' }}</p>
                  <p><strong>备注：</strong>{{ row.remarks || '-' }}</p>
                  <p><strong>申请原因：</strong>{{ row.reason || '-' }}</p>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="software_name" label="软件名称" width="120" />
            <el-table-column prop="version" label="版本" width="80" />
            <el-table-column prop="publisher" label="发行者" width="100" />
            <el-table-column label="开源" width="60">
              <template #default="{ row }">
                <el-tag :type="row.is_open_source ? 'success' : 'warning'" size="small">
                  {{ row.is_open_source ? '是' : '否' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="country" label="国籍" width="70" />
            <el-table-column prop="usage_type" label="性质" width="80" />
            <el-table-column prop="category" label="分类" width="80" />
            <el-table-column label="提交时间" width="140">
              <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
            </el-table-column>
            <el-table-column label="操作" width="140" fixed="right">
              <template #default="{ row }">
                <el-button type="success" size="small" @click="reviewApplication(row, 'approved')">通过</el-button>
                <el-button type="danger" size="small" @click="openRejectDialog(row)">拒绝</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>

      <!-- 新增/编辑弹窗 -->
      <el-dialog v-model="showDialog" :title="editMode ? '编辑记录' : '新增记录'" width="600px">
        <el-form :model="form" label-width="100px">
          <el-form-item label="软件名称" required>
            <el-input v-model="form.name" />
          </el-form-item>
          <el-row>
            <el-col :span="12">
              <el-form-item label="版本">
                <el-input v-model="form.version" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="发行者">
                <el-input v-model="form.publisher" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row>
            <el-col :span="12">
              <el-form-item label="是否开源">
                <el-select v-model="form.is_open_source" style="width: 100%">
                  <el-option label="是" value="yes" />
                  <el-option label="否" value="no" />
                  <el-option label="未知" value="unknown" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="厂商国籍">
                <el-input v-model="form.country" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="软件用途">
            <el-input v-model="form.usage" type="textarea" :rows="2" />
          </el-form-item>
          <el-row>
            <el-col :span="12">
              <el-form-item label="使用性质">
                <el-input v-model="form.usage_type" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="软件分类">
                <el-input v-model="form.category" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="可替代软件">
            <el-input v-model="form.alternatives" type="textarea" :rows="2" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="form.remarks" type="textarea" :rows="2" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showDialog = false">取消</el-button>
          <el-button type="primary" @click="saveItem" :loading="saving">保存</el-button>
        </template>
      </el-dialog>

      <!-- 拒绝原因弹窗 -->
      <el-dialog v-model="showRejectDialog" title="拒绝原因" width="400px">
        <el-input v-model="rejectReason" type="textarea" :rows="3" placeholder="请输入拒绝原因" />
        <template #footer>
          <el-button @click="showRejectDialog = false">取消</el-button>
          <el-button type="danger" @click="confirmReject" :loading="rejecting">确认拒绝</el-button>
        </template>
      </el-dialog>

      <!-- 导入弹窗 -->
      <el-dialog v-model="showImportDialog" title="批量导入" width="500px">
        <el-alert type="info" :closable="false" style="margin-bottom: 16px">
          <template #default>
            <p>Excel 文件格式要求：</p>
            <p>第一行为表头，从第二行开始为数据</p>
            <p>列顺序：软件名称、版本、发行者、是否开源、厂商国籍、软件用途、使用性质、软件分类、可替代软件、备注</p>
            <p>是否开源可填：是/否/未知</p>
          </template>
        </el-alert>
        <el-upload
          drag
          accept=".xlsx,.xls"
          :auto-upload="false"
          :on-change="handleFileChange"
          :limit="1"
          :disabled="importing"
        >
          <el-icon><UploadFilled /></el-icon>
          <div>拖拽文件到此处或点击上传</div>
          <template #tip>
            <div class="el-upload__tip">支持 .xlsx/.xls 格式</div>
          </template>
        </el-upload>
        <div v-if="importing" style="margin-top: 16px">
          <el-progress
            :percentage="importProgress"
            :indeterminate="importProgress >= 100"
            :stroke-width="10"
          />
        </div>
        <template #footer>
          <el-button @click="showImportDialog = false" :disabled="importing">取消</el-button>
          <el-button type="primary" @click="handleImport" :loading="importing">开始导入</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { softwareComplianceAPI, uploadWithProgress } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'

const activeTab = ref('list')
const list = ref([])
const loading = ref(false)
const keyword = ref('')
const showDialog = ref(false)
const editMode = ref(false)
const editId = ref(null)
const saving = ref(false)
const form = ref({
  name: '', version: '', publisher: '', is_open_source: 'unknown',
  country: '', usage: '', usage_type: '', category: '',
  alternatives: '', remarks: ''
})

const openSourceTagMap = {
  yes: 'success',
  no: 'warning',
  unknown: 'info'
}
const openSourceTextMap = {
  yes: '是',
  no: '否',
  unknown: '未知'
}

const pendingApplications = ref([])
const loadingPending = ref(false)
const showRejectDialog = ref(false)
const rejectReason = ref('')
const rejecting = ref(false)
const currentRejectApp = ref(null)

const showImportDialog = ref(false)
const importing = ref(false)
const importProgress = ref(0)
const uploadFile = ref(null)

onMounted(() => {
  fetchList()
})

watch(activeTab, (val) => {
  if (val === 'pending') {
    fetchPendingApplications()
  }
})

async function fetchList() {
  loading.value = true
  try {
    const { data } = await softwareComplianceAPI.getList(keyword.value || undefined)
    list.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => fetchList(), 300)
}

function openAddDialog() {
  editMode.value = false
  editId.value = null
  form.value = {
    name: '', version: '', publisher: '', is_open_source: 'unknown',
    country: '', usage: '', usage_type: '', category: '',
    alternatives: '', remarks: ''
  }
  showDialog.value = true
}

function openEditDialog(row) {
  editMode.value = true
  editId.value = row.id
  form.value = { ...row }
  showDialog.value = true
}

async function saveItem() {
  if (!form.value.name) {
    ElMessage.warning('请输入软件名称')
    return
  }
  saving.value = true
  try {
    if (editMode.value) {
      await softwareComplianceAPI.update(editId.value, form.value)
      ElMessage.success('已更新')
    } else {
      await softwareComplianceAPI.create(form.value)
      ElMessage.success('已添加')
    }
    showDialog.value = false
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function deleteItem(id) {
  try {
    await softwareComplianceAPI.delete(id)
    ElMessage.success('已删除')
    fetchList()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

async function fetchPendingApplications() {
  loadingPending.value = true
  try {
    const { data } = await softwareComplianceAPI.getPendingApplications()
    pendingApplications.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loadingPending.value = false
  }
}

async function reviewApplication(row, status) {
  try {
    await softwareComplianceAPI.reviewApplication(row.id, { status })
    ElMessage.success('已审核')
    fetchPendingApplications()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '审核失败')
  }
}

function openRejectDialog(row) {
  currentRejectApp.value = row
  rejectReason.value = ''
  showRejectDialog.value = true
}

async function confirmReject() {
  if (!currentRejectApp.value) return
  rejecting.value = true
  try {
    await softwareComplianceAPI.reviewApplication(currentRejectApp.value.id, {
      status: 'rejected',
      review_comment: rejectReason.value
    })
    ElMessage.success('已拒绝')
    showRejectDialog.value = false
    fetchPendingApplications()
  } catch (e) {
    ElMessage.error('操作失败')
  } finally {
    rejecting.value = false
  }
}

function handleFileChange(file) {
  uploadFile.value = file.raw
}

async function handleImport() {
  if (!uploadFile.value) {
    ElMessage.warning('请选择文件')
    return
  }
  importing.value = true
  importProgress.value = 0
  try {
    const formData = new FormData()
    formData.append('file', uploadFile.value)
    const { data } = await uploadWithProgress('post', '/software-compliance/import', formData, (p) => {
      importProgress.value = p
    }, 300000)
    ElMessage.success(`导入完成：成功 ${data.success} 条，失败 ${data.failed} 条`)
    if (data.errors.length > 0) {
      console.error('导入错误:', data.errors)
    }
    showImportDialog.value = false
    uploadFile.value = null
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '导入失败')
  } finally {
    importing.value = false
    importProgress.value = 0
  }
}
</script>

<style scoped>
.admin-page h2 { margin-bottom: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.header-actions { display: flex; gap: 8px; }
.expand-content { padding: 12px 20px; background: #f5f7fa; font-size: 13px; }
.expand-content p { margin: 4px 0; }
</style>
