"""
数据管理 API 端点
提供数据下载、状态查询、数据列表等功能
"""
from fastapi import APIRouter, HTTPException
from typing import Optional

from app.models.schemas import (
    DataDownloadRequest,
    DataDownloadStatus,
    DataListResponse,
    BaseResponse,
    MarketType,
    TaskStatus
)
from app.services.qlib_service import qlib_service

router = APIRouter()


@router.post("/download", response_model=BaseResponse)
async def download_data(request: DataDownloadRequest):
    """
    下载股票数据到 Qlib
    
    - **market**: 市场类型 (cn: 中国A股, us: 美股)
    - **start_date**: 可选，开始日期
    - **end_date**: 可选，结束日期
    """
    try:
        result = await qlib_service.download_data(
            market=request.market.value
        )
        return BaseResponse(
            success=True,
            message="数据下载任务已启动",
            data=result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动下载任务失败: {str(e)}")


@router.get("/status/{task_id}")
async def get_download_status(task_id: str):
    """
    查询数据下载状态
    
    - **task_id**: 下载任务ID
    """
    status = qlib_service.get_download_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return BaseResponse(
        success=True,
        message="获取状态成功",
        data=status
    )


@router.get("/list")
async def list_data():
    """
    列出已有数据信息
    
    返回数据目录中的数据概况
    """
    info = qlib_service.get_data_info()
    return BaseResponse(
        success=True,
        message="获取数据信息成功",
        data=info
    )


@router.get("/instruments")
async def list_instruments(market: MarketType = MarketType.CN):
    """
    获取股票列表
    
    - **market**: 市场类型
    """
    instruments = qlib_service.get_instruments(market=market.value)
    return BaseResponse(
        success=True,
        message="获取股票列表成功",
        data={
            "total": len(instruments),
            "instruments": instruments
        }
    )


@router.get("/stock/{code}")
async def get_stock_data(
    code: str,
    start_date: str,
    end_date: str,
    fields: Optional[str] = "$close,$volume,$open,$high,$low"
):
    """
    获取单只股票数据
    
    - **code**: 股票代码
    - **start_date**: 开始日期 (YYYY-MM-DD)
    - **end_date**: 结束日期 (YYYY-MM-DD)
    - **fields**: 字段列表，逗号分隔
    """
    if not qlib_service.is_initialized:
        raise HTTPException(status_code=400, detail="Qlib 未初始化，请先下载数据")
    
    field_list = [f.strip() for f in fields.split(",")]
    
    try:
        data = qlib_service.get_stock_data(
            instruments=[code],
            fields=field_list,
            start_date=start_date,
            end_date=end_date
        )
        
        if data is None:
            raise HTTPException(status_code=404, detail="未找到数据")
        
        # 转换为 JSON 友好格式
        result = data.reset_index().to_dict(orient="records")
        
        return BaseResponse(
            success=True,
            message="获取数据成功",
            data={
                "code": code,
                "start_date": start_date,
                "end_date": end_date,
                "records": result
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")
