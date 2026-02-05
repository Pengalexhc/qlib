"""
Pydantic 数据模型定义
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from enum import Enum


# ==================== 通用模型 ====================

class MarketType(str, Enum):
    """市场类型"""
    CN = "cn"  # 中国A股
    US = "us"  # 美股


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class BaseResponse(BaseModel):
    """基础响应模型"""
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None


# ==================== 数据管理模型 ====================

class DataDownloadRequest(BaseModel):
    """数据下载请求"""
    market: MarketType = MarketType.CN
    start_date: Optional[str] = None  # 格式: YYYY-MM-DD
    end_date: Optional[str] = None


class DataDownloadStatus(BaseModel):
    """数据下载状态"""
    task_id: str
    status: TaskStatus
    progress: float = 0.0  # 0-100
    message: str = ""
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class StockInfo(BaseModel):
    """股票信息"""
    code: str
    name: str
    market: MarketType
    start_date: str
    end_date: str


class DataListResponse(BaseModel):
    """数据列表响应"""
    total: int
    instruments: List[str]
    date_range: Dict[str, str]


# ==================== 回测模型 ====================

class BacktestStrategy(str, Enum):
    """内置策略类型"""
    TOP_K = "topk"  # TopK 策略
    SIGNAL = "signal"  # 信号策略
    CUSTOM = "custom"  # 自定义策略


class BacktestRequest(BaseModel):
    """回测请求"""
    strategy: BacktestStrategy = BacktestStrategy.TOP_K
    start_date: str = Field(..., description="回测开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="回测结束日期 YYYY-MM-DD")
    benchmark: str = Field(default="SH000300", description="基准指数")
    instruments: Optional[List[str]] = Field(default=None, description="股票池，为空则使用全市场")
    initial_cash: float = Field(default=1000000, description="初始资金")
    
    # TopK 策略参数
    topk: int = Field(default=50, description="持仓数量")
    
    # 自定义策略代码
    custom_strategy_code: Optional[str] = None


class BacktestMetrics(BaseModel):
    """回测指标"""
    total_return: float  # 总收益率
    annual_return: float  # 年化收益率
    max_drawdown: float  # 最大回撤
    sharpe_ratio: float  # 夏普比率
    win_rate: float  # 胜率
    profit_loss_ratio: float  # 盈亏比


class BacktestResult(BaseModel):
    """回测结果"""
    task_id: str
    status: TaskStatus
    metrics: Optional[BacktestMetrics] = None
    equity_curve: Optional[List[Dict[str, Any]]] = None  # 权益曲线
    trades: Optional[List[Dict[str, Any]]] = None  # 交易记录
    positions: Optional[List[Dict[str, Any]]] = None  # 持仓记录


# ==================== 因子分析模型 ====================

class FactorType(str, Enum):
    """因子类型"""
    ALPHA158 = "alpha158"
    ALPHA360 = "alpha360"
    CUSTOM = "custom"


class FactorAnalysisRequest(BaseModel):
    """因子分析请求"""
    factor_type: FactorType = FactorType.ALPHA158
    factors: Optional[List[str]] = Field(default=None, description="指定因子列表")
    start_date: str
    end_date: str
    instruments: Optional[List[str]] = None


class FactorInfo(BaseModel):
    """因子信息"""
    name: str
    description: str
    category: str


class ICAnalysis(BaseModel):
    """IC 分析结果"""
    factor_name: str
    ic_mean: float  # IC 均值
    ic_std: float  # IC 标准差
    icir: float  # ICIR
    ic_series: List[Dict[str, Any]]  # IC 时间序列


class FactorAnalysisResult(BaseModel):
    """因子分析结果"""
    task_id: str
    status: TaskStatus
    ic_analysis: Optional[List[ICAnalysis]] = None
    factor_returns: Optional[List[Dict[str, Any]]] = None


# ==================== 实时数据模型 ====================

class RealtimeSubscribeRequest(BaseModel):
    """实时数据订阅请求"""
    instruments: List[str]
    fields: List[str] = ["price", "volume", "change"]


class RealtimeQuote(BaseModel):
    """实时行情数据"""
    code: str
    price: float
    change: float
    change_pct: float
    volume: int
    amount: float
    timestamp: datetime
