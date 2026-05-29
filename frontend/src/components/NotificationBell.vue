<template>
  <div class="notification-bell">
    <el-badge :value="unreadCount" :hidden="unreadCount === 0" type="danger">
      <el-dropdown @command="handleCommand">
        <span class="bell-icon">
          <el-icon size="20"><Bell /></el-icon>
        </span>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="mark_all">全部标记为已读</el-dropdown-item>
            <el-dropdown-item command="clear">清空已读</el-dropdown-item>
            <el-dropdown-item divided command="view_all">查看全部</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </el-badge>

    <!-- 通知列表对话框 -->
    <el-dialog
      v-model="dialogVisible"
      title="我的通知"
      width="700px"
    >
      <el-tabs v-model="activeTab">
        <el-tab-pane label="全部通知" name="all">
          <el-table :data="notifications" v-loading="loading">
            <el-table-column prop="type" label="类型" width="80">
              <template #default="{ row }">
                <el-tag :type="getTypeTag(row.type)" size="small">
                  {{ getTypeText(row.type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="title" label="标题" min-width="200" />
            <el-table-column prop="content" label="内容" min-width="300" show-overflow-tooltip />
            <el-table-column prop="is_read" label="状态" width="80">
              <template #default="{ row }">
                <el-tag v-if="row.is_read" type="info" size="small">已读</el-tag>
                <el-tag v-else type="warning" size="small">未读</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="160">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
        <el-tab-pane label="未读通知" name="unread">
          <el-table :data="unreadNotifications" v-loading="loading">
            <el-table-column prop="type" label="类型" width="80">
              <template #default="{ row }">
                <el-tag :type="getTypeTag(row.type)" size="small">
                  {{ getTypeText(row.type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="title" label="标题" min-width="200" />
            <el-table-column prop="content" label="内容" min-width="300" show-overflow-tooltip />
            <el-table-column prop="created_at" label="时间" width="160">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>

      <template #footer>
        <el-button @click="dialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="handleMarkSelected">标记选中为已读</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Bell } from '@element-plus/icons-vue'
import api from '@/api'

const unreadCount = ref(0)
const loading = ref(false)
const dialogVisible = ref(false)
const activeTab = ref('all')
const notifications = ref([])
const unreadNotifications = ref([])

// 轮询间隔（毫秒）
const POLLING_INTERVAL = 30000

let pollingTimer = null

// 获取未读通知数量
const fetchUnreadCount = async () => {
  try {
    const res = await api.get('/notifications/internal/count')
    unreadCount.value = res.unread_count
  } catch (error) {
    console.error('获取未读通知数量失败:', error)
  }
}

// 获取通知列表
const fetchNotifications = async (unreadOnly = false) => {
  loading.value = true
  try {
    const res = await api.get('/notifications/internal', {
      params: { unread_only: unreadOnly, page: 1, limit: 100 }
    })
    notifications.value = res.items
  } catch (error) {
    console.error('获取通知列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 获取未读通知列表
const fetchUnreadNotifications = async () => {
  loading.value = true
  try {
    const res = await api.get('/notifications/internal', {
      params: { unread_only: true, page: 1, limit: 100 }
    })
    unreadNotifications.value = res.items
  } catch (error) {
    console.error('获取未读通知列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 标记为已读
const markAsRead = async (ids) => {
  try {
    await api.post('/notifications/internal/mark-as-read', ids)
    await fetchUnreadCount()
    await fetchNotifications()
    await fetchUnreadNotifications()
    
    const selectedItems = notifications.value.filter(n => ids.includes(n.id))
    selectedItems.forEach(item => {
      item.is_read = true
    })
    
    ElMessage.success('已标记为已读')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 全部标记为已读
const markAllAsRead = async () => {
  try {
    await api.post('/notifications/internal/mark-all-as-read')
    await fetchUnreadCount()
    await fetchNotifications()
    unreadNotifications.value = []
    ElMessage.success('已全部标记为已读')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 清空已读
const clearNotifications = async () => {
  try {
    await api.delete('/notifications/internal/clear')
    await fetchNotifications()
    ElMessage.success('已清空已读通知')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleCommand = (command) => {
  switch (command) {
    case 'mark_all':
      markAllAsRead()
      break
    case 'clear':
      clearNotifications()
      break
    case 'view_all':
      dialogVisible.value = true
      fetchNotifications()
      fetchUnreadNotifications()
      break
  }
}

const handleMarkSelected = () => {
  const selected = notifications.value
    .filter(n => !n.is_read)
    .map(n => n.id)
  
  if (selected.length === 0) {
    ElMessage.warning('没有可选中的未读通知')
    return
  }
  
  markAsRead(selected)
}

const getTypeTag = (type) => {
  const tags = {
    info: 'info',
    warning: 'warning',
    error: 'danger',
    success: 'success'
  }
  return tags[type] || 'info'
}

const getTypeText = (type) => {
  const texts = {
    info: '通知',
    warning: '警告',
    error: '错误',
    success: '成功'
  }
  return texts[type] || type
}

const formatTime = (timeStr) => {
  if (!timeStr) return '-'
  return new Date(timeStr).toLocaleString('zh-CN')
}

// 启动轮询
const startPolling = () => {
  fetchUnreadCount()
  pollingTimer = setInterval(() => {
    fetchUnreadCount()
  }, POLLING_INTERVAL)
}

// 停止轮询
const stopPolling = () => {
  if (pollingTimer) {
    clearInterval(pollingTimer)
    pollingTimer = null
  }
}

onMounted(() => {
  startPolling()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<style scoped>
.notification-bell {
  display: inline-block;
}

.bell-icon {
  cursor: pointer;
  color: #606266;
  padding: 8px;
  border-radius: 4px;
  transition: background-color 0.2s;
}

.bell-icon:hover {
  background-color: #f5f7fa;
}

:deep(.el-badge) {
  cursor: pointer;
}
</style>
