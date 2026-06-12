<template>
  <AppLayout>
    <div class="upload-page">
      <h2>上传工具</h2>
      <el-card style="max-width: 600px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="工具名称" required>
            <el-input v-model="form.name" placeholder="请输入工具名称" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="form.description" type="textarea" :rows="3" placeholder="工具描述和使用说明" />
          </el-form-item>
          <el-form-item label="分类" required>
            <el-select v-model="form.category" placeholder="选择分类">
              <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
            </el-select>
          </el-form-item>
          <el-form-item label="适用系统">
            <el-select v-model="form.os_type" multiple placeholder="选择系统（可多选）">
              <el-option label="Windows" value="Windows" />
              <el-option label="Mac" value="Mac" />
              <el-option label="Linux" value="Linux" />
              <el-option label="Android" value="Android" />
            </el-select>
          </el-form-item>
          <el-form-item label="文件" required>
            <el-upload
              :auto-upload="false"
              :limit="1"
              :on-change="handleFileChange"
              :on-remove="() => file = null"
            >
              <el-button type="primary" size="small">选择文件</el-button>
              <template #tip><div class="el-upload__tip">支持常见安装包、脚本、文档等格式（.exe .zip .py .sh .bat .js .pdf .docx 等），文件大小限制 300MB</div></template>
            </el-upload>
          </el-form-item>
          <el-form-item v-if="uploadProgress > 0 && uploadProgress < 100" label="上传进度">
            <el-progress :percentage="uploadProgress" :stroke-width="10" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" size="small" @click="submit" :loading="submitting">提交审核</el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { sharedToolsAPI, categoriesAPI, uploadWithProgress } from '../api'
import AppLayout from '../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const router = useRouter()
const categories = ref([])
const file = ref(null)
const submitting = ref(false)
const uploadProgress = ref(0)
const form = ref({ name: '', description: '', category: '', os_type: [] })

onMounted(async () => {
  try {
    const { data } = await categoriesAPI.getList('shared_tool')
    categories.value = data.map((c) => c.name)
  } catch (e) { console.warn('分类加载失败', e) }
})

function handleFileChange(uploadFile) {
  const maxSize = 300 * 1024 * 1024  // 300MB
  if (uploadFile.size > maxSize) {
    ElMessage.error('文件大小超过限制 (300MB)')
    return false
  }
  file.value = uploadFile.raw
}

async function submit() {
  if (!form.value.name || !form.value.category || !file.value) {
    ElMessage.warning('请填写必填项')
    return
  }
  submitting.value = true
  uploadProgress.value = 0
  try {
    const fd = new FormData()
    fd.append('name', form.value.name)
    fd.append('description', form.value.description)
    fd.append('category', form.value.category)
    fd.append('os_type', form.value.os_type.join(','))
    fd.append('file', file.value)
    await uploadWithProgress('post', '/shared-tools', fd, (p) => {
      uploadProgress.value = p
    }, 300000)  // 5分钟超时
    ElMessage.success('上传成功，等待管理员审核')
    router.push('/shared-tools')
  } catch (e) {
    ElMessage.error('上传失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    submitting.value = false
    uploadProgress.value = 0
  }
}
</script>

<style scoped>
.upload-page h2 { margin-bottom: 16px; }
</style>
