<template>
  <div class="scanner-create">
    <div class="page-header">
      <h2>{{ isEdit ? '编辑扫描器' : '添加扫描器' }}</h2>
      <el-button @click="handleBack">返回</el-button>
    </div>

    <el-card>
      <el-form
        ref="formRef"
        :model="formData"
        :rules="rules"
        label-width="120px"
        class="scanner-form"
      >
        <el-form-item label="扫描器名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入扫描器名称" />
        </el-form-item>

        <el-form-item label="扫描器类型" prop="scanner_type">
          <el-select v-model="formData.scanner_type" placeholder="请选择扫描器类型">
            <el-option label="绿盟 RSAS" value="rsas" />
          </el-select>
        </el-form-item>

        <el-form-item label="IP 地址" prop="ip_address">
          <el-input v-model="formData.ip_address" placeholder="请输入扫描器 IP 地址" />
        </el-form-item>

        <el-form-item label="端口" prop="port">
          <el-input-number v-model="formData.port" :min="1" :max="65535" style="width: 100%" />
        </el-form-item>

        <el-form-item label="用户名" prop="username">
          <el-input v-model="formData.username" placeholder="请输入登录用户名" />
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input
            v-model="formData.password"
            type="password"
            placeholder="请输入登录密码"
            show-password
          />
        </el-form-item>

        <el-form-item label="描述信息" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="请输入描述信息（可选）"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit">
            {{ isEdit ? '保存' : '添加' }}
          </el-button>
          <el-button @click="handleTestConnection">测试连接</el-button>
          <el-button @click="handleBack">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scannerAPI } from '@/api'

const route = useRoute()
const router = useRouter()
const formRef = ref(null)
const submitting = ref(false)

const isEdit = computed(() => !!route.query.id)

const formData = reactive({
  name: '',
  scanner_type: 'rsas',
  ip_address: '',
  port: 443,
  username: '',
  password: '',
  description: ''
})

const rules = {
  name: [{ required: true, message: '请输入扫描器名称', trigger: 'blur' }],
  scanner_type: [{ required: true, message: '请选择扫描器类型', trigger: 'change' }],
  ip_address: [
    { required: true, message: '请输入扫描器 IP 地址', trigger: 'blur' },
    { pattern: /^[\d.]+$/, message: 'IP 地址格式不正确', trigger: 'blur' }
  ],
  port: [{ required: true, message: '请输入端口号', trigger: 'blur' }],
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const fetchScanner = async () => {
  if (!route.query.id) return
  try {
    const res = await scannerAPI.get(route.query.id)
    Object.assign(formData, {
      name: res.name,
      scanner_type: res.scanner_type,
      ip_address: res.ip_address,
      port: res.port,
      username: res.username,
      password: res.password,
      description: res.description || ''
    })
  } catch (error) {
    console.error('获取扫描器信息失败:', error)
    ElMessage.error('获取扫描器信息失败')
  }
}

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    submitting.value = true

    if (isEdit.value) {
      await scannerAPI.update(route.query.id, formData)
      ElMessage.success('更新成功')
    } else {
      await scannerAPI.create(formData)
      ElMessage.success('添加成功')
    }

    router.push('/admin/scanners')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('提交失败:', error)
    }
  } finally {
    submitting.value = false
  }
}

const handleTestConnection = async () => {
  try {
    await formRef.value.validate()
    const res = await scannerAPI.testConnection({
      ip_address: formData.ip_address,
      port: formData.port,
      username: formData.username,
      password: formData.password
    })

    if (res.success) {
      ElMessage.success('连接测试成功')
      if (res.scanner_info) {
        ElMessageBox.alert(
          `设备名称：${res.scanner_info.device_name || 'N/A'}\n` +
          `设备类型：${res.scanner_info.device_type || 'N/A'}\n` +
          `版本：${res.scanner_info.version || 'N/A'}\n` +
          `运行任务数：${res.scanner_info.task_running || 0}`,
          '扫描器信息',
          { confirmButtonText: '确定' }
        )
      }
    } else {
      ElMessage.error(res.message || '连接测试失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('测试连接失败:', error)
    }
  }
}

const handleBack = () => {
  router.back()
}

onMounted(() => {
  fetchScanner()
})
</script>

<style scoped>
.scanner-create {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
}

.scanner-form {
  max-width: 600px;
}
</style>
