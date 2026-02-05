<template>
  <div class="data-management">
    <el-row :gutter="20">
      <!-- 数据下载 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>数据下载</span>
              <el-tag :type="dataInfo?.initialized ? 'success' : 'danger'" size="small">
                {{ dataInfo?.initialized ? '已初始化' : '未初始化' }}
              </el-tag>
            </div>
          </template>

          <el-form label-width="100px">
            <el-form-item label="市场">
              <el-select v-model="downloadForm.market" style="width: 200px">
                <el-option label="中国 A 股" value="cn" />
                <el-option label="美股" value="us" />
              </el-select>
            </el-form-item>

            <el-form-item>
              <el-button type="primary" :loading="downloading" @click="startDownload">
                <el-icon><Download /></el-icon>
                开始下载
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 下载进度 -->
          <div v-if="downloadStatus" class="download-progress">
            <el-divider />
            <div class="progress-info">
              <span>任务ID: {{ downloadStatus.task_id }}</span>
              <el-tag :type="getStatusType(downloadStatus.status)" size="small">
                {{ downloadStatus.status }}
              </el-tag>
            </div>
            <el-progress
              :percentage="downloadStatus.progress"
              :status="downloadStatus.status === 'completed' ? 'success' : downloadStatus.status === 'failed' ? 'exception' : undefined"
            />
            <p class="progress-message">{{ downloadStatus.message }}</p>
          </div>
        </el-card>
      </el-col>

      <!-- 数据状态 -->
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>数据状态</span>
          </template>

          <el-descriptions :column="1" border>
            <el-descriptions-item label="初始化状态">
              <el-tag :type="dataInfo?.initialized ? 'success' : 'info'">
                {{ dataInfo?.initialized ? '已初始化' : '未初始化' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="数据目录">
              {{ dataInfo?.data_path || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="开始日期">
              {{ dataInfo?.date_range?.start || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="结束日期">
              {{ dataInfo?.date_range?.end || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="数据天数">
              {{ dataInfo?.total_days || 0 }} 天
            </el-descriptions-item>
          </el-descriptions>

          <el-button style="margin-top: 16px" @click="refreshDataInfo">
            <el-icon><Refresh /></el-icon>
            刷新状态
          </el-button>
        </el-card>
      </el-col>
    </el-row>

    <!-- 股票列表 -->
    <el-card shadow="hover" style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span>股票列表</span>
          <el-select v-model="selectedMarket" size="small" style="width: 120px" @change="loadInstruments">
            <el-option label="中国 A 股" value="cn" />
            <el-option label="美股" value="us" />
          </el-select>
        </div>
      </template>

      <div v-if="instruments.length > 0">
        <p style="margin-bottom: 12px; color: #909399">共 {{ instruments.length }} 只股票</p>
        <div class="instrument-tags">
          <el-tag
            v-for="code in displayedInstruments"
            :key="code"
            size="small"
            style="margin: 4px"
          >
            {{ code }}
          </el-tag>
          <el-tag v-if="instruments.length > 100" type="info" size="small" style="margin: 4px">
            ... 还有 {{ instruments.length - 100 }} 只
          </el-tag>
        </div>
      </div>
      <el-empty v-else description="暂无股票数据" :image-size="80" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import type { DataInfo, DataDownloadStatus, MarketType } from '@/types'

const dataInfo = ref<DataInfo | null>(null)
const downloadStatus = ref<DataDownloadStatus | null>(null)
const downloading = ref(false)
const instruments = ref<string[]>([])
const selectedMarket = ref<MarketType>('cn')

const downloadForm = ref({
  market: 'cn' as MarketType
})

const displayedInstruments = computed(() => instruments.value.slice(0, 100))

function getStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return map[status] || 'info'
}

async function refreshDataInfo() {
  try {
    const response = await api.getDataInfo()
    dataInfo.value = response.data
  } catch (error) {
    ElMessage.error('获取数据信息失败')
  }
}

async function loadInstruments() {
  try {
    const response = await api.getInstruments(selectedMarket.value)
    instruments.value = response.data?.instruments || []
  } catch (error) {
    console.error('获取股票列表失败:', error)
    instruments.value = []
  }
}

async function startDownload() {
  downloading.value = true
  try {
    const response = await api.downloadData({
      market: downloadForm.value.market
    })
    
    const taskId = response.data?.task_id
    if (taskId) {
      ElMessage.success('下载任务已启动')
      pollDownloadStatus(taskId)
    }
  } catch (error) {
    ElMessage.error('启动下载失败')
    downloading.value = false
  }
}

async function pollDownloadStatus(taskId: string) {
  const poll = async () => {
    try {
      const response = await api.getDownloadStatus(taskId)
      downloadStatus.value = response.data

      if (response.data?.status === 'running') {
        setTimeout(poll, 2000)
      } else {
        downloading.value = false
        if (response.data?.status === 'completed') {
          ElMessage.success('数据下载完成')
          refreshDataInfo()
          loadInstruments()
        } else if (response.data?.status === 'failed') {
          ElMessage.error('数据下载失败')
        }
      }
    } catch (error) {
      downloading.value = false
      ElMessage.error('获取下载状态失败')
    }
  }

  poll()
}

onMounted(() => {
  refreshDataInfo()
  loadInstruments()
})
</script>

<style scoped>
.data-management {
  max-width: 1400px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.download-progress {
  margin-top: 16px;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.progress-message {
  margin-top: 8px;
  color: #909399;
  font-size: 13px;
}

.instrument-tags {
  max-height: 300px;
  overflow-y: auto;
}
</style>
