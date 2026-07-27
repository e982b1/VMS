<template>
  <div class="notification-config">
    <el-card>
      <template #header>
        <div class="card-header">
          <span class="title">通知配置</span>
          <el-button type="primary" @click="handleSave" :loading="saving">保存配置</el-button>
        </div>
      </template>

      <el-form :model="config" label-width="120px" size="large">
        <el-divider content-position="left">基础配置</el-divider>
        <el-form-item label="配置名称">
          <el-input v-model="config.name" placeholder="请输入配置名称" />
        </el-form-item>

        <el-divider content-position="left">邮件通知</el-divider>
        <el-form-item label="启用邮件">
          <el-switch v-model="config.smtp_enabled" />
        </el-form-item>

        <el-form-item label="SMTP 服务器" v-if="config.smtp_enabled">
          <el-input v-model="config.smtp_host" placeholder="例如：smtp.example.com" />
        </el-form-item>

        <el-form-item label="SMTP 端口" v-if="config.smtp_enabled">
          <el-input-number v-model="config.smtp_port" :min="1" :max="65535" />
        </el-form-item>

        <el-form-item label="用户名" v-if="config.smtp_enabled">
          <el-input v-model="config.smtp_user" placeholder="SMTP 用户名" />
        </el-form-item>

        <el-form-item label="密码" v-if="config.smtp_enabled">
          <el-input v-model="config.smtp_password" type="password" show-password placeholder="SMTP 密码" />
        </el-form-item>

        <el-form-item label="发件人邮箱" v-if="config.smtp_enabled">
          <el-input v-model="config.smtp_from" type="email" placeholder="发件人邮箱地址" />
        </el-form-item>

        <el-form-item label="默认接收人" v-if="config.smtp_enabled">
          <el-select
            v-model="config.default_receivers"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="输入邮箱地址，按回车添加"
            style="width: 100%"
          >
            <el-option
              v-for="email in config.default_receivers"
              :key="email"
              :label="email"
              :value="email"
            />
          </el-select>
        </el-form-item>

        <el-form-item v-if="config.smtp_enabled">
          <el-button @click="testEmail">发送测试邮件</el-button>
        </el-form-item>

        <el-divider content-position="left">钉钉通知</el-divider>
        <el-form-item label="启用钉钉">
          <el-switch v-model="config.dingtalk_enabled" />
        </el-form-item>

        <el-form-item label="Webhook 地址" v-if="config.dingtalk_enabled">
          <el-input
            v-model="config.dingtalk_webhook"
            type="textarea"
            rows="3"
            placeholder="钉钉机器人 Webhook 地址"
          />
        </el-form-item>

        <el-form-item label="加签密钥" v-if="config.dingtalk_enabled">
          <el-input
            v-model="config.dingtalk_secret"
            type="password"
            show-password
            placeholder="可选，钉钉加签密钥"
          />
        </el-form-item>

        <el-form-item label="默认接收人" v-if="config.dingtalk_enabled">
          <el-select
            v-model="config.default_dingtalk_receivers"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="输入钉钉用户 ID，按回车添加"
            style="width: 100%"
          >
            <el-option
              v-for="uid in config.default_dingtalk_receivers"
              :key="uid"
              :label="uid"
              :value="uid"
            />
          </el-select>
        </el-form-item>

        <el-form-item v-if="config.dingtalk_enabled">
          <el-button @click="testDingTalk">发送测试消息</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { notificationAPI } from '@/api'

const config = ref({
  name: '默认配置',
  smtp_enabled: false,
  smtp_host: '',
  smtp_port: 587,
  smtp_user: '',
  smtp_password: '',
  smtp_from: '',
  default_receivers: [],
  dingtalk_enabled: false,
  dingtalk_webhook: '',
  dingtalk_secret: '',
  default_dingtalk_receivers: [],
  is_default: false
})

const saving = ref(false)

const loadConfig = async () => {
  try {
    const data = await notificationAPI.getConfig()
    config.value = {
      name: data.name || '默认配置',
      smtp_enabled: data.smtp_enabled ?? false,
      smtp_host: data.smtp_host || '',
      smtp_port: data.smtp_port ?? 587,
      smtp_user: data.smtp_user || '',
      smtp_password: data.smtp_password || '',
      smtp_from: data.smtp_from || '',
      default_receivers: data.default_receivers || [],
      dingtalk_enabled: data.dingtalk_enabled ?? false,
      dingtalk_webhook: data.dingtalk_webhook || '',
      dingtalk_secret: data.dingtalk_secret || '',
      default_dingtalk_receivers: data.default_dingtalk_receivers || [],
      is_default: data.is_default ?? false
    }
  } catch (error) {
    if (error.response?.status === 404) {
      ElMessage.info('暂无配置，请创建新配置')
    } else {
      ElMessage.error('加载配置失败')
    }
  }
}

const handleSave = async () => {
  saving.value = true
  try {
    await notificationAPI.updateConfig(null, config.value)
    ElMessage.success('保存成功')
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const testEmail = async () => {
  if (!config.value.smtp_enabled) {
    ElMessage.warning('请先启用邮件通知')
    return
  }

  const testEmail = config.value.default_receivers?.[0] || ''
  if (!testEmail) {
    ElMessage.warning('请先配置默认接收人')
    return
  }

  try {
    await notificationAPI.testEmail({
      to: testEmail,
      subject: '[VMS] 邮件测试',
      content: '这是一封测试邮件，用于验证邮件通知配置是否正确。'
    })
    ElMessage.success('测试邮件发送成功')
  } catch (error) {
    ElMessage.error('测试邮件发送失败')
  }
}

const testDingTalk = async () => {
  if (!config.value.dingtalk_enabled) {
    ElMessage.warning('请先启用钉钉通知')
    return
  }

  try {
    await notificationAPI.testDingTalk({
      content: '【VMS 系统测试】\n这是一条测试消息，用于验证钉钉通知配置是否正确。',
      msgtype: 'text'
    })
    ElMessage.success('测试消息发送成功')
  } catch (error) {
    ElMessage.error('测试消息发送失败')
  }
}

onMounted(() => {
  loadConfig()
})
</script>

<style scoped>
.notification-config {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.title {
  font-size: 18px;
  font-weight: bold;
}

:deep(.el-divider__text) {
  font-weight: bold;
  font-size: 14px;
}
</style>
