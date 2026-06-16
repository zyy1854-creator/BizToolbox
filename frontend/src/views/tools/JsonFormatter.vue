<template>
  <div>
    <el-input v-model="input" type="textarea" :rows="6" placeholder="请输入JSON文本" />
    <div style="margin-top: 12px; display: flex; gap: 8px">
      <el-button type="primary" size="small" @click="format">格式化</el-button>
      <el-button size="small" @click="compress">压缩</el-button>
      <el-button size="small" @click="validate">校验</el-button>
      <el-button v-if="parsedJson" size="small" @click="expandAll">全部展开</el-button>
      <el-button v-if="parsedJson" size="small" @click="collapseAll">全部折叠</el-button>
      <el-button v-if="output" size="small" @click="copyOutput">复制结果</el-button>
    </div>

    <div v-if="showTree && parsedJson" class="json-output">
      <VueJsonPretty :key="treeKey" :data="parsedJson" :deep="collapseDeep" showLine />
    </div>
    <el-input v-else-if="output !== null" type="textarea" :rows="8" :model-value="output" readonly style="margin-top: 12px" />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import VueJsonPretty from 'vue-json-pretty'
import 'vue-json-pretty/lib/styles.css'
import { reportToolUsage } from '../../utils/usageReport'

const input = ref('')
const output = ref(null)
const showTree = ref(false)
const collapseDeep = ref(3)
const treeKey = ref(0)

const parsedJson = computed(() => {
  if (!showTree.value || !output.value) return null
  try { return JSON.parse(output.value) }
  catch { return null }
})

function format() {
  try {
    output.value = JSON.stringify(JSON.parse(input.value), null, 2)
    showTree.value = true
    collapseDeep.value = 3
    reportToolUsage('json-formatter')
  } catch { ElMessage.error('JSON格式无效') }
}

function compress() {
  try {
    output.value = JSON.stringify(JSON.parse(input.value))
    showTree.value = false
  } catch { ElMessage.error('JSON格式无效') }
}

function validate() {
  try {
    JSON.parse(input.value)
    output.value = null
    showTree.value = false
    ElMessage.success('JSON格式有效')
  } catch { ElMessage.error('JSON格式无效') }
}

function expandAll() {
  collapseDeep.value = Infinity
  treeKey.value++
}

function collapseAll() {
  collapseDeep.value = 1
  treeKey.value++
}

async function copyOutput() {
  await navigator.clipboard.writeText(output.value)
  ElMessage.success('已复制')
}
</script>

<style scoped>
.json-output {
  margin-top: 12px;
  padding: 12px;
  background: var(--bg-elevated);
  border-radius: var(--el-border-radius-small);
  border: 1px solid var(--border-light);
  max-height: 400px;
  overflow: auto;
}
</style>
