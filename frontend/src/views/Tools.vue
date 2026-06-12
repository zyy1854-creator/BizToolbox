<template>
  <AppLayout>
    <div class="tools-page">
      <h2>在线工具</h2>
      <el-tabs v-model="activeCategory" type="card">
        <el-tab-pane v-for="cat in categories" :key="cat" :label="cat" :name="cat">
          <el-row :gutter="16">
            <el-col v-for="tool in toolsByCategory[cat]" :key="tool.id" :span="8" style="margin-bottom: 16px">
              <el-card @click="selectTool(tool)" class="tool-card">
                <div class="tool-info">
                  <el-icon :size="24"><component :is="tool.icon" /></el-icon>
                  <span class="tool-name">{{ tool.name }}</span>
                </div>
                <p class="tool-desc">{{ tool.desc }}</p>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>
      </el-tabs>

      <el-dialog v-model="dialogVisible" :title="currentTool?.name" :width="dialogWidth" destroy-on-close>
        <component
          v-if="currentTool"
          :is="toolComponent"
          :key="currentTool.id"
        />
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, computed, shallowRef, defineAsyncComponent, h } from 'vue'
import AppLayout from '../components/AppLayout.vue'

const AsyncErrorComponent = { render() { return h('div', { style: 'padding:20px;text-align:center;color:var(--text-tertiary)' }, '组件加载失败，请刷新页面重试') } }

// 懒加载工具组件（含错误回退）
const asyncComp = (loader) => defineAsyncComponent({ loader, errorComponent: AsyncErrorComponent, timeout: 10000 })
const PasswordGenerator = asyncComp(() => import('./tools/PasswordGenerator.vue'))
const JsonFormatter = asyncComp(() => import('./tools/JsonFormatter.vue'))
const Base64Tool = asyncComp(() => import('./tools/Base64Tool.vue'))
const UrlCodec = asyncComp(() => import('./tools/UrlCodec.vue'))
const TimestampConverter = asyncComp(() => import('./tools/TimestampConverter.vue'))
const RegexTester = asyncComp(() => import('./tools/RegexTester.vue'))
const PdfToWord = asyncComp(() => import('./tools/PdfToWord.vue'))
const WordToPdf = asyncComp(() => import('./tools/WordToPdf.vue'))
const ImageToPdf = asyncComp(() => import('./tools/ImageToPdf.vue'))
const ExcelMerge = asyncComp(() => import('./tools/ExcelMerge.vue'))
const ExcelSplit = asyncComp(() => import('./tools/ExcelSplit.vue'))
const ExcelConvert = asyncComp(() => import('./tools/ExcelConvert.vue'))
const PdfSplit = asyncComp(() => import('./tools/PdfSplit.vue'))
const PdfMerge = asyncComp(() => import('./tools/PdfMerge.vue'))
const PdfCompress = asyncComp(() => import('./tools/PdfCompress.vue'))
const BankCodeQuery = asyncComp(() => import('./tools/BankCodeQuery.vue'))

const tools = [
  { id: 'password-generator', name: '密码生成器', category: '文本工具', icon: 'Lock', comp: PasswordGenerator, desc: '生成随机安全密码' },
  { id: 'json-formatter', name: 'JSON格式化', category: '文本工具', icon: 'Operation', comp: JsonFormatter, desc: 'JSON美化、压缩与校验' },
  { id: 'base64', name: 'Base64编解码', category: '编码工具', icon: 'Switch', comp: Base64Tool, desc: '文本与Base64互转' },
  { id: 'url-codec', name: 'URL编解码', category: '编码工具', icon: 'Link', comp: UrlCodec, desc: 'URL编码与解码' },
  { id: 'timestamp', name: '时间戳转换', category: '时间工具', icon: 'Timer', comp: TimestampConverter, desc: '时间戳与日期互转' },
  { id: 'regex', name: '正则测试', category: '开发工具', icon: 'Search', comp: RegexTester, desc: '正则表达式在线测试' },
  { id: 'pdf-to-word', name: 'PDF转Word', category: '文件转换', icon: 'Document', comp: PdfToWord, desc: '上传PDF转换为Word文档' },
  { id: 'word-to-pdf', name: 'Word转PDF', category: '文件转换', icon: 'Document', comp: WordToPdf, desc: '上传Word转换为PDF' },
  { id: 'image-to-pdf', name: '图片转PDF', category: '文件转换', icon: 'Picture', comp: ImageToPdf, desc: '上传图片转换为PDF' },
  { id: 'pdf-split', name: 'PDF拆分', category: 'PDF处理', icon: 'Document', comp: PdfSplit, desc: '按页数或范围拆分PDF' },
  { id: 'pdf-merge', name: 'PDF合并', category: 'PDF处理', icon: 'Document', comp: PdfMerge, desc: '合并多个PDF文件' },
  { id: 'pdf-compress', name: 'PDF压缩', category: 'PDF处理', icon: 'Document', comp: PdfCompress, desc: '压缩PDF文件大小' },
  { id: 'excel-merge', name: 'Excel合并', category: 'Excel处理', icon: 'Grid', comp: ExcelMerge, desc: '合并多个Excel文件或工作表' },
  { id: 'excel-split', name: 'Excel拆分', category: 'Excel处理', icon: 'Grid', comp: ExcelSplit, desc: '按工作表、行数或列值拆分Excel' },
  { id: 'excel-convert', name: 'Excel格式转换', category: 'Excel处理', icon: 'Switch', comp: ExcelConvert, desc: '批量转换 xls/xlsx 格式' },
  { id: 'bank-code-query', name: '联行号查询', category: '查询工具', icon: 'Search', comp: BankCodeQuery, desc: '查询银行联行号与开户行信息' },
]

const categories = computed(() => [...new Set(tools.map((t) => t.category))])
const toolsByCategory = computed(() => {
  const map = {}
  for (const cat of categories.value) {
    map[cat] = tools.filter((t) => t.category === cat)
  }
  return map
})
const activeCategory = ref(categories.value[0])

const dialogVisible = ref(false)
const currentTool = ref(null)
const toolComponent = shallowRef(null)

const dialogWidth = computed(() => {
  if (currentTool.value?.id === 'regex') return '800px'
  if (currentTool.value?.id === 'bank-code-query') return '1200px'
  return '600px'
})

function selectTool(tool) {
  currentTool.value = tool
  toolComponent.value = tool.comp
  dialogVisible.value = true
}
</script>

<style scoped>
.tools-page h2 { margin-bottom: 16px; }
.tool-card { cursor: pointer; }
.tool-info { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.tool-name { font-size: 15px; font-weight: 500; }
.tool-desc { color: var(--text-tertiary); font-size: 13px; margin: 0; }
</style>
