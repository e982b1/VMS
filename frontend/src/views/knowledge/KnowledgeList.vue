<template>
  <div class="knowledge-list">
    <div class="toolbar">
      <h2>知识库</h2>
      <div class="actions">
        <el-input v-model="searchKeyword" placeholder="搜索知识..." style="width: 200px; margin-right: 10px" clearable @keyup.enter="handleSearch" />
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button v-if="userStore.canManageVulnerabilities" type="primary" @click="$router.push('/admin/knowledge/create')">新建文章</el-button>
      </div>
    </div>

    <el-row :gutter="20">
      <el-col :span="6">
        <el-card>
          <template #header>
            <span>分类</span>
          </template>
          <el-tree
            :data="categories"
            :props="{ label: 'name', children: 'children' }"
            @node-click="handleCategoryClick"
            highlight-current
            default-expand-all
          />
        </el-card>
      </el-col>

      <el-col :span="18">
        <el-table :data="knowledgeList" v-loading="loading" stripe @selection-change="handleSelectionChange">
          <el-table-column type="selection" width="55" />
          <el-table-column prop="id" label="ID" width="60" />
          <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
          <el-table-column prop="category" label="分类" width="120">
            <template #default="{ row }">
              {{ row.category?.name || '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="related_types" label="相关漏洞类型" width="150">
            <template #default="{ row }">
              {{ row.related_types || '-' }}
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="180" />
          <el-table-column label="操作" width="150" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="$router.push(`/admin/knowledge/${row.id}`)">查看</el-button>
              <el-button v-if="userStore.canManageVulnerabilities" type="primary" link size="small" @click="handleEdit(row)">编辑</el-button>
              <el-button v-if="userStore.isAdmin" type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div class="batch-operations" v-if="userStore.canManageVulnerabilities && selectedRows.length > 0">
          <el-button v-if="userStore.isAdmin" type="danger" size="small" @click="handleBatchDelete">批量删除</el-button>
          <span class="selected-count">已选择 {{ selectedRows.length }} 项</span>
        </div>

        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          style="margin-top: 20px; justify-content: flex-end"
          @current-change="loadKnowledge"
          @size-change="loadKnowledge"
        />
      </el-col>
    </el-row>

    <el-dialog v-model="editDialogVisible" :title="editForm.id ? '编辑文章' : '新建文章'" width="800px">
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="标题">
          <el-input v-model="editForm.title" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editForm.category_id" placeholder="选择分类" style="width: 100%">
            <el-option v-for="cat in flatCategories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="相关漏洞类型">
          <el-input v-model="editForm.related_types" placeholder="多个类型用逗号分隔，如: SQL注入,XSS" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="editForm.content" type="textarea" :rows="15" placeholder="支持 Markdown 格式" />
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
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { knowledgeAPI } from '@/api'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

const knowledgeList = ref([])
const categories = ref([])
const loading = ref(false)
const searchKeyword = ref('')
const selectedCategoryId = ref(null)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const selectedRows = ref([])

const editDialogVisible = ref(false)
const editForm = reactive({
  id: null,
  title: '',
  content: '',
  category_id: null,
  related_types: ''
})

const flatCategories = computed(() => {
  const flatten = (cats, result = []) => {
    for (const cat of cats) {
      result.push(cat)
      if (cat.children?.length) {
        flatten(cat.children, result)
      }
    }
    return result
  }
  return flatten(categories.value)
})

const loadKnowledge = async () => {
  loading.value = true
  try {
    let res
    if (searchKeyword.value) {
      res = await knowledgeAPI.search(searchKeyword.value)
      knowledgeList.value = res.items || []
      total.value = res.total || 0
    } else {
      res = await knowledgeAPI.list({
        page: page.value,
        page_size: pageSize.value,
        category_id: selectedCategoryId.value || undefined
      })
      knowledgeList.value = res.items || []
      total.value = res.total || 0
    }
  } catch (error) {
    console.error('Failed to load knowledge:', error)
  } finally {
    loading.value = false
  }
}

const loadCategories = async () => {
  try {
    const res = await knowledgeAPI.getCategories()
    categories.value = buildTree(res)
  } catch (error) {
    console.error('Failed to load categories:', error)
  }
}

const buildTree = (list, parentId = null) => {
  return list
    .filter(item => item.parent_id === parentId)
    .map(item => ({
      ...item,
      children: buildTree(list, item.id)
    }))
}

const handleSearch = () => {
  page.value = 1
  loadKnowledge()
}

const handleCategoryClick = (data) => {
  selectedCategoryId.value = data.id
  page.value = 1
  loadKnowledge()
}

const handleEdit = (row) => {
  Object.assign(editForm, {
    id: row.id,
    title: row.title,
    content: row.content,
    category_id: row.category_id,
    related_types: row.related_types
  })
  editDialogVisible.value = true
}

const handleSave = async () => {
  try {
    const payload = {
      title: editForm.title,
      content: editForm.content || null,
      category_id: editForm.category_id,
      related_types: editForm.related_types || null
    }
    if (editForm.id) {
      await knowledgeAPI.update(editForm.id, payload)
      ElMessage.success('更新成功')
    } else {
      await knowledgeAPI.create(payload)
      ElMessage.success('创建成功')
    }
    editDialogVisible.value = false
    loadKnowledge()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该文章吗？', '提示', { type: 'warning' })
    await knowledgeAPI.delete(row.id)
    ElMessage.success('删除成功')
    loadKnowledge()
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
    ElMessage.warning('请选择至少一篇文章')
    return
  }
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedRows.value.length} 篇文章吗？`, '确认批量删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const ids = selectedRows.value.map(row => row.id)
    await knowledgeAPI.batchDelete(ids)
    ElMessage.success('批量删除成功')
    selectedRows.value = []
    loadKnowledge()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  }
}

onMounted(() => {
  loadKnowledge()
  loadCategories()
})
</script>

<style scoped>
.knowledge-list {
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
