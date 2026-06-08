<template>
  <div class="converter">
    <el-form label-width="100px" size="small">
      <el-form-item label="拆分模式">
        <el-radio-group v-model="splitMode" @change="handleModeChange">
          <el-radio label="by-sheet">按工作表拆分</el-radio>
          <el-radio label="by-rows">按行数拆分</el-radio>
          <el-radio label="by-column">按列值拆分</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <el-upload
      :auto-upload="false"
      :limit="1"
      :on-change="handleFileChange"
      :on-remove="handleRemove"
      :file-list="fileList"
      accept=".xlsx,.xls"
    >
      <el-button type="primary" size="small">选择 Excel 文件</el-button>
      <template #tip>
        <div class="el-upload__tip">支持 .xlsx/.xls 格式，文件大小限制 30MB</div>
      </template>
    </el-upload>

    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-tag type="info">{{ fileList[0].name }}</el-tag>
      <el-button link size="small" @click="clearFiles" style="margin-left: 8px">移除</el-button>
    </div>

    <!-- 动态参数区域 -->
    <div v-if="fileList.length > 0" style="margin-top: 12px">
      <el-form label-width="100px" size="small">
        <!-- 按行数拆分 -->
        <el-form-item v-if="splitMode === 'by-rows'" label="每文件行数">
          <el-input-number v-model="rowsPerFile" :min="1" :max="100000" style="width: 200px" />
          <span style="margin-left: 8px; color: #909399; font-size: 12px">每个拆分文件包含的数据行数</span>
        </el-form-item>

        <!-- 按列值拆分 -->
        <el-form-item v-if="splitMode === 'by-column'" label="拆分列">
          <el-select
            v-model="splitColumn"
            placeholder="请选择拆分列"
            style="width: 200px"
            :loading="loadingColumns"
            filterable
          >
            <el-option
              v-for="col in columns"
              :key="col"
              :label="col"
              :value="col"
            />
          </el-select>
          <span style="margin-left: 8px; color: #909399; font-size: 12px">根据此列的值拆分文件</span>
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

const splitMode = ref('by-sheet')
const fileList = ref([])
const outputName = ref('')
const rowsPerFile = ref(1000)
const splitColumn = ref('')
const columns = ref([])
const loadingColumns = ref(false)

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

const canSubmit = computed(() => {
  if (fileList.value.length === 0) return false
  if (splitMode.value === 'by-column' && !splitColumn.value) return false
  return true
})

function handleModeChange() {
  splitColumn.value = ''
  // 只清除任务结果，不设置 submitting
  clearTaskResult()
  // 如果已经有文件且切换到按列值拆分，加载列名
  if (splitMode.value === 'by-column' && fileList.value.length > 0) {
    loadColumns()
  }
}

function handleFileChange(file, list) {
  const maxSize = 30 * 1024 * 1024
  if (file.size > maxSize) {
    ElMessage.error(`文件 ${file.name} 超过 30MB 限制`)
    return false
  }

  fileList.value = list

  if (fileList.value.length > 0) {
    outputName.value = fileList.value[0].name.replace(/\.(xlsx|xls)$/i, '') + '_拆分'

    // 如果是按列值拆分模式，加载列名
    if (splitMode.value === 'by-column') {
      loadColumns()
    }
  }
}

function handleRemove(file, list) {
  fileList.value = list
  splitColumn.value = ''
  columns.value = []
}

function clearFiles() {
  fileList.value = []
  outputName.value = ''
  splitColumn.value = ''
  columns.value = []
}

async function loadColumns() {
  if (!fileList.value.length) return

  loadingColumns.value = true
  columns.value = []

  try {
    const fd = new FormData()
    fd.append('file', fileList.value[0].raw)

    const { data } = await toolsAPI.getExcelColumns(fd)
    columns.value = data.columns || []
  } catch (e) {
    console.error('加载列名失败:', e)
    ElMessage.warning('无法读取文件列名，请手动输入')
  } finally {
    loadingColumns.value = false
  }
}

async function startConvert() {
  if (!outputName.value.trim()) {
    ElMessage.warning('请输入文件名前缀')
    return
  }

  if (splitMode.value === 'by-column' && !splitColumn.value) {
    ElMessage.warning('请选择拆分列')
    return
  }

  resetState()

  try {
    const fd = new FormData()
    fd.append('file', fileList.value[0].raw)
    fd.append('type', 'excel-split')
    fd.append('split_mode', splitMode.value)

    if (splitMode.value === 'by-rows') {
      fd.append('split_param', rowsPerFile.value.toString())
    } else if (splitMode.value === 'by-column') {
      fd.append('split_param', splitColumn.value)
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
