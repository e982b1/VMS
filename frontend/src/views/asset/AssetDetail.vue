<template>
  <div class="asset-detail" v-loading="loading">
    <el-page-header @back="$router.push('/admin/assets')" content="资产详情">
      <template #extra>
        <el-button v-if="userStore.canManageAssets" type="primary" @click="handleEdit">编辑</el-button>
      </template>
    </el-page-header>

    <el-card style="margin-top: 20px">
      <template #header>
        <span>基本信息</span>
      </template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="IP地址">{{ asset.ip || '-' }}</el-descriptions-item>
        <el-descriptions-item label="操作系统">{{ asset.os || '-' }}</el-descriptions-item>
        <el-descriptions-item label="数据库类型">{{ asset.db_type || '-' }}</el-descriptions-item>
        <el-descriptions-item label="URL">{{ asset.url || '-' }}</el-descriptions-item>
        <el-descriptions-item label="负责人">{{ asset.owner?.username || '-' }}</el-descriptions-item>
        <el-descriptions-item label="部门">{{ asset.department || '-' }}</el-descriptions-item>
        <el-descriptions-item label="应用系统">{{ asset.app_system || '-' }}</el-descriptions-item>
        <el-descriptions-item label="系统类型">
          <el-tag v-if="asset.system_type === 'internal'" type="success">内网系统</el-tag>
          <el-tag v-else-if="asset.system_type === 'internet'" type="warning">互联网系统</el-tag>
          <el-tag v-else-if="asset.system_type === 'third_party'" type="info">三方互联系统</el-tag>
          <span v-else>-</span>
        </el-descriptions-item>
        <el-descriptions-item label="技术栈" :span="2">
          <template v-if="asset.tech_stack">
            <el-tag v-for="(tag, index) in asset.tech_stack.split(',').filter(t => t.trim())" :key="index" style="margin-right: 4px; margin-bottom: 4px">
              {{ tag.trim() }}
            </el-tag>
          </template>
          <template v-else>-</template>
        </el-descriptions-item>
        <el-descriptions-item label="端口/服务" :span="2">{{ asset.port_service || '-' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ asset.created_at || '-' }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ asset.updated_at || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span>漏洞统计</span>
      </template>
      <el-row :gutter="20">
        <el-col :span="4">
          <div class="stat-item">
            <div class="stat-value">{{ stats.total }}</div>
            <div class="stat-label">总数</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-item critical">
            <div class="stat-value">{{ stats.critical_count }}</div>
            <div class="stat-label">严重</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-item high">
            <div class="stat-value">{{ stats.high_count }}</div>
            <div class="stat-label">高危</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-item medium">
            <div class="stat-value">{{ stats.medium_count }}</div>
            <div class="stat-label">中危</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-item low">
            <div class="stat-value">{{ stats.low_count }}</div>
            <div class="stat-label">低危</div>
          </div>
        </el-col>
        <el-col :span="4">
          <div class="stat-item success">
            <div class="stat-value">{{ stats.closed_count }}</div>
            <div class="stat-label">已关闭</div>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span>关联漏洞</span>
      </template>
      <el-table :data="vulnerabilities" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="title" label="漏洞标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="level" label="等级" width="80">
          <template #default="{ row }">
            <el-tag :type="getLevelType(row.level)" size="small">{{ getLevelText(row.level) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="discovered_at" label="发现日期" width="120" />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="$router.push(`/admin/vulnerabilities/${row.id}`)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card style="margin-top: 20px">
      <template #header>
        <span>变更历史</span>
      </template>
      <el-table :data="history" stripe>
        <el-table-column prop="field_name" label="变更字段" width="120" />
        <el-table-column prop="old_value" label="旧值" min-width="150" show-overflow-tooltip />
        <el-table-column prop="new_value" label="新值" min-width="150" show-overflow-tooltip />
        <el-table-column prop="created_at" label="变更时间" width="180" />
      </el-table>
    </el-card>

    <el-dialog v-model="editDialogVisible" title="编辑资产" width="600px">
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="IP 地址">
          <el-input v-model="editForm.ip" />
        </el-form-item>
        <el-form-item label="操作系统">
          <el-select v-model="editForm.os" placeholder="请选择操作系统" filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in osTypes" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="数据库类型">
          <el-select v-model="editForm.db_type" placeholder="请选择数据库类型" filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in dbTypes" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="URL">
          <el-input v-model="editForm.url" />
        </el-form-item>
        <el-form-item label="负责人">
          <el-select v-model="editForm.owner_id" placeholder="选择负责人" style="width: 100%">
            <el-option v-for="user in users" :key="user.id" :label="user.username" :value="user.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="部门">
          <el-select v-model="editForm.department" placeholder="请选择部门" filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in departments" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="应用系统">
          <el-input v-model="editForm.app_system" />
        </el-form-item>
        <el-form-item label="技术栈">
          <el-select v-model="editForm.tech_stack" placeholder="请选择技术栈（可多选）" filterable allow-create default-first-option multiple style="width: 100%">
            <el-option v-for="item in techStacks" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="端口/服务">
          <el-input v-model="editForm.port_service" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { assetAPI, userAPI, vulnerabilityAPI, dictionaryAPI } from '@/api'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const asset = ref({})
const stats = ref({})
const vulnerabilities = ref([])
const history = ref([])
const users = ref([])
const osTypes = ref([])
const dbTypes = ref([])
const departments = ref([])
const techStacks = ref([])
const loading = ref(false)
const editDialogVisible = ref(false)

const editForm = reactive({
  ip: '',
  os: '',
  db_type: '',
  url: '',
  owner_id: null,
  department: '',
  app_system: '',
  tech_stack: [],
  port_service: ''
})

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

const loadData = async () => {
  loading.value = true
  try {
    const id = route.params.id
    const [assetRes, statsRes, historyRes, vulnsRes, usersRes] = await Promise.all([
      assetAPI.get(id),
      assetAPI.getStatistics(id),
      assetAPI.getHistory(id),
      vulnerabilityAPI.list({ asset_id: id, page_size: 100 }),
      userAPI.list()
    ])
    asset.value = assetRes
    stats.value = statsRes
    history.value = historyRes
    vulnerabilities.value = vulnsRes.items || []
    users.value = usersRes
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleEdit = () => {
  Object.assign(editForm, {
    ip: asset.value.ip,
    os: asset.value.os,
    db_type: asset.value.db_type,
    url: asset.value.url,
    owner_id: asset.value.owner_id,
    department: asset.value.department,
    app_system: asset.value.app_system,
    tech_stack: asset.value.tech_stack ? asset.value.tech_stack.split(',').filter(t => t.trim()) : [],
    port_service: asset.value.port_service
  })
  editDialogVisible.value = true
}

const handleSave = async () => {
  try {
    const submitData = {
      ...editForm,
      tech_stack: Array.isArray(editForm.tech_stack) ? editForm.tech_stack.join(',') : editForm.tech_stack
    }
    await assetAPI.update(route.params.id, submitData)
    ElMessage.success('更新成功')
    editDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error('更新失败')
  }
}

const getLevelType = (level) => {
  const map = { critical: 'danger', high: 'warning', medium: '', low: 'info', info: 'info' }
  return map[level] || ''
}

const getLevelText = (level) => {
  const map = { critical: '严重', high: '高危', medium: '中危', low: '低危', info: '信息' }
  return map[level] || level
}

const getStatusType = (status) => {
  const map = { submitted: 'info', assigned: 'warning', fixing: '', retest: 'primary', closed: 'success' }
  return map[status] || ''
}

const getStatusText = (status) => {
  const map = { submitted: '已提交', assigned: '已分派', fixing: '修复中', retest: '待复测', closed: '已关闭' }
  return map[status] || status
}

onMounted(() => {
  loadData()
  loadDictionaries()
})
</script>

<style scoped>
.asset-detail {
  padding: 20px;
}

.stat-item {
  text-align: center;
  padding: 20px 0;
}

.stat-item .stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #409eff;
}

.stat-item.critical .stat-value { color: #791a1a; }
.stat-item.high .stat-value { color: #e6422e; }
.stat-item.medium .stat-value { color: #f5a623; }
.stat-item.low .stat-value { color: #4caf50; }
.stat-item.success .stat-value { color: #67c23a; }

.stat-item .stat-label {
  margin-top: 8px;
  color: #909399;
}
</style>
