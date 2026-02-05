"""
因子分析服务模块
提供因子计算和分析功能
"""
import asyncio
import uuid
import json
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from app.config import settings
from app.models.schemas import FactorType, TaskStatus

logger = logging.getLogger(__name__)


# 预定义因子列表
ALPHA158_FACTORS = [
    {"name": "KMID", "description": "价格动量中间值", "category": "动量"},
    {"name": "KLEN", "description": "价格波动幅度", "category": "波动"},
    {"name": "KMID2", "description": "价格动量中间值2", "category": "动量"},
    {"name": "KUP", "description": "上涨动量", "category": "动量"},
    {"name": "KUP2", "description": "上涨动量2", "category": "动量"},
    {"name": "KLOW", "description": "下跌动量", "category": "动量"},
    {"name": "KLOW2", "description": "下跌动量2", "category": "动量"},
    {"name": "KSFT", "description": "价格偏移", "category": "动量"},
    {"name": "KSFT2", "description": "价格偏移2", "category": "动量"},
    {"name": "ROC5", "description": "5日收益率", "category": "动量"},
    {"name": "ROC10", "description": "10日收益率", "category": "动量"},
    {"name": "ROC20", "description": "20日收益率", "category": "动量"},
    {"name": "ROC60", "description": "60日收益率", "category": "动量"},
    {"name": "MA5", "description": "5日均线偏离", "category": "均线"},
    {"name": "MA10", "description": "10日均线偏离", "category": "均线"},
    {"name": "MA20", "description": "20日均线偏离", "category": "均线"},
    {"name": "MA60", "description": "60日均线偏离", "category": "均线"},
    {"name": "STD5", "description": "5日标准差", "category": "波动"},
    {"name": "STD10", "description": "10日标准差", "category": "波动"},
    {"name": "STD20", "description": "20日标准差", "category": "波动"},
    {"name": "STD60", "description": "60日标准差", "category": "波动"},
    {"name": "BETA5", "description": "5日Beta", "category": "风险"},
    {"name": "BETA10", "description": "10日Beta", "category": "风险"},
    {"name": "BETA20", "description": "20日Beta", "category": "风险"},
    {"name": "RSQR5", "description": "5日R方", "category": "风险"},
    {"name": "RSQR10", "description": "10日R方", "category": "风险"},
    {"name": "RSQR20", "description": "20日R方", "category": "风险"},
    {"name": "CORR5", "description": "5日相关性", "category": "相关"},
    {"name": "CORR10", "description": "10日相关性", "category": "相关"},
    {"name": "CORR20", "description": "20日相关性", "category": "相关"},
    {"name": "CORD5", "description": "5日协方差", "category": "相关"},
    {"name": "CORD10", "description": "10日协方差", "category": "相关"},
    {"name": "CORD20", "description": "20日协方差", "category": "相关"},
    {"name": "CNTP5", "description": "5日涨跌计数", "category": "统计"},
    {"name": "CNTP10", "description": "10日涨跌计数", "category": "统计"},
    {"name": "CNTP20", "description": "20日涨跌计数", "category": "统计"},
    {"name": "SUMP5", "description": "5日涨幅总和", "category": "统计"},
    {"name": "SUMP10", "description": "10日涨幅总和", "category": "统计"},
    {"name": "SUMP20", "description": "20日涨幅总和", "category": "统计"},
    {"name": "VMA5", "description": "5日成交量均值", "category": "量能"},
    {"name": "VMA10", "description": "10日成交量均值", "category": "量能"},
    {"name": "VMA20", "description": "20日成交量均值", "category": "量能"},
    {"name": "VSTD5", "description": "5日成交量标准差", "category": "量能"},
    {"name": "VSTD10", "description": "10日成交量标准差", "category": "量能"},
    {"name": "VSTD20", "description": "20日成交量标准差", "category": "量能"},
]


