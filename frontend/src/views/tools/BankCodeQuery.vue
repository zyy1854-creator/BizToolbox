<template>
  <div class="bank-code-query">
    <!-- 查询表单 -->
    <el-form :inline="true" :model="queryParams" class="query-form">
      <el-form-item label="联行号">
        <el-input
          v-model="queryParams.bank_code"
          placeholder="精确查询"
          clearable
          style="width: 150px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="关键词">
        <el-input
          v-model="queryParams.keyword"
          placeholder="支持模糊搜索，如：招商三孝口"
          clearable
          style="width: 240px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="银行">
        <el-select v-model="queryParams.bank_name" placeholder="全部" clearable style="width: 150px">
          <el-option v-for="bank in bankList" :key="bank" :label="bank" :value="bank" />
        </el-select>
      </el-form-item>
      <el-form-item label="省份">
        <el-select v-model="queryParams.province" placeholder="全部" clearable style="width: 120px" @change="loadCities">
          <el-option v-for="p in provinceList" :key="p" :label="p" :value="p" />
        </el-select>
      </el-form-item>
      <el-form-item label="城市">
        <el-select v-model="queryParams.city" placeholder="全部" clearable style="width: 120px">
          <el-option v-for="c in cityList" :key="c" :label="c" :value="c" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleSearch" :loading="loading">查询</el-button>
        <el-button @click="handleReset">重置</el-button>
      </el-form-item>
    </el-form>

    <!-- 结果表格 -->
    <el-table :data="tableData" stripe v-loading="loading" max-height="400">
      <el-table-column prop="bank_code" label="联行号" width="140" />
      <el-table-column prop="bank_name" label="银行名" width="120" />
      <el-table-column prop="province" label="省" width="80" />
      <el-table-column prop="city" label="市" width="100" />
      <el-table-column prop="county" label="县" width="100" />
      <el-table-column prop="branch_name" label="支行名" min-width="300" />
      <el-table-column label="操作" width="80" fixed="right">
        <template #default="{ row }">
          <el-button size="small" link type="primary" @click="copyCode(row.bank_code)">复制</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <el-pagination
      v-model:current-page="queryParams.page"
      v-model:page-size="queryParams.page_size"
      :total="total"
      :page-sizes="[20, 50, 100]"
      layout="total, sizes, prev, pager, next"
      @size-change="handleSearch"
      @current-change="handleSearch"
      style="margin-top: 16px; justify-content: flex-end"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { bankCodesAPI } from '../../api'
import { ElMessage } from 'element-plus'

const queryParams = ref({
  bank_code: '',
  keyword: '',
  bank_name: '',
  province: '',
  city: '',
  page: 1,
  page_size: 20
})

const tableData = ref([])
const total = ref(0)
const loading = ref(false)
const bankList = ref([])
const provinceList = ref([])
const cityList = ref([])

onMounted(async () => {
  await Promise.all([loadBanks(), loadProvinces()])
  await handleSearch()
})

async function handleSearch() {
  loading.value = true
  try {
    const { data } = await bankCodesAPI.getList(queryParams.value)
    tableData.value = data.items
    total.value = data.total
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '查询失败')
  } finally {
    loading.value = false
  }
}

function handleReset() {
  queryParams.value = {
    bank_code: '', keyword: '', bank_name: '',
    province: '', city: '', page: 1, page_size: 20
  }
  cityList.value = []
  handleSearch()
}

async function loadBanks() {
  try {
    const { data } = await bankCodesAPI.getBanks()
    bankList.value = data
  } catch (e) {
    // 忽略错误
  }
}

async function loadProvinces() {
  try {
    const { data } = await bankCodesAPI.getProvinces()
    provinceList.value = data
  } catch (e) {
    // 忽略错误
  }
}

async function loadCities() {
  if (queryParams.value.province) {
    try {
      const { data } = await bankCodesAPI.getCities(queryParams.value.province)
      cityList.value = data
    } catch (e) {
      cityList.value = []
    }
  } else {
    cityList.value = []
    queryParams.value.city = ''
  }
}

function copyCode(code) {
  navigator.clipboard.writeText(code)
  ElMessage.success('已复制')
}
</script>

<style scoped>
.bank-code-query {
  padding: 16px;
}
.query-form {
  margin-bottom: 16px;
}
</style>
