<template>
  <div>
    <el-radio-group v-model="mode" style="margin-bottom: 12px">
      <el-radio value="encode">编码(Encode)</el-radio>
      <el-radio value="decode">解码(Decode)</el-radio>
    </el-radio-group>
    <el-input v-model="input" type="textarea" :rows="5" :placeholder="mode === 'encode' ? '输入URL或文本' : '输入编码后的URL'" />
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
    output.value = mode.value === 'encode' ? encodeURIComponent(input.value) : decodeURIComponent(input.value)
    reportToolUsage('url-codec')
  } catch { ElMessage.error('编码/解码失败，请检查输入内容') }
}
</script>
