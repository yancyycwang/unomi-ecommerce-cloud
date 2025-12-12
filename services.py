import pandas as pd
from sqlalchemy import text, inspect, select
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import io
from typing import Dict
from models import LiveSalesData

# ==========================================
# 1. 配置区域 (未来只需要修改这里)
# ==========================================

# 数据库表名
TABLE_NAME = "live_sales_data"

# 字段映射配置： { "Excel中的列名": "数据库中的字段名" }
# 注意：Excel列名变动或需要新增字段时，在此处修改/添加即可
FIELD_MAPPING = {
    "自播间": "room_name",      # 当前的主键
    "客单价": "unit_price",
    "日销售": "daily_sales",
    "月销售": "monthly_sales",
    # "新增Excel列": "new_db_field"  <-- 未来直接在这里加
}

# 指定哪个数据库字段是主键 (用于更新时的去重判断)
# 如果未来想换成其他字段做主键，修改这个变量即可
PRIMARY_KEY_FIELD = "room_name" 

# 字段类型映射：用于动态添加字段时确定数据类型
FIELD_TYPE_MAPPING = {
    "room_name": "VARCHAR(255)",
    "unit_price": "NUMERIC(10, 2)",
    "daily_sales": "NUMERIC(10, 2)",
    "monthly_sales": "NUMERIC(10, 2)",
}

# ==========================================
# 2. 核心服务逻辑
# ==========================================

