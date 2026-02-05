"""
因子分析 API 端点
提供因子计算和分析功能
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional

from app.models.schemas import (
    FactorAnalysisRequest,
    FactorAnalysisResult,
    FactorInfo,
    BaseResponse,
    FactorType
)
from app.services.factor_service import factor_service

router = APIRouter()


@router.get("/list")
async def list_factors(factor_type: FactorType = FactorType.ALPHA158):
    """
    列出可用因子
    
    - **factor_type**: 因子类型 (alpha158/alpha360/custom)
    """
    factors = factor_service.list_factors(factor_type)
    
    # 按类别分组
    categories = {}
    for factor in factors:
        cat = factor["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(factor)
    
    return BaseResponse(
        success=True,
        message="获取因子列表成功",
        data={
            "total": len(factors),
            "categories": categories,
            "factors": factors
        }
    )


@router.post("/analyze", response_model=BaseResponse)
async def analyze_factors(request: FactorAnalysisRequest):
    """
    执行因子分析
    
    - **factor_type**: 因子类型
    - **factors**: 指定要分析的因子列表，为空则分析全部
    - **start_date**: 开始日期
    - **end_date**: 结束日期
    - **instruments**: 股票池
    """
    try:
        result = await factor_service.analyze_factors(
            factor_type=request.factor_type,
            factors=request.factors,
            start_date=request.start_date,
            end_date=request.end_date,
            instruments=request.instruments
        )
        return BaseResponse(
            success=True,
            message="因子分析任务已启动",
            data=result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动分析失败: {str(e)}")


@router.get("/status/{task_id}")
async def get_analysis_status(task_id: str):
    """
    获取因子分析任务状态
    
    - **task_id**: 任务ID
    """
    status = factor_service.get_task_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return BaseResponse(
        success=True,
        message="获取状态成功",
        data=status
    )


@router.get("/results/{task_id}")
async def get_analysis_results(task_id: str):
    """
    获取因子分析结果
    
    - **task_id**: 任务ID
    """
    result = factor_service.get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="结果不存在或任务未完成")
    
    return BaseResponse(
        success=True,
        message="获取结果成功",
        data=result
    )


@router.get("/categories")
async def list_factor_categories():
    """
    列出因子类别
    """
    categories = [
        {"id": "momentum", "name": "动量", "description": "价格动量相关因子"},
        {"id": "volatility", "name": "波动", "description": "价格波动相关因子"},
        {"id": "volume", "name": "量能", "description": "成交量相关因子"},
        {"id": "value", "name": "价值", "description": "估值相关因子"},
        {"id": "quality", "name": "质量", "description": "财务质量相关因子"},
        {"id": "technical", "name": "技术", "description": "技术指标相关因子"},
    ]
    return BaseResponse(
        success=True,
        message="获取因子类别成功",
        data=categories
    )
