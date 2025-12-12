from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from database import AsyncSessionLocal, init_db
from models import LiveSalesData
from schemas import LiveSalesDataResponse, StatisticsResponse
from decimal import Decimal
import services
import uvicorn

app = FastAPI(title="Douyin Data Sync")

# 挂载静态文件 (用于简单的前端界面)
app.mount("/static", StaticFiles(directory="static"), name="static")

# 数据库依赖
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@app.on_event("startup")
async def on_startup():
    await init_db()

@app.post("/api/upload")
async def upload_excel(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="仅支持 Excel 文件")
    
    content = await file.read()
    try:
        stats = await services.process_excel_file(content, db)
        return {"filename": file.filename, "status": "success", "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")

@app.get("/api/data", response_model=list[LiveSalesDataResponse])
async def get_sales_data(db: AsyncSession = Depends(get_db)):
    """获取所有直播间销售数据"""
    try:
        stmt = select(LiveSalesData).order_by(LiveSalesData.room_name)
        result = await db.execute(stmt)
        data = result.scalars().all()
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据失败: {str(e)}")

@app.get("/api/statistics", response_model=StatisticsResponse)
async def get_statistics(db: AsyncSession = Depends(get_db)):
    """获取统计信息：总日销售额、总月销售额、平均客单价"""
    try:
        # 计算总日销售额
        total_daily_stmt = select(func.sum(LiveSalesData.daily_sales)).where(
            LiveSalesData.daily_sales.isnot(None)
        )
        total_daily_result = await db.execute(total_daily_stmt)
        total_daily_sales = total_daily_result.scalar() or Decimal('0')
        
        # 计算总月销售额
        total_monthly_stmt = select(func.sum(LiveSalesData.monthly_sales)).where(
            LiveSalesData.monthly_sales.isnot(None)
        )
        total_monthly_result = await db.execute(total_monthly_stmt)
        total_monthly_sales = total_monthly_result.scalar() or Decimal('0')
        
        # 计算平均客单价
        avg_price_stmt = select(func.avg(LiveSalesData.unit_price)).where(
            LiveSalesData.unit_price.isnot(None)
        )
        avg_price_result = await db.execute(avg_price_stmt)
        average_unit_price = avg_price_result.scalar() or Decimal('0')
        
        # 计算总直播间数
        count_stmt = select(func.count(LiveSalesData.id))
        count_result = await db.execute(count_stmt)
        total_rooms = count_result.scalar() or 0
        
        return StatisticsResponse(
            total_daily_sales=total_daily_sales,
            total_monthly_sales=total_monthly_sales,
            average_unit_price=average_unit_price,
            total_rooms=total_rooms
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)