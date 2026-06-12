<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>软件管理</h2>
        <el-button type="primary" size="small" @click="openCreate">新增软件</el-button>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column label="平台版本" min-width="200">
          <template #default="{ row }">
            <el-tag v-for="v in row.versions" :key="v.id" size="small" style="margin-right: 4px">
              {{ v.platform }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="下载次数" width="100">
          <template #default="{ row }">{{ row.download_count }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference><el-button size="small" type="danger">删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-dialog v-model="dialogVisible" :title="editingId ? '编辑软件' : '新增软件'" width="650px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="名称" required><el-input v-model="form.name" /></el-form-item>
          <el-form-item label="版本"><el-input v-model="form.version" /></el-form-item>
          <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
          <el-form-item label="分类" required>
            <el-select v-model="form.category" placeholder="选择分类">
              <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
            </el-select>
          </el-form-item>

          <el-form-item label="平台版本" required>
            <div class="platform-versions">
              <div v-for="(pv, index) in form.platformVersions" :key="index" class="platform-version-item">
                <el-select v-model="pv.platform" placeholder="平台" style="width: 100px">
                  <el-option label="Windows" value="Windows" />
                  <el-option label="Mac" value="Mac" />
                  <el-option label="Linux" value="Linux" />
                  <el-option label="Android" value="Android" />
                </el-select>

                <el-radio-group v-model="pv.link_type" style="margin-left: 8px">
                  <el-radio value="internal">内部文件</el-radio>
                  <el-radio value="external">外部链接</el-radio>
                </el-radio-group>

                <div v-if="pv.link_type === 'internal'" style="margin-left: 8px; display: flex; align-items: center; gap: 8px">
                  <el-upload
                    :auto-upload="false"
                    :show-file-list="false"
                    :on-change="(f) => handleSoftwareFileChange(f, pv)"
                  >
                    <el-button size="small" type="primary">
                      {{ pv.existingFile ? '更换文件' : '选择文件' }}
                    </el-button>
                  </el-upload>
                  <span class="el-upload__tip" style="font-size: 12px; color: #909399;">限制 1GB</span>
                  <span v-if="pv.existingFile && !pv.file" class="existing-file-hint">
                    已有: {{ pv.existingFile }}
                  </span>
                  <span v-else-if="pv.file" class="file-selected-hint">
                    已选择: {{ pv.file.name }}
                  </span>
                </div>

                <el-input
                  v-else
                  v-model="pv.download_url"
                  placeholder="需以 http:// 或 https:// 开头"
                  style="width: 250px; margin-left: 8px"
                />

                <el-button
                  type="danger"
                  size="small"
                  :icon="Delete"
                  circle
                  style="margin-left: 8px"
                  @click="removePlatformVersion(index)"
                />
              </div>

              <el-button type="primary" size="small" plain @click="addPlatformVersion">
                + 添加平台版本
              </el-button>
            </div>
          </el-form-item>

          <el-form-item v-if="uploadProgress > 0 && uploadProgress < 100" label="上传进度">
            <el-progress :percentage="uploadProgress" :stroke-width="10" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button size="small" @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" size="small" @click="handleSubmit" :loading="submitting">保存</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { softwareAPI, categoriesAPI, uploadWithProgress } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'
import { Delete } from '@element-plus/icons-vue'

const list = ref([])
const categories = ref([])
const dialogVisible = ref(false)
const editingId = ref(null)
const submitting = ref(false)
const uploadProgress = ref(0)
const form = ref({
  name: '',
  version: '',
  description: '',
  category: '',
  platformVersions: []
})

onMounted(async () => {
  await fetchList()
  try {
    const { data } = await categoriesAPI.getList('software')
    categories.value = data.map((c) => c.name)
  } catch (e) { console.warn('分类加载失败', e) }
})

async function fetchList() {
  try {
    const { data } = await softwareAPI.getList()
    list.value = data
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  }
}

function handleSoftwareFileChange(file, pv) {
  const maxSize = 1024 * 1024 * 1024  // 1GB
  if (file.size > maxSize) {
    ElMessage.error('文件大小超过限制 (1GB)')
    return false
  }
  pv.file = file.raw
}

function openCreate() {
  editingId.value = null
  form.value = {
    name: '',
    version: '',
    description: '',
    category: '',
    platformVersions: []
  }
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  form.value = {
    name: row.name,
    version: row.version || '',
    description: row.description || '',
    category: row.category,
    platformVersions: (row.versions || []).map(v => ({
      id: v.id,
      platform: v.platform,
      link_type: v.link_type,
      download_url: v.download_url || '',
      file: null,
      existingFile: v.file_name || null
    }))
  }
  if (form.value.platformVersions.length === 0) {
    addPlatformVersion()
  }
  dialogVisible.value = true
}

function addPlatformVersion() {
  form.value.platformVersions.push({
    id: null,
    platform: '',
    link_type: 'internal',
    download_url: '',
    file: null,
    existingFile: null
  })
}

function removePlatformVersion(index) {
  form.value.platformVersions.splice(index, 1)
}

async function handleSubmit() {
  if (!form.value.name || !form.value.category) {
    ElMessage.warning('请填写必填项')
    return
  }
  if (form.value.platformVersions.length === 0) {
    ElMessage.warning('至少添加一个平台版本')
    return
  }
  for (const pv of form.value.platformVersions) {
    if (!pv.platform) {
      ElMessage.warning('请选择平台')
      return
    }
    if (pv.link_type === 'external' && !pv.download_url) {
      ElMessage.warning('请填写外部链接')
      return
    }
    if (pv.link_type === 'external' && pv.download_url && !/^https?:\/\/.+/.test(pv.download_url)) {
      ElMessage.warning('外部链接必须以 http:// 或 https:// 开头')
      return
    }
    if (pv.link_type === 'internal' && !pv.file && !pv.existingFile) {
      ElMessage.warning('请选择文件')
      return
    }
  }

  submitting.value = true
  uploadProgress.value = 0

  try {
    const fd = new FormData()
    fd.append('name', form.value.name)
    fd.append('version', form.value.version)
    fd.append('description', form.value.description)
    fd.append('category', form.value.category)

    // 构建平台配置，标记哪些有新文件
    const platforms = form.value.platformVersions.map(pv => ({
      id: pv.id,
      platform: pv.platform,
      link_type: pv.link_type,
      download_url: pv.link_type === 'external' ? pv.download_url : null,
      has_new_file: pv.link_type === 'internal' && !!pv.file
    }))
    fd.append('platforms', JSON.stringify(platforms))

    // 添加文件
    form.value.platformVersions.forEach(pv => {
      if (pv.link_type === 'internal' && pv.file) {
        fd.append('files', pv.file)
      }
    })

    if (editingId.value) {
      await uploadWithProgress('put', `/software/${editingId.value}`, fd, (p) => {
        uploadProgress.value = p
      }, 600000)  // 10分钟超时
      ElMessage.success('更新成功')
    } else {
      await uploadWithProgress('post', '/software', fd, (p) => {
        uploadProgress.value = p
      }, 600000)  // 10分钟超时
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    submitting.value = false
    uploadProgress.value = 0
  }
}

async function handleDelete(id) {
  try {
    await softwareAPI.delete(id)
    ElMessage.success('已删除')
    await fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.page-header h2 {
  margin: 0;
}
.platform-versions {
  width: 100%;
}
.platform-version-item {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}
.existing-file-hint {
  color: #67c23a;
  font-size: 12px;
}
.file-selected-hint {
  color: #409eff;
  font-size: 12px;
}
</style>
