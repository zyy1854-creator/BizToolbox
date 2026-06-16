<template>
  <div>
    <el-radio-group v-model="mode" style="margin-bottom: 12px">
      <el-radio value="to-date">时间戳→日期</el-radio>
      <el-radio value="to-ts">日期→时间戳</el-radio>
    </el-radio-group>
    <template v-if="mode === 'to-date'">
      <el-input v-model="tsInput" placeholder="输入时间戳（秒或毫秒）" />
      <el-button type="primary" size="small" @click="tsToDate" style="margin-top: 12px">转换</el-button>
      <el-input v-if="result" :model-value="result" readonly style="margin-top: 12px" />
    </template>
    <template v-else>
      <el-date-picker v-model="dateInput" type="datetime" placeholder="选择日期时间" style="width: 100%" />
      <el-button type="primary" size="small" @click="dateToTs" style="margin-top: 12px">转换</el-button>
      <el-input v-if="result" :model-value="result" readonly style="margin-top: 12px" />
    </template>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { reportToolUsage } from '../../utils/usageReport'

const mode = ref('to-date')
const tsInput = ref('')
const dateInput = ref(null)
const result = ref('')

function tsToDate() {
  const ts = parseInt(tsInput.value)
  if (isNaN(ts)) return
  const ms = ts > 9999999999 ? ts : ts * 1000
  result.value = new Date(ms).toLocaleString('zh-CN')
  reportToolUsage('timestamp')
}
function dateToTs() {
  if (!dateInput.value) return
  const d = new Date(dateInput.value)
  result.value = `${Math.floor(d.getTime() / 1000)} (秒)`
  reportToolUsage('timestamp')
}
</script>
