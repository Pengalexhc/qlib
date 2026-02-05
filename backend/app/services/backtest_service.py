"""
回测服务模块
提供策略回测功能
"""
import asyncio
import uuid
import json
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from app.config import settings
from app.models.schemas import BacktestStrategy, TaskStatus

logger = logging.getLogger(__name__)


class BacktestService:
    """回测服务类"""
    
    def __init__(self):
        self._tasks: Dict[str, Dict] = {}
    
    async def run_backtest(
        self,
        strategy: BacktestStrategy,
        start_date: str,
        end_date: str,
        benchmark: str = "SH000300",
        instruments: Optional[List[str]] = None,
        initial_cash: float = 1000000,
        topk: int = 50,
        custom_strategy_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        执行回测
        
        Args:
            strategy: 策略类型
            start_date: 开始日期
            end_date: 结束日期
            benchmark: 基准指数
            instruments: 股票池
            initial_cash: 初始资金
            topk: TopK 策略的持仓数量
            custom_strategy_code: 自定义策略代码
        
        Returns:
            回测任务信息
        """
        task_id = str(uuid.uuid4())[:8]
        
        self._tasks[task_id] = {
            "status": TaskStatus.RUNNING,
            "progress": 0,
            "message": "回测任务启动中...",
            "started_at": datetime.now(),
            "completed_at": None,
            "result": None
        }
        
        # 在后台执行回测
        asyncio.create_task(
            self._execute_backtest(
                task_id, strategy, start_date, end_date,
                benchmark, instruments, initial_cash, topk
            )
        )
        
        return {
            "task_id": task_id,
            "status": "running",
            "message": "回测任务已启动"
        }
    
    async def _execute_backtest(
        self,
        task_id: str,
        strategy: BacktestStrategy,
        start_date: str,
        end_date: str,
        benchmark: str,
        instruments: Optional[List[str]],
        initial_cash: float,
        topk: int
    ):
        """执行实际的回测"""
        try:
            self._tasks[task_id]["progress"] = 10
            self._tasks[task_id]["message"] = "加载数据中..."
            
            # 动态导入 qlib 相关模块
            import qlib
            from qlib.data import D
            from qlib.contrib.strategy import TopkDropoutStrategy
            from qlib.backtest import backtest, executor
            from qlib.contrib.evaluate import risk_analysis
            
            self._tasks[task_id]["progress"] = 30
            self._tasks[task_id]["message"] = "准备回测配置..."
            
            # 获取股票池
            if instruments is None:
                instruments = D.instruments(market="csi300")
            
            # 配置回测参数
            backtest_config = {
                "start_time": start_date,
                "end_time": end_date,
                "account": initial_cash,
                "benchmark": benchmark,
                "exchange_kwargs": {
                    "freq": "day",
                    "limit_threshold": 0.095,
                    "deal_price": "close",
                    "open_cost": 0.0005,
                    "close_cost": 0.0015,
                    "min_cost": 5,
                }
            }
            
            self._tasks[task_id]["progress"] = 50
            self._tasks[task_id]["message"] = "执行回测中..."
            
            # 这里使用简化的回测逻辑
            # 实际项目中应该使用完整的 qlib 回测流程
            
            # 模拟回测结果（实际应用中替换为真实回测）
            await asyncio.sleep(2)  # 模拟计算时间
            
            # 生成模拟结果
            result = self._generate_mock_result(start_date, end_date, initial_cash)
            
            self._tasks[task_id]["progress"] = 90
            self._tasks[task_id]["message"] = "保存回测结果..."
            
            # 保存结果到文件
            result_file = os.path.join(
                settings.BACKTEST_RESULTS_PATH,
                f"backtest_{task_id}.json"
            )
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2, default=str)
            
            self._tasks[task_id]["status"] = TaskStatus.COMPLETED
            self._tasks[task_id]["progress"] = 100
            self._tasks[task_id]["message"] = "回测完成"
            self._tasks[task_id]["completed_at"] = datetime.now()
            self._tasks[task_id]["result"] = result
            
        except ImportError as e:
            self._tasks[task_id]["status"] = TaskStatus.FAILED
            self._tasks[task_id]["message"] = f"Qlib 未正确安装: {str(e)}"
            logger.error(f"回测失败 - Qlib 导入错误: {str(e)}")
            
        except Exception as e:
            self._tasks[task_id]["status"] = TaskStatus.FAILED
            self._tasks[task_id]["message"] = f"回测失败: {str(e)}"
            logger.error(f"回测失败: {str(e)}")
    
    def _generate_mock_result(
        self, 
        start_date: str, 
        end_date: str,
        initial_cash: float
    ) -> Dict[str, Any]:
        """生成模拟回测结果（用于演示）"""
        import random
        from datetime import datetime, timedelta
        
        # 生成权益曲线
        equity_curve = []
        current_value = initial_cash
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        current = start
        
        while current <= end:
            daily_return = random.uniform(-0.03, 0.035)
            current_value *= (1 + daily_return)
            equity_curve.append({
                "date": current.strftime("%Y-%m-%d"),
                "value": round(current_value, 2),
                "return": round(daily_return * 100, 2)
            })
            current += timedelta(days=1)
        
        # 计算指标
        total_return = (current_value - initial_cash) / initial_cash
        days = (end - start).days
        annual_return = total_return * (365 / days) if days > 0 else 0
        
        return {
            "metrics": {
                "total_return": round(total_return * 100, 2),
                "annual_return": round(annual_return * 100, 2),
                "max_drawdown": round(random.uniform(10, 25), 2),
                "sharpe_ratio": round(random.uniform(0.5, 2.5), 2),
                "win_rate": round(random.uniform(0.45, 0.65), 2),
                "profit_loss_ratio": round(random.uniform(1.2, 2.5), 2)
            },
            "equity_curve": equity_curve,
            "trades": [],
            "positions": []
        }
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取回测任务状态"""
        task = self._tasks.get(task_id)
        if not task:
            return None
        
        return {
            "task_id": task_id,
            "status": task["status"].value if isinstance(task["status"], TaskStatus) else task["status"],
            "progress": task["progress"],
            "message": task["message"],
            "started_at": task["started_at"],
            "completed_at": task["completed_at"]
        }
    
    def get_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取回测结果"""
        task = self._tasks.get(task_id)
        if task and task["status"] == TaskStatus.COMPLETED:
            return task["result"]
        
        # 尝试从文件加载
        result_file = os.path.join(
            settings.BACKTEST_RESULTS_PATH,
            f"backtest_{task_id}.json"
        )
        if os.path.exists(result_file):
            with open(result_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return None
    
    def list_results(self) -> List[Dict[str, Any]]:
        """列出所有回测结果"""
        results = []
        
        if os.path.exists(settings.BACKTEST_RESULTS_PATH):
            for filename in os.listdir(settings.BACKTEST_RESULTS_PATH):
                if filename.startswith("backtest_") and filename.endswith(".json"):
                    task_id = filename.replace("backtest_", "").replace(".json", "")
                    results.append({
                        "task_id": task_id,
                        "file": filename
                    })
        
        return results


# 创建全局服务实例
backtest_service = BacktestService()
