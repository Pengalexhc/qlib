<template>
  <div class="home-page">
    <el-row :gutter="20">
      <!-- 系统状态卡片 -->
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" :style="{ backgroundColor: dataInfo?.initialized ? '#67c23a' : '#f56c6c' }">
            <el-icon :size="28"><Connection /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ dataInfo?.initialized ? '已就绪' : '未初始化' }}</div>
            <div class="stat-label">Qlib 状态</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background-color: #409eff">
            <el-icon :size="28"><Calendar /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ dataInfo?.total_days || 0 }}</div>
            <div class="stat-label">数据天数</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background-color: #e6a23c">
            <el-icon :size="28"><TrendCharts /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ backtestCount }}</div>
            <div class="stat-label">回测记录</div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background-color: #909399">
            <el-icon :size="28"><DataAnalysis /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ factorCount }}</div>
            <div class="stat-label">可用因子</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快捷操作 -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>快捷操作</span>
          </template>
          <div class="quick-actions">
            <el-button type="primary" @click="$router.push('/data')">
              <el-icon><Coin /></el-icon>
              数据管理
            </el-button>
            <el-button type="success" @click="$router.push('/backtest')">
              <el-icon><TrendCharts /></el-icon>
              开始回测
            </el-button>
            <el-button type="warning" @click="$router.push('/factor')">
              <el-icon><DataAnalysis /></el-icon>
              因子分析
            </el-button>
            <el-button type="info" @click="$router.push('/realtime')">
              <el-icon><Monitor /></el-icon>
              实时行情
            </el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <span>数据日期范围</span>
          </template>
          <div v-if="dataInfo?.date_range" class="date-range">
            <el-tag type="info">开始: {{ dataInfo.date_range.start }}</el-tag>
            <el-icon><Right /></el-icon>
            <el-tag type="info">结束: {{ dataInfo.date_range.end }}</el-tag>
          </div>
          <el-empty v-else description="暂无数据，请先下载" :image-size="80" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 系统说明 -->
    <el-card shadow="hover" style="margin-top: 20px">
      <template #header>
        <span>平台简介</span>
      </template>
      <div class="platform-intro">
        <p>Qlib 量化投资平台是基于微软 Qlib 框架构建的云端量化分析系统，提供以下核心功能：</p>
        <el-row :gutter="20" style="margin-top: 20px">
          <el-col :span="6">
            <div class="feature-item">
              <el-icon :size="32" color="#409eff"><Coin /></el-icon>
              <h4>数据管理</h4>
              <p>自动下载和管理 A 股市场数据</p>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="feature-item">
              <el-icon :size="32" color="#67c23a"><TrendCharts /></el-icon>
              <h4>策略回测</h4>
              <p>支持多种内置策略和自定义策略回测</p>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="feature-item">
              <el-icon :size="32" color="#e6a23c"><DataAnalysis /></el-icon>
              <h4>因子分析</h4>
              <p>Alpha158/360 因子库和 IC 分析</p>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="feature-item">
              <el-icon :size="32" color="#909399"><Monitor /></el-icon>
              <h4>实时行情</h4>
              <p>WebSocket 实时数据推送</p>
            </div>
          </el-col>
        </el-row>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import type { DataInfo } from '@/types'

const dataInfo = ref<DataInfo | null>(null)
const backtestCount = ref(0)
const factorCount = ref(0)

onMounted(async () => {
  try {
    // 获取数据信息
    const dataResponse = await api.getDataInfo()
    dataInfo.value = dataResponse.data

    // 获取回测记录数
    const backtestResponse = await api.listBacktestResults()
    backtestCount.value = backtestResponse.data?.total || 0

    // 获取因子数量
    const factorResponse = await api.getFactors()
    factorCount.value = factorResponse.data?.total || 0
  } catch (error) {
    console.error('加载数据失败:', error)
  }
})
</script>

<style scoped>
.home-page {
  max-width: 1400px;
  margin: 0 auto;
}

.stat-card {
  display: flex;
  align-items: center;
}

.stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  width: 100%;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  flex-shrink: 0;
}

.stat-content {
  margin-left: 16px;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.quick-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.date-range {
  display: flex;
  align-items: center;
  gap: 12px;
}

.platform-intro p {
  color: #606266;
  line-height: 1.8;
}

.feature-item {
  text-align: center;
  padding: 20px;
}

.feature-item h4 {
  margin: 12px 0 8px;
  color: #303133;
}

.feature-item p {
  font-size: 13px;
  color: #909399;
  margin: 0;
}
</style>
