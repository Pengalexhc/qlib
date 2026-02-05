"""
回测 API 端点
提供策略回测功能
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional

from app.models.schemas import (
    BacktestRequest,
    BacktestResult,
    BaseResponse,
    BacktestStrategy
)
from app.services.backtest_service import backtest_service

router = APIRouter()


@router.post("/run", response_model=BaseResponse)
async def run_backtest(request: BacktestRequest):
    """
    执行策略回测
    
    - **strategy**: 策略类型 (topk/signal/custom)
    - **start_date**: 回测开始日期
    - **end_date**: 回测结束日期
    - **benchmark**: 基准指数，默认 SH000300 (沪深300)
    - **instruments**: 股票池，为空则使用全市场
    - **initial_cash**: 初始资金
    - **topk**: TopK 策略的持仓数量
    """
    try:
        result = await backtest_service.run_backtest(
            strategy=request.strategy,
            start_date=request.start_date,
            end_date=request.end_date,
            benchmark=request.benchmark,
            instruments=request.instruments,
            initial_cash=request.initial_cash,
            topk=request.topk,
            custom_strategy_code=request.custom_strategy_code
        )
        return BaseResponse(
            success=True,
            message="回测任务已启动",
            data=result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动回测失败: {str(e)}")


@router.get("/status/{task_id}")
async def get_backtest_status(task_id: str):
    """
    获取回测任务状态
    
    - **task_id**: 回测任务ID
    """
    status = backtest_service.get_task_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return BaseResponse(
        success=True,
        message="获取状态成功",
        data=status
    )


@router.get("/results/{task_id}")
async def get_backtest_results(task_id: str):
    """
    获取回测结果
    
    - **task_id**: 回测任务ID
    """
    result = backtest_service.get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="结果不存在或任务未完成")
    
    return BaseResponse(
        success=True,
        message="获取结果成功",
        data=result
    )


@router.get("/list")
async def list_backtest_results():
    """
    列出所有回测结果
    """
    results = backtest_service.list_results()
    return BaseResponse(
        success=True,
        message="获取列表成功",
        data={
            "total": len(results),
            "results": results
        }
    )


@router.get("/strategies")
async def list_strategies():
    """
    列出可用的回测策略
    """
    strategies = [
        {
            "id": "topk",
            "name": "TopK 策略",
            "description": "选择预测得分最高的 K 只股票等权持仓",
            "params": ["topk"]
        },
        {
            "id": "signal",
            "name": "信号策略",
            "description": "根据模型输出的买卖信号进行交易",
            "params": []
        },
        {
            "id": "custom",
            "name": "自定义策略",
            "description": "用户自定义策略代码",
            "params": ["custom_strategy_code"]
        }
    ]
    return BaseResponse(
        success=True,
        message="获取策略列表成功",
        data=strategies
    )
