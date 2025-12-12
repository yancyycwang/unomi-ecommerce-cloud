# UNOMI 抖音电商数据入库控制台

一个基于 FastAPI 的电商数据同步系统，支持从 Excel 文件导入直播间销售数据，并提供数据展示和统计功能。

## 📋 项目简介

本项目旨在解决电商数据管理的痛点：
- **简化数据导入**：通过可视化界面上传 Excel 文件，自动导入直播间销售数据
- **动态字段映射**：支持 Excel 列名与数据库字段的灵活映射配置
- **自动表结构扩展**：当 Excel 新增字段时，自动检测并添加到数据库
- **数据统计展示**：实时展示总销售额、平均客单价等关键指标

## ✨ 功能特性

### 核心功能
- 📤 **Excel 文件上传**：支持 `.xlsx` 和 `.xls` 格式
- 🔄 **智能数据同步**：基于主键（直播间名称）的 Upsert 操作（存在则更新，不存在则插入）
- 📊 **实时数据统计**：
  - 总日销售额
  - 总月销售额
  - 平均客单价
  - 直播间总数
- 📋 **数据表格展示**：清晰展示所有直播间销售数据
- ⚙️ **动态字段配置**：通过配置文件轻松管理字段映射关系

### 技术特点
- 🚀 **异步处理**：基于 FastAPI 和 SQLAlchemy 异步引擎，高性能
- 🔧 **灵活配置**：字段映射和表结构配置集中在 `services.py`，易于维护
- 🛡️ **容错处理**：Excel 格式变动时自动跳过缺失字段，不影响整体导入
- 📱 **响应式设计**：前端界面适配不同屏幕尺寸

## 🛠️ 技术栈

- **后端框架**：FastAPI
- **数据库**：SQLite（可扩展至 MySQL/PostgreSQL）
- **ORM**：SQLAlchemy (异步)
- **数据处理**：Pandas
- **前端**：原生 HTML/CSS/JavaScript

## 📦 安装步骤

### 1. 克隆项目

```bash
git clone <repository-url>
cd unomi-ecommerce-cloud
```

### 2. 创建虚拟环境（推荐）

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 初始化数据库

数据库会在首次启动时自动创建。如果需要手动初始化：

```python
from database import init_db
import asyncio

asyncio.run(init_db())
```

## 🚀 使用方法

### 启动服务

```bash
python main.py
```

或者使用 uvicorn 直接启动：

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

服务启动后，访问：http://localhost:8000/static/index.html

### 使用流程

1. **访问前端界面**
   - 打开浏览器访问：http://localhost:8000/static/index.html
   - 页面会自动加载当前数据库中的数据和统计信息

2. **上传 Excel 文件**
   - 点击上传区域选择 Excel 文件
   - 系统会自动处理并导入数据
   - 上传成功后会自动刷新页面数据

3. **查看统计信息**
   - 页面顶部显示四个统计卡片：
     - 总日销售额
     - 总月销售额
     - 平均客单价
     - 直播间总数

4. **查看数据表格**
   - 页面下方展示所有直播间数据
   - 点击"刷新数据"按钮可手动更新

### Excel 文件格式要求

Excel 文件应包含以下列（列名可配置）：

| Excel 列名 | 数据库字段 | 说明 |
|-----------|-----------|------|
| 自播间 | room_name | 直播间名称（主键） |
| 客单价 | unit_price | 客单价 |
| 日销售 | daily_sales | 日销售额 |
| 月销售 | monthly_sales | 月销售额 |

> **注意**：列名可以在 `services.py` 中的 `FIELD_MAPPING` 配置中修改。

## ⚙️ 配置说明

### 字段映射配置

在 `services.py` 文件中修改字段映射：

