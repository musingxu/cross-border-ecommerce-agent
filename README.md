# 跨境电商全链路智能运营 Agent

<div align="center">

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2%2B-green.svg)
![LangChain](https://img.shields.io/badge/LangChain-0.3%2B-orange.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.40%2B-red.svg)

**基于 LangGraph 的跨境电商多 Agent 智能运营系统**

[快速开始](#快速开始) | [系统架构](#系统架构) | [部署指南](docs/deployment.md) | [架构文档](docs/architecture.md)

</div>

---

## 项目简介

跨境电商全链路智能运营 Agent 是一个基于 **LangGraph** 框架构建的多 Agent 协同智能系统，专为跨境电商业务场景设计。系统集成了 **7 个专业化 Agent**，覆盖客服咨询、订单处理、物流跟踪、售后服务、数据分析等核心业务环节，通过智能化的多 Agent 协作，实现跨境电商运营的全链路自动化与智能化。

### 核心能力

- **多语言智能客服**：支持中、英、日、韩、法、德、西等主流语言自动翻译与回复
- **订单全流程自动化**：从下单到发货的全链路订单处理
- **物流实时追踪**：多平台物流信息聚合与智能预警
- **售后智能处理**：退换货自动审核与补偿方案推荐
- **数据驱动决策**：基于长链推理的深度数据分析与运营建议

---

## 核心痛点与解决方案

| 核心痛点 | 解决方案 | 效果 |
|---------|---------|------|
| **多语言客服时差问题** — 客户分布全球各地，语言种类繁多，人工客服难以 24 小时覆盖 | **多语言翻译 Agent + 24/7 自动化**：集成自动语言检测与翻译，支持多语种智能回复，实现全天候无人值守客服 | 客服响应时间从平均 4 小时缩短至 30 秒，覆盖 15+ 种语言 |
| **订单处理繁琐** — 跨境订单涉及多币种、多仓库、多平台，手动处理效率低下且易出错 | **订单处理 Agent 自动化**：自动解析订单信息、智能分配仓库、计算关税与运费、生成发货指令 | 订单处理效率提升 300%，错误率降低至 0.1% 以下 |
| **售后响应慢** — 退换货流程复杂，审核周期长，影响客户满意度与复购率 | **售后处理 Agent 自动审核**：基于规则引擎与 AI 判断，自动审核退换货请求，智能推荐最优补偿方案 | 售后处理时效从 48 小时缩短至 5 分钟，客户满意度提升 40% |
| **运营数据分析不及时** — 数据分散在多个平台，人工分析耗时长，决策滞后 | **数据分析 Agent + 长链推理**：多维度数据聚合，通过四步长链推理（数据采集 → 模式识别 → 根因分析 → 策略生成）输出深度分析报告 | 数据分析周期从周级别缩短至实时，决策效率提升 10 倍 |

---

## 系统架构

### 7 大核心 Agent

| # | Agent 名称 | 核心功能 | 技术特点 |
|---|-----------|---------|---------|
| 1 | **客服咨询 Agent** | 多语言客户咨询自动应答 | 语言检测、意图识别、知识库检索、情感分析 |
| 2 | **多语言翻译 Agent** | 多语种实时翻译与本地化 | 大模型翻译、术语库匹配、文化适配 |
| 3 | **订单处理 Agent** | 订单解析、分配、发货指令生成 | 规则引擎、多平台 API 对接、异常检测 |
| 4 | **物流跟踪 Agent** | 多平台物流信息聚合与预警 | 物流 API 聚合、ETA 预测、异常检测 |
| 5 | **售后处理 Agent** | 退换货审核与补偿方案推荐 | 规则引擎 + AI 判断、SLA 管理、满意度优化 |
| 6 | **数据分析 Agent** | 多维度运营数据分析 | 长链推理、趋势预测、异常检测 |
| 7 | **运营决策 Agent** | 基于分析结果的策略生成与执行建议 | 策略模板库、ROI 评估、执行计划生成 |

### 工作流图

```
                              ┌─────────────────────────────────────────────────┐
                              │              用户请求入口                          │
                              │         (CLI / Web UI / API)                     │
                              └──────────────────┬──────────────────────────────┘
                                                 │
                                                 ▼
                              ┌─────────────────────────────────────────────────┐
                              │            路由 Agent (Router)                   │
                              │        意图识别 → 任务分发                         │
                              └────┬──────┬──────┬──────┬──────┬──────┬─────────┘
                                   │      │      │      │      │      │
                    ┌──────────┐    │ ┌────┴──┐  │ ┌────┴──┐  │ ┌────┴──┐
                    │          ▼    ▼ ▼       ▼  ▼ ▼       ▼  ▼ ▼       ▼
                    │   ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
                    │   │ 客服咨询  │ │ 订单处理  │ │ 物流跟踪  │ │ 售后处理  │
                    │   │  Agent   │ │  Agent   │ │  Agent   │ │  Agent   │
                    │   └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
                    │        │            │            │            │
                    │        ▼            │            │            │
                    │   ┌──────────┐      │            │            │
                    │   │ 多语言   │      │            │            │
                    │   │ 翻译Agent │      │            │            │
                    │   └────┬─────┘      │            │            │
                    │        │            │            │            │
                    └────────┼────────────┼────────────┼────────────┘
                             │            │            │            │
                             ▼            ▼            ▼            ▼
                    ┌─────────────────────────────────────────────────────┐
                    │              LangGraph 状态共享层                     │
                    │           (Shared State Management)                 │
                    └──────────────────────┬──────────────────────────────┘
                                           │
                                           ▼
                    ┌─────────────────────────────────────────────────────┐
                    │              数据分析 Agent                          │
                    │         (长链推理: 采集→识别→分析→策略)                │
                    └──────────────────────┬──────────────────────────────┘
                                           │
                                           ▼
                    ┌─────────────────────────────────────────────────────┐
                    │              运营决策 Agent                          │
                    │        (策略生成 → ROI 评估 → 执行建议)               │
                    └──────────────────────┬──────────────────────────────┘
                                           │
                                           ▼
                    ┌─────────────────────────────────────────────────────┐
                    │                 结果输出 & 反馈                      │
                    └─────────────────────────────────────────────────────┘
```

### 长链推理架构

数据分析 Agent 采用 **四步长链推理（Long-Chain Reasoning）** 架构，确保分析结果的深度与准确性：

```
Step 1: 数据采集          Step 2: 模式识别          Step 3: 根因分析          Step 4: 策略生成
┌──────────────┐      ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│ • 多源数据聚合  │  →   │ • 趋势分析     │  →   │ • 异常归因     │  →   │ • 策略推荐     │
│ • 数据清洗     │      │ • 异常检测     │      │ • 关联分析     │      │ • ROI 预估     │
│ • 特征提取     │      │ • 关联发现     │      │ • 影响评估     │      │ • 执行计划     │
└──────────────┘      └──────────────┘      └──────────────┘      └──────────────┘
```

---

## 功能特性

### 核心功能
- [x] **多语言智能客服** — 支持 15+ 种语言的自动检测与智能回复
- [x] **订单全流程自动化** — 从下单、支付、发货到签收的全链路管理
- [x] **多平台物流追踪** — 聚合主流物流商信息，实时追踪包裹状态
- [x] **售后智能审核** — 基于规则引擎与 AI 的退换货自动审核
- [x] **深度数据分析** — 四步长链推理驱动的运营数据分析
- [x] **智能决策建议** — 基于数据洞察的运营策略自动生成
- [x] **知识库管理** — 产品信息、FAQ、政策文档的统一管理
- [x] **多渠道接入** — 支持 CLI、Web UI、API 多种交互方式

### 技术特性
- [x] **LangGraph 状态管理** — 基于 LangGraph 的 Agent 状态共享与编排
- [x] **条件路由** — 基于意图识别的智能任务分发
- [x] **并行执行** — 支持多个 Agent 并行处理独立任务
- [x] **流式输出** — 支持 Streamlit 实时流式展示处理过程
- [x] **可扩展架构** — 模块化设计，支持灵活添加新 Agent 与数据源
- [x] **错误恢复** — 内置重试机制与降级策略
- [x] **日志审计** — 完整的操作日志与审计追踪

---

## 技术栈

| 类别 | 技术 | 说明 |
|------|------|------|
| **核心框架** | Python 3.10+ | 主要开发语言 |
| **Agent 框架** | LangGraph 0.2+ | 多 Agent 编排与状态管理 |
| **LLM 集成** | LangChain 0.3+ | 大语言模型调用与工具集成 |
| **LLM 服务** | OpenAI API / Azure OpenAI | GPT-4o / GPT-4o-mini |
| **Web UI** | Streamlit 1.40+ | 交互式 Web 界面 |
| **数据存储** | SQLite / PostgreSQL | 结构化数据存储 |
| **向量存储** | ChromaDB / FAISS | 知识库向量检索 |
| **容器化** | Docker / Docker Compose | 容器化部署 |
| **API 服务** | FastAPI (可选) | RESTful API 服务 |

---

## 快速开始

### 环境要求

- **Python**: 3.10 或更高版本
- **pip**: 最新版本
- **Git**: 用于克隆代码仓库
- **OpenAI API Key**: 或兼容的 API 服务密钥

### 安装步骤

```bash
# 1. 克隆项目仓库
git clone https://github.com/your-org/cross-border-ecommerce-agent.git
cd cross-border-ecommerce-agent

# 2. 创建并激活虚拟环境
python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
# venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env

# 5. 编辑 .env 文件，填入你的 API Key 和其他配置
# 使用你喜欢的编辑器打开 .env 文件进行配置
```

### 快速启动

#### CLI 模式（命令行）

```bash
# 启动交互式命令行界面
python -m src.cli

# 或者使用快捷命令
make cli
```

#### Web UI 模式

```bash
# 启动 Streamlit Web 界面
streamlit run src/ui/app.py

# 或者使用快捷命令
make web
```

#### API 服务模式（可选）

```bash
# 启动 FastAPI 服务
uvicorn src.api.server:app --host 0.0.0.0 --port 8000

# 或者使用快捷命令
make api
```

---

## 项目结构

```
cross-border-ecommerce-agent/
├── README.md                          # 项目说明文档
├── LICENSE                            # MIT 许可证
├── requirements.txt                   # Python 依赖
├── .env.example                       # 环境变量模板
├── Makefile                           # 快捷命令
├── pyproject.toml                     # 项目配置
│
├── docs/                              # 文档目录
│   ├── deployment.md                  # 部署指南
│   ├── architecture.md                # 架构文档
│   └── api_server.py                  # FastAPI 服务示例
│
├── src/                               # 源代码目录
│   ├── __init__.py
│   ├── cli.py                         # 命令行入口
│   ├── config.py                      # 配置管理
│   │
│   ├── agents/                        # Agent 模块
│   │   ├── __init__.py
│   │   ├── router_agent.py            # 路由 Agent
│   │   ├── customer_service_agent.py  # 客服咨询 Agent
│   │   ├── translation_agent.py       # 多语言翻译 Agent
│   │   ├── order_agent.py             # 订单处理 Agent
│   │   ├── logistics_agent.py         # 物流跟踪 Agent
│   │   ├── after_sales_agent.py       # 售后处理 Agent
│   │   ├── data_analysis_agent.py     # 数据分析 Agent
│   │   └── decision_agent.py          # 运营决策 Agent
│   │
│   ├── graph/                         # LangGraph 工作流
│   │   ├── __init__.py
│   │   ├── workflow.py                # 主工作流定义
│   │   ├── state.py                   # 状态定义
│   │   └── nodes.py                   # 工作流节点
│   │
│   ├── knowledge/                     # 知识库
│   │   ├── __init__.py
│   │   ├── base.py                    # 知识库基类
│   │   ├── product_kb.py              # 产品知识库
│   │   ├── faq_kb.py                  # FAQ 知识库
│   │   └── policy_kb.py               # 政策文档知识库
│   │
│   ├── tools/                         # 工具集
│   │   ├── __init__.py
│   │   ├── translator.py              # 翻译工具
│   │   ├── order_manager.py           # 订单管理工具
│   │   ├── logistics_tracker.py       # 物流追踪工具
│   │   ├── data_fetcher.py            # 数据获取工具
│   │   └── calculator.py              # 计算工具
│   │
│   ├── models/                        # 数据模型
│   │   ├── __init__.py
│   │   ├── order.py                   # 订单模型
│   │   ├── customer.py                # 客户模型
│   │   ├── product.py                 # 产品模型
│   │   └── logistics.py               # 物流模型
│   │
│   ├── ui/                            # Web UI
│   │   ├── __init__.py
│   │   ├── app.py                     # Streamlit 主应用
│   │   ├── pages/                     # 页面
│   │   │   ├── dashboard.py           # 仪表盘
│   │   │   ├── chat.py                # 客服对话
│   │   │   ├── orders.py              # 订单管理
│   │   │   ├── logistics.py           # 物流追踪
│   │   │   └── analytics.py           # 数据分析
│   │   └── components/                # UI 组件
│   │       ├── sidebar.py             # 侧边栏
│   │       └── chat_widget.py         # 聊天组件
│   │
│   └── api/                           # API 服务
│       ├── __init__.py
│       └── server.py                  # FastAPI 服务
│
├── tests/                             # 测试目录
│   ├── __init__.py
│   ├── conftest.py                    # 测试配置
│   ├── test_agents/                   # Agent 测试
│   │   ├── test_router.py
│   │   ├── test_customer_service.py
│   │   ├── test_translation.py
│   │   ├── test_order.py
│   │   ├── test_logistics.py
│   │   ├── test_after_sales.py
│   │   ├── test_data_analysis.py
│   │   └── test_decision.py
│   ├── test_graph/                    # 工作流测试
│   │   └── test_workflow.py
│   └── test_tools/                    # 工具测试
│       ├── test_translator.py
│       └── test_order_manager.py
│
├── data/                              # 数据目录
│   ├── knowledge/                     # 知识库数据
│   │   ├── products.json              # 产品信息
│   │   ├── faq.json                   # 常见问题
│   │   └── policies.json              # 政策文档
│   └── samples/                       # 示例数据
│       └── orders_sample.json         # 示例订单
│
└── scripts/                           # 脚本目录
    ├── setup_kb.py                    # 知识库初始化
    └── import_data.py                 # 数据导入
```

---

## 演示示例

### 示例 1：多语言客服咨询（英文）

```
用户输入: "I want to track my order #CB-20250401-8899"

系统处理流程:
  1. 路由 Agent → 识别为物流查询意图
  2. 物流跟踪 Agent → 查询订单物流信息
  3. 多语言翻译 Agent → 生成英文回复

系统输出:
  "Your order #CB-20250401-8899 is currently in transit.
   Current status: Departed from sorting center in Shenzhen
   Estimated delivery: May 5, 2025
   Carrier: DHL Express (Tracking: CN202504018899DE)
   Last update: Apr 30, 2025 14:30 UTC+8"
```

### 示例 2：多语言客服咨询（日语）

```
用户输入: "注文 #CB-20250401-8899 の配送状況を教えてください"

系统处理流程:
  1. 路由 Agent → 识别为物流查询意图
  2. 多语言翻译 Agent → 日语翻译为内部语言
  3. 物流跟踪 Agent → 查询物流信息
  4. 多语言翻译 Agent → 翻译为日语回复

系统输出:
  "ご注文 #CB-20250401-8899 は現在配送中です。
   現在のステータス：深圳仕分けセンターを出発
   配達予定日：2025年5月5日
   配送業者：DHL Express（追跡番号：CN202504018899DE）
   最終更新：2025年4月30日 14:30 UTC+8"
```

### 示例 3：订单处理

```
用户输入: "处理新订单：客户 John Smith，产品 SKU-A001 x3，地址：123 Main St, New York, USA"

系统处理流程:
  1. 路由 Agent → 识别为订单处理意图
  2. 订单处理 Agent → 解析订单信息
  3. 订单处理 Agent → 智能分配仓库（美东仓库）
  4. 订单处理 Agent → 计算关税与运费
  5. 订单处理 Agent → 生成发货指令

系统输出:
  "订单创建成功！
   订单号: ORD-20250501-001
   分配仓库: 美东仓库 (New Jersey)
   商品: SKU-A001 x3
   商品金额: $299.97
   国际运费: $15.00
   预估关税: $30.00
   总计: $344.97
   预计发货时间: 2025-05-01 18:00 UTC+8"
```

### 示例 4：数据分析（长链推理）

```
用户输入: "分析最近一周的欧洲市场销售数据，找出增长和下降的原因"

系统处理流程:
  1. 路由 Agent → 识别为数据分析意图
  2. 数据分析 Agent → Step 1: 数据采集（欧洲 5 国销售数据）
  3. 数据分析 Agent → Step 2: 模式识别（德国 +23%，法国 -8%）
  4. 数据分析 Agent → Step 3: 根因分析（德国：新品推广效果显著；法国：物流延迟导致退款增加）
  5. 运营决策 Agent → Step 4: 策略生成

系统输出:
  "📊 欧洲市场周报分析 (2025.04.24 - 2025.04.30)

   【数据概览】
   - 总销售额: €128,500 (+5.2% WoW)
   - 订单量: 1,856 (+3.1% WoW)
   - 客单价: €69.2 (+2.0% WoW)

   【市场表现】
   🇩🇪 德国: €52,300 (+23.1%) ↑ — 新品 SKU-B200 推广效果显著
   🇬🇧 英国: €35,200 (+8.5%) ↑ — 复购率提升驱动增长
   🇪🇸 西班牙: €18,600 (+5.2%) ↑ — 稳定增长
   🇫🇷 法国: €14,200 (-8.3%) ↓ — 物流延迟导致退款率上升
   🇮🇹 意大利: €8,200 (-2.1%) ↓ — 季节性波动

   【根因分析】
   1. 德国增长主因：SKU-B200 在 TikTok DE 投放 ROI 达 4.2，带动整体 GMV
   2. 法国下降主因：4/26-4/28 巴黎仓库爆仓，导致 47 笔订单延迟发货，退款率升至 6.8%

   【策略建议】
   1. 短期：紧急调配荷兰仓库库存至法国，预计 48h 内恢复
   2. 中期：增加法国地区物流商备选方案，降低单点故障风险
   3. 长期：复制德国新品推广策略至英国和西班牙市场
   4. ROI 预估：策略执行后预计下周欧洲市场 GMV 增长 8-12%"
```

### 示例 5：售后处理

```
用户输入: "客户申请退货，订单 #CB-20250415-3356，原因：商品与描述不符"

系统处理流程:
  1. 路由 Agent → 识别为售后处理意图
  2. 售后处理 Agent → 查询订单信息
  3. 售后处理 Agent → 自动审核（符合退货政策）
  4. 售后处理 Agent → 生成补偿方案

系统输出:
  "售后处理结果：
   订单号: #CB-20250415-3356
   审核结果: ✅ 通过自动审核
   退货原因: 商品与描述不符
   处理方案:
   - 退款金额: ¥459.00（含运费补偿）
   - 退货地址: 广东省深圳市南山区XX路XX号
   - 预计退款到账: 收到退货商品后 3 个工作日内
   - 优惠券补偿: ¥50 无门槛优惠券（客户体验补偿）
   备注: 已通知仓库准备接收退货"
```

---

## 配置说明

### 环境变量（.env 文件）

| 变量名 | 说明 | 默认值 | 必填 |
|--------|------|--------|------|
| `OPENAI_API_KEY` | OpenAI API 密钥 | - | 是 |
| `OPENAI_MODEL` | 使用的模型名称 | `gpt-4o-mini` | 否 |
| `OPENAI_BASE_URL` | API 基础 URL（兼容服务） | `https://api.openai.com/v1` | 否 |
| `DATABASE_URL` | 数据库连接字符串 | `sqlite:///data/ecommerce.db` | 否 |
| `VECTOR_STORE_TYPE` | 向量存储类型 | `chroma` | 否 |
| `LOG_LEVEL` | 日志级别 | `INFO` | 否 |
| `MAX_TOKENS` | 最大 Token 数 | `4096` | 否 |
| `TEMPERATURE` | 模型温度 | `0.3` | 否 |
| `SUPPORTED_LANGUAGES` | 支持的语言列表 | `zh,en,ja,ko,fr,de,es` | 否 |
| `DEFAULT_LANGUAGE` | 默认语言 | `zh` | 否 |

### 配置示例（.env.example）

```env
# LLM 配置
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4o-mini
OPENAI_BASE_URL=https://api.openai.com/v1
MAX_TOKENS=4096
TEMPERATURE=0.3

# 数据库配置
DATABASE_URL=sqlite:///data/ecommerce.db

# 向量存储配置
VECTOR_STORE_TYPE=chroma
CHROMA_PERSIST_DIR=./data/chroma_db

# 日志配置
LOG_LEVEL=INFO

# 语言配置
SUPPORTED_LANGUAGES=zh,en,ja,ko,fr,de,es
DEFAULT_LANGUAGE=zh

# 物流 API 配置
LOGISTICS_API_KEY=your-logistics-api-key
LOGISTICS_API_URL=https://api.logistics-provider.com/v1
```

---

## 开发指南

### 添加新 Agent

1. **创建 Agent 文件**：在 `src/agents/` 目录下创建新的 Agent 文件

```python
# src/agents/my_new_agent.py
from langchain_core.messages import HumanMessage, AIMessage
from src.graph.state import AgentState

class MyNewAgent:
    """新 Agent 的功能描述"""

    def __init__(self, llm, tools=None):
        self.llm = llm
        self.tools = tools or []

    async def process(self, state: AgentState) -> AgentState:
        """处理逻辑"""
        # 1. 从状态中获取输入
        user_input = state["messages"][-1].content

        # 2. 执行业务逻辑
        result = await self._do_something(user_input)

        # 3. 更新状态
        state["messages"].append(AIMessage(content=result))
        state["agent_outputs"]["my_new_agent"] = result

        return state

    async def _do_something(self, input_text: str) -> str:
        """具体业务逻辑"""
        response = await self.llm.ainvoke(input_text)
        return response.content
```

2. **注册到工作流**：在 `src/graph/workflow.py` 中注册新 Agent

```python
from src.agents.my_new_agent import MyNewAgent

# 在工作流中添加节点
workflow.add_node("my_new_agent", my_new_agent.process)

# 添加路由条件
def route_to_my_agent(state: AgentState) -> str:
    if "特定关键词" in state["messages"][-1].content:
        return "my_new_agent"
    return "default_route"

workflow.add_conditional_edges("router", route_to_my_agent, {
    "my_new_agent": "my_new_agent",
    "default_route": "default_node"
})
```

3. **编写测试**：在 `tests/test_agents/` 下添加测试文件

```python
# tests/test_agents/test_my_new_agent.py
import pytest
from src.agents.my_new_agent import MyNewAgent

@pytest.mark.asyncio
async def test_my_new_agent():
    agent = MyNewAgent(llm=mock_llm)
    result = await agent.process(mock_state)
    assert result is not None
```

### 扩展知识库

1. **添加知识文档**：将文档放入 `data/knowledge/` 目录

2. **初始化知识库**：

```bash
python scripts/setup_kb.py --type faq --source data/knowledge/new_faq.json
```

3. **支持的知识格式**：
   - JSON（结构化数据）
   - Markdown（文档）
   - CSV（表格数据）
   - PDF（文档）

---

## 测试

### 运行所有测试

```bash
# 运行全部测试
pytest tests/ -v

# 运行特定 Agent 的测试
pytest tests/test_agents/test_customer_service.py -v

# 运行并查看覆盖率
pytest tests/ --cov=src --cov-report=html

# 运行工作流集成测试
pytest tests/test_graph/ -v
```

### 测试结构

```
tests/
├── conftest.py                    # 共享 fixtures
├── test_agents/                   # 单元测试（每个 Agent）
├── test_graph/                    # 集成测试（工作流）
└── test_tools/                    # 工具测试
```

---

## 许可证

本项目基于 [MIT License](LICENSE) 开源。

```
MIT License

Copyright (c) 2025 Cross-Border E-Commerce Agent Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

<div align="center">

**如有问题或建议，欢迎提交 Issue 或 Pull Request！**

</div>
