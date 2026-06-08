<template>
  <div class="system-list">
    <div class="toolbar">
      <h2>资产管理</h2>
      <div class="actions">
        <el-input v-model="keyword" placeholder="搜索系统名称/部门" style="width: 200px; margin-right: 10px" clearable @clear="loadSystems" @keyup.enter="loadSystems" />
        <el-select v-model="department" placeholder="筛选部门" style="width: 150px; margin-right: 10px" clearable @change="loadSystems">
          <el-option v-for="item in deptOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-select v-model="ownerId" placeholder="筛选负责人" style="width: 150px; margin-right: 10px" clearable filterable @change="loadSystems">
          <el-option v-for="user in userOptions" :key="user.id" :label="user.username" :value="user.id" />
        </el-select>
        <el-button type="primary" @click="loadSystems">搜索</el-button>
        <el-button v-if="userStore.canManageAssets" type="success" @click="handleImport">导入</el-button>
        <el-button v-if="userStore.canManageAssets" type="warning" @click="handleDownloadTemplate">下载模板</el-button>
        <el-button v-if="userStore.canManageAssets" type="info" @click="handleExport">导出</el-button>
        <el-button v-if="userStore.canManageAssets" type="primary" @click="$router.push('/admin/assets/create')">新增资产</el-button>
      </div>
    </div>

    <el-table :data="systems" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="app_system" label="系统名称" min-width="150">
        <template #default="{ row }">
          <el-link type="primary" @click="handleDrillDown(row.app_system)">{{ row.app_system }}</el-link>
        </template>
      </el-table-column>
      <el-table-column prop="department" label="部门" width="120" />
      <el-table-column prop="owner" label="负责人" width="120">
        <template #default="{ row }">
          {{ row.owner?.username || '-' }}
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
    </el-table>

    <el-pagination
      v-model:current-page="page"
      v-model:page-size="pageSize"
      :total="total"
      :page-sizes="[10, 20, 50, 100]"
      layout="total, sizes, prev, pager, next"
      style="margin-top: 20px; justify-content: flex-end"
      @current-change="loadSystems"
      @size-change="loadSystems"
    />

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
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { assetAPI, dictionaryAPI, userAPI } from '@/api'

const router = useRouter()
const userStore = useUserStore()

const systems = ref([])
const loading = ref(false)
const keyword = ref('')
const department = ref('')
const ownerId = ref(null)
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
      owner_id: ownerId.value || undefined
    })
    systems.value = res
    total.value = res.length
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

onMounted(() => {
  loadSystems()
  loadDictionaries()
  loadUsers()
})
</script>

<style scoped>
.system-list {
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
