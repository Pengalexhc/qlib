"""
Qlib 云端量化投资平台 - FastAPI 后端入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.api import data, backtest, factor, realtime
from app.services.qlib_service import qlib_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化 Qlib
    qlib_service.initialize()
    yield
    # 关闭时清理资源
    pass


app = FastAPI(
    title="Qlib 量化投资平台",
    description="基于 Qlib 的云端量化投资分析平台",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置 - 允许本地前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(data.router, prefix="/api/data", tags=["数据管理"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["回测"])
app.include_router(factor.router, prefix="/api/factor", tags=["因子分析"])
app.include_router(realtime.router, prefix="/api/ws", tags=["实时数据"])


@app.get("/")
async def root():
    """根路径健康检查"""
    return {
        "status": "running",
        "service": "Qlib 量化投资平台",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "qlib_initialized": qlib_service.is_initialized
    }
