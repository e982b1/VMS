<template>
  <div class="system-list">
    <div class="page-header">
      <h2>资产管理</h2>
      <p class="page-subtitle">管理系统资产信息，支持批量导入导出</p>
    </div>

    <el-card class="filter-card" shadow="hover">
      <div class="toolbar">
        <div class="actions">
          <el-input v-model="keyword" placeholder="搜索系统名称/部门" style="width: 200px" clearable @clear="loadSystems" @keyup.enter="loadSystems">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-select v-model="department" placeholder="筛选部门" style="width: 150px" clearable @change="loadSystems">
            <el-option v-for="item in deptOptions" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-select v-model="ownerId" placeholder="筛选负责人" style="width: 150px" clearable filterable @change="loadSystems">
            <el-option v-for="user in userOptions" :key="user.id" :label="user.username" :value="user.id" />
          </el-select>
          <el-select v-model="systemType" placeholder="系统类型" style="width: 150px" clearable @change="loadSystems">
            <el-option label="内网系统" value="internal" />
            <el-option label="互联网系统" value="internet" />
            <el-option label="三方互联系统" value="third_party" />
          </el-select>
          <el-button type="primary" @click="loadSystems">
            <el-icon><Search /></el-icon>搜索
          </el-button>
        </div>
        <div class="action-buttons">
          <el-button v-if="userStore.canManageAssets" type="success" @click="handleImport">
            <el-icon><Upload /></el-icon>导入
          </el-button>
          <el-button v-if="userStore.canManageAssets" type="primary" @click="$router.push('/admin/assets/create')">
            <el-icon><Plus /></el-icon>新增资产
          </el-button>
        </div>
      </div>
    </el-card>

    <el-card class="table-card" shadow="hover">
      <el-table :data="systems" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="app_system" label="系统名称" min-width="150">
          <template #default="{ row }">
            <el-link type="primary" @click="handleDrillDown(row.app_system)">{{ row.app_system }}</el-link>
          </template>
        </el-table-column>
        <el-table-column prop="department" label="部门" width="120" />
        <el-table-column prop="system_type" label="系统类型" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.system_type === 'internal'" type="success" effect="dark">内网</el-tag>
            <el-tag v-else-if="row.system_type === 'internet'" type="warning" effect="dark">互联网</el-tag>
            <el-tag v-else-if="row.system_type === 'third_party'" type="info" effect="dark">三方互联</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="owner" label="负责人" width="120">
          <template #default="{ row }">
            <div class="owner-cell">
              <el-avatar :size="24" class="owner-avatar">{{ row.owner?.username?.charAt(0)?.toUpperCase() }}</el-avatar>
              <span>{{ row.owner?.username || '-' }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="tech_stack" label="技术栈" min-width="200">
          <template #default="{ row }">
            <template v-if="row.tech_stack">
              <el-tag v-for="(tag, index) in row.tech_stack.split(',').filter(t => t.trim()).slice(0, 3)" :key="index" size="small" style="margin-right: 4px; margin-bottom: 2px">
                {{ tag.trim() }}
              </el-tag>
              <el-tag v-if="row.tech_stack.split(',').filter(t => t.trim()).length > 3" size="small">+{{ row.tech_stack.split(',').filter(t => t.trim()).length - 3 }}</el-tag>
            </template>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="total_assets" label="资产数量" width="100" />
        <el-table-column label="漏洞统计" width="200">
          <template #default="{ row }">
            <div style="display: flex; flex-wrap: wrap; gap: 4px">
              <el-tag type="danger" size="small" v-if="row.critical_vulns > 0">{{ row.critical_vulns }} 严重</el-tag>
              <el-tag type="warning" size="small" v-if="row.high_vulns > 0">{{ row.high_vulns }} 高危</el-tag>
              <el-tag type="" size="small" v-if="row.medium_vulns > 0">{{ row.medium_vulns }} 中危</el-tag>
              <el-tag type="info" size="small" v-if="row.low_vulns > 0">{{ row.low_vulns }} 低危</el-tag>
              <el-tag type="info" size="small" v-if="row.info_vulns > 0">{{ row.info_vulns }} 信息</el-tag>
              <span v-if="row.total_vulns === 0" style="color: #909399">0</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button v-if="userStore.isAdmin" type="danger" link size="small" @click="handleDeleteSystem(row)">删除系统</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-row">
        <div class="bottom-actions">
          <el-button v-if="userStore.canManageAssets" plain @click="handleExport">
            <el-icon><Download /></el-icon>导出
          </el-button>
          <el-button v-if="userStore.canManageAssets" plain @click="handleDownloadTemplate">
            <el-icon><Document /></el-icon>下载模板
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          style="justify-content: flex-end"
          @current-change="loadSystems"
          @size-change="loadSystems"
        />
      </div>
    </el-card>

    <el-dialog v-model="importDialogVisible" title="导入资产" width="400px">
      <el-upload
        ref="uploadRef"
        drag
        :auto-upload="false"
        :limit="1"
        accept=".xlsx,.xls"
        :on-change="handleFileChange"
      >
        <el-icon><UploadFilled /></el-icon>
        <div>将文件拖到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">只能上传 xlsx/xls 文件</div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleImportSubmit">确定导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Upload, Download, Plus, Document, UploadFilled } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { assetAPI, dictionaryAPI, userAPI } from '@/api'

