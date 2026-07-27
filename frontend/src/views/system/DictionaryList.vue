<template>
  <div class="dictionary-page">
    <el-card>
      <div class="page-header">
        <h2>数据字典管理</h2>
        <el-button v-if="userStore.canManageVulnerabilities" type="primary" @click="showAddDialog">新增字典项</el-button>
      </div>

      <el-form :inline="true" class="search-form">
        <el-form-item label="类别">
          <el-select v-model="searchCategory" placeholder="全部类别" clearable @change="loadDictionaries">
            <el-option label="部门列表" value="department" />
            <el-option label="漏洞来源" value="vuln_source" />
            <el-option label="漏洞类型" value="vuln_type" />
            <el-option label="技术栈" value="tech_stack" />
            <el-option label="操作系统" value="os_type" />
            <el-option label="数据库类型" value="db_type" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="keyword" placeholder="搜索字典名称" clearable @keyup.enter="loadDictionaries" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadDictionaries">搜索</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="items" v-loading="loading" border style="width: 100%">
        <el-table-column prop="category" label="类别" width="120">
          <template #default="{ row }">
            {{ categoryLabels[row.category] || row.category }}
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="200" />
        <el-table-column prop="code" label="编码" width="150" />
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column prop="sort_order" label="排序" width="80" />
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button v-if="userStore.canManageVulnerabilities" type="primary" link size="small" @click="showEditDialog(row)">编辑</el-button>
            <el-button v-if="userStore.isAdmin" type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        style="margin-top: 20px; justify-content: flex-end"
        @current-change="loadDictionaries"
      />
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑字典项' : '新增字典项'" width="500px">
      <el-form ref="formRef" :model="formData" label-width="80px">
        <el-form-item label="类别" prop="category" :rules="{ required: true, message: '请选择类别', trigger: 'change' }">
          <el-select v-model="formData.category" placeholder="请选择类别" style="width: 100%" :disabled="isEdit">
            <el-option label="部门列表" value="department" />
            <el-option label="漏洞来源" value="vuln_source" />
            <el-option label="漏洞类型" value="vuln_type" />
            <el-option label="技术栈" value="tech_stack" />
            <el-option label="操作系统" value="os_type" />
            <el-option label="数据库类型" value="db_type" />
          </el-select>
        </el-form-item>
        <el-form-item label="名称" prop="name" :rules="{ required: true, message: '请输入名称', trigger: 'blur' }">
          <el-input v-model="formData.name" placeholder="请输入名称" />
        </el-form-item>
        <el-form-item label="编码" prop="code">
          <el-input v-model="formData.code" placeholder="请输入编码（可选）" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="formData.description" type="textarea" :rows="3" placeholder="请输入描述" />
        </el-form-item>
        <el-form-item label="排序" prop="sort_order">
          <el-input-number v-model="formData.sort_order" :min="0" :max="999" />
        </el-form-item>
        <el-form-item label="状态" prop="is_active">
          <el-switch v-model="formData.is_active" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { dictionaryAPI } from '@/api'

const userStore = useUserStore()

const categoryLabels = {
  department: '部门列表',
  vuln_source: '漏洞来源',
  vuln_type: '漏洞类型',
  tech_stack: '技术栈',
  os_type: '操作系统',
  db_type: '数据库类型'
}

const loading = ref(false)
const submitting = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const searchCategory = ref('')
const keyword = ref('')

const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)
const formData = reactive({
  category: '',
  name: '',
  code: '',
  description: '',
  sort_order: 0,
  is_active: 1
})

onMounted(() => {
  loadDictionaries()
})

const loadDictionaries = async () => {
  loading.value = true
  try {
    const res = await dictionaryAPI.list({
      page: page.value,
      page_size: pageSize.value,
      category: searchCategory.value || undefined,
      keyword: keyword.value || undefined
    })
    items.value = res.items
    total.value = res.total
  } catch (error) {
    ElMessage.error('加载数据字典失败')
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchCategory.value = ''
  keyword.value = ''
  page.value = 1
  loadDictionaries()
}

const showAddDialog = () => {
  isEdit.value = false
  Object.assign(formData, {
    id: undefined,
    category: '',
    name: '',
    code: '',
    description: '',
    sort_order: 0,
    is_active: 1
  })
  dialogVisible.value = true
}

const showEditDialog = (row) => {
  isEdit.value = true
  Object.assign(formData, {
    id: row.id,
    category: row.category,
    name: row.name,
    code: row.code,
    description: row.description,
    sort_order: row.sort_order,
    is_active: row.is_active
  })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitting.value = true
    try {
      const submitData = {
        ...formData,
        is_active: formData.is_active ? 1 : 0
      }
      if (isEdit.value) {
        await dictionaryAPI.update(formData.id, submitData)
        ElMessage.success('更新成功')
      } else {
        await dictionaryAPI.create(formData)
        ElMessage.success('创建成功')
      }
      dialogVisible.value = false
      loadDictionaries()
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || '操作失败')
    } finally {
      submitting.value = false
    }
  })
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该字典项吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await dictionaryAPI.delete(row.id)
    ElMessage.success('删除成功')
    loadDictionaries()
  } catch {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}
</script>

<style scoped>
.dictionary-page {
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
  font-size: 18px;
  font-weight: 500;
}

.search-form {
  margin-bottom: 20px;
}
</style>
