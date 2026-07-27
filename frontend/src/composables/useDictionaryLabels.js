import { reactive } from 'vue'
import api from '@/api'

const cache = {}

const defaults = {
  vuln_level: {
    critical: '严重',
    high: '高危',
    medium: '中危',
    low: '低危',
    info: '信息'
  },
  vuln_status: {
    submitted: '已提交',
    assigned: '已分派',
    fixing: '修复中',
    retest: '待复测',
    closed: '已关闭'
  }
}

const tagTypes = {
  vuln_level: {
    critical: 'danger',
    high: 'warning',
    medium: '',
    low: 'info',
    info: 'info'
  },
  vuln_status: {
    submitted: 'info',
    assigned: 'warning',
    fixing: '',
    retest: 'primary',
    closed: 'success'
  }
}

export function useDictionaryLabels(category) {
  if (!cache[category]) {
    cache[category] = reactive({ ...(defaults[category] || {}) })
    api.get(`/dictionaries/map/${category}`).then(res => {
      Object.assign(cache[category], res)
    }).catch(() => {})
  }

  const labels = cache[category]
  const getLabel = (code) => labels[code] || code
  const getTagType = (code) => (tagTypes[category] || {})[code] || ''

  return { labels, getLabel, getTagType }
}
