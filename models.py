from sqlalchemy import Column, Integer, String, DateTime, JSON, Float, Numeric
from sqlalchemy.sql import func
from database import Base

class EcommerceOrder(Base):
    __tablename__ = "ecommerce_orders"

    id = Column(Integer, primary_key=True, index=True)
    
    # 1. 核心字段 (固定不变的业务主键)
    order_id = Column(String, unique=True, index=True, nullable=False) # 抖音订单号
    product_name = Column(String)
    
    # 2. 灵活字段 (应对 Excel 变动)
    # 存储如：{"live_room": "直播间A", "daily_sales": 1000, "customer_unit_price": 59.9}
    # 这样前端修改字段映射时，只需改代码逻辑，不用改数据库表结构
    flexible_data = Column(JSON, default={})

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class LiveSalesData(Base):
    """
    直播间销售数据表 - 对应 services.py 中的 live_sales_data 表
    字段会根据 services.py 中的 FIELD_MAPPING 动态扩展
    """
    __tablename__ = "live_sales_data"
    
    id = Column(Integer, primary_key=True, index=True)
    room_name = Column(String, unique=True, index=True, nullable=False)  # 主键字段
    unit_price = Column(Numeric(10, 2), nullable=True)  # 客单价
    daily_sales = Column(Numeric(10, 2), nullable=True)  # 日销售
    monthly_sales = Column(Numeric(10, 2), nullable=True)  # 月销售
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())