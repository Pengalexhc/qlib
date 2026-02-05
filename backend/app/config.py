"""
配置管理模块
"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """应用配置"""
    
    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    
    # CORS 配置 - 允许的源
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",  # Vite 默认端口
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]
    
    # Qlib 数据配置
    QLIB_DATA_PATH: str = "/mnt/data/qlib_data"
    BACKTEST_RESULTS_PATH: str = "/mnt/data/backtest_results"
    FACTORS_PATH: str = "/mnt/data/factors"
    
    # 默认市场
    DEFAULT_MARKET: str = "cn"  # cn: 中国A股, us: 美股
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 创建全局设置实例
settings = Settings()

# 确保数据目录存在
os.makedirs(settings.QLIB_DATA_PATH, exist_ok=True)
os.makedirs(settings.BACKTEST_RESULTS_PATH, exist_ok=True)
os.makedirs(settings.FACTORS_PATH, exist_ok=True)
