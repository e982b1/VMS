<template>
  <div class="user-list">
    <div class="toolbar">
      <h2>用户管理</h2>
      <div class="actions">
        <el-button type="primary" @click="handleCreate">新增用户</el-button>
      </div>
    </div>

    <el-table :data="users" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="username" label="用户名" width="150" />
      <el-table-column prop="email" label="邮箱" min-width="180" />
      <el-table-column prop="role" label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="getRoleType(row.role)" size="small">{{ getRoleText(row.role) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="department" label="部门" width="120" />
      <el-table-column prop="created_at" label="创建时间" width="180" />
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="handleEdit(row)">编辑</el-button>
          <el-button type="danger" link size="small" @click="handleDelete(row)" :disabled="row.role === 'admin'">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editForm.id ? '编辑用户' : '新增用户'" width="500px">
      <el-form :model="editForm" :rules="rules" ref="formRef" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="editForm.username" :disabled="!!editForm.id" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="editForm.email" placeholder="选填" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="editForm.role" style="width: 100%">
            <el-option label="管理员" value="admin" />
            <el-option label="安全人员" value="security" />
            <el-option label="开发人员" value="developer" />
          </el-select>
        </el-form-item>
        <el-form-item label="部门">
          <el-select v-model="editForm.department" style="width: 100%" placeholder="请选择部门" clearable>
            <el-option v-for="dept in departments" :key="dept.value" :label="dept.label" :value="dept.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="密码" :prop="editForm.id ? '' : 'password'">
          <el-input v-if="!editForm.id" v-model="editForm.password" type="password" show-password disabled placeholder="默认密码: Aa1234!" />
          <el-input v-else v-model="editForm.password" type="password" show-password :placeholder="'留空则不修改'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userAPI, dictionaryAPI } from '@/api'

const formRef = ref()

const users = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const departments = ref([])

const editForm = reactive({
  id: null,
  username: '',
  email: '',
  role: 'developer',
  department: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

const loadDepartments = async () => {
  try {
    const res = await dictionaryAPI.list({ page_size: 1000 })
    departments.value = res.items.filter(item => item.category === 'department').map(i => ({ label: i.name, value: i.name }))
  } catch (error) {
    console.error('Failed to load departments:', error)
  }
}

const loadUsers = async () => {
  loading.value = true
  try {
    users.value = await userAPI.list()
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleCreate = () => {
  Object.assign(editForm, {
    id: null,
    username: '',
    email: '',
    role: 'developer',
    department: '',
    password: 'Aa1234!'
  })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  Object.assign(editForm, {
    id: row.id,
    username: row.username,
    email: row.email,
    role: row.role,
    department: row.department,
    password: ''
  })
  dialogVisible.value = true
}

const handleSave = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    const data = { ...editForm }
    if (!data.password) {
      delete data.password
    }
    if (!data.email) {
      data.email = null
    }
    if (editForm.id) {
      await userAPI.update(editForm.id, data)
      ElMessage.success('更新成功')
    } else {
      await userAPI.create(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadUsers()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该用户吗？', '提示', { type: 'warning' })
    await userAPI.delete(row.id)
    ElMessage.success('删除成功')
    loadUsers()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const getRoleType = (role) => {
  const map = { admin: 'danger', security: 'warning', developer: 'info' }
  return map[role] || ''
}

const getRoleText = (role) => {
  const map = { admin: '管理员', security: '安全人员', developer: '开发人员' }
  return map[role] || role
}

onMounted(() => {
  loadUsers()
  loadDepartments()
})
</script>

<style scoped>
.user-list {
  padding: 20px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.toolbar h2 {
  margin: 0;
}
</style>
