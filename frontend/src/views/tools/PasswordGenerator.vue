<template>
  <div>
    <el-form label-width="100px">
      <el-form-item label="密码长度">
        <el-input-number v-model="length" :min="8" :max="64" />
        <span v-if="selectedCount > length" class="length-warning">（已选{{ selectedCount }}种字符，长度至少{{ selectedCount }}）</span>
      </el-form-item>
      <el-form-item label="包含字符">
        <el-checkbox v-model="uppercase" :disabled="!hasAny">大写字母</el-checkbox>
        <el-checkbox v-model="lowercase" :disabled="!hasAny">小写字母</el-checkbox>
        <el-checkbox v-model="numbers" :disabled="!hasAny">数字</el-checkbox>
        <el-checkbox v-model="symbols" :disabled="!hasAny">常见符号 (!@#)</el-checkbox>
        <el-checkbox v-model="extraSymbols" :disabled="!hasAny">非常见符号</el-checkbox>
      </el-form-item>
      <el-form-item label="">
        <el-button type="primary" size="small" @click="generate">生成密码</el-button>
        <el-button size="small" @click="copy" :disabled="!password">复制</el-button>
      </el-form-item>
      <el-form-item v-if="password" label="生成结果">
        <el-input v-model="password" readonly size="large" />
      </el-form-item>
      <el-form-item v-if="history.length > 0" label="历史记录">
        <div class="history-section">
          <div class="history-tip">仅能查看最近5次生成的密码</div>
          <div class="history-list">
            <div v-for="(p, i) in history" :key="i" class="history-item">
              <span class="history-pwd">{{ p }}</span>
              <el-button link type="primary" @click="copyHistory(p)">复制</el-button>
            </div>
          </div>
        </div>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { reportToolUsage } from '../../utils/usageReport'

const HISTORY_KEY = 'pwd_gen_history'
const MAX_HISTORY = 5
const COMMON_SYMBOLS = '!@#'
const EXTRA_SYMBOLS = '%$^&*()_+-=[]{}|;:,.<>?'

const length = ref(16)
const uppercase = ref(true)
const lowercase = ref(true)
const numbers = ref(true)
const symbols = ref(true)
const extraSymbols = ref(false)
const password = ref('')
const history = ref([])

const selectedCount = computed(() => {
  let count = 0
  if (uppercase.value) count++
  if (lowercase.value) count++
  if (numbers.value) count++
  if (symbols.value) count++
  if (extraSymbols.value) count++
  return count
})

const hasAny = computed(() => uppercase.value || lowercase.value || numbers.value || symbols.value || extraSymbols.value)

onMounted(() => {
  const saved = localStorage.getItem(HISTORY_KEY)
  if (saved) {
    try { history.value = JSON.parse(saved) } catch {}
  }
})

function saveToHistory(pwd) {
  const list = [pwd, ...history.value.filter(p => p !== pwd)].slice(0, MAX_HISTORY)
  history.value = list
  localStorage.setItem(HISTORY_KEY, JSON.stringify(list))
}

function generate() {
  if (!hasAny.value) { ElMessage.warning('请至少选择一种字符类型'); return }

  // 确保长度至少等于选中的字符类型数
  const minLen = selectedCount.value
  const actualLength = Math.max(length.value, minLen)

  // 构建字符池
  const charPools = []
  if (uppercase.value) charPools.push('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
  if (lowercase.value) charPools.push('abcdefghijklmnopqrstuvwxyz')
  if (numbers.value) charPools.push('0123456789')
  if (symbols.value) charPools.push(COMMON_SYMBOLS)
  if (extraSymbols.value) charPools.push(EXTRA_SYMBOLS)

  const allChars = charPools.join('')

  // 安全随机索引（使用密码学安全的随机数）
  function secureRandomIndex(max) {
    const array = new Uint32Array(1)
    crypto.getRandomValues(array)
    return array[0] % max
  }

  // 确保每种选中的字符类型至少出现一次
  const resultChars = []
  for (const pool of charPools) {
    const randomIndex = secureRandomIndex(pool.length)
    resultChars.push(pool[randomIndex])
  }

  // 填充剩余位置
  const remaining = actualLength - resultChars.length
  for (let i = 0; i < remaining; i++) {
    const randomIndex = secureRandomIndex(allChars.length)
    resultChars.push(allChars[randomIndex])
  }

  // 打乱顺序（Fisher-Yates 洗牌，使用安全随机数）
  for (let i = resultChars.length - 1; i > 0; i--) {
    const j = secureRandomIndex(i + 1)
    ;[resultChars[i], resultChars[j]] = [resultChars[j], resultChars[i]]
  }

  password.value = resultChars.join('')
  saveToHistory(password.value)
  reportToolUsage('password-generator')
}

async function copy() { await navigator.clipboard.writeText(password.value); ElMessage.success('已复制') }

async function copyHistory(p) { await navigator.clipboard.writeText(p); ElMessage.success('已复制') }
</script>

<style scoped>
.length-warning { margin-left: 8px; font-size: 12px; color: var(--el-color-warning); }
.history-section { display: flex; flex-direction: column; gap: 8px; }
.history-tip { font-size: 12px; color: var(--text-tertiary); }
.history-list { display: flex; flex-direction: column; gap: 8px; }
.history-item { display: flex; align-items: center; gap: 12px; padding: 8px 12px; background: var(--bg-elevated); border-radius: 4px; border: 1px solid var(--border-light); }
.history-pwd { font-family: monospace; font-size: 14px; word-break: break-all; }
</style>
