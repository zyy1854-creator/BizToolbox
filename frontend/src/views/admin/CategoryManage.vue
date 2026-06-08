<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>分类管理</h2>
        <div>
          <el-select v-model="typeFilter" style="width: 150px; margin-right: 10px">
            <el-option label="软件分类" value="software" />
            <el-option label="分享工具分类" value="shared_tool" />
          </el-select>
          <el-button type="primary" size="small" @click="openCreate">新增分类</el-button>
        </div>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="type" label="类型" width="150" />
        <el-table-column prop="sort_order" label="排序" width="100" />
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference><el-button size="small" type="danger">删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-dialog v-model="dialogVisible" :title="editingId ? '编辑分类' : '新增分类'" width="400px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="名称" required><el-input v-model="form.name" /></el-form-item>
          <el-form-item label="类型" required><el-select v-model="form.type"><el-option label="软件" value="software" /><el-option label="分享工具" value="shared_tool" /></el-select></el-form-item>
          <el-form-item label="排序"><el-input-number v-model="form.sort_order" :min="0" /></el-form-item>
        </el-form>
        <template #footer>
          <el-button size="small" @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" size="small" @click="handleSubmit" :loading="submitting">保存</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { categoriesAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const list = ref([])
const typeFilter = ref('software')
const dialogVisible = ref(false)
const editingId = ref(null)
const submitting = ref(false)
const form = ref({ name: '', type: 'software', sort_order: 0 })

onMounted(() => fetchList())
watch(typeFilter, () => fetchList())

async function fetchList() {
  try {
    const { data } = await categoriesAPI.getList(typeFilter.value)
    list.value = data
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  }
}

function openCreate() {
  editingId.value = null
  form.value = { name: '', type: typeFilter.value, sort_order: 0 }
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  form.value = { name: row.name, type: row.type, sort_order: row.sort_order }
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!form.value.name) { ElMessage.warning('请填写名称'); return }
  submitting.value = true
  try {
    if (editingId.value) {
      await categoriesAPI.update(editingId.value, form.value)
      ElMessage.success('更新成功')
    } else {
      await categoriesAPI.create(form.value)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await fetchList()
  } catch { ElMessage.error('操作失败') }
  finally { submitting.value = false }
}

async function handleDelete(id) {
  try {
    await categoriesAPI.delete(id)
    ElMessage.success('已删除')
    await fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-header h2 { margin: 0; }
</style>
