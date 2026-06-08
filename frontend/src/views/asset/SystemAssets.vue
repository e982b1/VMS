<template>
  <div class="system-assets" v-loading="loading">
    <el-page-header @back="$router.push('/admin/assets')" :title="`系统资产清单 - ${systemName}`" />

    <el-card style="margin-top: 20px">
      <el-table :data="assets" stripe>
        <el-table-column prop="id" label="资产 ID" width="80" />
        <el-table-column prop="ip" label="IP 地址" min-width="150" />
        <el-table-column prop="url" label="URL" min-width="200" show-overflow-tooltip />
        <el-table-column prop="os" label="操作系统" width="120" />
        <el-table-column prop="db_type" label="数据库" width="120" />
        <el-table-column prop="port_service" label="端口/服务" min-width="200" show-overflow-tooltip />
        <el-table-column prop="owner" label="负责人" width="120">
          <template #default="{ row }">
            {{ row.owner?.username || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="漏洞统计" width="200">
          <template #default="{ row }">
            <div style="display: flex; flex-wrap: wrap; gap: 4px">
              <el-tag type="danger" size="small" v-if="row.vuln_stats?.critical > 0">{{ row.vuln_stats.critical }} 严重</el-tag>
              <el-tag type="warning" size="small" v-if="row.vuln_stats?.high > 0">{{ row.vuln_stats.high }} 高危</el-tag>
              <el-tag type="" size="small" v-if="row.vuln_stats?.medium > 0">{{ row.vuln_stats.medium }} 中危</el-tag>
              <el-tag type="info" size="small" v-if="row.vuln_stats?.low > 0">{{ row.vuln_stats.low }} 低危</el-tag>
              <span v-if="!row.vuln_stats || row.vuln_stats.total === 0" style="color: #909399">0</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="$router.push(`/admin/assets/${row.id}`)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { assetAPI } from '@/api'

const route = useRoute()
const assets = ref([])
const loading = ref(false)
const systemName = ref('')

const loadAssets = async () => {
  loading.value = true
  try {
    systemName.value = route.query.system || ''
    const res = await assetAPI.getSystemAssets(systemName.value)
    assets.value = res
  } catch (error) {
    console.error('Failed to load system assets:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadAssets()
})
</script>

<style scoped>
.system-assets {
  padding: 20px;
}
</style>
