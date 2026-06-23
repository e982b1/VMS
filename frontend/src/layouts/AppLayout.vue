<template>
  <el-container class="app-layout">
    <el-aside :class="{ collapsed: isCollapse }">
      <div class="logo" @click="isCollapse = !isCollapse">
        <div class="logo-content">
          <div class="logo-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
          </div>
          <span v-if="!isCollapse" class="logo-text">漏洞管理系统</span>
        </div>
      </div>
      <el-menu
        :default-active="$route.path"
        :collapse="isCollapse"
        router
      >
        <el-menu-item index="/admin/dashboard">
          <el-icon><HomeFilled /></el-icon>
          <template #title>仪表盘</template>
        </el-menu-item>
        <el-menu-item index="/admin/assets">
          <el-icon><Box /></el-icon>
          <template #title>资产管理</template>
        </el-menu-item>
        <el-menu-item index="/admin/vulnerabilities">
          <el-icon><Warning /></el-icon>
          <template #title>漏洞管理</template>
        </el-menu-item>
        <el-menu-item index="/admin/knowledge">
          <el-icon><Document /></el-icon>
          <template #title>知识库</template>
        </el-menu-item>
        <el-menu-item index="/admin/statistics">
          <el-icon><DataAnalysis /></el-icon>
          <template #title>统计分析</template>
        </el-menu-item>
        <el-menu-item v-if="userStore.isAdmin" index="/admin/scanners">
          <el-icon><Monitor /></el-icon>
          <template #title>扫描器管理</template>
        </el-menu-item>
        <el-sub-menu v-if="userStore.isAdmin" index="/admin/system">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统管理</span>
          </template>
          <el-menu-item index="/admin/users">
            <el-icon><User /></el-icon>
            <template #title>用户管理</template>
          </el-menu-item>
          <el-menu-item index="/admin/dictionaries">
            <el-icon><Document /></el-icon>
            <template #title>数据字典</template>
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header>
        <div class="header-left">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/admin/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-for="item in breadcrumbs" :key="item.path">{{ item.name }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <NotificationBell />
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" class="user-avatar">{{ userStore.user?.username?.charAt(0)?.toUpperCase() }}</el-avatar>
              <span class="username">{{ userStore.user?.username }}</span>
              <el-tag size="small" :type="roleTagType">{{ roleText }}</el-tag>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="changePassword">
                  <el-icon><Key /></el-icon>修改密码
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>

    <el-dialog v-model="changePwdVisible" title="修改密码" width="450px">
      <el-form :model="pwdForm" :rules="pwdRules" ref="pwdFormRef" label-width="80px">
        <el-form-item label="旧密码" prop="old_password">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码" prop="new_password">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm_password">
          <el-input v-model="pwdForm.confirm_password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="changePwdVisible = false">取消</el-button>
        <el-button type="primary" @click="handleChangePassword">确认修改</el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useRouter } from 'vue-router'
import { HomeFilled, Box, Warning, Document, DataAnalysis, Setting, User, Monitor, Fold, ArrowDown, Key, SwitchButton } from '@element-plus/icons-vue'
import { ElMessage, ElIcon } from 'element-plus'
import { authAPI } from '@/api'
import NotificationBell from '@/components/NotificationBell.vue'

const route = useRoute()
const userStore = useUserStore()
const router = useRouter()

const isCollapse = ref(false)

const breadcrumbs = computed(() => {
  const matched = route.matched.filter(item => item.meta?.title)
  return matched.map(item => ({ path: item.path, name: item.meta.title }))
})

const roleText = computed(() => {
  const role = userStore.user?.role
  if (role === 'admin') return '管理员'
  if (role === 'security') return '安全人员'
  return '开发人员'
})

const roleTagType = computed(() => {
  const role = userStore.user?.role
  if (role === 'admin') return 'danger'
  if (role === 'security') return 'warning'
  return 'info'
})

