/**
 * API 响应基础类型
 */
export interface BaseResponse<T = unknown> {
  success: boolean
  message: string
  data: T
}

/**
 * 市场类型
 */
export type MarketType = 'cn' | 'us'

/**
 * 任务状态
 */
export type TaskStatus = 'pending' | 'running' | 'completed' | 'failed'

/**
 * 数据下载请求
 */
export interface DataDownloadRequest {
  market: MarketType
  start_date?: string
  end_date?: string
}

/**
 * 数据下载状态
 */
export interface DataDownloadStatus {
  task_id: string
  status: TaskStatus
  progress: number
  message: string
  started_at?: string
  completed_at?: string
}

/**
 * 数据信息
 */
export interface DataInfo {
  initialized: boolean
  data_path?: string
  date_range?: {
    start: string
    end: string
  }
  total_days?: number
  message?: string
}

/**
 * 股票列表响应
 */
export interface InstrumentsResponse {
  total: number
  instruments: string[]
}

/**
 * 回测策略类型
 */
export type BacktestStrategy = 'topk' | 'signal' | 'custom'

/**
 * 回测请求
 */
export interface BacktestRequest {
  strategy: BacktestStrategy
  start_date: string
  end_date: string
  benchmark?: string
  instruments?: string[]
  initial_cash?: number
  topk?: number
  custom_strategy_code?: string
}

/**
 * 回测指标
 */
export interface BacktestMetrics {
  total_return: number
  annual_return: number
  max_drawdown: number
  sharpe_ratio: number
  win_rate: number
  profit_loss_ratio: number
}

/**
 * 权益曲线数据点
 */
export interface EquityCurvePoint {
  date: string
  value: number
  return: number
}

/**
 * 回测结果
 */
export interface BacktestResult {
  metrics: BacktestMetrics
  equity_curve: EquityCurvePoint[]
  trades: unknown[]
  positions: unknown[]
}

/**
 * 因子类型
 */
export type FactorType = 'alpha158' | 'alpha360' | 'custom'

/**
 * 因子信息
 */
export interface FactorInfo {
  name: string
  description: string
  category: string
}

/**
 * 因子分析请求
 */
export interface FactorAnalysisRequest {
  factor_type: FactorType
  factors?: string[]
  start_date: string
  end_date: string
  instruments?: string[]
}

/**
 * IC 序列数据点
 */
export interface ICPoint {
  date: string
  ic: number
}

/**
 * IC 分析结果
 */
export interface ICAnalysis {
  factor_name: string
  ic_mean: number
  ic_std: number
  icir: number
  ic_series: ICPoint[]
}

/**
 * 因子收益数据
 */
export interface FactorReturn {
  factor_name: string
  returns: Array<{
    date: string
    return: number
    cumulative: number
  }>
}

/**
 * 因子分析结果
 */
export interface FactorAnalysisResult {
  ic_analysis: ICAnalysis[]
  factor_returns: FactorReturn[]
}

/**
 * 实时行情数据
 */
export interface RealtimeQuote {
  code: string
  price: number
  change: number
  change_pct: number
  volume: number
  amount: number
  high: number
  low: number
  open: number
  timestamp: string
}

/**
 * WebSocket 消息类型
 */
export interface WSMessage {
  type: 'quote' | 'connected' | 'subscribed' | 'unsubscribed' | 'pong' | 'error'
  data?: RealtimeQuote
  message?: string
  instruments?: string[]
  timestamp?: string
}
