from pydantic import BaseModel
from typing import Optional
from decimal import Decimal
from datetime import datetime

class LiveSalesDataResponse(BaseModel):
    """直播间销售数据响应模型"""
    id: int
    room_name: str
    unit_price: Optional[Decimal] = None
    daily_sales: Optional[Decimal] = None
    monthly_sales: Optional[Decimal] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StatisticsResponse(BaseModel):
    """统计信息响应模型"""
    total_daily_sales: Decimal
    total_monthly_sales: Decimal
    average_unit_price: Decimal
    total_rooms: int

