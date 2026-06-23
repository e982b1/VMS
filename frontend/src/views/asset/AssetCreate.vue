<template>
  <div class="asset-create">
    <el-page-header @back="$router.push('/admin/assets')" content="新增资产" />

    <el-card style="margin-top: 20px">
      <el-form :model="form" ref="formRef" label-width="100px">
        <el-form-item label="系统名称" required>
          <el-input v-model="form.app_system" placeholder="请输入应用系统名称" />
        </el-form-item>
        <el-form-item label="IP 地址" required>
          <el-input v-model="form.ip" placeholder="请输入 IP 地址，多个 IP 用分号 (;) 分隔" />
          <div class="form-tip">支持多个 IP 地址，使用分号 (;) 分隔，例如：192.168.1.1;192.168.1.2</div>
        </el-form-item>
        <el-form-item label="URL">
          <el-input v-model="form.url" placeholder="如：https://example.com" />
        </el-form-item>
        <el-form-item label="操作系统">
          <el-select v-model="form.os" placeholder="请选择操作系统" filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in osTypes" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="数据库类型">
          <el-select v-model="form.db_type" placeholder="请选择数据库类型" filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in dbTypes" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="负责人">
          <el-select v-model="form.owner_id" placeholder="选择负责人" filterable style="width: 100%">
            <el-option v-for="user in users" :key="user.id" :label="user.username" :value="user.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="部门">
          <el-select v-model="form.department" placeholder="请选择部门" filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in departments" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="系统类型">
          <el-select v-model="form.system_type" placeholder="请选择系统类型" style="width: 100%">
            <el-option label="内网系统" value="internal" />
            <el-option label="互联网系统" value="internet" />
            <el-option label="三方互联系统" value="third_party" />
          </el-select>
        </el-form-item>
        <el-form-item label="技术栈">
          <el-select v-model="form.tech_stack" placeholder="请选择技术栈（可多选）" filterable allow-create default-first-option multiple style="width: 100%">
            <el-option v-for="item in techStacks" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="端口/服务">
          <el-input v-model="form.port_service" type="textarea" :rows="3" placeholder="如：80(HTTP), 443(HTTPS), 3306(MySQL)" />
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
import { assetAPI, userAPI, dictionaryAPI } from '@/api'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const users = ref([])
const osTypes = ref([])
const dbTypes = ref([])
const departments = ref([])
const techStacks = ref([])

const form = reactive({
  app_system: '',
  ip: '',
  os: '',
  db_type: '',
  url: '',
  owner_id: null,
  department: '',
  tech_stack: [],
  port_service: '',
  system_type: 'internal'
})

const loadUsers = async () => {
  try {
    const res = await userAPI.list()
    users.value = res
  } catch (error) {
    console.error('Failed to load users:', error)
  }
}

const loadDictionaries = async () => {
  try {
    const res = await dictionaryAPI.list({ page_size: 1000 })
    osTypes.value = res.items.filter(item => item.category === 'os_type').map(i => ({ label: i.name, value: i.name }))
    dbTypes.value = res.items.filter(item => item.category === 'db_type').map(i => ({ label: i.name, value: i.name }))
    departments.value = res.items.filter(item => item.category === 'department').map(i => ({ label: i.name, value: i.name }))
    techStacks.value = res.items.filter(item => item.category === 'tech_stack').map(i => ({ label: i.name, value: i.name }))
  } catch (error) {
    console.error('Failed to load dictionaries:', error)
  }
}

const handleSubmit = async () => {
  loading.value = true
  try {
    if (!form.app_system || !form.ip) {
      ElMessage.warning('系统名称和 IP 地址为必填项')
      loading.value = false
      return
    }
    
    const submitData = {
      ...form,
      tech_stack: Array.isArray(form.tech_stack) ? form.tech_stack.join(',') : form.tech_stack
    }
    await assetAPI.create(submitData)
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
  loadDictionaries()
})
</script>

<style scoped>
.asset-create {
  padding: 20px;
  max-width: 800px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