```python
# 字段映射配置： { "Excel中的列名": "数据库中的字段名" }
FIELD_MAPPING = {
    "自播间": "room_name",      # 当前的主键
    "客单价": "unit_price",
    "日销售": "daily_sales",
    "月销售": "monthly_sales",
    # "新增Excel列": "new_db_field"  <-- 未来直接在这里加
}

# 指定主键字段
PRIMARY_KEY_FIELD = "room_name"
```

### 数据库配置

在 `database.py` 中修改数据库连接：

```python
# SQLite（默认）
DATABASE_URL = "sqlite+aiosqlite:///./local_ecommerce.db"

# MySQL（示例）
# DATABASE_URL = "mysql+aiomysql://user:password@localhost/dbname"

# PostgreSQL（示例）
# DATABASE_URL = "postgresql+asyncpg://user:password@localhost/dbname"
```

## 📡 API 文档

启动服务后，访问 http://localhost:8000/docs 查看完整的 API 文档（Swagger UI）。

### 主要 API 端点

#### 1. 上传 Excel 文件
```
POST /api/upload
Content-Type: multipart/form-data

参数：
- file: Excel 文件（.xlsx 或 .xls）

响应：
{
  "filename": "example.xlsx",
  "status": "success",
  "stats": {
    "added": 10,
    "updated": 5
  }
}
```

#### 2. 获取所有数据
```
GET /api/data

响应：
[
  {
    "id": 1,
    "room_name": "直播间A",
    "unit_price": 59.9,
    "daily_sales": 1000.00,
    "monthly_sales": 30000.00,
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00"
  },
  ...
]
```

#### 3. 获取统计信息
```
GET /api/statistics

响应：
{
  "total_daily_sales": 50000.00,
  "total_monthly_sales": 1500000.00,
  "average_unit_price": 59.90,
  "total_rooms": 10
}
```

## 📁 项目结构

```
unomi-ecommerce-cloud/
├── main.py              # FastAPI 应用主文件
├── database.py          # 数据库配置和初始化
├── models.py            # SQLAlchemy 数据模型
├── schemas.py           # Pydantic 响应模型
├── services.py          # 核心业务逻辑（数据导入服务）
├── requirements.txt     # Python 依赖包
├── README.md           # 项目说明文档
├── PRD.md              # 产品需求文档
├── local_ecommerce.db  # SQLite 数据库文件（自动生成）
└── static/
    └── index.html      # 前端界面
```

## 🔧 开发说明

### 添加新字段

1. 在 `services.py` 的 `FIELD_MAPPING` 中添加映射：
   ```python
   FIELD_MAPPING = {
       ...
       "新Excel列名": "new_field_name",
   }
   ```

2. 在 `FIELD_TYPE_MAPPING` 中指定字段类型：
   ```python
   FIELD_TYPE_MAPPING = {
       ...
       "new_field_name": "VARCHAR(255)",  # 或 NUMERIC(10, 2) 等
   }
   ```

3. 系统会在下次导入时自动检测并添加新字段到数据库

### 修改主键字段

在 `services.py` 中修改：
```python
PRIMARY_KEY_FIELD = "your_primary_key_field"
```

## 🐛 常见问题

### Q: 上传 Excel 后提示"Excel 缺少必要列"
A: 检查 Excel 文件中的列名是否与 `services.py` 中 `FIELD_MAPPING` 配置的列名一致。如果列名不同，请修改配置或 Excel 文件。

### Q: 如何切换数据库？
A: 修改 `database.py` 中的 `DATABASE_URL`，并确保安装了相应的数据库驱动（如 `aiomysql` 或 `asyncpg`）。

### Q: 数据没有更新？
A: 检查主键字段（`room_name`）是否匹配。系统使用主键来判断是插入新记录还是更新现有记录。

## 📝 更新日志

### v1.0.0
- ✅ 实现 Excel 文件上传功能
- ✅ 实现数据导入和 Upsert 逻辑
- ✅ 实现前端数据展示和统计
- ✅ 支持动态字段映射配置
- ✅ 支持自动表结构扩展