class DataImportService:
    def __init__(self, db_session: AsyncSession):
        self.session = db_session
        self.logger = logging.getLogger(__name__)

    async def sync_table_schema(self):
        """
        核心功能：支持在运行中的数据库上增加字段。
        检查数据库现有列，如果 FIELD_MAPPING 中有新字段，自动添加到数据库。
        """
        # 获取数据库引擎
        engine = self.session.bind
        
        # 使用 run_sync 来执行同步的 inspect 操作
        def check_table_schema(sync_conn):
            inspector = inspect(sync_conn)
            
            # 1. 检查表是否存在，不存在则创建（通过 ORM 模型自动创建）
            if not inspector.has_table(TABLE_NAME):
                self.logger.info(f"表 {TABLE_NAME} 不存在，正在初始化...")
                # 表会通过 models.py 中的 Base.metadata.create_all 自动创建
                return []

            # 2. 获取数据库现有列名
            existing_columns = [col['name'] for col in inspector.get_columns(TABLE_NAME)]
            return existing_columns
        
        # 执行同步检查
        async with engine.connect() as conn:
            existing_columns = await conn.run_sync(lambda sync_conn: check_table_schema(sync_conn))
        
        if existing_columns is None:
            return
        
        # 3. 遍历配置，发现缺少的列则自动添加
        for excel_col, db_col in FIELD_MAPPING.items():
            if db_col not in existing_columns:
                self.logger.warning(f"检测到新字段: {db_col} (对应Excel: {excel_col})，正在添加到数据库...")
                try:
                    # 获取字段类型，默认为 VARCHAR(255)
                    field_type = FIELD_TYPE_MAPPING.get(db_col, "VARCHAR(255)")
                    # 注意：SQLite 的 ALTER TABLE ADD COLUMN 语法
                    alter_sql = text(f"ALTER TABLE {TABLE_NAME} ADD COLUMN {db_col} {field_type}")
                    async with engine.begin() as conn:
                        await conn.execute(alter_sql)
                    self.logger.info(f"成功添加字段: {db_col}")
                except Exception as e:
                    self.logger.error(f"自动添加字段失败: {e}")

    def process_excel_data(self, excel_content: bytes) -> pd.DataFrame:
        """
        读取并处理 Excel，仅提取配置中定义的列，忽略其他无关列。
        
        Args:
            excel_content: Excel 文件的字节内容
            
        Returns:
            处理后的 DataFrame
        """
        try:
            # 从字节内容读取 Excel
            df = pd.read_excel(io.BytesIO(excel_content))
            
            # 1. 验证关键列是否存在 (容错处理)
            # 找出 Config 中定义了，但在 Excel 中找不到的列
            missing_in_excel = [
                ex_col for ex_col in FIELD_MAPPING.keys() 
                if ex_col not in df.columns
            ]
            
            if missing_in_excel:
                # 策略 B: 只是警告，并跳过这些字段（防止Excel格式突变导致全盘崩溃）
                self.logger.warning(f"警告：Excel 中未找到以下配置列，将跳过导入: {missing_in_excel}")
                valid_mapping = {k: v for k, v in FIELD_MAPPING.items() if k not in missing_in_excel}
            else:
                valid_mapping = FIELD_MAPPING

            # 2. 重命名列 (Excel名 -> DB名)
            # 这一步会自动过滤掉 Excel 中存在但 Config 中没写的杂乱列
            df_to_save = df[list(valid_mapping.keys())].rename(columns=valid_mapping)
            
            # 3. 数据清洗 (可选)
            # 例如：处理主键为空的数据
            if PRIMARY_KEY_FIELD in df_to_save.columns:
                df_to_save = df_to_save.dropna(subset=[PRIMARY_KEY_FIELD])
            
            # 4. 数据类型转换
            for db_col in df_to_save.columns:
                if db_col in FIELD_TYPE_MAPPING:
                    field_type = FIELD_TYPE_MAPPING[db_col]
                    if "NUMERIC" in field_type or "FLOAT" in field_type:
                        df_to_save[db_col] = pd.to_numeric(df_to_save[db_col], errors='coerce')
            
            return df_to_save

        except Exception as e:
            self.logger.error(f"处理 Excel 失败: {e}")
            raise

    async def save_to_db(self, df: pd.DataFrame) -> Dict[str, int]:
        """
        将数据写入数据库 (Upsert: 存在则更新，不存在则插入)
        
        Returns:
            包含 added 和 updated 数量的字典
        """
        if df.empty:
            return {"added": 0, "updated": 0}

        # 确保数据库结构是最新的
        await self.sync_table_schema()
        
        added_count = 0
        updated_count = 0
        
        records = df.to_dict(orient='records')
        
        for row in records:
            try:
                # 获取主键值
                primary_key_value = row.get(PRIMARY_KEY_FIELD)
                if not primary_key_value:
                    self.logger.warning(f"跳过主键为空的记录: {row}")
                    continue
                
                # 查询是否存在
                stmt = select(LiveSalesData).where(
                    getattr(LiveSalesData, PRIMARY_KEY_FIELD) == primary_key_value
                )
                result = await self.session.execute(stmt)
                existing_record = result.scalar_one_or_none()
                
                if existing_record:
                    # 更新现有记录
                    for key, value in row.items():
                        if hasattr(existing_record, key):
                            setattr(existing_record, key, value)
                    updated_count += 1
                else:
                    # 插入新记录
                    new_record = LiveSalesData(**row)
                    self.session.add(new_record)
                    added_count += 1
                    
            except Exception as e:
                self.logger.error(f"处理记录失败: {row}, 错误: {e}")
                continue
        
        # 提交事务
        try:
            await self.session.commit()
            self.logger.info(f"成功处理 {len(records)} 条数据: 新增 {added_count}, 更新 {updated_count}")
        except Exception as e:
            await self.session.rollback()
            self.logger.error(f"提交事务失败: {e}")
            raise
        
        return {"added": added_count, "updated": updated_count}


# ==========================================
# 3. 便捷函数（供 FastAPI 路由调用）
# ==========================================

async def process_excel_file(excel_content: bytes, db_session: AsyncSession) -> Dict[str, int]:
    """
    处理 Excel 文件并导入数据库的便捷函数
    
    Args:
        excel_content: Excel 文件的字节内容
        db_session: 数据库会话
        
    Returns:
        包含 added 和 updated 数量的字典
    """
    service = DataImportService(db_session)
    df = service.process_excel_data(excel_content)
    stats = await service.save_to_db(df)
    return stats
