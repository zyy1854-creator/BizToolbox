<template>
  <div class="converter">
    <el-upload
      :auto-upload="false"
      :limit="20"
      multiple
      :on-change="handleFileChange"
      :on-remove="handleRemove"
      :file-list="fileList"
      accept=".jpg,.jpeg,.png,.bmp,.gif,.webp"
    >
      <el-button size="small" type="primary">选择图片文件（最多20张）</el-button>
      <template #tip>
        <div class="el-upload__tip">支持 jpg/png/bmp/gif/webp，可多选，最多20张，总大小限制 100MB</div>
      </template>
    </el-upload>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-tag type="info">已选择 {{ fileList.length }} 张图片</el-tag>
      <el-button link size="small" @click="clearFiles" style="margin-left: 8px">清空</el-button>
    </div>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-form label-width="100px" size="small">
        <el-form-item label="每页图片数">
          <el-select v-model="imagesPerPage" style="width: 200px">
            <el-option label="1 张/页" :value="1" />
            <el-option label="2 张/页" :value="2" />
            <el-option label="4 张/页" :value="4" />
            <el-option label="6 张/页" :value="6" />
          </el-select>
        </el-form-item>
        <el-form-item label="输出文件名">
          <el-input v-model="outputName" style="width: 200px"><template #append>.pdf</template></el-input>
        </el-form-item>
      </el-form>
    </div>

    <el-button size="small" type="success" @click="startConvert" :loading="submitting" :disabled="fileList.length === 0 || converting" style="margin-top: 12px">转换</el-button>

    <div v-if="converting" class="progress-section">
      <el-alert type="warning" :closable="false" style="margin-bottom: 12px">
        <template #title>
          <strong>转换中，请勿刷新或关闭此页面</strong>
        </template>
      </el-alert>
      <el-progress :percentage="progress" :status="progressStatus" :stroke-width="12" />
      <div class="progress-message">{{ progressMessage }}</div>
      <div class="elapsed-time">已用时: {{ elapsedTime }}秒</div>
    </div>

    <div v-if="taskId && !converting && taskStatus === 'completed'" class="result-section">
      <el-alert type="success" :closable="false">
        <template #title>转换完成</template>
      </el-alert>
      <el-button size="small" type="primary" @click="handleDownload" style="margin-top: 12px">下载结果</el-button>
    </div>

    <div v-if="taskId && taskStatus === 'failed'" class="result-section">
      <el-alert type="error" :closable="false">
        <template #title>转换失败</template>
        {{ errorMessage }}
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { toolsAPI } from '../../api'
import { useTaskProgress } from '../../utils/taskProgress'

const fileList = ref([])
const outputName = ref('')
const imagesPerPage = ref(1)

const {
  submitting,
  converting,
  progress,
  progressMessage,
  progressStatus,
  elapsedTime,
  taskId,
  taskStatus,
  errorMessage,
  startProgressStream,
  startTimer,
  startConverting,
  resetState,
  downloadResult
} = useTaskProgress()

function handleFileChange(file, list) {
  const maxSize = 100 * 1024 * 1024  // 100MB
  const totalSize = list.reduce((sum, f) => sum + f.size, 0)
  if (totalSize > maxSize) {
    ElMessage.error('文件总大小超过限制 (100MB)')
    return false
  }
  if (list.length > 20) {
    ElMessage.warning('最多只能选择20张图片')
    fileList.value = list.slice(0, 20)
  } else {
    fileList.value = list
  }
  if (fileList.value.length > 0 && !outputName.value) {
    outputName.value = fileList.value[0].name.replace(/\.(jpg|jpeg|png|bmp|gif|webp)$/i, '')
  }
}

function handleRemove(file, list) {
  fileList.value = list
}

function clearFiles() {
  fileList.value = []
  outputName.value = ''
}

async function startConvert() {
  if (!outputName.value.trim()) {
    ElMessage.warning('请输入文件名')
    return
  }

  resetState()

  try {
    const fd = new FormData()
    fileList.value.forEach((f) => {
      fd.append('files', f.raw)
    })
    fd.append('type', 'image-to-pdf')
    fd.append('images_per_page', imagesPerPage.value)
    fd.append('output_name', outputName.value.trim())

    const { data } = await toolsAPI.convert(fd)
    taskId.value = data.task_id
    startConverting()
    startTimer()
    startProgressStream(data.sse_token, (success) => {
      if (success) {
        ElMessage.success('转换完成')
      }
    })
  } catch (e) {
    submitting.value = false
    ElMessage.error(e.response?.data?.detail || '提交失败')
  }
}

async function handleDownload() {
  const result = await downloadResult()
  if (result.success) {
    ElMessage.success('下载已开始')
  } else {
    ElMessage.error(result.error || '下载失败')
  }
}
</script>

<style scoped>
.converter { padding: 10px 0; }
.progress-section { margin-top: 16px; padding: 12px; background: #f5f7fa; border-radius: 4px; }
.progress-message { margin-top: 8px; font-size: 14px; color: #606266; }
.elapsed-time { margin-top: 4px; font-size: 12px; color: #909399; }
.result-section { margin-top: 16px; }
</style>