const router = useRouter()
const userStore = useUserStore()

const systems = ref([])
const loading = ref(false)
const keyword = ref('')
const department = ref('')
const ownerId = ref(null)
const systemType = ref('')
const deptOptions = ref([])
const userOptions = ref([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const importDialogVisible = ref(false)
const uploadRef = ref()
const importFile = ref()

const loadSystems = async () => {
  loading.value = true
  try {
    const res = await assetAPI.listSystems({
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
      department: department.value || undefined,
      owner_id: ownerId.value || undefined,
      system_type: systemType.value || undefined
    })
    systems.value = res.items || res
    total.value = res.total || res.length
  } catch (error) {
    console.error('Failed to load systems:', error)
  } finally {
    loading.value = false
  }
}

const loadDictionaries = async () => {
  try {
    const res = await dictionaryAPI.list({ page_size: 1000 })
    deptOptions.value = res.items.filter(item => item.category === 'department').map(i => ({ label: i.name, value: i.name }))
  } catch (error) {
    console.error('Failed to load dictionaries:', error)
  }
}

const loadUsers = async () => {
  try {
    const res = await userAPI.list()
    userOptions.value = res
  } catch (error) {
    console.error('Failed to load users:', error)
  }
}

const handleDrillDown = (systemName) => {
  router.push({
    path: '/admin/assets/system-assets',
    query: { system: systemName }
  })
}

const handleImport = () => {
  importDialogVisible.value = true
}

const handleFileChange = (file) => {
  importFile.value = file.raw
}

const handleDownloadTemplate = async () => {
  try {
    const res = await assetAPI.downloadTemplate()
    const blob = new Blob([res], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'asset_template.xlsx'
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('模板下载成功')
  } catch (error) {
    ElMessage.error('模板下载失败')
  }
}

const handleImportSubmit = async () => {
  if (!importFile.value) {
    ElMessage.warning('请选择文件')
    return
  }
  const formData = new FormData()
  formData.append('file', importFile.value)
  try {
    await assetAPI.import(formData)
    ElMessage.success('导入成功')
    importDialogVisible.value = false
    loadSystems()
  } catch (error) {
    ElMessage.error('导入失败')
  }
}

const handleExport = async () => {
  try {
    const res = await assetAPI.export()
    const blob = new Blob([res], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'assets.xlsx'
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const handleDeleteSystem = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除系统"${row.app_system}"及其所有 ${row.total_assets} 个资产吗？此操作不可恢复。`,
      '警告',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
    await assetAPI.deleteBySystem(row.app_system)
    ElMessage.success('删除成功')
    loadSystems()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error.response?.data?.detail || '删除失败')
    }
  }
}

onMounted(() => {
  loadSystems()
  loadDictionaries()
  loadUsers()
})
</script>

<style scoped>
.system-list {
  padding: 0;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h2 {
  font-size: 20px;
  font-weight: 600;
  color: #1e293b;
  margin: 0 0 4px;
}

.page-subtitle {
  color: #64748b;
  font-size: 13px;
  margin: 0;
}

.filter-card {
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  margin-bottom: 16px;
}

:deep(.filter-card .el-card__body) {
  padding: 16px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  flex: 1;
}

.action-buttons {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.table-card {
  border-radius: 12px;
  border: 1px solid #e2e8f0;
}

.owner-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.owner-avatar {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #fff;
  font-size: 10px;
  font-weight: 600;
}

.pagination-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #f1f5f9;
}

.bottom-actions {
  display: flex;
  gap: 8px;
}

:deep(.el-table th) {
  background-color: #f8fafc;
  color: #475569;
  font-weight: 600;
}

:deep(.el-table--striped .el-table__body tr.el-table__row--striped td) {
  background-color: #fafbfc;
}

:deep(.el-table .el-link) {
  font-weight: 500;
}
</style>
