<template>
  <div class="converter">
    <el-form label-width="100px" size="small">
      <el-form-item label="拆分模式">
        <el-radio-group v-model="splitMode" @change="handleModeChange">
          <el-radio label="by-pages">按页数拆分</el-radio>
          <el-radio label="by-range">按范围拆分</el-radio>
          <el-radio label="extract">提取指定页</el-radio>
        </el-radio-group>
        <div style="margin-top: 4px; color: #909399; font-size: 12px">
          {{ modeDesc }}
        </div>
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
        <div class="el-upload__tip">支持 .pdf 格式，文件大小限制 50MB</div>
      </template>
    </el-upload>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-tag type="info">{{ fileList[0].name }}（{{ totalPages > 0 ? totalPages + ' 页' : '加载中...' }}）</el-tag>
      <el-button link size="small" @click="clearFiles" style="margin-left: 8px">移除</el-button>
    </div>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-form label-width="100px" size="small">
        <el-form-item v-if="splitMode === 'by-pages'" label="每文件页数">
          <el-input-number v-model="pagesPerFile" :min="1" :max="totalPages || 100" style="width: 200px" />
          <span v-if="totalPages > 0" style="margin-left: 8px; color: #909399; font-size: 12px">
            将生成 {{ Math.ceil(totalPages / pagesPerFile) }} 个文件
          </span>
        </el-form-item>

        <el-form-item v-if="splitMode === 'by-range'" label="页码范围">
          <el-input v-model="pageRange" style="width: 200px" placeholder="如: 1-5,10-15,20" />
          <span style="margin-left: 8px; color: #909399; font-size: 12px">用逗号分隔多个范围</span>
        </el-form-item>

        <el-form-item v-if="splitMode === 'extract'" label="提取页码">
          <el-input v-model="pageList" style="width: 200px" placeholder="如: 1,3,5,7" />
          <span style="margin-left: 8px; color: #909399; font-size: 12px">用逗号分隔页码</span>
        </el-form-item>

        <el-form-item label="输出文件前缀">
          <el-input v-model="outputName" style="width: 200px" placeholder="拆分结果" />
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
      开始拆分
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
        <template #title>拆分完成</template>
      </el-alert>
      <el-button type="primary" size="small" @click="handleDownload" style="margin-top: 12px">下载 ZIP 文件</el-button>
    </div>

    <div v-if="taskId && taskStatus === 'failed'" class="result-section">
      <el-alert type="error" :closable="false">
        <template #title>拆分失败</template>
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

const splitMode = ref('by-pages')
const fileList = ref([])
const outputName = ref('')
const pagesPerFile = ref(1)
const pageRange = ref('')
const pageList = ref('')
const totalPages = ref(0)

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

const modeDesc = computed(() => {
  const descs = {
    'by-pages': '将 PDF 按指定页数拆分为多个文件',
    'by-range': '按自定义页码范围拆分，如 1-5,10-15',
    'extract': '提取指定页面为单独文件'
  }
  return descs[splitMode.value]
})

const canSubmit = computed(() => {
  if (fileList.value.length === 0) return false
  if (splitMode.value === 'by-range' && !pageRange.value.trim()) return false
  if (splitMode.value === 'extract' && !pageList.value.trim()) return false
  return true
})

function handleModeChange() {
  clearTaskResult()
}

async function handleFileChange(file, list) {
  const maxSize = 50 * 1024 * 1024
  if (file.size > maxSize) {
    ElMessage.error(`文件 ${file.name} 超过 50MB 限制`)
    return false
  }

  fileList.value = list

  if (fileList.value.length > 0) {
    outputName.value = fileList.value[0].name.replace(/\.pdf$/i, '') + '_拆分'

    const fd = new FormData()
    fd.append('file', fileList.value[0].raw)
    try {
      const { data } = await toolsAPI.getPdfInfo(fd)
      totalPages.value = data.pages || 0
      pagesPerFile.value = Math.max(1, Math.floor(totalPages.value / 2))
    } catch (e) {
      totalPages.value = 0
    }
  }
}

function handleRemove(file, list) {
  fileList.value = list
  totalPages.value = 0
}

function clearFiles() {
  fileList.value = []
  outputName.value = ''
  totalPages.value = 0
}

async function startConvert() {
  if (!outputName.value.trim()) {
    ElMessage.warning('请输入文件名前缀')
    return
  }

  resetState()

  try {
    const fd = new FormData()
    fd.append('file', fileList.value[0].raw)
    fd.append('type', 'pdf-split')
    fd.append('split_mode', splitMode.value)

    if (splitMode.value === 'by-pages') {
      fd.append('split_param', pagesPerFile.value.toString())
    } else if (splitMode.value === 'by-range') {
      fd.append('split_param', pageRange.value.trim())
    } else if (splitMode.value === 'extract') {
      fd.append('split_param', pageList.value.trim())
    }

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
