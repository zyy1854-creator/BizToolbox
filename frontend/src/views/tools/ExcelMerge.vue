<template>
  <div class="converter">
    <el-form label-width="120px" size="small">
      <el-form-item label="合并模式">
        <el-radio-group v-model="mergeMode" @change="handleModeChange">
          <el-radio label="multi-sheet">多文件 → 多工作表</el-radio>
          <el-radio label="single-sheet">多文件 → 单工作表</el-radio>
          <el-radio label="sheets-to-one">单文件多工作表合并</el-radio>
        </el-radio-group>
      </el-form-item>

      <el-form-item v-if="mergeMode !== 'multi-sheet'" label="表头处理">
        <el-radio-group v-model="keepHeaders">
          <el-radio label="first">仅保留第一个表头</el-radio>
          <el-radio label="all">保留所有表头</el-radio>
        </el-radio-group>
        <div style="margin-top: 4px; color: #909399; font-size: 12px">
          {{ keepHeaders === 'first' ? '合并后只保留一个表头行' : '每个文件的表头行都会保留' }}
        </div>
      </el-form-item>
    </el-form>

    <el-upload
      :auto-upload="false"
      :limit="maxFiles"
      :multiple="isMultiFile"
      :on-change="handleFileChange"
      :on-remove="handleRemove"
      :file-list="fileList"
      accept=".xlsx,.xls"
    >
      <el-button type="primary" size="small">{{ uploadButtonText }}</el-button>
      <template #tip>
        <div class="el-upload__tip">
          {{ uploadTip }}
        </div>
      </template>
    </el-upload>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-tag type="info">已选择 {{ fileList.length }} 个文件</el-tag>
      <el-button link size="small" @click="clearFiles" style="margin-left: 8px">清空</el-button>
    </div>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-form label-width="120px" size="small">
        <el-form-item label="输出文件名">
          <el-input v-model="outputName" style="width: 200px"><template #append>.xlsx</template></el-input>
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
      开始合并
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
        <template #title>合并完成</template>
      </el-alert>
      <el-button type="primary" size="small" @click="handleDownload" style="margin-top: 12px">下载结果</el-button>
    </div>

    <div v-if="taskId && taskStatus === 'failed'" class="result-section">
      <el-alert type="error" :closable="false">
        <template #title>合并失败</template>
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

const mergeMode = ref('multi-sheet')
const keepHeaders = ref('first')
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

const isMultiFile = computed(() => {
  return mergeMode.value !== 'sheets-to-one'
})

const maxFiles = computed(() => {
  return mergeMode.value === 'sheets-to-one' ? 1 : 20
})

const uploadButtonText = computed(() => {
  return mergeMode.value === 'sheets-to-one'
    ? '选择 Excel 文件'
    : '选择 Excel 文件（可多选）'
})

const uploadTip = computed(() => {
  const sizeLimit = '文件大小限制 30MB'
  if (mergeMode.value === 'sheets-to-one') {
    return `支持 .xlsx/.xls 格式，${sizeLimit}`
  }
  return `支持 .xlsx/.xls 格式，最多 ${maxFiles.value} 个文件，${sizeLimit}`
})

const canSubmit = computed(() => {
  if (fileList.value.length === 0) return false
  if (mergeMode.value === 'sheets-to-one') {
    return fileList.value.length === 1
  }
  return fileList.value.length >= 2
})

function handleModeChange() {
  clearFiles()
  clearTaskResult()
}

function handleFileChange(file, list) {
  const maxSize = 30 * 1024 * 1024
  if (file.size > maxSize) {
    ElMessage.error(`文件 ${file.name} 超过 30MB 限制`)
    return false
  }

  // 检查合并模式下的文件总大小
  if (mergeMode.value !== 'sheets-to-one') {
    const totalSize = list.reduce((sum, f) => sum + f.size, 0)
    if (totalSize > maxSize) {
      ElMessage.error('文件总大小超过 30MB 限制')
      return false
    }
  }

  if (list.length > maxFiles.value) {
    ElMessage.warning(mergeMode.value === 'sheets-to-one'
      ? '只能选择 1 个文件'
      : `最多只能选择 ${maxFiles.value} 个文件`
    )
    fileList.value = list.slice(0, maxFiles.value)
  } else {
    fileList.value = list
  }

  if (fileList.value.length > 0 && !outputName.value) {
    outputName.value = fileList.value[0].name.replace(/\.(xlsx|xls)$/i, '') + '_合并'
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

    if (mergeMode.value === 'sheets-to-one') {
      fd.append('file', fileList.value[0].raw)
    } else {
      fileList.value.forEach((f) => {
        fd.append('files', f.raw)
      })
    }

    fd.append('type', 'excel-merge')
    fd.append('merge_mode', mergeMode.value)
    fd.append('keep_headers', keepHeaders.value)
    fd.append('output_name', outputName.value.trim())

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
