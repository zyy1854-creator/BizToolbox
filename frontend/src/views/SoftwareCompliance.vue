<template>
  <AppLayout>
    <div class="compliance-page">
      <div class="page-header">
        <h2>软件合规查询</h2>
        <div class="header-actions">
          <el-button type="primary" size="small" @click="openApplyDialog">提交申请</el-button>
          <el-button size="small" @click="loadMyApplications">我的申请</el-button>
        </div>
      </div>

      <el-alert
        type="info"
        :closable="false"
        style="margin-bottom: 16px"
      >
        此清单为初步评估，如发现错误，可反馈至综合管理中心赵益义进行修正
      </el-alert>

      <el-input
        v-model="keyword"
        placeholder="搜索软件名称、发行者或分类..."
        clearable
        @input="handleSearch"
        style="margin-bottom: 16px; max-width: 400px"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>

      <el-table :data="list" stripe v-loading="loading">
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="name" label="软件名称" min-width="150" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="publisher" label="发行者" min-width="120" />
        <el-table-column label="是否开源" width="90">
          <template #default="{ row }">
            <el-tag :type="openSourceTagMap[row.is_open_source]" size="small">
              {{ openSourceTextMap[row.is_open_source] }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="country" label="厂商国籍" width="90" />
        <el-table-column prop="usage" label="软件用途" min-width="150" show-overflow-tooltip />
        <el-table-column prop="usage_type" label="使用性质" width="90" />
        <el-table-column prop="category" label="软件分类" width="90" />
        <el-table-column prop="alternatives" label="可替代软件" min-width="150" show-overflow-tooltip />
        <el-table-column prop="remarks" label="备注" min-width="120" show-overflow-tooltip />
      </el-table>

      <!-- 申请弹窗 -->
      <el-dialog v-model="showApplyDialog" title="软件合规申请" width="650px">
        <el-form :model="applyForm" label-width="100px">
          <el-form-item label="软件名称" required>
            <el-input v-model="applyForm.software_name" placeholder="请输入软件名称" />
          </el-form-item>
          <el-row>
            <el-col :span="12">
              <el-form-item label="版本">
                <el-input v-model="applyForm.version" placeholder="版本号" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="发行者">
                <el-input v-model="applyForm.publisher" placeholder="发行者/厂商" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row>
            <el-col :span="12">
              <el-form-item label="是否开源">
                <el-select v-model="applyForm.is_open_source" style="width: 100%">
                  <el-option label="是" value="yes" />
                  <el-option label="否" value="no" />
                  <el-option label="未知" value="unknown" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="厂商国籍">
                <el-input v-model="applyForm.country" placeholder="如：中国、美国" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="软件用途">
            <el-input v-model="applyForm.usage" type="textarea" :rows="2" placeholder="请描述软件用途" />
          </el-form-item>
          <el-row>
            <el-col :span="12">
              <el-form-item label="使用性质">
                <el-input v-model="applyForm.usage_type" placeholder="如：办公、开发" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="软件分类">
                <el-input v-model="applyForm.category" placeholder="如：办公软件、开发工具" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="可替代软件">
            <el-input v-model="applyForm.alternatives" type="textarea" :rows="2" placeholder="可替代的开源或免费软件" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="applyForm.remarks" type="textarea" :rows="2" placeholder="其他补充信息" />
          </el-form-item>
          <el-form-item label="申请原因">
            <el-input v-model="applyForm.reason" type="textarea" :rows="2" placeholder="请说明申请原因" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showApplyDialog = false">取消</el-button>
          <el-button type="primary" @click="submitApplication" :loading="submitting">提交</el-button>
        </template>
      </el-dialog>

      <!-- 我的申请弹窗 -->
      <el-dialog v-model="showMyApplications" title="我的申请" width="900px">
        <el-table :data="myApplications" v-loading="loadingMy">
          <el-table-column prop="software_name" label="软件名称" width="120" />
          <el-table-column prop="version" label="版本" width="80" />
          <el-table-column prop="publisher" label="发行者" width="100" />
          <el-table-column label="是否开源" width="80">
            <template #default="{ row }">
              <el-tag :type="openSourceTagMap[row.is_open_source]" size="small">
                {{ openSourceTextMap[row.is_open_source] }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="statusMap[row.status]" size="small">{{ statusText[row.status] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="review_comment" label="审核意见" min-width="120" show-overflow-tooltip />
          <el-table-column label="提交时间" width="140">
            <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
          </el-table-column>
        </el-table>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { softwareComplianceAPI } from '../api'
import AppLayout from '../components/AppLayout.vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'

const list = ref([])
const loading = ref(false)
const keyword = ref('')
const showApplyDialog = ref(false)
const showMyApplications = ref(false)
const submitting = ref(false)
const loadingMy = ref(false)
const myApplications = ref([])

const emptyForm = {
  software_name: '',
  version: '',
  publisher: '',
  is_open_source: 'unknown',
  country: '',
  usage: '',
  usage_type: '',
  category: '',
  alternatives: '',
  remarks: '',
  reason: ''
}
const applyForm = ref({ ...emptyForm })

const openSourceTagMap = {
  yes: 'success',
  no: 'warning',
  unknown: 'info'
}
const openSourceTextMap = {
  yes: '是',
  no: '否',
  unknown: '未知'
}

const statusMap = {
  pending: 'warning',
  approved: 'success',
  rejected: 'danger'
}
const statusText = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已拒绝'
}

onMounted(() => {
  fetchList()
})

async function fetchList() {
  loading.value = true
  try {
    const { data } = await softwareComplianceAPI.getList(keyword.value || undefined)
    list.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    fetchList()
  }, 300)
}

function openApplyDialog() {
  applyForm.value = { ...emptyForm }
  showApplyDialog.value = true
}

async function submitApplication() {
  if (!applyForm.value.software_name) {
    ElMessage.warning('请输入软件名称')
    return
  }
  submitting.value = true
  try {
    await softwareComplianceAPI.submitApplication(applyForm.value)
    ElMessage.success('申请已提交')
    showApplyDialog.value = false
    applyForm.value = { ...emptyForm }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '提交失败')
  } finally {
    submitting.value = false
  }
}

async function loadMyApplications() {
  loadingMy.value = true
  showMyApplications.value = true
  try {
    const { data } = await softwareComplianceAPI.getMyApplications()
    myApplications.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loadingMy.value = false
  }
}
</script>

<style scoped>
.compliance-page { max-width: 1400px; margin: 0 auto; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.header-actions { display: flex; gap: 8px; }
</style>
