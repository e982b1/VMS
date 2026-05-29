<template>
  <div class="scanner-list">
    <div class="page-header">
      <h2>扫描器管理</h2>
      <el-button type="primary" @click="handleCreate">添加扫描器</el-button>
    </div>

    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="hover">
      <el-form :inline="true">
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="扫描器名称或 IP" clearable />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="searchForm.scanner_type" placeholder="全部" clearable>
            <el-option label="绿盟 RSAS" value="rsas" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.scanner_status" placeholder="全部" clearable>
            <el-option label="在线" value="online" />
            <el-option label="离线" value="offline" />
            <el-option label="错误" value="error" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">查询</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 扫描器列表 -->
    <el-card shadow="hover">
      <el-table :data="scanners" v-loading="loading" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="scanner_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag>{{ row.scanner_type === 'rsas' ? '绿盟 RSAS' : row.scanner_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="ip_address" label="IP 地址" width="150" />
        <el-table-column prop="port" label="端口" width="80" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_checked_at" label="最后检查时间" width="180">
          <template #default="{ row }">
            {{ row.last_checked_at ? formatTime(row.last_checked_at) : '未检查' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="handleTestConnection(row)">测试连接</el-button>
            <el-button size="small" @click="handleView(row)">详情</el-button>
            <el-button size="small" @click="handleEdit(row)">编辑</el-button>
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
        @current-change="fetchScanners"
        @size-change="fetchScanners"
        style="margin-top: 20px; justify-content: flex-end"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { scannerAPI } from '@/api'

const router = useRouter()
const loading = ref(false)
const scanners = ref([])
const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0
})

const searchForm = reactive({
  keyword: '',
  scanner_type: '',
  scanner_status: ''
})

const fetchScanners = async () => {
  loading.value = true
  try {
    const res = await scannerAPI.list({
      page: pagination.page,
      page_size: pagination.page_size,
      keyword: searchForm.keyword || undefined,
      scanner_type: searchForm.scanner_type || undefined,
      scanner_status: searchForm.scanner_status || undefined
    })
    scanners.value = res.items
    pagination.total = res.total
  } catch (error) {
    console.error('获取扫描器列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  fetchScanners()
}

const resetSearch = () => {
  searchForm.keyword = ''
  searchForm.scanner_type = ''
  searchForm.scanner_status = ''
  pagination.page = 1
  fetchScanners()
}

const handleCreate = () => {
  router.push('/admin/scanners/create')
}

const handleView = (row) => {
  router.push(`/admin/scanners/${row.id}`)
}

const handleEdit = (row) => {
  router.push(`/admin/scanners/create?id=${row.id}`)
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确定要删除扫描器 "${row.name}" 吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await scannerAPI.delete(row.id)
    ElMessage.success('删除成功')
    fetchScanners()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
    }
  }
}

const handleTestConnection = async (row) => {
  try {
    const res = await scannerAPI.testConnectionById(row.id)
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
      fetchScanners() // 刷新状态
    } else {
      ElMessage.error(res.message || '连接测试失败')
    }
  } catch (error) {
    console.error('测试连接失败:', error)
  }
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
  if (!timeStr) return '未检查'
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

onMounted(() => {
  fetchScanners()
})
</script>

<style scoped>
.scanner-list {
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
</style>
