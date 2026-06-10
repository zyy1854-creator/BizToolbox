<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>用户管理</h2>
        <el-button type="primary" size="small" @click="showDialog = true">新增用户</el-button>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="email" label="邮箱" min-width="180" />
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_admin ? 'danger' : 'info'">{{ row.is_admin ? '管理员' : '普通用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'">{{ row.is_active ? '正常' : '已停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最后登录" width="140">
          <template #default="{ row }">
            {{ row.last_login_at ? new Date(row.last_login_at).toLocaleString() : '从未登录' }}
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="140">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_admin"
              :type="row.is_active ? 'warning' : 'success'"
              size="small"
              @click="toggleActive(row)"
            >
              {{ row.is_active ? '停用' : '激活' }}
            </el-button>
            <el-popconfirm
              :title="row.is_admin ? '确定取消管理员？' : '确定设为管理员？'"
              @confirm="toggleAdmin(row)"
            >
              <template #reference>
                <el-button :type="row.is_admin ? 'warning' : 'primary'" size="small">
                  {{ row.is_admin ? '取消管理员' : '设为管理员' }}
                </el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-dialog v-model="showDialog" title="新增用户" width="400px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="用户名" required>
            <el-input v-model="form.username" placeholder="请输入用户名" />
          </el-form-item>
          <el-form-item label="密码" required>
            <el-input v-model="form.password" type="password" placeholder="请输入密码" show-password />
          </el-form-item>
          <el-form-item label="邮箱">
            <el-input v-model="form.email" placeholder="请输入邮箱（可选）" />
          </el-form-item>
          <el-form-item label="角色">
            <el-checkbox v-model="form.is_admin">设为管理员</el-checkbox>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button size="small" @click="showDialog = false">取消</el-button>
          <el-button type="primary" size="small" @click="createUser" :loading="submitting">确定</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { usersAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const list = ref([])
const showDialog = ref(false)
const submitting = ref(false)
const form = ref({ username: '', password: '', email: '', is_admin: false })

onMounted(async () => {
  try {
    const { data } = await usersAPI.getList()
    list.value = data.items || []
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载失败')
  }
})

async function toggleActive(row) {
  try {
    await usersAPI.toggleActive(row.id, !row.is_active)
    ElMessage.success(row.is_active ? '已停用' : '已激活')
    row.is_active = !row.is_active
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  }
}

async function toggleAdmin(row) {
  try {
    await usersAPI.toggleAdmin(row.id, !row.is_admin)
    ElMessage.success('已更新')
    row.is_admin = !row.is_admin
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

async function createUser() {
  if (!form.value.username || !form.value.password) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  submitting.value = true
  try {
    const { data } = await usersAPI.create(form.value)
    list.value.unshift(data)
    showDialog.value = false
    form.value = { username: '', password: '', email: '', is_admin: false }
    ElMessage.success('创建成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.admin-page h2 { margin-bottom: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
</style>
