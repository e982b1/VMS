import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authAPI } from '@/api'
import router from '@/router'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isSecurity = computed(() => user.value?.role === 'security')
  const isDeveloper = computed(() => user.value?.role === 'developer')
  const canManageAssets = computed(() => isAdmin.value || isSecurity.value)
  const canManageVulnerabilities = computed(() => isAdmin.value || isSecurity.value)

  async function login(username, password) {
    const res = await authAPI.login(username, password)
    token.value = res.access_token
    user.value = res.user
    localStorage.setItem('token', res.access_token)
    localStorage.setItem('user', JSON.stringify(res.user))
    return res
  }

  async function logout() {
    try {
      await authAPI.logout()
    } catch {
    } finally {
      token.value = ''
      user.value = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    }
  }

  async function fetchCurrentUser() {
    if (!token.value) return null
    try {
      const res = await authAPI.getMe()
      user.value = res
      localStorage.setItem('user', JSON.stringify(res))
      return res
    } catch {
      logout()
      return null
    }
  }

  return {
    token,
    user,
    isLoggedIn,
    isAdmin,
    isSecurity,
    isDeveloper,
    canManageAssets,
    canManageVulnerabilities,
    login,
    logout,
    fetchCurrentUser
  }
})
