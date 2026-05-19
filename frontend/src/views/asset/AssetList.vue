<template>
  <div class="asset-list">
    <div class="toolbar">
      <h2>资产管理</h2>
      <div class="actions">
        <el-input v-model="keyword" placeholder="搜索IP/URL/应用系统" style="width: 200px; margin-right: 10px" clearable @clear="loadAssets" @keyup.enter="loadAssets" />
        <el-select v-model="department" placeholder="筛选部门" style="width: 150px; margin-right: 10px" clearable @change="loadAssets">
          <el-option v-for="item in deptOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-button type="primary" @click="loadAssets">搜索</el-button>
        <el-button v-if="userStore.canManageAssets" type="success" @click="handleImport">导入</el-button>
        <el-button v-if="userStore.canManageAssets" type="warning" @click="handleDownloadTemplate">下载模板</el-button>
        <el-button v-if="userStore.canManageAssets" type="info" @click="handleExport">导出</el-button>
        <el-button v-if="userStore.canManageAssets" type="primary" @click="$router.push('/admin/assets/create')">新增资产</el-button>
      </div>
    </div>

    <el-table :data="assets" v-loading="loading" stripe @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" />
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="ip" label="IP地址" width="130" />
      <el-table-column prop="os" label="操作系统" width="100" />
      <el-table-column prop="app_system" label="应用系统" min-width="120" />
      <el-table-column prop="department" label="部门" width="100" />
      <el-table-column prop="owner" label="负责人" width="100">
        <template #default="{ row }">
          {{ row.owner?.username || '-' }}
        </template>
      </el-table-column>
      <el-table-column prop="tech_stack" label="技术栈" min-width="150">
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
      <el-table-column label="漏洞统计" width="150">
        <template #default="{ row }">
          <el-tag type="danger" size="small" v-if="row.vuln_stats?.critical > 0">{{ row.vuln_stats.critical }} 严重</el-tag>
          <el-tag type="warning" size="small" v-if="row.vuln_stats?.high > 0">{{ row.vuln_stats.high }} 高危</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="$router.push(`/admin/assets/${row.id}`)">详情</el-button>
          <el-button v-if="userStore.canManageAssets" type="primary" link size="small" @click="handleEdit(row)">编辑</el-button>
          <el-button v-if="userStore.isAdmin" type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="batch-operations" v-if="userStore.canManageAssets && selectedRows.length > 0">
      <el-button v-if="userStore.isAdmin" type="danger" size="small" @click="handleBatchDelete" :disabled="selectedRows.length === 0">批量删除</el-button>
      <span class="selected-count">已选择 {{ selectedRows.length }} 项</span>
    </div>

    <el-pagination
      v-model:current-page="page"
      v-model:page-size="pageSize"
      :total="total"
      :page-sizes="[10, 20, 50, 100]"
      layout="total, sizes, prev, pager, next"
      style="margin-top: 20px; justify-content: flex-end"
      @current-change="loadAssets"
      @size-change="loadAssets"
    />

    <el-dialog v-model="editDialogVisible" :title="editForm.id ? '编辑资产' : '新增资产'" width="600px">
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
            <el-option v-for="item in deptOptions" :key="item.value" :label="item.label" :value="item.value" />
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { assetAPI, userAPI, dictionaryAPI } from '@/api'

const userStore = useUserStore()

const assets = ref([])
const loading = ref(false)
const keyword = ref('')
const department = ref('')
const departments = ref([])
const deptOptions = ref([])
const osTypes = ref([])
const dbTypes = ref([])
const techStacks = ref([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const users = ref([])

const editDialogVisible = ref(false)
const importDialogVisible = ref(false)
const uploadRef = ref()
const importFile = ref()
const selectedRows = ref([])

const editForm = reactive({
  id: null,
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

const loadAssets = async () => {
  loading.value = true
  try {
    const res = await assetAPI.list({
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
      department: department.value || undefined
    })
    assets.value = res
    total.value = res.length
  } catch (error) {
    console.error('Failed to load assets:', error)
  } finally {
    loading.value = false
  }
}

const loadUsers = async () => {
  try {
    const res = await userAPI.list()
    users.value = res
  } catch (error) {
    console.error('Failed to load users:', error)
  }
}

const loadDepartments = async () => {
  const allAssets = await assetAPI.list({ page_size: 1000 })
  const depts = [...new Set(allAssets.map(a => a.department).filter(Boolean))]
  departments.value = depts
}

const loadDictionaries = async () => {
  try {
    const res = await dictionaryAPI.list({ page_size: 1000 })
    deptOptions.value = res.items.filter(item => item.category === 'department').map(i => ({ label: i.name, value: i.name }))
    osTypes.value = res.items.filter(item => item.category === 'os_type').map(i => ({ label: i.name, value: i.name }))
    dbTypes.value = res.items.filter(item => item.category === 'db_type').map(i => ({ label: i.name, value: i.name }))
    techStacks.value = res.items.filter(item => item.category === 'tech_stack').map(i => ({ label: i.name, value: i.name }))
  } catch (error) {
    console.error('Failed to load dictionaries:', error)
  }
}

const handleEdit = (row) => {
  Object.assign(editForm, {
    id: row.id,
    ip: row.ip,
    os: row.os,
    db_type: row.db_type,
    url: row.url,
    owner_id: row.owner_id,
    department: row.department,
    app_system: row.app_system,
    tech_stack: row.tech_stack ? row.tech_stack.split(',').filter(t => t.trim()) : [],
    port_service: row.port_service
  })
  editDialogVisible.value = true
}

const handleSave = async () => {
  try {
    const submitData = {
      ...editForm,
      tech_stack: Array.isArray(editForm.tech_stack) ? editForm.tech_stack.join(',') : editForm.tech_stack
    }
    if (editForm.id) {
      await assetAPI.update(editForm.id, submitData)
      ElMessage.success('更新成功')
    } else {
      await assetAPI.create(submitData)
      ElMessage.success('创建成功')
    }
    editDialogVisible.value = false
    loadAssets()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该资产吗？', '提示', { type: 'warning' })
    await assetAPI.delete(row.id)
    ElMessage.success('删除成功')
    loadAssets()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleSelectionChange = (selection) => {
  selectedRows.value = selection
}

const handleBatchDelete = async () => {
  if (selectedRows.value.length === 0) {
    ElMessage.warning('请选择至少一个资产')
    return
  }
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedRows.value.length} 个资产吗？`, '确认批量删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const ids = selectedRows.value.map(row => row.id)
    await assetAPI.batchDelete(ids)
    ElMessage.success('批量删除成功')
    selectedRows.value = []
    loadAssets()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  }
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
    loadAssets()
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

onMounted(() => {
  loadAssets()
  loadUsers()
  loadDepartments()
  loadDictionaries()
})
</script>

<style scoped>
.asset-list {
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

.actions {
  display: flex;
  align-items: center;
}
</style>
