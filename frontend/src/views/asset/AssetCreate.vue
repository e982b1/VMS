<template>
  <div class="asset-create">
    <el-page-header @back="$router.push('/admin/assets')" content="新增资产" />

    <el-card style="margin-top: 20px">
      <el-form :model="form" ref="formRef" label-width="100px">
        <el-form-item label="IP地址">
          <el-input v-model="form.ip" placeholder="请输入IP地址" />
        </el-form-item>
        <el-form-item label="操作系统">
          <el-input v-model="form.os" placeholder="如: Windows Server 2019" />
        </el-form-item>
        <el-form-item label="数据库类型">
          <el-input v-model="form.db_type" placeholder="如: MySQL 8.0" />
        </el-form-item>
        <el-form-item label="URL">
          <el-input v-model="form.url" placeholder="如: https://example.com" />
        </el-form-item>
        <el-form-item label="负责人">
          <el-select v-model="form.owner_id" placeholder="选择负责人" filterable style="width: 100%">
            <el-option v-for="user in users" :key="user.id" :label="user.username" :value="user.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="部门">
          <el-input v-model="form.department" placeholder="请输入部门名称" />
        </el-form-item>
        <el-form-item label="应用系统">
          <el-input v-model="form.app_system" placeholder="请输入应用系统名称" />
        </el-form-item>
        <el-form-item label="技术栈">
          <el-input v-model="form.tech_stack" placeholder="如: Vue3, FastAPI, MySQL" />
        </el-form-item>
        <el-form-item label="端口/服务">
          <el-input v-model="form.port_service" type="textarea" :rows="3" placeholder="如: 80(HTTP), 443(HTTPS), 3306(MySQL)" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleSubmit">保存</el-button>
          <el-button @click="$router.push('/admin/assets')">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { assetAPI, userAPI } from '@/api'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const users = ref([])

const form = reactive({
  ip: '',
  os: '',
  db_type: '',
  url: '',
  owner_id: null,
  department: '',
  app_system: '',
  tech_stack: '',
  port_service: ''
})

const loadUsers = async () => {
  try {
    const res = await userAPI.list()
    users.value = res
  } catch (error) {
    console.error('Failed to load users:', error)
  }
}

const handleSubmit = async () => {
  loading.value = true
  try {
    await assetAPI.create(form)
    ElMessage.success('资产创建成功')
    router.push('/admin/assets')
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadUsers()
})
</script>

<style scoped>
.asset-create {
  padding: 20px;
  max-width: 800px;
}
</style>
