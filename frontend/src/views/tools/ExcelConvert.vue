<template>
  <div class="converter">
    <el-form label-width="100px" size="small">
      <el-form-item label="转换方向">
        <el-radio-group v-model="convertMode" @change="handleModeChange">
          <el-radio label="xls-to-xlsx">.xls 转 .xlsx</el-radio>
          <el-radio label="xlsx-to-xls">.xlsx 转 .xls</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <el-upload
      :auto-upload="false"
      :limit="20"
      :on-change="handleFileChange"
      :on-remove="handleRemove"
      :file-list="fileList"
      :accept="acceptExt"
      multiple
    >
      <el-button type="primary" size="small">选择 Excel 文件</el-button>
      <template #tip>
        <div class="el-upload__tip">
          {{ tipText }}，每个文件大小限制 30MB
        </div>
      </template>
    </el-upload>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-tag v-for="file in fileList" :key="file.uid" type="info" style="margin-right: 4px; margin-bottom: 4px">
        {{ file.name }}
      </el-tag>
      <el-button link size="small" @click="clearFiles" style="margin-left: 8px">清空</el-button>
    </div>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-form label-width="100px" size="small">
        <el-form-item label="输出文件前缀">
          <el-input v-model="outputName" style="width: 200px" placeholder="转换结果" />
        </el-form-item>
      </el-form>
    </div>

    <el-button
      type="success"
      size="small"
      @click="startConvert"
      :loading="submitting"
      :disabled="!canSubmit || converting"
      style="margin-top: 12px"
    >
      开始转换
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
        <template #title>转换完成</template>
      </el-alert>
      <el-button type="primary" size="small" @click="handleDownload" style="margin-top: 12px">下载 ZIP 文件</el-button>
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
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { toolsAPI } from '../../api'
import { useTaskProgress } from '../../utils/taskProgress'

const convertMode = ref('xls-to-xlsx')
const fileList = ref([])
const outputName = ref('')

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
  clearTaskResult,
  downloadResult
} = useTaskProgress()

const acceptExt = computed(() => {
  return convertMode.value === 'xls-to-xlsx' ? '.xls' : '.xlsx'
})

const tipText = computed(() => {
  return convertMode.value === 'xls-to-xlsx'
    ? '请选择 .xls 格式文件，最多20个'
    : '请选择 .xlsx 格式文件，最多20个'
})

const canSubmit = computed(() => {
  return fileList.value.length > 0
})

function handleModeChange() {
  // 切换模式时清空文件列表并清除任务结果
  fileList.value = []
  outputName.value = ''
  clearTaskResult()
}

function handleFileChange(file, list) {
  const maxSize = 30 * 1024 * 1024
  if (file.size > maxSize) {
    ElMessage.error(`文件 ${file.name} 超过 30MB 限制`)
    return false
  }

  // 检查扩展名是否匹配
  const ext = file.name.split('.').pop().toLowerCase()
  const expectedExt = convertMode.value === 'xls-to-xlsx' ? 'xls' : 'xlsx'
  if (ext !== expectedExt) {
    ElMessage.error(`转换模式为 .${expectedExt} 转 .${convertMode.value === 'xls-to-xlsx' ? 'xlsx' : 'xls'}，但文件 ${file.name} 扩展名是 .${ext}`)
    return false
  }

  fileList.value = list

  if (fileList.value.length > 0 && !outputName.value) {
    outputName.value = '转换结果'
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
  if (fileList.value.length === 0) {
    ElMessage.warning('请选择文件')
    return
  }

  resetState()

  try {
    const fd = new FormData()
    fileList.value.forEach(file => {
      fd.append('files', file.raw)
    })
    fd.append('type', 'excel-convert')
    fd.append('convert_mode', convertMode.value)
    if (outputName.value.trim()) {
      fd.append('output_name', outputName.value.trim())
    }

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
