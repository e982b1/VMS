import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { public: true }
  },
  {
    path: '/',
    redirect: '/admin/dashboard'
  },
  {
    path: '/admin',
    component: () => import('@/layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue')
      },
      {
        path: 'assets',
        name: 'Assets',
        component: () => import('@/views/asset/AssetList.vue')
      },
      {
        path: 'assets/create',
        name: 'AssetCreate',
        component: () => import('@/views/asset/AssetCreate.vue')
      },
      {
        path: 'assets/:id',
        name: 'AssetDetail',
        component: () => import('@/views/asset/AssetDetail.vue')
      },
      {
        path: 'vulnerabilities',
        name: 'Vulnerabilities',
        component: () => import('@/views/vulnerability/VulnerabilityList.vue')
      },
      {
        path: 'vulnerabilities/create',
        name: 'VulnerabilityCreate',
        component: () => import('@/views/vulnerability/VulnerabilityCreate.vue')
      },
      {
        path: 'vulnerabilities/:id',
        name: 'VulnerabilityDetail',
        component: () => import('@/views/vulnerability/VulnerabilityDetail.vue')
      },
      {
        path: 'vulnerabilities/:id/edit',
        name: 'VulnerabilityEdit',
        component: () => import('@/views/vulnerability/VulnerabilityEdit.vue')
      },
      {
        path: 'knowledge',
        name: 'Knowledge',
        component: () => import('@/views/knowledge/KnowledgeList.vue')
      },
      {
        path: 'knowledge/create',
        name: 'KnowledgeCreate',
        component: () => import('@/views/knowledge/KnowledgeCreate.vue')
      },
      {
        path: 'knowledge/:id',
        name: 'KnowledgeDetail',
        component: () => import('@/views/knowledge/KnowledgeDetail.vue')
      },
      {
        path: 'statistics',
        name: 'Statistics',
        component: () => import('@/views/statistics/Statistics.vue')
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('@/views/user/UserList.vue'),
        meta: { requiresAdmin: true }
      },
      {
        path: 'dictionaries',
        name: 'Dictionaries',
        component: () => import('@/views/system/DictionaryList.vue'),
        meta: { requiresAdmin: true }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()

  if (to.meta.public) {
    next()
    return
  }

  if (!userStore.isLoggedIn) {
    next('/login')
    return
  }

  if (to.meta.requiresAdmin && !userStore.isAdmin) {
    next('/admin/dashboard')
    return
  }

  next()
})

export default router
