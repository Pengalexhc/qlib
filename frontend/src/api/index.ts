import axios from 'axios'
import type {
  BaseResponse,
  DataDownloadRequest,
  DataDownloadStatus,
  DataInfo,
  InstrumentsResponse,
  BacktestRequest,
  BacktestResult,
  FactorAnalysisRequest,
  FactorAnalysisResult,
  FactorInfo,
  MarketType,
  FactorType
} from '@/types'

// 创建 axios 实例
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败'
    return Promise.reject(new Error(message))
  }
)

/**
 * API 封装
 */
export const api = {
  /**
   * 健康检查
   */
  async healthCheck(): Promise<BaseResponse<{ status: string; qlib_initialized: boolean }>> {
    return apiClient.get('/health')
  },

  // ==================== 数据管理 API ====================

  /**
   * 下载数据
   */
  async downloadData(request: DataDownloadRequest): Promise<BaseResponse<{ task_id: string }>> {
    return apiClient.post('/api/data/download', request)
  },

  /**
   * 获取下载状态
   */
  async getDownloadStatus(taskId: string): Promise<BaseResponse<DataDownloadStatus>> {
    return apiClient.get(`/api/data/status/${taskId}`)
  },

  /**
   * 获取数据信息
   */
  async getDataInfo(): Promise<BaseResponse<DataInfo>> {
    return apiClient.get('/api/data/list')
  },

  /**
   * 获取股票列表
   */
  async getInstruments(market: MarketType = 'cn'): Promise<BaseResponse<InstrumentsResponse>> {
    return apiClient.get('/api/data/instruments', { params: { market } })
  },

  /**
   * 获取股票数据
   */
  async getStockData(
    code: string,
    startDate: string,
    endDate: string,
    fields?: string
  ): Promise<BaseResponse<unknown>> {
    return apiClient.get(`/api/data/stock/${code}`, {
      params: { start_date: startDate, end_date: endDate, fields }
    })
  },

  // ==================== 回测 API ====================

  /**
   * 执行回测
   */
  async runBacktest(request: BacktestRequest): Promise<BaseResponse<{ task_id: string }>> {
    return apiClient.post('/api/backtest/run', request)
  },

  /**
   * 获取回测状态
   */
  async getBacktestStatus(taskId: string): Promise<BaseResponse<{ status: string; progress: number; message: string }>> {
    return apiClient.get(`/api/backtest/status/${taskId}`)
  },

  /**
   * 获取回测结果
   */
  async getBacktestResults(taskId: string): Promise<BaseResponse<BacktestResult>> {
    return apiClient.get(`/api/backtest/results/${taskId}`)
  },

  /**
   * 列出回测结果
   */
  async listBacktestResults(): Promise<BaseResponse<{ total: number; results: Array<{ task_id: string; file: string }> }>> {
    return apiClient.get('/api/backtest/list')
  },

  /**
   * 获取策略列表
   */
  async getStrategies(): Promise<BaseResponse<Array<{ id: string; name: string; description: string; params: string[] }>>> {
    return apiClient.get('/api/backtest/strategies')
  },

  // ==================== 因子分析 API ====================

  /**
   * 获取因子列表
   */
  async getFactors(factorType: FactorType = 'alpha158'): Promise<BaseResponse<{ total: number; categories: Record<string, FactorInfo[]>; factors: FactorInfo[] }>> {
    return apiClient.get('/api/factor/list', { params: { factor_type: factorType } })
  },

  /**
   * 执行因子分析
   */
  async analyzeFactors(request: FactorAnalysisRequest): Promise<BaseResponse<{ task_id: string }>> {
    return apiClient.post('/api/factor/analyze', request)
  },

  /**
   * 获取因子分析状态
   */
  async getFactorAnalysisStatus(taskId: string): Promise<BaseResponse<{ status: string; progress: number; message: string }>> {
    return apiClient.get(`/api/factor/status/${taskId}`)
  },

  /**
   * 获取因子分析结果
   */
  async getFactorAnalysisResults(taskId: string): Promise<BaseResponse<FactorAnalysisResult>> {
    return apiClient.get(`/api/factor/results/${taskId}`)
  },

  /**
   * 获取因子类别
   */
  async getFactorCategories(): Promise<BaseResponse<Array<{ id: string; name: string; description: string }>>> {
    return apiClient.get('/api/factor/categories')
  }
}

/**
 * WebSocket 连接管理
 */
export class RealtimeWebSocket {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectInterval = 3000
  private messageHandlers: ((message: unknown) => void)[] = []

  constructor(private url: string = `${import.meta.env.VITE_WS_URL || 'ws://localhost:8000'}/api/ws/realtime`) {}

  /**
   * 连接 WebSocket
   */
  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url)

        this.ws.onopen = () => {
          console.log('WebSocket 已连接')
          this.reconnectAttempts = 0
          resolve()
        }

        this.ws.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data)
            this.messageHandlers.forEach((handler) => handler(message))
          } catch (e) {
            console.error('解析 WebSocket 消息失败:', e)
          }
        }

        this.ws.onclose = () => {
          console.log('WebSocket 已断开')
          this.attemptReconnect()
        }

        this.ws.onerror = (error) => {
          console.error('WebSocket 错误:', error)
          reject(error)
        }
      } catch (error) {
        reject(error)
      }
    })
  }

  /**
   * 断开连接
   */
  disconnect(): void {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  /**
   * 订阅股票
   */
  subscribe(instruments: string[]): void {
    this.send({ action: 'subscribe', instruments })
  }

  /**
   * 取消订阅
   */
  unsubscribe(instruments: string[]): void {
    this.send({ action: 'unsubscribe', instruments })
  }

  /**
   * 发送心跳
   */
  ping(): void {
    this.send({ action: 'ping' })
  }

  /**
   * 发送消息
   */
  private send(data: unknown): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    }
  }

  /**
   * 添加消息处理器
   */
  onMessage(handler: (message: unknown) => void): void {
    this.messageHandlers.push(handler)
  }

  /**
   * 移除消息处理器
   */
  removeMessageHandler(handler: (message: unknown) => void): void {
    const index = this.messageHandlers.indexOf(handler)
    if (index > -1) {
      this.messageHandlers.splice(index, 1)
    }
  }

  /**
   * 尝试重连
   */
  private attemptReconnect(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`尝试重连 (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`)
      setTimeout(() => this.connect(), this.reconnectInterval)
    }
  }

  /**
   * 获取连接状态
   */
  get isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }
}

// 导出默认 WebSocket 实例
export const realtimeWS = new RealtimeWebSocket()
