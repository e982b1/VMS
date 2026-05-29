<template>
  <div class="scanner-tasks">
    <div class="page-header">
      <h2>扫描任务管理</h2>
      <div>
        <el-button @click="handleBack">返回</el-button>
        <el-button type="primary" @click="handleCreateTask">新建任务</el-button>
      </div>
    </div>

    <!-- 筛选 -->
    <el-card class="search-card" shadow="hover">
      <el-form :inline="true">
        <el-form-item label="状态">
          <el-select v-model="statusFilter" placeholder="全部" clearable @change="fetchTasks">
            <el-option label="等待中" value="pending" />
            <el-option label="运行中" value="running" />
            <el-option label="已完成" value="completed" />
            <el-option label="失败" value="failed" />
            <el-option label="已暂停" value="paused" />
          </el-select>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 任务列表 -->
    <el-card shadow="hover">
      <el-button type="primary" @click="handleCreateTask" style="margin-bottom: 15px">
        + 新建扫描任务
      </el-button>
      <el-table :data="tasks" v-loading="loading">
        <el-table-column prop="id" label="任务 ID" width="80" />
        <el-table-column prop="task_name" label="任务名称" min-width="200" />
        <el-table-column prop="task_type" label="任务类型" width="120">
          <template #default="{ row }">
            <el-tag>
              {{ getTaskTypeText(row.task_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="targets" label="扫描目标" min-width="200" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="progress" label="进度" width="150">
          <template #default="{ row }">
            <el-progress :percentage="row.progress" :status="row.status === 'failed' ? 'exception' : undefined" />
          </template>
        </el-table-column>
        <el-table-column prop="vuln_import_status" label="漏洞导入" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.vuln_import_status === 'completed'" type="success" size="small">
              已完成 ({{ row.vuln_import_count }})
            </el-tag>
            <el-tag v-else-if="row.vuln_import_status === 'processing'" type="warning" size="small">
              进行中
            </el-tag>
            <el-tag v-else-if="row.vuln_import_status === 'failed'" type="danger" size="small">
              失败
            </el-tag>
            <el-tag v-else size="small">{{ row.vuln_import_count || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ row.start_time ? formatTime(row.start_time) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="end_time" label="结束时间" width="180">
          <template #default="{ row }">
            {{ row.end_time ? formatTime(row.end_time) : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="350" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="handleRefresh(row)">刷新</el-button>
            <el-button 
              v-if="row.status === 'completed'" 
              size="small" 
              type="primary" 
              @click="handleImportVulns(row)"
            >
              导入漏洞
            </el-button>
            <el-button 
              v-if="row.status === 'completed'" 
              size="small" 
              @click="handleViewVulns(row)"
            >
              查看漏洞
            </el-button>
            <el-button 
              v-if="row.status === 'running'" 
              size="small" 
              type="warning" 
              @click="handlePause(row)"
            >
              暂停
            </el-button>
            <el-button 
              v-if="row.status === 'paused'" 
              size="small" 
              type="success" 
              @click="handleResume(row)"
            >
              继续
            </el-button>
            <el-button 
              v-if="['running', 'paused'].includes(row.status)" 
              size="small" 
              type="danger" 
              @click="handleStop(row)"
            >
              停止
            </el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.page_size"
        :total="pagination.total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="fetchTasks"
        @size-change="fetchTasks"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>

    <!-- 创建任务对话框 -->
    <el-dialog
      v-model="dialogVisible"
      title="创建扫描任务"
      width="600px"
      :close-on-click-modal="false"
      @close="resetForm"
    >
      <el-form ref="formRef" :model="taskForm" :rules="rules" label-width="120px">
        <el-form-item label="任务名称" prop="task_name">
          <el-input v-model="taskForm.task_name" placeholder="例如：每周例行扫描" />
        </el-form-item>

        <el-form-item label="扫描目标" prop="targets">
          <el-input
            v-model="taskForm.targets"
            type="textarea"
            :rows="3"
            placeholder="IP 地址或网段，多个用分号分隔。例如：192.168.1.0/24; 192.168.2.100"
          />
        </el-form-item>

        <el-form-item label="扫描模板" prop="template_id">
          <el-select v-model="taskForm.template_id" placeholder="选择模板（可选）" clearable>
            <el-option v-for="tpl in templates" :key="tpl.id" :label="tpl.name" :value="tpl.id.toString()" />
          </el-select>
        </el-form-item>

        <el-divider content-position="left">通知设置</el-divider>
        <el-form-item label="启用通知">
          <el-switch v-model="taskForm.notify_enabled" />
        </el-form-item>

        <el-form-item label="通知接收人" v-if="taskForm.notify_enabled">
          <el-select
            v-model="taskForm.notify_receivers"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="输入邮箱地址，按回车添加"
            style="width: 100%"
          />
          <div class="form-tip">
            留空则使用通知配置中的默认接收人
          </div>
        </el-form-item>

        <el-form-item label="通知渠道" v-if="taskForm.notify_enabled">
          <el-checkbox-group v-model="taskForm.notify_channels">
            <el-checkbox label="email">邮件</el-checkbox>
            <el-checkbox label="dingtalk">钉钉</el-checkbox>
          </el-checkbox-group>
        </el-form-item>

        <el-divider content-position="left">漏洞导入</el-divider>
        <el-form-item label="自动导入漏洞">
          <el-switch v-model="taskForm.auto_import_vulns" />
          <div class="form-tip">
            开启后，扫描完成自动将结果导入漏洞库，缺失资产自动创建
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="creatingTask" @click="handleSubmit">
          确定
        </el-button>
      </template>
    </el-dialog>

    <!-- 查看漏洞对话框 -->
    <el-dialog
      v-model="vulnDialogVisible"
      title="导入的漏洞列表"
      width="900px"
    >
      <el-table :data="currentVulns" v-loading="vulnLoading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="title" label="漏洞名称" min-width="300" show-overflow-tooltip />
        <el-table-column prop="level" label="风险等级" width="100">
          <template #default="{ row }">
            <el-tag :type="getLevelType(row.level)">{{ getLevelText(row.level) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="asset_ip" label="受影响资产" width="150" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getVulnStatusType(row.status)">{{ getVulnStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="发现时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scannerAPI } from '@/api'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const tasks = ref([])
const statusFilter = ref('')

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

// 创建任务相关
const dialogVisible = ref(false)
const creatingTask = ref(false)
const templates = ref([])
const formRef = ref(null)

const taskForm = reactive({
  task_name: '',
  task_type: 'vul',
  targets: '',
  template_id: '',
  notify_enabled: true,
  notify_receivers: [],
  notify_channels: ['email', 'dingtalk'],
  auto_import_vulns: true
})

const rules = {
  task_name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  targets: [{ required: true, message: '请输入扫描目标', trigger: 'blur' }]
}

// 漏洞列表相关
const vulnDialogVisible = ref(false)
const vulnLoading = ref(false)
const currentVulns = ref([])

const fetchTasks = async () => {
  loading.value = true
  try {
    const res = await scannerAPI.listTasks(route.params.id, {
      page: pagination.page,
      page_size: pagination.page_size,
      status_filter: statusFilter.value || undefined
    })
    tasks.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('获取任务列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleRefresh = async (row) => {
  try {
    await scannerAPI.syncTaskStatus(row.id)
    ElMessage.success('状态已刷新')
    fetchTasks()
  } catch (error) {
    console.error('刷新任务状态失败:', error)
  }
}

const handlePause = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要暂停任务 "${row.task_name}" 吗？`, '确认暂停', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await scannerAPI.pauseTask(row.id)
    ElMessage.success('任务暂停成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('暂停任务失败:', error)
    }
  }
}

const handleResume = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要继续任务 "${row.task_name}" 吗？`, '确认继续', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await scannerAPI.resumeTask(row.id)
    ElMessage.success('任务继续成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('继续任务失败:', error)
    }
  }
}

const handleStop = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要停止任务 "${row.task_name}" 吗？`, '确认停止', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await scannerAPI.stopTask(row.id)
    ElMessage.success('任务停止成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('停止任务失败:', error)
    }
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除任务 "${row.task_name}" 吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await scannerAPI.deleteTask(row.id)
    ElMessage.success('任务删除成功')
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除任务失败:', error)
    }
  }
}

const handleCreateTask = () => {
  dialogVisible.value = true
}

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    creatingTask.value = true

    await scannerAPI.createScanTaskEnhanced(route.params.id, taskForm)
    ElMessage.success('任务创建成功')
    dialogVisible.value = false
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('创建任务失败:', error)
    }
  } finally {
    creatingTask.value = false
  }
}

const resetForm = () => {
  taskForm.task_name = ''
  taskForm.targets = ''
  taskForm.template_id = ''
  taskForm.notify_enabled = true
  taskForm.notify_receivers = []
  taskForm.notify_channels = ['email', 'dingtalk']
  taskForm.auto_import_vulns = true
  formRef.value?.clearValidate()
}

const handleImportVulns = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要导入任务 "${row.task_name}" 的漏洞吗？`, '确认导入', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })
    const res = await scannerAPI.importVulns(row.id)
    ElMessage.success(`导入完成：成功${res.result.success_count}个，跳过${res.result.skipped_count}个`)
    fetchTasks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('导入漏洞失败:', error)
    }
  }
}

const handleViewVulns = async (row) => {
  vulnDialogVisible.value = true
  vulnLoading.value = true
  try {
    const res = await scannerAPI.getTaskVulns(row.id, { skip: 0, limit: 100 })
    currentVulns.value = res.items
  } catch (error) {
    console.error('获取漏洞列表失败:', error)
  } finally {
    vulnLoading.value = false
  }
}

const handleBack = () => {
  router.back()
}

const getStatusType = (status) => {
  const types = {
    pending: 'info',
    running: '',
    completed: 'success',
    failed: 'danger',
    paused: 'warning'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    pending: '等待中',
    running: '运行中',
    completed: '已完成',
    failed: '失败',
    paused: '已暂停'
  }
  return texts[status] || status
}

const getLevelType = (level) => {
  const types = {
    critical: 'danger',
    high: 'danger',
    medium: 'warning',
    low: 'info',
    info: 'info'
  }
  return types[level] || 'info'
}

const getLevelText = (level) => {
  const texts = {
    critical: '严重',
    high: '高',
    medium: '中',
    low: '低',
    info: '提示'
  }
  return texts[level] || level
}

const getVulnStatusType = (status) => {
  const types = {
    submitted: 'info',
    assigned: 'warning',
    fixing: 'warning',
    retest: '',
    closed: 'success'
  }
  return types[status] || 'info'
}

const getVulnStatusText = (status) => {
  const texts = {
    submitted: '待处理',
    assigned: '已分配',
    fixing: '修复中',
    retest: '复测中',
    closed: '已关闭'
  }
  return texts[status] || status
}

const getTaskTypeText = (type) => {
  const texts = {
    vul: '漏洞扫描',
    baseline: '配置核查',
    pwd: '口令猜测',
    web: 'Web 扫描'
  }
  return texts[type] || type
}

const formatTime = (timeStr) => {
  if (!timeStr) return '-'
  return new Date(timeStr).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchTasks()
})
</script>

<style scoped>
.scanner-tasks {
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

.search-card {
  margin-bottom: 20px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}
</style>