class FactorService:
    """因子分析服务类"""
    
    def __init__(self):
        self._tasks: Dict[str, Dict] = {}
    
    def list_factors(self, factor_type: FactorType = FactorType.ALPHA158) -> List[Dict]:
        """获取可用因子列表"""
        if factor_type == FactorType.ALPHA158:
            return ALPHA158_FACTORS
        elif factor_type == FactorType.ALPHA360:
            # Alpha360 包含更多因子
            return ALPHA158_FACTORS + [
                {"name": f"ALPHA{i}", "description": f"Alpha因子{i}", "category": "综合"}
                for i in range(159, 361)
            ]
        return []
    
    async def analyze_factors(
        self,
        factor_type: FactorType,
        factors: Optional[List[str]],
        start_date: str,
        end_date: str,
        instruments: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        执行因子分析
        
        Args:
            factor_type: 因子类型
            factors: 指定的因子列表
            start_date: 开始日期
            end_date: 结束日期
            instruments: 股票池
        
        Returns:
            分析任务信息
        """
        task_id = str(uuid.uuid4())[:8]
        
        self._tasks[task_id] = {
            "status": TaskStatus.RUNNING,
            "progress": 0,
            "message": "因子分析任务启动中...",
            "started_at": datetime.now(),
            "completed_at": None,
            "result": None
        }
        
        # 在后台执行分析
        asyncio.create_task(
            self._execute_analysis(
                task_id, factor_type, factors, start_date, end_date, instruments
            )
        )
        
        return {
            "task_id": task_id,
            "status": "running",
            "message": "因子分析任务已启动"
        }
    
    async def _execute_analysis(
        self,
        task_id: str,
        factor_type: FactorType,
        factors: Optional[List[str]],
        start_date: str,
        end_date: str,
        instruments: Optional[List[str]]
    ):
        """执行实际的因子分析"""
        try:
            self._tasks[task_id]["progress"] = 10
            self._tasks[task_id]["message"] = "加载因子数据..."
            
            await asyncio.sleep(1)  # 模拟加载时间
            
            self._tasks[task_id]["progress"] = 40
            self._tasks[task_id]["message"] = "计算 IC 值..."
            
            await asyncio.sleep(1)
            
            # 生成模拟分析结果
            result = self._generate_mock_analysis(
                factor_type, factors, start_date, end_date
            )
            
            self._tasks[task_id]["progress"] = 80
            self._tasks[task_id]["message"] = "保存分析结果..."
            
            # 保存结果
            result_file = os.path.join(
                settings.FACTORS_PATH,
                f"factor_analysis_{task_id}.json"
            )
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2, default=str)
            
            self._tasks[task_id]["status"] = TaskStatus.COMPLETED
            self._tasks[task_id]["progress"] = 100
            self._tasks[task_id]["message"] = "因子分析完成"
            self._tasks[task_id]["completed_at"] = datetime.now()
            self._tasks[task_id]["result"] = result
            
        except Exception as e:
            self._tasks[task_id]["status"] = TaskStatus.FAILED
            self._tasks[task_id]["message"] = f"分析失败: {str(e)}"
            logger.error(f"因子分析失败: {str(e)}")
    
    def _generate_mock_analysis(
        self,
        factor_type: FactorType,
        factors: Optional[List[str]],
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """生成模拟分析结果"""
        import random
        from datetime import datetime, timedelta
        
        # 确定要分析的因子
        if factors:
            factor_list = factors[:10]  # 最多分析10个因子
        else:
            factor_list = [f["name"] for f in ALPHA158_FACTORS[:10]]
        
        ic_analysis = []
        for factor_name in factor_list:
            ic_mean = random.uniform(-0.1, 0.15)
            ic_std = random.uniform(0.05, 0.15)
            icir = ic_mean / ic_std if ic_std > 0 else 0
            
            # 生成 IC 时间序列
            ic_series = []
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            current = start
            
            while current <= end:
                ic_series.append({
                    "date": current.strftime("%Y-%m-%d"),
                    "ic": round(random.gauss(ic_mean, ic_std), 4)
                })
                current += timedelta(days=7)  # 周度 IC
            
            ic_analysis.append({
                "factor_name": factor_name,
                "ic_mean": round(ic_mean, 4),
                "ic_std": round(ic_std, 4),
                "icir": round(icir, 4),
                "ic_series": ic_series
            })
        
        # 生成因子收益
        factor_returns = []
        for factor_name in factor_list:
            returns = []
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            current = start
            cumulative = 0
            
            while current <= end:
                daily_ret = random.gauss(0.0005, 0.01)
                cumulative += daily_ret
                returns.append({
                    "date": current.strftime("%Y-%m-%d"),
                    "return": round(daily_ret * 100, 4),
                    "cumulative": round(cumulative * 100, 4)
                })
                current += timedelta(days=1)
            
            factor_returns.append({
                "factor_name": factor_name,
                "returns": returns
            })
        
        return {
            "ic_analysis": ic_analysis,
            "factor_returns": factor_returns
        }
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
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
        """获取分析结果"""
        task = self._tasks.get(task_id)
        if task and task["status"] == TaskStatus.COMPLETED:
            return task["result"]
        
        # 尝试从文件加载
        result_file = os.path.join(
            settings.FACTORS_PATH,
            f"factor_analysis_{task_id}.json"
        )
        if os.path.exists(result_file):
            with open(result_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return None


# 创建全局服务实例
factor_service = FactorService()
