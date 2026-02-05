"""
Qlib 服务封装模块
提供 Qlib 初始化、数据下载、数据查询等功能
"""
import os
import asyncio
import subprocess
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class QlibService:
    """Qlib 服务封装类"""
    
    def __init__(self):
        self._initialized = False
        self._qlib = None
        self._download_tasks: Dict[str, Dict] = {}
    
    @property
    def is_initialized(self) -> bool:
        return self._initialized
    
    def initialize(self, provider_uri: Optional[str] = None):
        """
        初始化 Qlib
        
        Args:
            provider_uri: 数据目录路径，默认使用配置中的路径
        """
        if self._initialized:
            logger.info("Qlib 已经初始化")
            return
        
        try:
            import qlib
            from qlib.config import REG_CN
            
            data_path = provider_uri or settings.QLIB_DATA_PATH
            
            # 检查数据目录是否存在且有数据
            if os.path.exists(data_path) and os.listdir(data_path):
                qlib.init(provider_uri=data_path, region=REG_CN)
                self._initialized = True
                logger.info(f"Qlib 初始化成功，数据目录: {data_path}")
            else:
                logger.warning(f"Qlib 数据目录为空或不存在: {data_path}，需要先下载数据")
                self._initialized = False
            
            self._qlib = qlib
            
        except ImportError:
            logger.error("Qlib 未安装，请运行: pip install pyqlib")
            self._initialized = False
        except Exception as e:
            logger.error(f"Qlib 初始化失败: {str(e)}")
            self._initialized = False
    
    async def download_data(
        self, 
        market: str = "cn",
        target_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        下载 Qlib 数据
        
        Args:
            market: 市场类型 (cn/us)
            target_dir: 目标目录
        
        Returns:
            下载任务信息
        """
        import uuid
        
        task_id = str(uuid.uuid4())[:8]
        target = target_dir or settings.QLIB_DATA_PATH
        
        self._download_tasks[task_id] = {
            "status": "running",
            "progress": 0,
            "message": "开始下载数据...",
            "started_at": datetime.now(),
            "completed_at": None
        }
        
        # 在后台线程中执行下载
        asyncio.create_task(self._run_download(task_id, market, target))
        
        return {
            "task_id": task_id,
            "status": "running",
            "message": f"数据下载任务已启动，目标目录: {target}"
        }
    
    async def _run_download(self, task_id: str, market: str, target_dir: str):
        """执行实际的数据下载"""
        try:
            self._download_tasks[task_id]["progress"] = 10
            self._download_tasks[task_id]["message"] = "正在下载数据..."
            
            # 使用 qlib 的数据下载命令
            # python -m qlib.run.get_data qlib_data_cn --target_dir ~/.qlib/qlib_data/cn_data
            if market == "cn":
                data_name = "qlib_data_cn"
            else:
                data_name = "qlib_data_us"
            
            process = await asyncio.create_subprocess_exec(
                "python", "-m", "qlib.run.get_data",
                data_name,
                "--target_dir", target_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            self._download_tasks[task_id]["progress"] = 50
            self._download_tasks[task_id]["message"] = "数据下载中..."
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self._download_tasks[task_id]["status"] = "completed"
                self._download_tasks[task_id]["progress"] = 100
                self._download_tasks[task_id]["message"] = "数据下载完成"
                self._download_tasks[task_id]["completed_at"] = datetime.now()
                
                # 重新初始化 Qlib
                self._initialized = False
                self.initialize(target_dir)
            else:
                error_msg = stderr.decode() if stderr else "未知错误"
                self._download_tasks[task_id]["status"] = "failed"
                self._download_tasks[task_id]["message"] = f"下载失败: {error_msg}"
                
        except Exception as e:
            self._download_tasks[task_id]["status"] = "failed"
            self._download_tasks[task_id]["message"] = f"下载异常: {str(e)}"
            logger.error(f"数据下载失败: {str(e)}")
    
    def get_download_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取下载任务状态"""
        return self._download_tasks.get(task_id)
    
    def get_instruments(self, market: str = "cn") -> List[str]:
        """
        获取股票列表
        
        Args:
            market: 市场类型
        
        Returns:
            股票代码列表
        """
        if not self._initialized:
            return []
        
        try:
            from qlib.data import D
            
            if market == "cn":
                instruments = D.instruments(market="csi300")
            else:
                instruments = D.instruments(market="sp500")
            
            return D.list_instruments(instruments=instruments, as_list=True)
        except Exception as e:
            logger.error(f"获取股票列表失败: {str(e)}")
            return []
    
    def get_stock_data(
        self,
        instruments: List[str],
        fields: List[str],
        start_date: str,
        end_date: str
    ) -> Optional[Any]:
        """
        获取股票数据
        
        Args:
            instruments: 股票代码列表
            fields: 字段列表，如 ["$close", "$volume", "$open", "$high", "$low"]
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            pandas DataFrame
        """
        if not self._initialized:
            logger.warning("Qlib 未初始化")
            return None
        
        try:
            from qlib.data import D
            
            data = D.features(
                instruments=instruments,
                fields=fields,
                start_time=start_date,
                end_time=end_date
            )
            return data
        except Exception as e:
            logger.error(f"获取股票数据失败: {str(e)}")
            return None
    
    def get_data_info(self) -> Dict[str, Any]:
        """获取数据信息"""
        if not self._initialized:
            return {
                "initialized": False,
                "message": "Qlib 未初始化，请先下载数据"
            }
        
        try:
            from qlib.data import D
            
            # 获取日历范围
            calendar = D.calendar(freq="day")
            
            return {
                "initialized": True,
                "data_path": settings.QLIB_DATA_PATH,
                "date_range": {
                    "start": str(calendar[0]) if calendar else None,
                    "end": str(calendar[-1]) if calendar else None
                },
                "total_days": len(calendar) if calendar else 0
            }
        except Exception as e:
            logger.error(f"获取数据信息失败: {str(e)}")
            return {
                "initialized": self._initialized,
                "error": str(e)
            }


# 创建全局服务实例
qlib_service = QlibService()
