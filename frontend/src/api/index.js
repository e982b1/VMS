import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response
      if (status === 401) {
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        router.push('/login')
        ElMessage.error('登录已过期，请重新登录')
      } else if (status === 403) {
        // 403 错误由各页面自行处理，不全局提示
        console.warn('403 Forbidden:', data?.detail || '没有权限访问该资源')
      } else if (status === 404) {
        ElMessage.error('资源不存在')
      } else if (status === 500) {
        ElMessage.error('服务器错误')
      } else {
        ElMessage.error(data.detail || '请求失败')
      }
    } else {
      ElMessage.error('网络错误')
    }
    return Promise.reject(error)
  }
)

export default api

export const authAPI = {
  login: (username, password) => api.post('/auth/login', { username, password }),
  logout: () => api.post('/auth/logout'),
  getMe: () => api.get('/auth/me'),
  changePassword: (data) => api.post('/auth/change-password', data)
}

export const userAPI = {
  list: () => api.get('/users/'),
  get: (id) => api.get(`/users/${id}`),
  create: (data) => api.post('/users/', data),
  update: (id, data) => api.put(`/users/${id}`, data),
  delete: (id) => api.delete(`/users/${id}`)
}

export const assetAPI = {
  list: (params) => api.get('/assets/', { params }),
  get: (id) => api.get(`/assets/${id}`),
  create: (data) => api.post('/assets/', data),
  update: (id, data) => api.put(`/assets/${id}`, data),
  delete: (id) => api.delete(`/assets/${id}`),
  import: (formData) => api.post('/assets/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  downloadTemplate: () => api.get('/assets/template', { responseType: 'blob' }),
  export: (params) => api.get('/assets/export', { params, responseType: 'blob' }),
  batchDelete: (ids) => api.post('/assets/batch-delete', null, {
    params: { ids: ids.join(',') },
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
  }),
  getStatistics: (id) => api.get(`/assets/${id}/statistics`),
  getHistory: (id) => api.get(`/assets/${id}/history`),
  listSystems: (params) => api.get('/assets/systems', { params }),
  getSystemAssets: (systemName, params) => api.get(`/assets/systems/${encodeURIComponent(systemName)}/assets`, { params }),
  deleteBySystem: (systemName) => api.delete(`/assets/system/${encodeURIComponent(systemName)}`)
}

export const vulnerabilityAPI = {
  list: (params) => api.get('/vulnerabilities/', { params }),
  get: (id) => api.get(`/vulnerabilities/${id}`),
  create: (data) => api.post('/vulnerabilities/', data),
  update: (id, data) => api.put(`/vulnerabilities/${id}`, data),
  delete: (id) => api.delete(`/vulnerabilities/${id}`),
  import: (data) => api.post('/vulnerabilities/import', data),
  importExcel: (formData) => api.post('/vulnerabilities/import/excel', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  downloadTemplate: () => api.get('/vulnerabilities/template', { responseType: 'blob' }),
  assign: (id, assignee_id) => api.put(`/vulnerabilities/${id}/assign`, { assignee_id }),
  bulkAssign: (vulnerability_ids, assignee_id) => api.post('/vulnerabilities/bulk-assign', { vulnerability_ids, assignee_id }),
  markFixed: (id, description) => {
    const formData = new FormData()
    if (description) formData.append('description', description)
    return api.put(`/vulnerabilities/${id}/fix`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  markFixedWithAttachment: (id, formData) => api.put(`/vulnerabilities/${id}/fix-with-attachment`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  retest: (id, data) => api.put(`/vulnerabilities/${id}/retest`, data),
  close: (id, reason, files) => {
    const formData = new FormData()
    formData.append('reason', reason)
    if (files && files.length > 0) {
      files.forEach(file => formData.append('files', file))
    }
    return api.put(`/vulnerabilities/${id}/close`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  getLogs: (id) => api.get(`/vulnerabilities/${id}/logs`),
  getRetests: (id) => api.get(`/vulnerabilities/${id}/retests`),
  getAttachments: (id) => api.get(`/vulnerabilities/${id}/attachments`),
  downloadAttachment: (vulnId, attId) => `${api.defaults.baseURL}/vulnerabilities/${vulnId}/attachments/${attId}/download`,
  previewAttachment: (vulnId, attId) => `${api.defaults.baseURL}/vulnerabilities/${vulnId}/attachments/${attId}/preview`,
  uploadAttachment: (id, formData) => api.post(`/vulnerabilities/${id}/attachments`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  bulkDelete: (ids) => api.post('/vulnerabilities/bulk-delete', { vulnerability_ids: ids }),
  toKnowledge: (id) => api.post(`/vulnerabilities/${id}/to-knowledge`),
  exportSelected: (ids) => api.post('/vulnerabilities/export', { ids }, { responseType: 'blob' })
}

export const knowledgeAPI = {
  list: (params) => api.get('/knowledge/', { params }),
  get: (id) => api.get(`/knowledge/${id}`),
  create: (data) => api.post('/knowledge/', data),
  update: (id, data) => api.put(`/knowledge/${id}`, data),
  delete: (id) => api.delete(`/knowledge/${id}`),
  search: (q) => api.get('/knowledge/search', { params: { q } }),
  recommend: (vulnType) => api.get(`/knowledge/recommend/${vulnType}`),
  getCategories: () => api.get('/knowledge/categories'),
  createCategory: (data) => api.post('/knowledge/categories', data),
  updateCategory: (id, data) => api.put(`/knowledge/categories/${id}`, data),
  deleteCategory: (id) => api.delete(`/knowledge/categories/${id}`),
  batchDelete: (ids) => api.post('/knowledge/batch-delete', null, {
    params: { ids: ids.join(',') },
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
  }),
  downloadAttachment: (knowledgeId, filename) => `${api.defaults.baseURL}/knowledge/${knowledgeId}/attachments/${filename}`
}

export const statisticsAPI = {
  getOverview: () => api.get('/statistics/overview'),
  getTrend: (days) => api.get('/statistics/trend', { params: { days } }),
  getRiskDistribution: () => api.get('/statistics/risk-distribution'),
  getDevelopers: () => api.get('/statistics/developers'),
  getDepartments: () => api.get('/statistics/departments'),
  getAssetRisk: () => api.get('/statistics/assets/risk'),
  getTopRiskAssets: (limit) => api.get('/statistics/assets/top-risk', { params: { limit } }),
  getVulnerabilityTypes: () => api.get('/statistics/vulnerability-types')
}

export const dictionaryAPI = {
  list: (params) => api.get('/dictionaries/', { params }),
  getCategories: () => api.get('/dictionaries/categories'),
  get: (id) => api.get(`/dictionaries/${id}`),
  create: (data) => api.post('/dictionaries/', data),
  update: (id, data) => api.put(`/dictionaries/${id}`, data),
  delete: (id) => api.delete(`/dictionaries/${id}`)
}

export const scannerAPI = {
  list: (params) => api.get('/scanners/', { params }),
  get: (id) => api.get(`/scanners/${id}`),
  create: (data) => api.post('/scanners/', data),
  update: (id, data) => api.put(`/scanners/${id}`, data),
  delete: (id) => api.delete(`/scanners/${id}`),
  testConnection: (data) => api.post('/scanners/test-connection', data),
  testConnectionById: (id) => api.post(`/scanners/${id}/test-connection`),
  createScanTask: (id, data) => api.post(`/scanners/${id}/scan`, data),
  createScanTaskEnhanced: (id, data) => api.post(`/scanners/${id}/scan-enhanced`, data),
  listTasks: (id, params) => api.get(`/scanners/${id}/tasks`, { params }),
  getTask: (id) => api.get(`/scanners/tasks/${id}`),
  syncTaskStatus: (id) => api.get(`/scanners/tasks/${id}/sync-status`),
  importVulns: (id) => api.post(`/scanners/tasks/${id}/import-vulns`),
  getTaskVulns: (id, params) => api.get(`/scanners/tasks/${id}/vulns`, { params }),
  pauseTask: (id) => api.post(`/scanners/tasks/${id}/pause`),
  resumeTask: (id) => api.post(`/scanners/tasks/${id}/resume`),
  stopTask: (id) => api.post(`/scanners/tasks/${id}/stop`),
  deleteTask: (id) => api.delete(`/scanners/tasks/${id}`)
}

export const notificationAPI = {
  getConfig: (configId) => api.get('/notifications/config', { params: { config_id: configId } }),
  updateConfig: (configId, data) => api.put('/notifications/config', data, { params: { config_id: configId } }),
  testEmail: (data) => api.post('/notifications/test-email', data),
  testDingTalk: (data) => api.post('/notifications/test-dingtalk', data)
}
