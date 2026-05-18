<template>
  <div class="knowledge-detail" v-loading="loading">
    <el-page-header @back="$router.push('/admin/knowledge')" :content="knowledge.title">
      <template #extra>
        <el-button v-if="userStore.canManageVulnerabilities" type="primary" @click="handleEdit">编辑</el-button>
      </template>
    </el-page-header>

    <el-card style="margin-top: 20px">
      <div class="article-meta">
        <el-tag v-if="knowledge.category">{{ knowledge.category.name }}</el-tag>
        <span class="meta-item">作者：{{ knowledge.author?.username || '-' }}</span>
        <span class="meta-item">创建时间：{{ knowledge.created_at }}</span>
        <span class="meta-item">更新时间：{{ knowledge.updated_at }}</span>
      </div>
      <div class="article-tags" v-if="knowledge.related_types">
        <el-tag type="info" size="small" v-for="type in knowledge.related_types.split(',')" :key="type" style="margin-right: 8px">
          {{ type.trim() }}
        </el-tag>
      </div>
      <el-divider />
      <div class="article-content" v-html="renderedContent"></div>
      <el-divider v-if="knowledge.attachments && knowledge.attachments.length > 0" />
      <div class="article-attachments" v-if="knowledge.attachments && knowledge.attachments.length > 0">
        <h4>附件</h4>
        <el-table :data="knowledge.attachments" style="width: 100%">
          <el-table-column prop="filename" label="文件名" min-width="200" />
          <el-table-column prop="file_type" label="类型" width="100" />
          <el-table-column prop="file_size" label="大小" width="100">
            <template #default="{ row }">
              {{ formatFileSize(row.file_size) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="downloadAttachment(row)">下载</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>

    <el-dialog v-model="editDialogVisible" title="编辑文章" width="800px">
      <el-form :model="editForm" label-width="100px">
        <el-form-item label="标题">
          <el-input v-model="editForm.title" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="editForm.category_id" placeholder="选择分类" style="width: 100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="相关漏洞类型">
          <el-input v-model="editForm.related_types" placeholder="多个类型用逗号分隔" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="editForm.content" type="textarea" :rows="15" />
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
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { knowledgeAPI } from '@/api'
import { useUserStore } from '@/stores/user'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt()
const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const knowledge = ref({})
const categories = ref([])
const loading = ref(false)
const editDialogVisible = ref(false)

const editForm = reactive({
  title: '',
  content: '',
  category_id: null,
  related_types: ''
})

const renderedContent = computed(() => {
  if (knowledge.value.content) {
    return md.render(knowledge.value.content)
  }
  return ''
})

const loadData = async () => {
  loading.value = true
  try {
    const id = route.params.id
    const [knowledgeRes, categoriesRes] = await Promise.all([
      knowledgeAPI.get(id),
      knowledgeAPI.getCategories()
    ])
    knowledge.value = knowledgeRes
    categories.value = categoriesRes
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

const handleEdit = () => {
  Object.assign(editForm, {
    title: knowledge.value.title,
    content: knowledge.value.content,
    category_id: knowledge.value.category_id,
    related_types: knowledge.value.related_types
  })
  editDialogVisible.value = true
}

const handleSave = async () => {
  try {
    await knowledgeAPI.update(route.params.id, editForm)
    ElMessage.success('更新成功')
    editDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error('更新失败')
  }
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.knowledge-detail {
  padding: 20px;
}

.article-meta {
  display: flex;
  align-items: center;
  gap: 20px;
  color: #909399;
  font-size: 14px;
}

.meta-item {
  margin-right: 20px;
}

.article-tags {
  margin-top: 10px;
}

.article-content {
  line-height: 1.8;
}

.article-content :deep(h1) {
  font-size: 24px;
  margin: 20px 0;
}

.article-content :deep(h2) {
  font-size: 20px;
  margin: 16px 0;
}

.article-content :deep(pre) {
  background: #f6f8fa;
  padding: 16px;
  border-radius: 4px;
  overflow-x: auto;
}

.article-content :deep(code) {
  background: #f6f8fa;
  padding: 2px 6px;
  border-radius: 2px;
}
</style>
