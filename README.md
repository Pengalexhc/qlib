# Qlib 云端量化投资平台

基于微软 Qlib 框架构建的前后端分离量化投资平台。前端使用 Vue 3 + TypeScript，后端使用 FastAPI + Qlib。

## 项目结构

```
├── backend/                # 后端服务 (FastAPI + Qlib)
│   ├── app/
│   │   ├── main.py        # FastAPI 入口
│   │   ├── config.py      # 配置管理
│   │   ├── api/           # API 端点
│   │   ├── services/      # 业务服务
│   │   └── models/        # 数据模型
│   └── requirements.txt
│
├── frontend/               # 前端应用 (Vue 3 + TypeScript)
│   ├── src/
│   │   ├── views/         # 页面组件
│   │   ├── components/    # 公共组件
│   │   ├── api/           # API 封装
│   │   ├── stores/        # Pinia 状态管理
│   │   └── types/         # TypeScript 类型
│   └── package.json
│
└── data/                   # 数据目录
    ├── qlib_data/         # Qlib 数据
    ├── backtest_results/  # 回测结果
    └── factors/           # 因子数据
```

## 功能特性

- **数据管理**: 自动下载和管理 A 股/美股市场数据
- **策略回测**: 支持 TopK、信号策略和自定义策略回测
- **因子分析**: Alpha158/360 因子库，IC 分析和因子收益可视化
- **实时行情**: WebSocket 实时数据推送

## 快速开始

### 1. 启动后端服务

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端 API 文档: http://localhost:8000/docs

### 2. 启动前端应用

```bash
cd frontend

# 安装依赖
npm install

# 配置 API 地址 (编辑 .env 文件)
# VITE_API_URL=http://your-server-ip:8000

# 启动开发服务器
npm run dev
```

前端访问地址: http://localhost:5173

### 3. 下载数据

首次使用需要下载 Qlib 数据：

1. 打开前端页面，进入「数据管理」
2. 选择市场（中国 A 股 / 美股）
3. 点击「开始下载」

或使用命令行：

```bash
python -m qlib.run.get_data qlib_data_cn --target_dir /mnt/data/qlib_data
```

## API 端点

### 数据管理
- `POST /api/data/download` - 下载股票数据
- `GET /api/data/status/{task_id}` - 查询下载状态
- `GET /api/data/list` - 获取数据信息
- `GET /api/data/instruments` - 获取股票列表

### 策略回测
- `POST /api/backtest/run` - 执行回测
- `GET /api/backtest/status/{task_id}` - 查询回测状态
- `GET /api/backtest/results/{task_id}` - 获取回测结果

### 因子分析
- `GET /api/factor/list` - 获取因子列表
- `POST /api/factor/analyze` - 执行因子分析
- `GET /api/factor/results/{task_id}` - 获取分析结果

### 实时数据
- `WS /api/ws/realtime` - WebSocket 实时行情

## 技术栈

### 后端
- Python 3.10+
- FastAPI
- Qlib (微软量化库)
- Pandas, NumPy

### 前端
- Vue 3 + TypeScript
- Vite
- Pinia
- Element Plus
- ECharts

## 配置说明

### 后端配置 (backend/.env)

```env
# Qlib 数据目录
QLIB_DATA_PATH=/mnt/data/qlib_data
BACKTEST_RESULTS_PATH=/mnt/data/backtest_results
FACTORS_PATH=/mnt/data/factors

# CORS 配置
CORS_ORIGINS=["http://localhost:5173"]
```

### 前端配置 (frontend/.env)

```env
# 云端 API 地址
VITE_API_URL=http://your-server-ip:8000
VITE_WS_URL=ws://your-server-ip:8000
```

## 部署

### 使用 Docker

```bash
# 构建后端镜像
cd backend
docker build -t qlib-backend .

# 运行容器
docker run -d -p 8000:8000 -v /mnt/data:/mnt/data qlib-backend
```

### 生产环境前端

```bash
cd frontend
npm run build
# 将 dist 目录部署到静态服务器
```

## 许可证

MIT License
