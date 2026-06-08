<template>
  <div class="converter">
    <el-form label-width="100px" size="small">
      <el-form-item label="压缩质量">
        <el-radio-group v-model="quality">
          <el-radio label="low">高压缩比</el-radio>
          <el-radio label="medium">平衡</el-radio>
          <el-radio label="high">高质量</el-radio>
        </el-radio-group>
        <div style="margin-top: 4px; color: #909399; font-size: 12px">
          {{ qualityDesc }}
        </div>
      </el-form-item>

      <el-form-item label="压缩选项">
        <el-checkbox v-model="removeMetadata">移除元数据</el-checkbox>
        <span style="margin-left: 8px; color: #909399; font-size: 12px">移除文档属性信息</span>
      </el-form-item>
    </el-form>

    <el-upload
      :auto-upload="false"
      :limit="1"
      :on-change="handleFileChange"
      :on-remove="handleRemove"
      :file-list="fileList"
      accept=".pdf"
    >
      <el-button type="primary" size="small">选择 PDF 文件</el-button>
      <template #tip>
        <div class="el-upload__tip">支持 .pdf 格式，文件大小限制 100MB</div>
      </template>
    </el-upload>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-tag type="info">{{ fileList[0].name }}（{{ formatSize(fileList[0].size) }}）</el-tag>
      <el-button link size="small" @click="clearFiles" style="margin-left: 8px">移除</el-button>
    </div>

    <el-button
      type="success"
      size="small"
      @click="startConvert"
      :loading="submitting"
      :disabled="!canSubmit || converting"
      style="margin-top: 12px"
    >
      开始压缩
    </el-button>

    <div v-if="converting" class="progress-section">
      <el-alert type="warning" :closable="false" style="margin-bottom: 12px">
        <template #title>
          <strong>处理中，请勿刷新或关闭此页面</strong>
        </template>
      </el-alert>
      <el-progress :percentage="progress" :status="progressStatus" :stroke-width="12" />
      <div class="progress-message">{{ progressMessage }}</div>
      <div class="elapsed-time">已用时: {{ elapsedTime }}秒</div>
    </div>

    <div v-if="taskId && !converting && taskStatus === 'completed'" class="result-section">
      <el-alert type="success" :closable="false">
        <template #title>压缩完成</template>
      </el-alert>
      <el-button type="primary" size="small" @click="handleDownload" style="margin-top: 12px">下载结果</el-button>
    </div>

    <div v-if="taskId && taskStatus === 'failed'" class="result-section">
      <el-alert type="error" :closable="false">
        <template #title>压缩失败</template>
        {{ errorMessage }}
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { toolsAPI } from '../../api'
import { useTaskProgress } from '../../utils/taskProgress'

const quality = ref('medium')
const removeMetadata = ref(true)
const fileList = ref([])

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

const qualityDesc = computed(() => {
  const descs = {
    'low': '适合网络传输，文件最小，图片质量较低',
    'medium': '平衡文件大小和质量，推荐使用',
    'high': '适合打印，文件较大，图片质量高'
  }
  return descs[quality.value]
})

const canSubmit = computed(() => {
  return fileList.value.length > 0
})

function formatSize(size) {
  for (const unit of ['B', 'KB', 'MB', 'GB']) {
    if (size < 1024) {
      return `${size.toFixed(1)} ${unit}`
    }
    size /= 1024
  }
  return `${size.toFixed(1)} TB`
}

function handleFileChange(file, list) {
  const maxSize = 100 * 1024 * 1024
  if (file.size > maxSize) {
    ElMessage.error(`文件 ${file.name} 超过 100MB 限制`)
    return false
  }

  fileList.value = list
}

function handleRemove(file, list) {
  fileList.value = list
}

function clearFiles() {
  fileList.value = []
}

async function startConvert() {
  resetState()

  try {
    const fd = new FormData()
    fd.append('file', fileList.value[0].raw)
    fd.append('type', 'pdf-compress')
    fd.append('quality', quality.value)
    fd.append('remove_metadata', removeMetadata.value)

    const { data } = await toolsAPI.convert(fd)

    taskId.value = data.task_id
    startConverting()
    startTimer()
    startProgressStream(data.sse_token)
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
    ElMessage.error(result.error)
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
