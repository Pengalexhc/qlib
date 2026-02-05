<template>
  <div class="backtest-page">
    <el-row :gutter="20">
      <!-- 回测配置 -->
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span>回测配置</span>
          </template>

          <el-form :model="backtestForm" label-width="100px">
            <el-form-item label="策略类型">
              <el-select v-model="backtestForm.strategy" style="width: 100%">
                <el-option
                  v-for="s in strategies"
                  :key="s.id"
                  :label="s.name"
                  :value="s.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="回测日期">
              <el-date-picker
                v-model="dateRange"
                type="daterange"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>

            <el-form-item label="基准指数">
              <el-select v-model="backtestForm.benchmark" style="width: 100%">
                <el-option label="沪深300 (SH000300)" value="SH000300" />
                <el-option label="上证50 (SH000016)" value="SH000016" />
                <el-option label="中证500 (SH000905)" value="SH000905" />
              </el-select>
            </el-form-item>

            <el-form-item label="初始资金">
              <el-input-number
                v-model="backtestForm.initial_cash"
                :min="10000"
                :step="100000"
                style="width: 100%"
              />
            </el-form-item>

            <el-form-item v-if="backtestForm.strategy === 'topk'" label="持仓数量">
              <el-input-number
                v-model="backtestForm.topk"
                :min="1"
                :max="500"
                style="width: 100%"
              />
            </el-form-item>

            <el-form-item>
              <el-button type="primary" :loading="running" @click="runBacktest" style="width: 100%">
                <el-icon><CaretRight /></el-icon>
                开始回测
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 回测进度 -->
          <div v-if="taskStatus" class="task-progress">
            <el-divider />
            <div class="progress-info">
              <span>任务: {{ taskStatus.task_id }}</span>
              <el-tag :type="getStatusType(taskStatus.status)" size="small">
                {{ taskStatus.status }}
              </el-tag>
            </div>
            <el-progress :percentage="taskStatus.progress" />
            <p class="progress-message">{{ taskStatus.message }}</p>
          </div>
        </el-card>

        <!-- 历史回测 -->
        <el-card shadow="hover" style="margin-top: 20px">
          <template #header>
            <span>历史回测</span>
          </template>
          <el-table :data="historyResults" size="small" style="width: 100%">
            <el-table-column prop="task_id" label="任务ID" width="100" />
            <el-table-column prop="file" label="文件" />
            <el-table-column label="操作" width="80">
              <template #default="{ row }">
                <el-button size="small" text type="primary" @click="loadResult(row.task_id)">
                  查看
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <!-- 回测结果 -->
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <span>回测结果</span>
          </template>

          <template v-if="result">
            <!-- 指标卡片 -->
            <el-row :gutter="16" class="metrics-row">
              <el-col :span="4">
                <div class="metric-card">
                  <div class="metric-value" :class="{ positive: result.metrics.total_return > 0, negative: result.metrics.total_return < 0 }">
                    {{ result.metrics.total_return.toFixed(2) }}%
                  </div>
                  <div class="metric-label">总收益率</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="metric-card">
                  <div class="metric-value" :class="{ positive: result.metrics.annual_return > 0, negative: result.metrics.annual_return < 0 }">
                    {{ result.metrics.annual_return.toFixed(2) }}%
                  </div>
                  <div class="metric-label">年化收益</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="metric-card">
                  <div class="metric-value negative">
                    {{ result.metrics.max_drawdown.toFixed(2) }}%
                  </div>
                  <div class="metric-label">最大回撤</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="metric-card">
                  <div class="metric-value">
                    {{ result.metrics.sharpe_ratio.toFixed(2) }}
                  </div>
                  <div class="metric-label">夏普比率</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="metric-card">
                  <div class="metric-value">
                    {{ (result.metrics.win_rate * 100).toFixed(1) }}%
                  </div>
                  <div class="metric-label">胜率</div>
                </div>
              </el-col>
              <el-col :span="4">
                <div class="metric-card">
                  <div class="metric-value">
                    {{ result.metrics.profit_loss_ratio.toFixed(2) }}
                  </div>
                  <div class="metric-label">盈亏比</div>
                </div>
              </el-col>
            </el-row>

            <!-- 权益曲线图表 -->
            <div class="chart-container">
              <v-chart :option="chartOption" autoresize style="height: 400px" />
            </div>
          </template>
          <el-empty v-else description="请配置并运行回测" :image-size="120" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { api } from '@/api'
