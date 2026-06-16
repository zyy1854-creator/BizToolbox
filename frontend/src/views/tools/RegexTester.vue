<template>
  <div>
    <el-form label-width="80px" size="small">
      <el-form-item label="预设模板">
        <el-select v-model="selectedPreset" placeholder="选择常用正则" clearable @change="applyPreset" style="width: 100%">
          <el-option v-for="p in presets" :key="p.value" :label="p.label" :value="p.value">
            <span>{{ p.label }}</span>
            <span style="color: var(--text-tertiary); margin-left: 8px; font-size: 12px">{{ p.value }}</span>
          </el-option>
        </el-select>
      </el-form-item>
      <el-form-item label="正则表达式">
        <el-input v-model="regex" placeholder="/正则表达式/标志 如: /^\d+$/g" />
      </el-form-item>
      <el-form-item label="测试文本">
        <el-input v-model="text" type="textarea" :rows="4" placeholder="输入测试文本" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" size="small" @click="test">测试匹配</el-button>
      </el-form-item>
    </el-form>

    <div v-if="results.length" class="result-section">
      <p>{{ results.length }} 个匹配</p>
      <div class="match-tags">
        <el-tag v-for="(r, i) in results" :key="i" style="margin-right: 4px; margin-bottom: 4px">{{ r }}</el-tag>
      </div>
    </div>
    <el-alert v-if="error" :title="error" type="error" style="margin-top: 12px" />

    <el-divider />

    <div class="code-gen-section">
      <div class="code-header">
        <span>生成代码</span>
        <el-radio-group v-model="lang" size="small">
          <el-radio-button label="js">JavaScript</el-radio-button>
          <el-radio-button label="python">Python</el-radio-button>
          <el-radio-button label="java">Java</el-radio-button>
          <el-radio-button label="php">PHP</el-radio-button>
        </el-radio-group>
      </div>
      <div class="code-block">
        <pre>{{ generatedCode }}</pre>
        <el-button type="primary" size="small" @click="copyCode">复制代码</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { reportToolUsage } from '../../utils/usageReport'

const presets = [
  { label: '纯数字', value: '/^\\d+$/' },
  { label: '纯字母', value: '/^[a-zA-Z]+$/' },
  { label: '字母+数字', value: '/^[a-zA-Z0-9]+$/' },
  { label: '中文字符', value: '/^[一-龥]+$/' },
  { label: '邮箱', value: '/^[\\w.-]+@[\\w.-]+\\.\\w+$/' },
  { label: '手机号', value: '/^1[3-9]\\d{9}$/' },
  { label: 'URL', value: '/^https?:\\/\\/[\\w.-]+(?:\\/[\\w./-]*)*$/' },
  { label: 'IP地址', value: '/^\\d{1,3}(\\.\\d{1,3}){3}$/' },
  { label: '身份证号', value: '/^\\d{17}[\\dXx]$/' },
  { label: '日期(YYYY-MM-DD)', value: '/^\\d{4}-\\d{2}-\\d{2}$/' },
  { label: '时间(HH:mm:ss)', value: '/^\\d{2}:\\d{2}:\\d{2}$/' },
  { label: '十六进制颜色', value: '/^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/' },
]

const selectedPreset = ref('')
const regex = ref('')
const text = ref('')
const results = ref([])
const error = ref('')
const lang = ref('js')

function applyPreset(val) {
  if (val) regex.value = val
}

function test() {
  error.value = ''
  results.value = []
  if (!regex.value) { error.value = '请输入正则表达式'; return }
  try {
    const match = regex.value.match(/^\/(.+)\/([gimsu]*)$/)
    if (!match) { error.value = '格式错误，请使用 /pattern/flags 格式'; return }
    // 限制测试文本长度，防止 ReDoS
    const MAX_TEXT_LENGTH = 50000
    const testText = text.value.length > MAX_TEXT_LENGTH ? text.value.slice(0, MAX_TEXT_LENGTH) : text.value
    const start = performance.now()
    const re = new RegExp(match[1], match[2])
    const found = testText.match(re)
    const elapsed = performance.now() - start
    if (elapsed > 2000) {
      error.value = '正则执行超时，可能存在灾难性回溯，请简化正则表达式'
      return
    }
    if (found) results.value = match[2]?.includes('g') ? [...found] : [found[0]]
    if (text.value.length > MAX_TEXT_LENGTH) error.value = `测试文本已截断至 ${MAX_TEXT_LENGTH} 字符`
    reportToolUsage('regex')
  } catch (e) { error.value = '正则语法错误: ' + e.message }
}

const parsedRegex = computed(() => {
  const match = regex.value.match(/^\/(.+)\/([gimsu]*)$/)
  if (!match) return null
  return { pattern: match[1], flags: match[2] }
})

const generatedCode = computed(() => {
  const r = parsedRegex.value
  if (!r) return '// 请先输入有效的正则表达式'
  const { pattern, flags } = r
  const escapedPattern = pattern.replace(/\\/g, '\\\\')
  switch (lang.value) {
    case 'js':
      return `const regex = /${pattern}/${flags};\nconst matches = text.match(regex);`
    case 'python':
      const pyFlags = flags.includes('i') ? 're.IGNORECASE' : '0'
      const pyFlagsStr = flags ? `, flags=${pyFlags}` : ''
      return `import re\npattern = re.compile(r"${escapedPattern}"${pyFlagsStr})\nmatches = pattern.findall(text)`
    case 'java':
      const javaFlags = flags.includes('i') ? ', Pattern.CASE_INSENSITIVE' : ''
      return `import java.util.regex.*;\nPattern pattern = Pattern.compile("${escapedPattern.replace(/"/g, '\\"')}"${javaFlags});\nMatcher matcher = pattern.matcher(text);`
    case 'php':
      return `<?php\n$pattern = '/${pattern}/${flags}';\npreg_match_all($pattern, $text, $matches);`
    default:
      return ''
  }
})

async function copyCode() {
  await navigator.clipboard.writeText(generatedCode.value)
  ElMessage.success('代码已复制')
}
</script>

<style scoped>
.result-section { margin-top: 12px; }
.match-tags { margin-top: 8px; }
.code-gen-section { margin-top: 12px; }
.code-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.code-header span { font-weight: 500; }
.code-block { position: relative; background: var(--bg-elevated); border-radius: var(--el-border-radius-small); border: 1px solid var(--border-light); padding: 12px 80px 12px 12px; }
.code-block pre { margin: 0; font-family: monospace; font-size: 13px; white-space: pre-wrap; word-break: break-all; color: var(--text-primary); }
.code-block .el-button { position: absolute; top: 8px; right: 8px; }
</style>
