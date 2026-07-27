<template>
  <div class="scanner-detail">
    <div class="page-header">
      <h2>扫描器详情</h2>
      <el-button @click="handleBack">返回</el-button>
    </div>

    <el-row :gutter="20">
      <!-- 基本信息 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>基本信息</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="ID">{{ scanner.id }}</el-descriptions-item>
            <el-descriptions-item label="名称">{{ scanner.name }}</el-descriptions-item>
            <el-descriptions-item label="类型">
              <el-tag>{{ scanner.scanner_type === 'rsas' ? '绿盟 RSAS' : scanner.scanner_type }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="IP 地址">{{ scanner.ip_address }}</el-descriptions-item>
            <el-descriptions-item label="端口">{{ scanner.port }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="getStatusType(scanner.status)">
                {{ getStatusText(scanner.status) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="用户名">{{ scanner.username }}</el-descriptions-item>
            <el-descriptions-item label="描述">{{ scanner.description || '无' }}</el-descriptions-item>
            <el-descriptions-item label="最后检查时间">
              {{ scanner.last_checked_at ? formatTime(scanner.last_checked_at) : '未检查' }}
            </el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatTime(scanner.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="更新时间">{{ formatTime(scanner.updated_at) }}</el-descriptions-item>
          </el-descriptions>

          <div style="margin-top: 20px">
            <el-button type="primary" @click="handleTestConnection">测试连接</el-button>
            <el-button @click="handleEdit">编辑</el-button>
            <el-button type="primary" @click="handleShowTasks">管理任务</el-button>
          </div>
        </el-card>
      </el-col>

      <!-- 扫描器信息（连接测试后显示） -->
      <el-col :span="12">
        <el-card shadow="hover" v-if="scannerInfo">
          <template #header>
            <span>扫描器状态</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="设备名称">{{ scannerInfo.device_name }}</el-descriptions-item>
            <el-descriptions-item label="设备类型">{{ scannerInfo.device_type }}</el-descriptions-item>
            <el-descriptions-item label="系统版本">{{ scannerInfo.version }}</el-descriptions-item>
            <el-descriptions-item label="漏洞版本">{{ scannerInfo.vul_version }}</el-descriptions-item>
            <el-descriptions-item label="运行任务数">{{ scannerInfo.task_running }}</el-descriptions-item>
            <el-descriptions-item label="CPU 使用率">{{ scannerInfo.cpu }}%</el-descriptions-item>
            <el-descriptions-item label="内存使用率">{{ scannerInfo.memory }}%</el-descriptions-item>
            <el-descriptions-item label="磁盘使用率">{{ scannerInfo.disk }}%</el-descriptions-item>
          </el-descriptions>
        </el-card>

        <el-card shadow="hover">
          <template #header>
            <span>快速创建扫描任务</span>
          </template>
          <el-form :model="quickTaskForm" label-width="100px">
            <el-form-item label="任务名称">
              <el-input v-model="quickTaskForm.task_name" placeholder="任务名称" />
            </el-form-item>
            <el-form-item label="扫描目标">
              <el-input
                v-model="quickTaskForm.targets"
                placeholder="IP 地址或网段，多个用分号分隔"
              />
            </el-form-item>
            <el-form-item label="扫描模板">
              <el-select v-model="quickTaskForm.template_id" placeholder="选择模板（可选）" clearable>
                <el-option v-for="tpl in templates" :key="tpl.id" :label="tpl.name" :value="tpl.id.toString()" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="creatingTask" @click="handleCreateTask">
                创建扫描任务
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { scannerAPI } from '@/api'

const route = useRoute()
const router = useRouter()
const creatingTask = ref(false)

const scanner = ref({})
const scannerInfo = ref(null)
const templates = ref([])

const quickTaskForm = reactive({
  task_name: '',
  targets: '',
  template_id: ''
})

const fetchScanner = async () => {
  try {
    const res = await scannerAPI.get(route.params.id)
    scanner.value = res
  } catch (error) {
    console.error('获取扫描器信息失败:', error)
    ElMessage.error('获取扫描器信息失败')
  }
}

const handleTestConnection = async () => {
  try {
    const res = await scannerAPI.testConnectionById(route.params.id)
    if (res.success) {
      ElMessage.success('连接测试成功')
      scannerInfo.value = res.scanner_info
      
      // 获取模板列表
      fetchTemplates()
    } else {
      ElMessage.error(res.message || '连接测试失败')
    }
  } catch (error) {
    console.error('测试连接失败:', error)
  }
}

const fetchTemplates = async () => {
  // TODO: 实现获取模板列表的 API
  templates.value = [
    { id: 0, name: '自动匹配扫描' },
    { id: 10, name: '端口扫描' },
    { id: 103, name: '高危漏洞扫描' }
  ]
}

const handleCreateTask = async () => {
  if (!quickTaskForm.task_name || !quickTaskForm.targets) {
    ElMessage.warning('请填写任务名称和扫描目标')
    return
  }

  try {
    creatingTask.value = true
    const payload = {
      task_name: quickTaskForm.task_name,
      targets: quickTaskForm.targets,
      template_id: quickTaskForm.template_id || null
    }
    await scannerAPI.createScanTask(route.params.id, payload)
    ElMessage.success('扫描任务创建成功')
    
    // 清空表单
    quickTaskForm.task_name = ''
    quickTaskForm.targets = ''
    quickTaskForm.template_id = ''
    
    // 跳转到任务列表
    router.push(`/admin/scanners/${route.params.id}/tasks`)
  } catch (error) {
    console.error('创建任务失败:', error)
  } finally {
    creatingTask.value = false
  }
}

const handleEdit = () => {
  router.push(`/admin/scanners/create?id=${route.params.id}`)
}

const handleShowTasks = () => {
  router.push(`/admin/scanners/${route.params.id}/tasks`)
}

const handleBack = () => {
  router.back()
}

const getStatusType = (status) => {
  const types = {
    online: 'success',
    offline: 'info',
    error: 'danger'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    online: '在线',
    offline: '离线',
    error: '错误'
  }
  return texts[status] || status
}

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  return new Date(timeStr).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchScanner()
})
</script>

<style scoped>
.scanner-detail {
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
</style>