import type { BacktestResult, BacktestStrategy } from '@/types'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, LegendComponent])

const strategies = ref<Array<{ id: string; name: string; description: string }>>([])
const running = ref(false)
const taskStatus = ref<{ task_id: string; status: string; progress: number; message: string } | null>(null)
const result = ref<BacktestResult | null>(null)
const historyResults = ref<Array<{ task_id: string; file: string }>>([])
const dateRange = ref<[string, string]>(['2023-01-01', '2023-12-31'])

const backtestForm = ref({
  strategy: 'topk' as BacktestStrategy,
  benchmark: 'SH000300',
  initial_cash: 1000000,
  topk: 50
})

const chartOption = computed(() => {
  if (!result.value?.equity_curve) return {}

  const dates = result.value.equity_curve.map(d => d.date)
  const values = result.value.equity_curve.map(d => d.value)

  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params: unknown[]) => {
        const p = params[0] as { axisValue: string; value: number }
        return `${p.axisValue}<br/>净值: ${p.value.toLocaleString()}`
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: (val: number) => (val / 10000).toFixed(0) + '万'
      }
    },
    series: [{
      name: '账户净值',
      type: 'line',
      data: values,
      smooth: true,
      lineStyle: { width: 2 },
      areaStyle: {
        opacity: 0.3
      }
    }]
  }
})

function getStatusType(status: string) {
  const map: Record<string, string> = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return map[status] || 'info'
}

async function loadStrategies() {
  try {
    const response = await api.getStrategies()
    strategies.value = response.data || []
  } catch (error) {
    console.error('加载策略失败:', error)
  }
}

async function loadHistoryResults() {
  try {
    const response = await api.listBacktestResults()
    historyResults.value = response.data?.results || []
  } catch (error) {
    console.error('加载历史回测失败:', error)
  }
}

async function loadResult(taskId: string) {
  try {
    const response = await api.getBacktestResults(taskId)
    result.value = response.data
  } catch (error) {
    ElMessage.error('加载回测结果失败')
  }
}

async function runBacktest() {
  if (!dateRange.value || dateRange.value.length !== 2) {
    ElMessage.warning('请选择回测日期范围')
    return
  }

  running.value = true
  result.value = null

  try {
    const response = await api.runBacktest({
      strategy: backtestForm.value.strategy,
      start_date: dateRange.value[0],
      end_date: dateRange.value[1],
      benchmark: backtestForm.value.benchmark,
      initial_cash: backtestForm.value.initial_cash,
      topk: backtestForm.value.topk
    })

    const taskId = response.data?.task_id
    if (taskId) {
      ElMessage.success('回测任务已启动')
      pollTaskStatus(taskId)
    }
  } catch (error) {
    ElMessage.error('启动回测失败')
    running.value = false
  }
}

async function pollTaskStatus(taskId: string) {
  const poll = async () => {
    try {
      const response = await api.getBacktestStatus(taskId)
      taskStatus.value = { task_id: taskId, ...response.data }

      if (response.data?.status === 'running') {
        setTimeout(poll, 1000)
      } else {
        running.value = false
        if (response.data?.status === 'completed') {
          ElMessage.success('回测完成')
          loadResult(taskId)
          loadHistoryResults()
        } else if (response.data?.status === 'failed') {
          ElMessage.error('回测失败: ' + response.data?.message)
        }
      }
    } catch (error) {
      running.value = false
      ElMessage.error('获取回测状态失败')
    }
  }

  poll()
}

onMounted(() => {
  loadStrategies()
  loadHistoryResults()
})
</script>

<style scoped>
.backtest-page {
  max-width: 1600px;
  margin: 0 auto;
}

.task-progress {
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

.metrics-row {
  margin-bottom: 20px;
}

.metric-card {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
  text-align: center;
}

.metric-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.metric-value.positive {
  color: #67c23a;
}

.metric-value.negative {
  color: #f56c6c;
}

.metric-label {
  font-size: 13px;
  color: #909399;
  margin-top: 8px;
}

.chart-container {
  margin-top: 20px;
}
</style>
