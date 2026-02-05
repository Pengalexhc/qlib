import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/api'

export const useAppStore = defineStore('app', () => {
  const isQlibInitialized = ref(false)
  const connectionStatus = ref<'connected' | 'disconnected'>('disconnected')
  const loading = ref(false)

  async function checkHealth() {
    try {
      const response = await api.healthCheck()
      isQlibInitialized.value = response.data?.qlib_initialized || false
      connectionStatus.value = 'connected'
    } catch {
      connectionStatus.value = 'disconnected'
      isQlibInitialized.value = false
    }
  }

  return {
    isQlibInitialized,
    connectionStatus,
    loading,
    checkHealth
  }
})
