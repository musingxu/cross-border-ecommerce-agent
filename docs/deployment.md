# 部署指南

本文档详细介绍跨境电商全链路智能运营 Agent 的部署流程，涵盖本地开发环境、生产环境（Docker、Docker Compose、Systemd）以及 API 服务部署。

---

## 目录

1. [部署概述](#部署概述)
2. [环境要求](#环境要求)
3. [本地开发部署](#本地开发部署)
4. [生产环境部署](#生产环境部署)
5. [API 服务部署](#api-服务部署)
6. [性能优化建议](#性能优化建议)
7. [监控与日志](#监控与日志)
8. [常见问题排查](#常见问题排查)
9. [安全注意事项](#安全注意事项)

---

## 部署概述

本系统支持多种部署方式，以满足不同场景的需求：

| 部署方式 | 适用场景 | 复杂度 | 推荐指数 |
|---------|---------|--------|---------|
| **本地开发** | 开发调试、功能验证 | 低 | ★★★★★ |
| **Docker** | 单机生产部署、测试环境 | 中 | ★★★★☆ |
| **Docker Compose** | 包含数据库的完整部署 | 中 | ★★★★★ |
| **Systemd** | Linux 服务器长期运行 | 中 | ★★★★☆ |
| **FastAPI 服务** | 提供 API 接口给外部系统 | 中高 | ★★★☆☆ |

### 部署架构概览

```
                    ┌─────────────────────────────────────┐
                    │           用户访问层                  │
                    │   CLI / Streamlit UI / REST API      │
                    └──────────────┬──────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────┐
                    │         应用服务层                    │
                    │   LangGraph Agent 工作流引擎         │
                    │   7 个专业 Agent + 路由分发           │
                    └──────────────┬──────────────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              │                    │                    │
    ┌─────────▼─────────┐ ┌───────▼───────┐ ┌─────────▼─────────┐
    │   LLM 服务         │ │  数据存储层    │ │   向量存储层       │
    │  OpenAI API       │ │  PostgreSQL   │ │   ChromaDB        │
    │  / Azure OpenAI   │ │  / SQLite     │ │   / FAISS         │
    └───────────────────┘ └───────────────┘ └───────────────────┘
```

---

## 环境要求

### 硬件要求

| 资源 | 最低要求 | 推荐配置 | 说明 |
|------|---------|---------|------|
| **CPU** | 2 核 | 4 核+ | Agent 并行处理需要多核支持 |
| **内存** | 4 GB | 8 GB+ | 向量存储和 LLM 调用需要较多内存 |
| **磁盘** | 10 GB | 50 GB+ | 知识库数据、日志、数据库 |
| **网络** | 稳定互联网连接 | 低延迟连接 | 需要访问 OpenAI API |

### 软件要求

| 软件 | 版本要求 | 说明 |
|------|---------|------|
| **Python** | 3.10+ | 推荐 3.11 或 3.12 |
| **pip** | 23.0+ | Python 包管理器 |
| **Git** | 2.30+ | 代码版本管理 |
| **Docker** (可选) | 24.0+ | 容器化部署 |
| **Docker Compose** (可选) | 2.20+ | 多容器编排 |
| **Node.js** (可选) | 18+ | Streamlit 前端依赖 |

### 操作系统支持

| 操作系统 | 支持状态 | 说明 |
|---------|---------|------|
| **Ubuntu 20.04/22.04/24.04** | 完全支持 | 推荐生产环境 |
| **CentOS 7/8/9** | 完全支持 | 企业环境常用 |
| **macOS 12+** | 完全支持 | 开发环境推荐 |
| **Windows 10/11** | 支持 | 需使用 WSL2 |

---

## 本地开发部署

### 第一步：克隆项目

```bash
# 克隆仓库
git clone https://github.com/your-org/cross-border-ecommerce-agent.git

# 进入项目目录
cd cross-border-ecommerce-agent
```

### 第二步：创建虚拟环境

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Linux / macOS
source venv/bin/activate

# Windows (PowerShell)
venv\Scripts\Activate.ps1

# Windows (CMD)
venv\Scripts\activate.bat

# 验证 Python 版本
python --version
# 预期输出: Python 3.10.x 或更高
```

### 第三步：安装依赖

```bash
# 升级 pip
pip install --upgrade pip

# 安装项目依赖
pip install -r requirements.txt

# 如果需要开发工具（测试、格式化等）
pip install -r requirements-dev.txt
```

### 第四步：配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑环境变量
# Linux / macOS
nano .env

# Windows
notepad .env
```

**必填配置项**：

```env
# LLM API 配置（必填）
OPENAI_API_KEY=sk-your-api-key-here

# 如果使用兼容 API 服务（如 Azure OpenAI、国内代理等）
# OPENAI_BASE_URL=https://your-proxy-url/v1
# OPENAI_MODEL=gpt-4o-mini
```

### 第五步：初始化知识库

```bash
# 初始化所有知识库
python scripts/setup_kb.py --all

# 或单独初始化
python scripts/setup_kb.py --type product --source data/knowledge/products.json
python scripts/setup_kb.py --type faq --source data/knowledge/faq.json
python scripts/setup_kb.py --type policy --source data/knowledge/policies.json
```

### 第六步：运行 CLI 模式

```bash
# 启动交互式命令行
python -m src.cli

# 使用示例
# > 你好，我想查询订单 CB-20250401-8899 的物流信息
# > Help me track my order #CB-20250401-8899
# > 分析最近一周的销售数据
```

### 第七步：运行 Web UI 模式

```bash
# 启动 Streamlit Web 界面
streamlit run src/ui/app.py --server.port 8501

# 指定其他端口
streamlit run src/ui/app.py --server.port 8080

# 允许外部访问
streamlit run src/ui/app.py --server.address 0.0.0.0 --server.port 8501

# 浏览器访问
# http://localhost:8501
```

### 第八步：运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行特定模块测试
pytest tests/test_agents/ -v

# 生成覆盖率报告
pytest tests/ --cov=src --cov-report=html --cov-report=term

# 查看覆盖率报告
# 打开 htmlcov/index.html
```

---

## 生产环境部署

### Docker 部署

#### 1. 创建 Dockerfile

在项目根目录创建 `Dockerfile`：

```dockerfile
# ============================================
# 跨境电商智能运营 Agent - Docker 镜像
# ============================================

# ---- 构建阶段 ----
FROM python:3.11-slim AS builder

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ---- 运行阶段 ----
FROM python:3.11-slim AS runtime

WORKDIR /app

# 安装运行时系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 创建非 root 用户
RUN groupadd -r appuser && useradd -r -g appuser appuser

# 从构建阶段复制已安装的依赖
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 复制项目文件
COPY src/ ./src/
COPY data/ ./data/
COPY scripts/ ./scripts/

# 创建必要目录
RUN mkdir -p /app/data /app/logs && \
    chown -R appuser:appuser /app

# 切换到非 root 用户
USER appuser

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LOG_LEVEL=INFO \
    PYTHONPATH=/app

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# 暴露端口（Streamlit 默认端口）
EXPOSE 8501

# 启动命令
CMD ["streamlit", "run", "src/ui/app.py", \
     "--server.address", "0.0.0.0", \
     "--server.port", "8501", \
     "--server.headless", "true", \
     "--browser.gatherUsageStats", "false"]
```

#### 2. 创建 .dockerignore

```
# .dockerignore
venv/
__pycache__/
*.pyc
*.pyo
.env
.git/
.gitignore
*.md
tests/
htmlcov/
.pytest_cache/
.mypy_cache/
data/chroma_db/
*.db
```

#### 3. 构建与运行 Docker 镜像

```bash
# 构建镜像
docker build -t ecommerce-agent:latest .

# 运行容器
docker run -d \
  --name ecommerce-agent \
  -p 8501:8501 \
  -v ./data:/app/data \
  -v ./logs:/app/logs \
  --env-file .env \
  --restart unless-stopped \
  ecommerce-agent:latest

# 查看日志
docker logs -f ecommerce-agent

# 停止容器
docker stop ecommerce-agent

# 删除容器
docker rm ecommerce-agent
```

### Docker Compose 部署

#### 1. 创建 docker-compose.yml

在项目根目录创建 `docker-compose.yml`：

```yaml
# ============================================
# 跨境电商智能运营 Agent - Docker Compose 配置
# ============================================

version: "3.8"

services:
  # ---- 主应用服务 ----
  app:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: ecommerce-agent-app
    restart: unless-stopped
    ports:
      - "8501:8501"   # Streamlit Web UI
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    env_file:
      - .env
    environment:
      - DATABASE_URL=postgresql://ecommerce:ecommerce123@postgres:5432/ecommerce_db
      - VECTOR_STORE_TYPE=chroma
      - CHROMA_PERSIST_DIR=/app/data/chroma_db
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - ecommerce-net
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8501/_stcore/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s

  # ---- API 服务（可选）----
  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    container_name: ecommerce-agent-api
    restart: unless-stopped
    ports:
      - "8000:8000"   # FastAPI
    volumes:
      - ./data:/app/data
    env_file:
      - .env
    environment:
      - DATABASE_URL=postgresql://ecommerce:ecommerce123@postgres:5432/ecommerce_db
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - ecommerce-net

  # ---- PostgreSQL 数据库 ----
  postgres:
    image: postgres:16-alpine
    container_name: ecommerce-agent-db
    restart: unless-stopped
    ports:
      - "5432:5432"
    environment:
      POSTGRES_USER: ecommerce
      POSTGRES_PASSWORD: ecommerce123
      POSTGRES_DB: ecommerce_db
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - ecommerce-net
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ecommerce -d ecommerce_db"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ---- Nginx 反向代理（可选）----
  nginx:
    image: nginx:alpine
    container_name: ecommerce-agent-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
    depends_on:
      - app
      - api
    networks:
      - ecommerce-net

volumes:
  postgres_data:
    driver: local

networks:
  ecommerce-net:
    driver: bridge
```

#### 2. 创建 Dockerfile.api（API 服务专用）

```dockerfile
# API 服务 Dockerfile
FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim AS runtime

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r appuser && useradd -r -g appuser appuser

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY src/ ./src/
COPY data/ ./data/

RUN mkdir -p /app/data /app/logs && \
    chown -R appuser:appuser /app

USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

EXPOSE 8000

CMD ["uvicorn", "src.api.server:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4"]
```

#### 3. Docker Compose 操作命令

```bash
# 启动所有服务
docker compose up -d

# 仅启动应用服务（不含数据库）
docker compose up -d app

# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f app
docker compose logs -f api

# 停止所有服务
docker compose down

# 停止并清除数据卷
docker compose down -v

# 重新构建并启动
docker compose up -d --build

# 扩展 API 服务实例
docker compose up -d --scale api=3
```

### Systemd 服务配置

#### 1. 创建 Systemd 服务文件

```bash
# 创建服务文件
sudo nano /etc/systemd/system/ecommerce-agent.service
```

```ini
[Unit]
Description=Cross-Border E-Commerce Intelligent Operation Agent
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=appuser
Group=appuser
WorkingDirectory=/opt/ecommerce-agent
Environment="PATH=/opt/ecommerce-agent/venv/bin"
EnvironmentFile=/opt/ecommerce-agent/.env
ExecStart=/opt/ecommerce-agent/venv/bin/streamlit run src/ui/app.py \
    --server.address 0.0.0.0 \
    --server.port 8501 \
    --server.headless true \
    --browser.gatherUsageStats false
Restart=always
RestartSec=10
StandardOutput=append:/var/log/ecommerce-agent/app.log
StandardError=append:/var/log/ecommerce-agent/error.log

# 安全加固
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/opt/ecommerce-agent/data /opt/ecommerce-agent/logs /var/log/ecommerce-agent

# 资源限制
MemoryMax=4G
CPUQuota=200%

[Install]
WantedBy=multi-user.target
```

#### 2. 创建 API 服务文件（可选）

```bash
sudo nano /etc/systemd/system/ecommerce-agent-api.service
```

```ini
[Unit]
Description=Cross-Border E-Commerce Agent API Service
After=network.target postgresql.service

[Service]
Type=simple
User=appuser
Group=appuser
WorkingDirectory=/opt/ecommerce-agent
Environment="PATH=/opt/ecommerce-agent/venv/bin"
EnvironmentFile=/opt/ecommerce-agent/.env
ExecStart=/opt/ecommerce-agent/venv/bin/uvicorn src.api.server:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4
Restart=always
RestartSec=10
StandardOutput=append:/var/log/ecommerce-agent/api.log
StandardError=append:/var/log/ecommerce-agent/api-error.log

NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/opt/ecommerce-agent/data /var/log/ecommerce-agent

MemoryMax=2G
CPUQuota=100%

[Install]
WantedBy=multi-user.target
```

#### 3. Systemd 管理命令

```bash
# 重新加载配置
sudo systemctl daemon-reload

# 启动服务
sudo systemctl start ecommerce-agent

# 设置开机自启
sudo systemctl enable ecommerce-agent

# 查看服务状态
sudo systemctl status ecommerce-agent

# 查看日志
sudo journalctl -u ecommerce-agent -f

# 重启服务
sudo systemctl restart ecommerce-agent

# 停止服务
sudo systemctl stop ecommerce-agent
```

---

## API 服务部署

### FastAPI 服务配置

在 `docs/api_server.py` 中提供了完整的 FastAPI 服务示例代码（详见 [api_server.py](api_server.py)）。

### 快速启动 API 服务

```bash
# 安装 API 相关依赖
pip install fastapi uvicorn[standard] pydantic

# 启动服务
uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload

# 生产模式（多 Worker）
uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --workers 4
```

### API 接口列表

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查 |
| `POST` | `/api/v1/chat` | 客服对话 |
| `POST` | `/api/v1/order/create` | 创建订单 |
| `GET` | `/api/v1/order/{order_id}` | 查询订单 |
| `GET` | `/api/v1/logistics/{tracking_number}` | 物流追踪 |
| `POST` | `/api/v1/after-sales/apply` | 售后申请 |
| `POST` | `/api/v1/analytics/report` | 数据分析 |
| `GET` | `/api/v1/agents/status` | Agent 状态 |

### API 调用示例

```bash
# 健康检查
curl http://localhost:8000/health

# 客服对话
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我想查询订单 CB-20250401-8899 的物流信息",
    "session_id": "session-001",
    "language": "zh"
  }'

# 创建订单
curl -X POST http://localhost:8000/api/v1/order/create \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "John Smith",
    "customer_email": "john@example.com",
    "items": [{"sku": "SKU-A001", "quantity": 3}],
    "shipping_address": "123 Main St, New York, USA"
  }'

# 物流追踪
curl http://localhost:8000/api/v1/logistics/CN202504018899DE

# 数据分析
curl -X POST http://localhost:8000/api/v1/analytics/report \
  -H "Content-Type: application/json" \
  -d '{
    "type": "weekly_sales",
    "region": "europe",
    "date_range": ["2025-04-24", "2025-04-30"]
  }'
```

---

## 性能优化建议

### 1. LLM 调用优化

| 优化项 | 说明 | 预期效果 |
|--------|------|---------|
| **模型选择** | 简单任务使用 GPT-4o-mini，复杂分析使用 GPT-4o | 成本降低 60-80% |
| **Prompt 缓存** | 缓存常用 Prompt 模板 | 响应时间减少 30% |
| **批量处理** | 合并多个小请求为批量请求 | 吞吐量提升 50% |
| **异步调用** | 使用 `ainvoke` 替代 `invoke` | 并发能力提升 3-5 倍 |
| **流式输出** | 启用流式响应 | 首字响应时间减少 70% |

### 2. 向量检索优化

```python
# 配置建议
VECTOR_STORE_CONFIG = {
    "collection_name": "ecommerce_kb",
    "embedding_model": "text-embedding-3-small",  # 性价比最优
    "top_k": 5,                  # 检索结果数量
    "score_threshold": 0.7,      # 相似度阈值
    "persist_directory": "./data/chroma_db",
}
```

### 3. 数据库优化

```python
# PostgreSQL 优化配置
DATABASE_CONFIG = {
    "pool_size": 10,              # 连接池大小
    "max_overflow": 20,           # 最大溢出连接
    "pool_timeout": 30,           # 连接超时
    "pool_recycle": 3600,         # 连接回收时间
    "echo": False,                # 关闭 SQL 日志
}
```

### 4. 缓存策略

```python
# Redis 缓存配置（推荐）
CACHE_CONFIG = {
    "redis_url": "redis://localhost:6379/0",
    "default_ttl": 3600,          # 默认缓存 1 小时
    "cache_prefix": "ecommerce:",
    # 缓存场景
    "caches": {
        "translation": {"ttl": 86400},      # 翻译缓存 24 小时
        "product_info": {"ttl": 3600},       # 产品信息 1 小时
        "logistics": {"ttl": 300},           # 物流信息 5 分钟
        "analytics": {"ttl": 1800},          # 分析结果 30 分钟
    }
}
```

### 5. 并发配置

```python
# LangGraph 并发配置
GRAPH_CONFIG = {
    "max_concurrent_agents": 5,   # 最大并发 Agent 数
    "request_timeout": 60,        # 请求超时（秒）
    "max_retries": 3,             # 最大重试次数
    "retry_delay": 1,             # 重试延迟（秒）
}
```

---

## 监控与日志

### 日志配置

系统使用 Python 标准 `logging` 模块，支持多级别日志输出：

```python
# 日志配置示例（src/config.py）
import logging

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        },
        "detailed": {
            "format": "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(funcName)s: %(message)s"
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "level": "INFO"
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/app.log",
            "maxBytes": 10485760,  # 10MB
            "backupCount": 10,
            "formatter": "detailed",
            "level": "DEBUG"
        },
        "error_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "logs/error.log",
            "maxBytes": 10485760,
            "backupCount": 10,
            "formatter": "detailed",
            "level": "ERROR"
        }
    },
    "loggers": {
        "src": {
            "handlers": ["console", "file", "error_file"],
            "level": "INFO",
            "propagate": False
        },
        "src.agents": {
            "level": "DEBUG"
        },
        "langgraph": {
            "level": "WARNING"
        }
    }
}
```

### 日志级别说明

| 级别 | 用途 | 示例场景 |
|------|------|---------|
| `DEBUG` | 详细调试信息 | Agent 内部处理步骤、Prompt 内容 |
| `INFO` | 常规运行信息 | 请求处理、Agent 调度、结果输出 |
| `WARNING` | 警告信息 | API 限流、重试、降级策略触发 |
| `ERROR` | 错误信息 | API 调用失败、数据处理异常 |
| `CRITICAL` | 严重错误 | 服务不可用、数据丢失 |

### 监控指标

建议监控以下关键指标：

| 指标类别 | 指标名称 | 告警阈值 |
|---------|---------|---------|
| **性能** | 请求平均响应时间 | > 30 秒 |
| **性能** | Agent 执行时间 | > 20 秒 |
| **可用性** | 服务可用率 | < 99.5% |
| **可用性** | 错误率 | > 5% |
| **资源** | 内存使用率 | > 85% |
| **资源** | CPU 使用率 | > 90% |
| **业务** | LLM Token 消耗 | 超出预算 |
| **业务** | 日处理请求数 | 异常波动 |

### 推荐监控方案

```bash
# Prometheus + Grafana（推荐）
# 1. 在应用中集成 prometheus-client
pip install prometheus-client

# 2. 添加指标采集端点
# 3. 配置 Prometheus 抓取
# 4. 在 Grafana 中创建仪表盘
```

---

## 常见问题排查

### Q1: 启动时报 "ModuleNotFoundError"

**原因**：依赖未正确安装或虚拟环境未激活。

**解决方案**：
```bash
# 确认虚拟环境已激活
which python

# 重新安装依赖
pip install -r requirements.txt

# 确认关键包已安装
pip list | grep -E "langchain|langgraph|streamlit"
```

### Q2: OpenAI API 调用失败

**原因**：API Key 无效、网络不通或配额不足。

**解决方案**：
```bash
# 1. 检查 API Key 配置
cat .env | grep OPENAI_API_KEY

# 2. 测试 API 连通性
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"

# 3. 如果使用代理，检查代理配置
echo $HTTP_PROXY
echo $HTTPS_PROXY

# 4. 检查 API 配额
# 登录 OpenAI 控制台查看用量
```

### Q3: 知识库初始化失败

**原因**：数据文件不存在或格式不正确。

**解决方案**：
```bash
# 检查数据文件
ls -la data/knowledge/

# 验证 JSON 格式
python -c "import json; json.load(open('data/knowledge/products.json'))"

# 重新初始化
python scripts/setup_kb.py --all --force
```

### Q4: Streamlit 页面加载缓慢

**原因**：LLM 调用延迟或网络问题。

**解决方案**：
```bash
# 1. 启用流式输出
# 在 .env 中添加
STREAMLIT_SERVER_ENABLE_CORS=true
STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false

# 2. 使用更快的模型
OPENAI_MODEL=gpt-4o-mini

# 3. 检查网络延迟
ping api.openai.com
```

### Q5: Docker 容器启动失败

**原因**：端口冲突、权限问题或配置错误。

**解决方案**：
```bash
# 检查端口占用
lsof -i :8501
lsof -i :8000

# 查看容器日志
docker logs ecommerce-agent

# 以交互模式调试
docker run -it --rm \
  -v $(pwd):/app \
  --env-file .env \
  ecommerce-agent:latest \
  /bin/bash
```

### Q6: 数据库连接失败

**原因**：PostgreSQL 未启动或连接配置错误。

**解决方案**：
```bash
# 检查 PostgreSQL 状态
sudo systemctl status postgresql

# 测试连接
psql -U ecommerce -d ecommerce_db -h localhost

# 检查连接字符串
echo $DATABASE_URL

# Docker Compose 环境
docker compose exec postgres psql -U ecommerce -d ecommerce_db
```

### Q7: 内存占用过高

**原因**：向量数据库加载过多数据或 LLM 响应缓存堆积。

**解决方案**：
```bash
# 1. 限制向量数据库内存
# 在 .env 中设置
CHROMA_MAX_MEMORY=512MB

# 2. 清理缓存
python -c "from src.knowledge.base import clear_cache; clear_cache()"

# 3. 设置进程内存限制
# Docker 中已通过 MemoryMax 限制
# Systemd 中已通过 MemoryMax 限制
```

---

## 安全注意事项

### 1. API Key 安全

```bash
# 绝对不要将 API Key 提交到代码仓库
# 确保 .env 在 .gitignore 中
echo ".env" >> .gitignore

# 使用环境变量而非硬编码
# 错误示例 ❌
api_key = "sk-xxxx"

# 正确示例 ✅
api_key = os.environ.get("OPENAI_API_KEY")
```

### 2. 网络安全

| 措施 | 说明 | 配置方式 |
|------|------|---------|
| **HTTPS** | 生产环境必须启用 HTTPS | Nginx 配置 SSL 证书 |
| **防火墙** | 限制数据库端口访问 | `ufw allow 8501/tcp` |
| **CORS** | 限制跨域请求来源 | Streamlit / FastAPI CORS 配置 |
| **Rate Limiting** | 防止 API 滥用 | FastAPI 中间件 |
| **认证** | API 接口添加认证 | JWT / API Key 认证 |

### 3. 数据安全

```python
# 敏感数据脱敏
def mask_sensitive_data(data: dict) -> dict:
    """对敏感字段进行脱敏处理"""
    sensitive_fields = ["email", "phone", "address", "credit_card"]
    masked = data.copy()
    for field in sensitive_fields:
        if field in masked:
            value = str(masked[field])
            if len(value) > 4:
                masked[field] = value[:2] + "***" + value[-2:]
    return masked

# 数据库密码加密
# 使用 bcrypt 或 argon2 存储用户密码
import bcrypt
hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
```

### 4. 容器安全

```dockerfile
# Dockerfile 安全最佳实践

# 1. 使用非 root 用户
RUN groupadd -r appuser && useradd -r -g appuser appuser
USER appuser

# 2. 使用精简基础镜像
FROM python:3.11-slim  # 而非 python:3.11

# 3. 固定镜像版本
FROM python:3.11.7-slim  # 而非 python:3.11

# 4. 不安装不必要的软件包
RUN apt-get install -y --no-install-recommends ...

# 5. 设置只读文件系统（运行时）
# docker run --read-only ...
```

### 5. 访问控制

```python
# FastAPI 认证中间件示例
from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != os.environ.get("API_ACCESS_KEY"):
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key
```

### 6. 审计日志

所有关键操作（订单创建、退款处理、数据导出等）应记录审计日志：

```python
import logging

audit_logger = logging.getLogger("audit")

def log_audit_event(event_type: str, user: str, details: dict):
    """记录审计事件"""
    audit_logger.info({
        "event": event_type,
        "user": user,
        "details": details,
        "timestamp": datetime.utcnow().isoformat(),
        "ip": request.client.host if request else None
    })
```

---

## 附录

### A. 环境变量完整列表

| 变量名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `OPENAI_API_KEY` | string | - | OpenAI API 密钥（必填） |
| `OPENAI_MODEL` | string | `gpt-4o-mini` | 默认模型 |
| `OPENAI_BASE_URL` | string | `https://api.openai.com/v1` | API 基础 URL |
| `DATABASE_URL` | string | `sqlite:///data/ecommerce.db` | 数据库连接 |
| `VECTOR_STORE_TYPE` | string | `chroma` | 向量存储类型 |
| `CHROMA_PERSIST_DIR` | string | `./data/chroma_db` | ChromaDB 持久化目录 |
| `LOG_LEVEL` | string | `INFO` | 日志级别 |
| `MAX_TOKENS` | int | `4096` | 最大 Token 数 |
| `TEMPERATURE` | float | `0.3` | 模型温度 |
| `SUPPORTED_LANGUAGES` | string | `zh,en,ja,ko,fr,de,es` | 支持语言 |
| `DEFAULT_LANGUAGE` | string | `zh` | 默认语言 |
| `API_ACCESS_KEY` | string | - | API 访问密钥 |
| `REDIS_URL` | string | - | Redis 连接 URL |
| `LOGISTICS_API_KEY` | string | - | 物流 API 密钥 |

### B. 端口列表

| 端口 | 服务 | 说明 |
|------|------|------|
| 8501 | Streamlit | Web UI |
| 8000 | FastAPI | REST API |
| 5432 | PostgreSQL | 数据库 |
| 6379 | Redis | 缓存（可选） |
| 80 | Nginx | HTTP 反向代理 |
| 443 | Nginx | HTTPS 反向代理 |

### C. 常用 Makefile 命令

```makefile
# Makefile 示例
.PHONY: cli web api test build deploy

cli:
    source venv/bin/activate && python -m src.cli

web:
    source venv/bin/activate && streamlit run src/ui/app.py

api:
    source venv/bin/activate && uvicorn src.api.server:app --reload

test:
    source venv/bin/activate && pytest tests/ -v

build:
    docker build -t ecommerce-agent:latest .

deploy:
    docker compose up -d --build

lint:
    source venv/bin/activate && ruff check src/ tests/

format:
    source venv/bin/activate && ruff format src/ tests/
```
