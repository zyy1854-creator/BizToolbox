<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>联行号管理</h2>
        <div class="header-actions">
          <el-button type="danger" size="small" @click="showClearConfirm = true">清空数据</el-button>
          <el-button type="warning" size="small" @click="showImportDialog = true">批量导入</el-button>
          <el-button type="primary" size="small" @click="openCreate">新增</el-button>
        </div>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <el-input v-model="searchKeyword" placeholder="联行号/支行名" style="width: 200px" clearable @keyup.enter="handleSearch" />
        <el-button type="primary" size="small" @click="handleSearch">搜索</el-button>
        <el-button size="small" @click="handleReset">重置</el-button>
        <el-button
          type="danger"
          size="small"
          :disabled="selectedIds.length === 0"
          @click="handleBatchDelete"
        >
          批量删除 ({{ selectedIds.length }})
        </el-button>
      </div>

      <!-- 数据表格 -->
      <el-table
        :data="tableData"
        stripe
        v-loading="loading"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="50" />
        <el-table-column prop="bank_code" label="联行号" width="130" />
        <el-table-column prop="bank_name" label="银行名" width="120" />
        <el-table-column prop="province" label="省" width="80" />
        <el-table-column prop="city" label="市" width="100" />
        <el-table-column prop="county" label="县" width="100" />
        <el-table-column prop="branch_name" label="支行名" min-width="180" />
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button size="small" link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button size="small" link type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchList"
        @current-change="fetchList"
        style="margin-top: 16px; justify-content: flex-end"
      />

      <!-- 新增/编辑弹窗 -->
      <el-dialog v-model="showDialog" :title="editingId ? '编辑联行号' : '新增联行号'" width="500px">
        <el-form :model="form" label-width="100px">
          <el-form-item label="联行号" required>
            <el-input v-model="form.bank_code" placeholder="12位联行号" />
          </el-form-item>
          <el-form-item label="银行名" required>
            <el-input v-model="form.bank_name" placeholder="如：工商银行" />
          </el-form-item>
          <el-form-item label="省" required>
            <el-input v-model="form.province" placeholder="省名" />
          </el-form-item>
          <el-form-item label="市" required>
            <el-input v-model="form.city" placeholder="市名" />
          </el-form-item>
          <el-form-item label="县">
            <el-input v-model="form.county" placeholder="县名（可选）" />
          </el-form-item>
          <el-form-item label="支行名" required>
            <el-input v-model="form.branch_name" placeholder="支行全称" />
          </el-form-item>
          <el-form-item label="地区码">
            <el-input v-model="form.region_code" placeholder="地区码（可选）" />
          </el-form-item>
          <el-form-item label="银行编号">
            <el-input v-model="form.bank_code_short" placeholder="银行编号（可选）" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button size="small" @click="showDialog = false">取消</el-button>
          <el-button type="primary" size="small" @click="handleSubmit" :loading="submitting">保存</el-button>
        </template>
      </el-dialog>

      <!-- 导入弹窗 -->
      <el-dialog v-model="showImportDialog" title="批量导入" width="500px">
        <el-alert type="info" :closable="false" style="margin-bottom: 16px">
          <template #default>
            <p>Excel 文件格式要求：</p>
            <p>第一行为表头，从第二行开始为数据</p>
            <p>列顺序：联行号、银行名、省名、市名、县名、支行名、地区码、银行编号</p>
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
            <div class="el-upload__tip">支持 .xlsx/.xls 格式，文件大小限制 100MB</div>
          </template>
        </el-upload>

        <!-- 进度条 -->
        <div v-if="importing" style="margin-top: 16px">
          <el-progress
            v-if="importProgress < 100"
            :percentage="importProgress"
            :stroke-width="10"
            :format="(p) => p < 100 ? `上传中 ${p}%` : '处理中...'"
          />
          <el-progress
            v-else
            :percentage="100"
            :indeterminate="true"
            :stroke-width="10"
            :format="() => '正在写入数据库...'"
          />
        </div>

        <template #footer>
          <el-button size="small" @click="showImportDialog = false" :disabled="importing">取消</el-button>
          <el-button type="primary" size="small" @click="handleImport" :loading="importing">
            开始导入
          </el-button>
        </template>
      </el-dialog>

      <!-- 清空确认弹窗 -->
      <el-dialog v-model="showClearConfirm" title="危险操作" width="400px">
        <el-alert type="error" :closable="false">
          <p>确定要清空所有联行号数据吗？此操作不可恢复！</p>
        </el-alert>
        <template #footer>
          <el-button size="small" @click="showClearConfirm = false">取消</el-button>
          <el-button type="danger" size="small" @click="handleClearAll">确认清空</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { bankCodesAPI, uploadWithProgress } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'

