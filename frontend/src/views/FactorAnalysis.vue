<template>
  <div class="factor-analysis-page">
    <el-row :gutter="20">
      <!-- 因子选择和分析配置 -->
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span>因子分析配置</span>
          </template>

          <el-form :model="analysisForm" label-width="100px">
            <el-form-item label="因子类型">
              <el-select v-model="analysisForm.factor_type" style="width: 100%" @change="loadFactors">
                <el-option label="Alpha158" value="alpha158" />
                <el-option label="Alpha360" value="alpha360" />
              </el-select>
            </el-form-item>

            <el-form-item label="分析日期">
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

            <el-form-item label="选择因子">
              <el-select
                v-model="analysisForm.factors"
                multiple
                collapse-tags
                collapse-tags-tooltip
                placeholder="选择要分析的因子"
                style="width: 100%"
              >
                <el-option
                  v-for="factor in factors"
                  :key="factor.name"
                  :label="factor.name"
                  :value="factor.name"
                />
              </el-select>
            </el-form-item>

            <el-form-item>
              <el-button type="primary" :loading="running" @click="runAnalysis" style="width: 100%">
                <el-icon><DataAnalysis /></el-icon>
                开始分析
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 分析进度 -->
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

        <!-- 因子列表 -->
        <el-card shadow="hover" style="margin-top: 20px">
          <template #header>
            <div class="card-header">
              <span>因子列表</span>
              <el-tag size="small">{{ factors.length }} 个</el-tag>
            </div>
          </template>

          <el-collapse>
            <el-collapse-item
              v-for="(categoryFactors, category) in factorCategories"
              :key="category"
              :title="category"
              :name="category"
            >
              <div class="factor-list">
                <el-tag
                  v-for="factor in categoryFactors"
                  :key="factor.name"
                  size="small"
                  :type="analysisForm.factors.includes(factor.name) ? 'primary' : 'info'"
                  style="margin: 4px; cursor: pointer"
                  @click="toggleFactor(factor.name)"
                >
                  {{ factor.name }}
                </el-tag>
              </div>
            </el-collapse-item>
          </el-collapse>
        </el-card>
      </el-col>

      <!-- 分析结果 -->
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <span>分析结果</span>
          </template>

          <template v-if="result">
            <!-- IC 分析表格 -->
            <h4 style="margin-bottom: 16px">IC 分析</h4>
            <el-table :data="result.ic_analysis" size="small" style="width: 100%">
              <el-table-column prop="factor_name" label="因子名称" width="120" />
              <el-table-column prop="ic_mean" label="IC均值" width="100">
                <template #default="{ row }">
                  <span :class="{ positive: row.ic_mean > 0, negative: row.ic_mean < 0 }">
                    {{ row.ic_mean.toFixed(4) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="ic_std" label="IC标准差" width="100">
                <template #default="{ row }">
                  {{ row.ic_std.toFixed(4) }}
                </template>
              </el-table-column>
              <el-table-column prop="icir" label="ICIR" width="100">
                <template #default="{ row }">
                  <span :class="{ positive: row.icir > 0, negative: row.icir < 0 }">
                    {{ row.icir.toFixed(4) }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="评级">
                <template #default="{ row }">
                  <el-rate
                    :model-value="getFactorRating(row.icir)"
                    disabled
                    :max="5"
                  />
                </template>
              </el-table-column>
            </el-table>

            <!-- IC 时间序列图表 -->
            <h4 style="margin: 24px 0 16px">IC 时间序列</h4>
            <div class="chart-container">
              <v-chart :option="icChartOption" autoresize style="height: 300px" />
            </div>

            <!-- 因子收益曲线 -->
            <h4 style="margin: 24px 0 16px">因子累计收益</h4>
            <div class="chart-container">
              <v-chart :option="returnChartOption" autoresize style="height: 300px" />
            </div>
          </template>
          <el-empty v-else description="请配置并运行因子分析" :image-size="120" />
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
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { api } from '@/api'
import type { FactorInfo, FactorAnalysisResult, FactorType } from '@/types'

use([CanvasRenderer, LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent])

const factors = ref<FactorInfo[]>([])
const running = ref(false)
const taskStatus = ref<{ task_id: string; status: string; progress: number; message: string } | null>(null)
const result = ref<FactorAnalysisResult | null>(null)
const dateRange = ref<[string, string]>(['2023-01-01', '2023-12-31'])

const analysisForm = ref({
  factor_type: 'alpha158' as FactorType,
  factors: [] as string[]
})

const factorCategories = computed(() => {
  const categories: Record<string, FactorInfo[]> = {}
  for (const factor of factors.value) {
    if (!categories[factor.category]) {
      categories[factor.category] = []
    }
    categories[factor.category].push(factor)
  }
  return categories
})

const icChartOption = computed(() => {
  if (!result.value?.ic_analysis?.length) return {}

  // 使用第一个因子的 IC 序列
  const firstFactor = result.value.ic_analysis[0]
  const dates = firstFactor.ic_series.map(d => d.date)

  const series = result.value.ic_analysis.slice(0, 5).map(factor => ({
    name: factor.factor_name,
    type: 'line',
    data: factor.ic_series.map(d => d.ic),
    smooth: true,
    lineStyle: { width: 1 }
  }))

  return {
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: series.map(s => s.name),
      bottom: 0
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '15%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { rotate: 45 }
    },
    yAxis: {
      type: 'value',
      name: 'IC'
    },
    series
  }
})

const returnChartOption = computed(() => {
  if (!result.value?.factor_returns?.length) return {}

  const firstFactor = result.value.factor_returns[0]
  const dates = firstFactor.returns.map(d => d.date)

  const series = result.value.factor_returns.slice(0, 5).map(factor => ({
    name: factor.factor_name,
    type: 'line',
    data: factor.returns.map(d => d.cumulative),
    smooth: true,
    lineStyle: { width: 1 }
  }))

  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params: unknown[]) => {
        let html = `${(params[0] as { axisValue: string }).axisValue}<br/>`
        for (const p of params as Array<{ seriesName: string; value: number; color: string }>) {
          html += `<span style="color:${p.color}">${p.seriesName}</span>: ${p.value.toFixed(2)}%<br/>`
        }
        return html
      }
    },
    legend: {
      data: series.map(s => s.name),
      bottom: 0
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '15%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { rotate: 45 }
    },
    yAxis: {
      type: 'value',
      name: '累计收益 (%)'
    },
    series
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

function getFactorRating(icir: number): number {
  const absIcir = Math.abs(icir)
  if (absIcir >= 0.5) return 5
  if (absIcir >= 0.3) return 4
  if (absIcir >= 0.2) return 3
  if (absIcir >= 0.1) return 2
  return 1
}

function toggleFactor(name: string) {
  const index = analysisForm.value.factors.indexOf(name)
  if (index > -1) {
    analysisForm.value.factors.splice(index, 1)
  } else {
    analysisForm.value.factors.push(name)
  }
}

async function loadFactors() {
  try {
    const response = await api.getFactors(analysisForm.value.factor_type)
    factors.value = response.data?.factors || []
  } catch (error) {
    console.error('加载因子失败:', error)
  }
}

async function runAnalysis() {
  if (!dateRange.value || dateRange.value.length !== 2) {
    ElMessage.warning('请选择分析日期范围')
    return
  }

  running.value = true
  result.value = null

  try {
    const response = await api.analyzeFactors({
      factor_type: analysisForm.value.factor_type,
      factors: analysisForm.value.factors.length > 0 ? analysisForm.value.factors : undefined,
      start_date: dateRange.value[0],
      end_date: dateRange.value[1]
    })

    const taskId = response.data?.task_id
    if (taskId) {
      ElMessage.success('因子分析任务已启动')
      pollTaskStatus(taskId)
    }
  } catch (error) {
    ElMessage.error('启动分析失败')
    running.value = false
  }
}

async function pollTaskStatus(taskId: string) {
  const poll = async () => {
    try {
      const response = await api.getFactorAnalysisStatus(taskId)
      taskStatus.value = { task_id: taskId, ...response.data }

      if (response.data?.status === 'running') {
        setTimeout(poll, 1000)
      } else {
        running.value = false
        if (response.data?.status === 'completed') {
          ElMessage.success('因子分析完成')
          loadResult(taskId)
        } else if (response.data?.status === 'failed') {
          ElMessage.error('因子分析失败: ' + response.data?.message)
        }
      }
    } catch (error) {
      running.value = false
      ElMessage.error('获取分析状态失败')
    }
  }

  poll()
}

async function loadResult(taskId: string) {
  try {
    const response = await api.getFactorAnalysisResults(taskId)
    result.value = response.data
  } catch (error) {
    ElMessage.error('加载分析结果失败')
  }
}

onMounted(() => {
  loadFactors()
})
</script>

<style scoped>
.factor-analysis-page {
  max-width: 1600px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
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

.factor-list {
  max-height: 200px;
  overflow-y: auto;
}

.positive {
  color: #67c23a;
}

.negative {
  color: #f56c6c;
}

.chart-container {
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 16px;
}
</style>