const changePwdVisible = ref(false)
const pwdFormRef = ref()
const pwdForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const validateConfirm = (rule, value, callback) => {
  if (value !== pwdForm.new_password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const pwdRules = {
  old_password: [{ required: true, message: '请输入旧密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' },
    { pattern: /[a-z]/, message: '密码必须包含小写字母', trigger: 'blur' },
    { pattern: /[A-Z]/, message: '密码必须包含大写字母', trigger: 'blur' },
    { pattern: /[0-9]/, message: '密码必须包含数字', trigger: 'blur' },
    { pattern: /[^a-zA-Z0-9]/, message: '密码必须包含特殊字符', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}

const handleCommand = async (command) => {
  if (command === 'logout') {
    await userStore.logout()
    router.push('/login')
  } else if (command === 'changePassword') {
    pwdForm.old_password = ''
    pwdForm.new_password = ''
    pwdForm.confirm_password = ''
    changePwdVisible.value = true
  }
}

const handleChangePassword = async () => {
  const valid = await pwdFormRef.value.validate().catch(() => false)
  if (!valid) return

  try {
    await authAPI.changePassword({
      old_password: pwdForm.old_password,
      new_password: pwdForm.new_password
    })
    ElMessage.success('密码修改成功')
    changePwdVisible.value = false
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '修改密码失败')
  }
}
</script>

<style scoped>
.app-layout {
  height: 100vh;
}

.el-aside {
  background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
  width: 220px !important;
  min-width: 220px !important;
  max-width: 220px !important;
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
  overflow: hidden;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
}

.el-aside.collapsed {
  width: 64px !important;
  min-width: 64px !important;
  max-width: 64px !important;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  transition: background-color 0.2s ease;
}

.logo:hover {
  background-color: rgba(255, 255, 255, 0.05);
}

.logo-content {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 16px;
}

.logo-icon {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #4facfe;
  flex-shrink: 0;
}

.logo-icon svg {
  width: 24px;
  height: 24px;
}

.logo-text {
  color: #f1f5f9;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.5px;
  white-space: nowrap;
}

.el-menu {
  border: none;
  background: transparent;
  padding: 8px;
  --el-menu-text-color: #e2e8f0;
  --el-menu-bg-color: transparent;
  --el-menu-hover-bg-color: rgba(99, 102, 241, 0.15);
  --el-menu-active-color: #6366f1;
}

:deep(.el-menu-item),
:deep(.el-sub-menu__title) {
  border-radius: 8px;
  margin-bottom: 4px;
  transition: all 0.2s ease;
  color: #e2e8f0;
}

:deep(.el-menu-item:hover),
:deep(.el-sub-menu__title:hover) {
  background-color: rgba(99, 102, 241, 0.15) !important;
  color: #ffffff !important;
}

:deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(99, 102, 241, 0.3) 0%, rgba(139, 92, 246, 0.15) 100%) !important;
  color: #ffffff !important;
  font-weight: 600;
}

:deep(.el-menu-item.is-active::before) {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 60%;
  background: linear-gradient(180deg, #6366f1 0%, #8b5cf6 100%);
  border-radius: 0 2px 2px 0;
}

:deep(.el-menu-item),
:deep(.el-sub-menu__title) {
  display: flex !important;
  justify-content: flex-start !important;
  align-items: center !important;
  text-align: left !important;
  padding-left: 16px !important;
}

:deep(.el-menu-item .el-icon),
:deep(.el-sub-menu__title .el-icon) {
  margin-right: 10px !important;
  font-size: 18px;
}

:deep(.el-menu--collapse) {
  padding: 8px 4px;
}

:deep(.el-menu--collapse .el-menu-item) {
  display: flex !important;
  justify-content: center !important;
  align-items: center !important;
  padding-left: 0 !important;
}

:deep(.el-menu--collapse .el-menu-item .el-icon) {
  margin: 0 !important;
  display: flex !important;
  font-size: 20px;
}

:deep(.el-menu--collapse .el-menu-item span),
:deep(.el-menu--collapse .el-menu-item .el-menu-title) {
  display: none !important;
}

.el-header {
  background: #fff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  border-bottom: 1px solid #f0f0f0;
}

.header-left {
  flex: 1;
}

:deep(.el-breadcrumb__item:last-child .el-breadcrumb__inner) {
  color: #303133;
  font-weight: 500;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-info {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 12px;
  border-radius: 8px;
  transition: background-color 0.2s ease;
}

.user-info:hover {
  background-color: #f5f7fa;
}

.user-avatar {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #fff;
  font-weight: 600;
}

.username {
  color: #303133;
  font-weight: 500;
}

.el-main {
  background-color: #f5f7fa;
  padding: 20px;
}
</style>