const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const searchKeyword = ref('')
const selectedIds = ref([])

const showDialog = ref(false)
const editingId = ref(null)
const submitting = ref(false)
const form = ref({
  bank_code: '',
  bank_name: '',
  province: '',
  city: '',
  county: '',
  branch_name: '',
  region_code: '',
  bank_code_short: ''
})

const showImportDialog = ref(false)
const importing = ref(false)
const importProgress = ref(0)
const uploadFile = ref(null)

const showClearConfirm = ref(false)

onMounted(() => {
  fetchList()
})

async function fetchList() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value
    }
    if (searchKeyword.value) {
      params.keyword = searchKeyword.value
    }
    const { data } = await bankCodesAPI.getList(params)
    tableData.value = data.items
    total.value = data.total
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  fetchList()
}

function handleReset() {
  searchKeyword.value = ''
  page.value = 1
  fetchList()
}

function handleSelectionChange(selection) {
  selectedIds.value = selection.map(item => item.id)
}

function openCreate() {
  editingId.value = null
  form.value = {
    bank_code: '',
    bank_name: '',
    province: '',
    city: '',
    county: '',
    branch_name: '',
    region_code: '',
    bank_code_short: ''
  }
  showDialog.value = true
}

function openEdit(row) {
  editingId.value = row.id
  form.value = {
    bank_code: row.bank_code,
    bank_name: row.bank_name,
    province: row.province,
    city: row.city,
    county: row.county || '',
    branch_name: row.branch_name,
    region_code: row.region_code || '',
    bank_code_short: row.bank_code_short || ''
  }
  showDialog.value = true
}

async function handleSubmit() {
  if (!form.value.bank_code || !form.value.bank_name || !form.value.province ||
      !form.value.city || !form.value.branch_name) {
    ElMessage.warning('请填写必填项')
    return
  }
  submitting.value = true
  try {
    if (editingId.value) {
      await bankCodesAPI.update(editingId.value, form.value)
      ElMessage.success('更新成功')
    } else {
      await bankCodesAPI.create(form.value)
      ElMessage.success('创建成功')
    }
    showDialog.value = false
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id) {
  try {
    await bankCodesAPI.delete(id)
    ElMessage.success('已删除')
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}

async function handleBatchDelete() {
  if (selectedIds.value.length === 0) {
    ElMessage.warning('请选择要删除的记录')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedIds.value.length} 条记录吗？`,
      '批量删除确认',
      { type: 'warning' }
    )
  } catch { return }
  try {
    await bankCodesAPI.batchDelete(selectedIds.value)
    ElMessage.success('批量删除成功')
    selectedIds.value = []
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}

function handleFileChange(file) {
  const maxSize = 100 * 1024 * 1024  // 100MB
  if (file.size > maxSize) {
    ElMessage.error('文件大小超过限制 (100MB)')
    return false
  }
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
    const { data } = await uploadWithProgress('post', '/bank-codes/import', formData, (p) => {
      importProgress.value = p
    }, 600000) // 10分钟超时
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

async function handleClearAll() {
  try {
    await bankCodesAPI.clearAll()
    ElMessage.success('已清空所有数据')
    showClearConfirm.value = false
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '清空失败')
  }
}
</script>

<style scoped>
.admin-page h2 { margin-bottom: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.header-actions { display: flex; gap: 8px; }
.search-bar { display: flex; gap: 8px; margin-bottom: 16px; }
</style>
