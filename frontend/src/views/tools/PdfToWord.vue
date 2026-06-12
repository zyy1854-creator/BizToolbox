<template>
  <div class="converter">
    <el-upload :auto-upload="false" :limit="1" :on-change="handleFileChange" :on-remove="handleRemove" accept=".pdf">
      <el-button size="small" type="primary">选择PDF文件</el-button>
      <template #tip>
        <div class="el-upload__tip">支持 .pdf 格式，文件大小限制 100MB</div>
      </template>
    </el-upload>

    <div v-if="fileName" style="margin-top: 12px">
      <el-form label-width="100px" size="small">
        <el-form-item label="输出文件名">
          <el-input v-model="outputName" style="width: 200px"><template #append>.docx</template></el-input>
        </el-form-item>
        <el-form-item label="图片转文字">
          <el-switch v-model="enableOcr" active-text="开启" inactive-text="关闭" />
          <div class="ocr-tip">
            开启后，PDF中的图片将被识别为可编辑文字<br>
            <strong style="color: #409EFF">系统会自动选择最优处理方式（本地/云端）</strong>
          </div>
        </el-form-item>
      </el-form>
    </div>

    <el-button size="small" type="success" @click="startConvert" :loading="submitting" :disabled="!file || converting" style="margin-top: 12px">
      {{ enableOcr ? '提交后台处理' : '转换' }}
    </el-button>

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

const file = ref(null)
const fileName = ref('')
const outputName = ref('')
const enableOcr = ref(false)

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

function handleFileChange(f) {
  const maxSize = 100 * 1024 * 1024  // 100MB
  if (f.size > maxSize) {
    ElMessage.error('文件大小超过限制 (100MB)')
    return false
  }
  file.value = f.raw
  fileName.value = f.name
  outputName.value = f.name.replace(/\.pdf$/i, '')
}

function handleRemove() {
  file.value = null
  fileName.value = ''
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
    fd.append('file', file.value)
    fd.append('type', 'pdf-to-word')
    fd.append('enable_ocr', enableOcr.value)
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
    ElMessage.success('下载已开始，请查看浏览器下载列表')
  } else {
    ElMessage.error(result.error || '下载失败')
  }
}
</script>

<style scoped>
.converter { padding: 10px 0; }
.ocr-tip { font-size: 12px; color: #909399; margin-top: 4px; }
.progress-section { margin-top: 16px; padding: 12px; background: #f5f7fa; border-radius: 4px; }
.progress-message { margin-top: 8px; font-size: 14px; color: #606266; }
.elapsed-time { margin-top: 4px; font-size: 12px; color: #909399; }
.result-section { margin-top: 16px; }
</style>
