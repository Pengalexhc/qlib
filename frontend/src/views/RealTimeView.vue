<template>
  <div class="realtime-page">
    <el-row :gutter="20">
      <!-- 订阅管理 -->
      <el-col :span="6">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>行情订阅</span>
              <el-tag :type="wsConnected ? 'success' : 'danger'" size="small">
                {{ wsConnected ? '已连接' : '未连接' }}
              </el-tag>
            </div>
          </template>

          <el-form label-width="80px">
            <el-form-item label="股票代码">
              <el-input
                v-model="newCode"
                placeholder="如 SH600000"
                @keyup.enter="addStock"
              >
                <template #append>
                  <el-button @click="addStock">添加</el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-form>

          <el-divider />

          <div class="subscription-list">
            <p v-if="subscriptions.length === 0" style="color: #909399; text-align: center">
              暂无订阅
            </p>
            <el-tag
              v-for="code in subscriptions"
              :key="code"
              closable
              style="margin: 4px"
              @close="removeStock(code)"
            >
              {{ code }}
            </el-tag>
          </div>

          <el-divider />

          <div class="quick-add">
            <p style="margin-bottom: 8px; font-size: 13px; color: #606266">快速添加</p>
            <el-button size="small" @click="addQuickStocks(['SH600000', 'SH600036', 'SH601318'])">
              金融三剑客
            </el-button>
            <el-button size="small" @click="addQuickStocks(['SZ000001', 'SZ000002', 'SZ000858'])">
              深市三雄
            </el-button>
          </div>

          <el-divider />

          <el-button
            :type="wsConnected ? 'danger' : 'primary'"
            style="width: 100%"
            @click="toggleConnection"
          >
            {{ wsConnected ? '断开连接' : '连接行情' }}
          </el-button>
        </el-card>
      </el-col>

      <!-- 实时行情表格 -->
      <el-col :span="18">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>实时行情</span>
              <span style="font-size: 13px; color: #909399">
                更新时间: {{ lastUpdateTime || '-' }}
              </span>
            </div>
          </template>

          <el-table
            :data="quoteList"
            size="default"
            style="width: 100%"
            :row-class-name="getRowClass"
          >
            <el-table-column prop="code" label="代码" width="100" fixed />
            <el-table-column prop="price" label="最新价" width="100">
              <template #default="{ row }">
                <span :class="getPriceClass(row)">
                  {{ row.price?.toFixed(2) || '-' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="change" label="涨跌" width="100">
              <template #default="{ row }">
                <span :class="getPriceClass(row)">
                  {{ row.change >= 0 ? '+' : '' }}{{ row.change?.toFixed(2) || '-' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="change_pct" label="涨跌幅" width="100">
              <template #default="{ row }">
                <span :class="getPriceClass(row)">
                  {{ row.change_pct >= 0 ? '+' : '' }}{{ row.change_pct?.toFixed(2) || '-' }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="open" label="开盘" width="100">
              <template #default="{ row }">
                {{ row.open?.toFixed(2) || '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="high" label="最高" width="100">
              <template #default="{ row }">
                <span style="color: #f56c6c">{{ row.high?.toFixed(2) || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="low" label="最低" width="100">
              <template #default="{ row }">
                <span style="color: #67c23a">{{ row.low?.toFixed(2) || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="volume" label="成交量" width="120">
              <template #default="{ row }">
                {{ formatVolume(row.volume) }}
              </template>
            </el-table-column>
            <el-table-column prop="amount" label="成交额" width="120">
              <template #default="{ row }">
                {{ formatAmount(row.amount) }}
              </template>
            </el-table-column>
            <el-table-column label="更新时间">
              <template #default="{ row }">
                {{ formatTime(row.timestamp) }}
              </template>
            </el-table-column>
          </el-table>

          <el-empty v-if="quoteList.length === 0" description="请添加股票并连接行情" />
        </el-card>

        <!-- 迷你 K 线 -->
        <el-card shadow="hover" style="margin-top: 20px" v-if="selectedStock">
          <template #header>
            <span>{{ selectedStock }} 分时走势</span>
          </template>
          <div class="chart-container">
            <v-chart :option="miniChartOption" autoresize style="height: 200px" />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { RealtimeWebSocket } from '@/api'
import type { RealtimeQuote, WSMessage } from '@/types'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])

const ws = new RealtimeWebSocket()
const wsConnected = ref(false)
const subscriptions = ref<string[]>([])
const quotes = ref<Map<string, RealtimeQuote>>(new Map())
const newCode = ref('')
const lastUpdateTime = ref('')
const selectedStock = ref<string | null>(null)
const priceHistory = ref<Map<string, Array<{ time: string; price: number }>>>(new Map())

const quoteList = computed(() => {
  return subscriptions.value.map(code => quotes.value.get(code) || { code })
})

const miniChartOption = computed(() => {
  if (!selectedStock.value) return {}

  const history = priceHistory.value.get(selectedStock.value) || []
  const times = history.map(h => h.time)
  const prices = history.map(h => h.price)

  return {
    tooltip: {
      trigger: 'axis'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: times,
      axisLabel: { show: false }
    },
    yAxis: {
      type: 'value',
      scale: true
    },
    series: [{
      type: 'line',
      data: prices,
      smooth: true,
      lineStyle: { width: 1 },
      areaStyle: { opacity: 0.3 },
      symbol: 'none'
    }]
  }
})

function getPriceClass(row: RealtimeQuote) {
  if (!row.change) return ''
  return row.change >= 0 ? 'price-up' : 'price-down'
}

function getRowClass({ row }: { row: RealtimeQuote }) {
  if (row.code === selectedStock.value) return 'selected-row'
  return ''
}

function formatVolume(volume: number): string {
  if (!volume) return '-'
  if (volume >= 100000000) return (volume / 100000000).toFixed(2) + '亿'
  if (volume >= 10000) return (volume / 10000).toFixed(2) + '万'
  return volume.toString()
}

function formatAmount(amount: number): string {
  if (!amount) return '-'
  if (amount >= 100000000) return (amount / 100000000).toFixed(2) + '亿'
  if (amount >= 10000) return (amount / 10000).toFixed(2) + '万'
  return amount.toFixed(2)
}

function formatTime(timestamp: string): string {
  if (!timestamp) return '-'
  return new Date(timestamp).toLocaleTimeString()
}

function addStock() {
  const code = newCode.value.trim().toUpperCase()
  if (!code) return

  if (!subscriptions.value.includes(code)) {
    subscriptions.value.push(code)
    if (wsConnected.value) {
      ws.subscribe([code])
    }
    if (!selectedStock.value) {
      selectedStock.value = code
    }
  }
  newCode.value = ''
}

function removeStock(code: string) {
  const index = subscriptions.value.indexOf(code)
  if (index > -1) {
    subscriptions.value.splice(index, 1)
    quotes.value.delete(code)
    priceHistory.value.delete(code)
    if (wsConnected.value) {
      ws.unsubscribe([code])
    }
    if (selectedStock.value === code) {
      selectedStock.value = subscriptions.value[0] || null
    }
  }
}

function addQuickStocks(codes: string[]) {
  for (const code of codes) {
    if (!subscriptions.value.includes(code)) {
      subscriptions.value.push(code)
    }
  }
  if (wsConnected.value) {
    ws.subscribe(codes)
  }
  if (!selectedStock.value && codes.length > 0) {
    selectedStock.value = codes[0]
  }
}

async function toggleConnection() {
  if (wsConnected.value) {
    ws.disconnect()
    wsConnected.value = false
    ElMessage.info('已断开连接')
  } else {
    try {
      await ws.connect()
      wsConnected.value = true
      
      // 订阅已有股票
      if (subscriptions.value.length > 0) {
        ws.subscribe(subscriptions.value)
      }
      
      ElMessage.success('连接成功')
    } catch (error) {
      ElMessage.error('连接失败')
    }
  }
}

function handleWSMessage(message: WSMessage) {
  if (message.type === 'quote' && message.data) {
    const quote = message.data
    quotes.value.set(quote.code, quote)
    lastUpdateTime.value = new Date().toLocaleTimeString()

    // 更新价格历史
    if (!priceHistory.value.has(quote.code)) {
      priceHistory.value.set(quote.code, [])
    }
    const history = priceHistory.value.get(quote.code)!
    history.push({
      time: new Date(quote.timestamp).toLocaleTimeString(),
      price: quote.price
    })
    // 保留最近 60 个数据点
    if (history.length > 60) {
      history.shift()
    }
  }
}

onMounted(() => {
  ws.onMessage(handleWSMessage)
})

onUnmounted(() => {
  ws.removeMessageHandler(handleWSMessage)
  ws.disconnect()
})
</script>

<style scoped>
.realtime-page {
  max-width: 1600px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.subscription-list {
  min-height: 60px;
}

.quick-add {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.price-up {
  color: #f56c6c;
}

.price-down {
  color: #67c23a;
}

:deep(.selected-row) {
  background-color: #ecf5ff !important;
}

.chart-container {
  border: 1px solid #ebeef5;
  border-radius: 4px;
}
</style>
