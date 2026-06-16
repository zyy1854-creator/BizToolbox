<template>
  <div>
    <el-radio-group v-model="mode" style="margin-bottom: 12px">
      <el-radio value="encode">编码(Encode)</el-radio>
      <el-radio value="decode">解码(Decode)</el-radio>
    </el-radio-group>
    <el-input v-model="input" type="textarea" :rows="5" :placeholder="mode === 'encode' ? '输入文本' : '输入Base64字符串'" />
    <el-button type="primary" size="small" @click="convert" style="margin-top: 12px">转换</el-button>
    <el-input v-if="output" type="textarea" :rows="5" :model-value="output" readonly style="margin-top: 12px" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { reportToolUsage } from '../../utils/usageReport'

const mode = ref('encode')
const input = ref('')
const output = ref('')

function convert() {
  try {
    if (mode.value === 'encode') {
      const bytes = new TextEncoder().encode(input.value)
      output.value = btoa(String.fromCharCode(...bytes))
    } else {
      const bytes = Uint8Array.from(atob(input.value), c => c.charCodeAt(0))
      output.value = new TextDecoder().decode(bytes)
    }
    reportToolUsage('base64')
  } catch { ElMessage.error('输入内容无效') }
}
</script>
