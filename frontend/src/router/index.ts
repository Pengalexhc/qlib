import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: { title: '首页' }
  },
  {
    path: '/data',
    name: 'DataManagement',
    component: () => import('@/views/DataManagement.vue'),
    meta: { title: '数据管理' }
  },
  {
    path: '/backtest',
    name: 'Backtest',
    component: () => import('@/views/Backtest.vue'),
    meta: { title: '策略回测' }
  },
  {
    path: '/factor',
    name: 'FactorAnalysis',
    component: () => import('@/views/FactorAnalysis.vue'),
    meta: { title: '因子分析' }
  },
  {
    path: '/realtime',
    name: 'RealTimeView',
    component: () => import('@/views/RealTimeView.vue'),
    meta: { title: '实时行情' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
