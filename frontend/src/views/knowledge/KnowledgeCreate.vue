<template>
  <div class="knowledge-create">
    <el-page-header @back="$router.push('/admin/knowledge')" content="新建文章" />

    <el-card style="margin-top: 20px">
      <el-form :model="form" ref="formRef" label-width="100px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入文章标题" />
        </el-form-item>

        <el-form-item label="分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="选择分类" style="width: 100%">
            <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>

        <el-form-item label="相关漏洞类型" prop="related_types">
          <el-input v-model="form.related_types" placeholder="多个类型用逗号分隔，如: SQL注入,XSS" />
        </el-form-item>

        <el-form-item label="内容" prop="content">
          <el-input v-model="form.content" type="textarea" :rows="15" placeholder="支持 Markdown 格式" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleSubmit">发布</el-button>
          <el-button @click="$router.push('/admin/knowledge')">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { knowledgeAPI } from '@/api'

const router = useRouter()

const formRef = ref()
const loading = ref(false)
const categories = ref([])

const form = reactive({
  title: '',
  content: '',
  category_id: null,
  related_types: ''
})

const loadCategories = async () => {
  try {
    const res = await knowledgeAPI.getCategories()
    categories.value = res
  } catch (error) {
    console.error('Failed to load categories:', error)
  }
}

const handleSubmit = async () => {
  if (!form.title) {
    ElMessage.warning('请输入标题')
    return
  }

  loading.value = true
  try {
    await knowledgeAPI.create(form)
    ElMessage.success('发布成功')
    router.push('/admin/knowledge')
  } catch (error) {
    ElMessage.error('发布失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadCategories()
})
</script>

<style scoped>
.knowledge-create {
  padding: 20px;
  max-width: 900px;
}
</style>
