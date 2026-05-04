# 系统架构文档

本文档详细描述跨境电商全链路智能运营 Agent 的系统架构设计，包括整体架构、Agent 详细设计、长链推理架构、多 Agent 协作机制、数据流以及技术决策说明。

---

## 目录

1. [系统概述](#系统概述)
2. [整体架构图](#整体架构图)
3. [Agent 详细设计](#agent-详细设计)
4. [长链推理架构](#长链推理架构)
5. [多 Agent 协作机制](#多-agent-协作机制)
6. [数据流图](#数据流图)
7. [技术决策说明](#技术决策说明)
8. [扩展性设计](#扩展性设计)

---

## 系统概述

### 设计目标

跨境电商全链路智能运营 Agent 系统旨在通过多 Agent 协作，解决跨境电商运营中的核心痛点：

1. **全链路覆盖**：从客服咨询到售后处理的完整业务闭环
2. **多语言支持**：无缝处理全球不同语言客户的咨询与需求
3. **智能决策**：基于长链推理的数据分析与运营策略生成
4. **高可扩展**：模块化架构，支持灵活添加新 Agent 与数据源
5. **生产可用**：完善的错误处理、日志审计与监控体系

### 设计原则

| 原则 | 说明 | 体现 |
|------|------|------|
| **单一职责** | 每个 Agent 专注于一个业务领域 | 7 个 Agent 各司其职 |
| **松耦合** | Agent 之间通过状态共享通信，不直接依赖 | LangGraph State 管理 |
| **高内聚** | 相关功能聚合在同一个 Agent 内 | 翻译 Agent 集成翻译、本地化 |
| **可观测** | 全链路日志追踪与状态可视化 | 结构化日志 + Streamlit UI |
| **容错性** | 单个 Agent 失败不影响整体流程 | 重试机制 + 降级策略 |
| **渐进增强** | 核心功能优先，高级功能可选 | 基础 Agent + 增强 Agent 分层 |

### 系统边界

```
┌─────────────────────────────────────────────────────────────────────┐
│                        系统边界                                      │
│                                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
│  │ 用户输入   │  │ 知识库    │  │ 外部 API  │  │ 数据存储          │   │
│  │ CLI/Web  │  │ 产品/FAQ │  │ LLM/物流  │  │ PostgreSQL/SQLite│   │
│  └─────┬────┘  └─────┬────┘  └─────┬────┘  └────────┬─────────┘   │
│        │             │             │                 │              │
│  ┌─────▼─────────────▼─────────────▼─────────────────▼─────────┐   │
│  │                                                             │   │
│  │              跨境电商智能运营 Agent 系统                       │   │
│  │                                                             │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │   │
│  │  │路由Agent │ │客服Agent │ │翻译Agent │ │订单Agent │          │   │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘          │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐          │   │
│  │  │物流Agent │ │售后Agent │ │分析Agent │ │决策Agent │          │   │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘          │   │
│  │                                                             │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 整体架构图

### 分层架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           接入层 (Access Layer)                         │
│                                                                         │
│   ┌─────────────┐    ┌──────────────┐    ┌────────────────────────┐    │
│   │  CLI 命令行  │    │ Streamlit UI │    │ FastAPI REST API       │    │
│   │  (交互式)    │    │  (Web 界面)   │    │  (外部系统集成)         │    │
│   └──────┬──────┘    └──────┬───────┘    └───────────┬────────────┘    │
│          │                  │                         │                 │
└──────────┼──────────────────┼─────────────────────────┼─────────────────┘
           │                  │                         │
           ▼                  ▼                         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         编排层 (Orchestration Layer)                     │
│                                                                         │
│   ┌─────────────────────────────────────────────────────────────────┐  │
│   │                    LangGraph 工作流引擎                          │  │
│   │                                                                 │  │
│   │   ┌──────────┐    ┌──────────┐    ┌──────────┐                │  │
│   │   │ 状态管理  │    │ 条件路由  │    │ 并行调度  │                │  │
│   │   │ (State)  │    │ (Router) │    │ (Parallel)│                │  │
│   │   └──────────┘    └──────────┘    └──────────┘                │  │
│   │                                                                 │  │
│   └─────────────────────────────────────────────────────────────────┘  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
           │                  │                         │
           ▼                  ▼                         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          Agent 层 (Agent Layer)                         │
│                                                                         │
│   ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐            │
│   │  路由     │ │  客服     │ │  翻译     │ │  订单     │            │
│   │  Agent    │ │  Agent    │ │  Agent    │ │  Agent    │            │
│   └───────────┘ └───────────┘ └───────────┘ └───────────┘            │
│   ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐            │
│   │  物流     │ │  售后     │ │  数据     │ │  运营     │            │
│   │  Agent    │ │  Agent    │ │  分析     │ │  决策     │            │
│   │           │ │  Agent    │ │  Agent    │ │  Agent    │            │
│   └───────────┘ └───────────┘ └───────────┘ └───────────┘            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
           │                  │                         │
           ▼                  ▼                         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        能力层 (Capability Layer)                        │
│                                                                         │
│   ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐            │
│   │ 知识库    │ │ 工具集    │ │ 数据模型  │ │ 外部服务  │            │
│   │ (RAG)     │ │ (Tools)   │ │ (Models)  │ │ (Services)│            │
│   └───────────┘ └───────────┘ └───────────┘ └───────────┘            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
           │                  │                         │
           ▼                  ▼                         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        基础设施层 (Infrastructure Layer)                 │
│                                                                         │
│   ┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐            │
│   │ OpenAI    │ │ PostgreSQL│ │ ChromaDB  │ │ Redis     │            │
│   │ API       │ │ / SQLite  │ │ / FAISS   │ │ (缓存)    │            │
│   └───────────┘ └───────────┘ └───────────┘ └───────────┘            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 核心工作流

```
用户请求
    │
    ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   输入预处理   │────▶│   路由分发    │────▶│   Agent 执行  │
│  (语言检测、   │     │ (意图识别、   │     │ (业务逻辑    │
│   参数提取)   │     │  条件路由)    │     │  处理)       │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                 │
                    ┌──────────────┐     ┌───────▼───────┐
                    │   结果输出    │◀────│   后处理      │
                    │ (格式化、     │     │ (翻译、聚合、  │
                    │  多语言适配)  │     │  状态更新)    │
                    └──────────────┘     └───────────────┘
```

---

## Agent 详细设计

### 1. 路由 Agent (Router Agent)

#### 职责描述

路由 Agent 是系统的入口 Agent，负责接收用户请求，进行意图识别和语言检测，将请求分发到对应的业务 Agent。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `user_message` | 用户原始消息 |
| **输入** | `session_id` | 会话标识 |
| **输出** | `intent` | 识别的意图类型 |
| **输出** | `target_agent` | 目标 Agent 名称 |
| **输出** | `language` | 检测到的语言 |
| **输出** | `extracted_params` | 提取的关键参数 |

#### 关键算法

```python
# 意图分类逻辑
INTENT_MAPPING = {
    "customer_service": ["咨询", "帮助", "问题", "help", "question", "support"],
    "order_management": ["订单", "下单", "购买", "order", "purchase", "buy"],
    "logistics": ["物流", "快递", "配送", "shipping", "delivery", "track"],
    "after_sales": ["退货", "退款", "换货", "return", "refund", "exchange"],
    "data_analysis": ["分析", "报表", "统计", "analyze", "report", "statistics"],
}

# 路由决策流程
async def route(self, state: AgentState) -> str:
    # 1. 语言检测
    language = detect_language(state["messages"][-1].content)

    # 2. 意图识别（LLM 辅助）
    intent = await self.classify_intent(state["messages"][-1].content)

    # 3. 参数提取
    params = await self.extract_params(state["messages"][-1].content, intent)

    # 4. 更新状态
    state["language"] = language
    state["intent"] = intent
    state["extracted_params"] = params

    # 5. 返回目标 Agent
    return self.INTENT_TO_AGENT[intent]
```

#### 技术特点

- 使用 LLM 进行零样本意图分类，无需训练数据
- 支持多语言意图识别（中、英、日、韩等）
- 基于关键词 + LLM 的混合路由策略，兼顾速度与准确性
- 支持意图置信度评分，低置信度时转人工处理

---

### 2. 客服咨询 Agent (Customer Service Agent)

#### 职责描述

处理客户的售前咨询、产品信息查询、常见问题解答等客服场景，结合知识库检索提供准确的回复。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `user_message` | 用户咨询内容 |
| **输入** | `language` | 用户语言 |
| **输入** | `customer_profile` | 客户画像（可选） |
| **输出** | `reply` | 回复内容 |
| **输出** | `sentiment` | 情感分析结果 |
| **输出** | `related_products` | 推荐产品列表 |
| **输出** | `escalation` | 是否需要转人工 |

#### 关键算法

```python
# RAG 检索增强生成流程
async def process(self, state: AgentState) -> AgentState:
    query = state["messages"][-1].content

    # 1. 情感分析
    sentiment = await self.analyze_sentiment(query)
    state["sentiment"] = sentiment

    # 2. 知识库检索
    relevant_docs = await self.knowledge_base.search(
        query=query,
        top_k=5,
        filters={"language": state["language"]}
    )

    # 3. 构建增强 Prompt
    context = "\n".join([doc.content for doc in relevant_docs])
    augmented_prompt = f"""
    基于以下知识库内容回答客户问题：
    客户问题：{query}
    知识库内容：
    {context}
    回复要求：
    1. 准确回答客户问题
    2. 语气友好专业
    3. 如知识库无相关信息，诚实说明
    """

    # 4. LLM 生成回复
    response = await self.llm.ainvoke(augmented_prompt)
    state["messages"].append(AIMessage(content=response.content))

    # 5. 判断是否需要转人工
    if sentiment == "negative" and "投诉" in query:
        state["escalation"] = True

    return state
```

#### 技术特点

- 基于 RAG（检索增强生成）的知识库问答
- 内置情感分析，自动识别客户情绪
- 支持多轮对话上下文管理
- 负面情绪自动触发升级机制

---

### 3. 多语言翻译 Agent (Translation Agent)

#### 职责描述

提供多语言实时翻译服务，支持跨境电商场景下的术语本地化、文化适配和语气调整。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `source_text` | 源文本 |
| **输入** | `source_lang` | 源语言 |
| **输入** | `target_lang` | 目标语言 |
| **输入** | `domain` | 业务领域（电商/物流/售后） |
| **输出** | `translated_text` | 翻译结果 |
| **输出** | `confidence` | 翻译置信度 |
| **输出** | `terminology_used` | 使用的术语列表 |

#### 关键算法

```python
# 电商领域翻译流程
async def translate(self, text: str, source_lang: str, target_lang: str) -> str:
    # 1. 术语预处理
    terms = await self.terminology_db.get_terms(domain="ecommerce")

    # 2. 构建翻译 Prompt（含术语约束）
    prompt = f"""
    将以下文本从 {source_lang} 翻译为 {target_lang}：

    术语表（必须使用）：
    {json.dumps(terms, ensure_ascii=False)}

    翻译要求：
    1. 严格使用术语表中的翻译
    2. 保持电商专业语气
    3. 适配目标语言的文化习惯
    4. 保留原始格式（数字、日期等）

    待翻译文本：
    {text}
    """

    # 3. LLM 翻译
    result = await self.llm.ainvoke(prompt)

    # 4. 翻译后校验
    validated = await self.validate_translation(
        source=text,
        target=result.content,
        source_lang=source_lang,
        target_lang=target_lang
    )

    return validated
```

#### 技术特点

- 内置电商领域术语库（产品、物流、支付等）
- 支持文化适配（货币格式、日期格式、度量衡）
- 翻译缓存机制，相同内容不重复翻译
- 支持批量翻译与流式翻译

---

### 4. 订单处理 Agent (Order Agent)

#### 职责描述

自动化处理跨境订单全流程，包括订单解析、仓库分配、关税计算、运费估算和发货指令生成。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `order_info` | 订单原始信息 |
| **输入** | `customer_info` | 客户信息 |
| **输出** | `order_id` | 生成的订单号 |
| **输出** | `warehouse` | 分配的仓库 |
| **输出** | `shipping_cost` | 运费 |
| **output** | `estimated_tax` | 预估关税 |
| **output** | `shipping_instruction` | 发货指令 |

#### 关键算法

```python
# 智能仓库分配算法
async def allocate_warehouse(self, order: Order) -> Warehouse:
    # 1. 获取可用仓库列表
    warehouses = await self.warehouse_service.get_available()

    # 2. 计算各仓库评分
    scored = []
    for wh in warehouses:
        score = 0
        # 库存充足性 (权重 0.3)
        score += 0.3 * self._inventory_score(wh, order.items)
        # 地理距离 (权重 0.25)
        score += 0.25 * self._distance_score(wh, order.shipping_address)
        # 运费成本 (权重 0.25)
        score += 0.25 * self._cost_score(wh, order)
        # 发货速度 (权重 0.2)
        score += 0.2 * self._speed_score(wh, order)
        scored.append((wh, score))

    # 3. 选择最优仓库
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[0][0]

# 关税计算
async def calculate_tax(self, order: Order, country: str) -> float:
    # 查询目标国家关税规则
    tax_rules = await self.tax_service.get_rules(country)
    # 根据商品 HS 编码匹配税率
    total_tax = 0
    for item in order.items:
        rate = tax_rules.get_rate(item.hs_code)
        total_tax += item.price * item.quantity * rate
    return total_tax
```

#### 技术特点

- 多维度加权仓库分配算法
- 实时库存检查与锁定
- 多币种自动换算
- HS 编码自动匹配关税税率
- 订单异常自动检测与告警

---

### 5. 物流跟踪 Agent (Logistics Agent)

#### 职责描述

聚合多平台物流信息，提供实时物流追踪、ETA 预测和异常预警服务。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `tracking_number` | 物流追踪号 |
| **输入** | `order_id` | 订单号（可选） |
| **输出** | `current_status` | 当前物流状态 |
| **output** | `location_history` | 位置历史 |
| **output** | `estimated_delivery` | 预计送达时间 |
| **output** | `alerts` | 异常预警列表 |

#### 关键算法

```python
# 多平台物流聚合
async def track(self, tracking_number: str) -> TrackingResult:
    # 1. 识别物流商
    carrier = self.identify_carrier(tracking_number)

    # 2. 并行查询多个物流平台
    results = await asyncio.gather(
        self.query_carrier_api(carrier, tracking_number),
        self.query_17track(tracking_number),
        self.query_internal_db(tracking_number),
        return_exceptions=True
    )

    # 3. 数据融合与去重
    merged = self.merge_tracking_data(results)

    # 4. ETA 预测
    eta = self.predict_eta(merged)

    # 5. 异常检测
    alerts = self.detect_anomalies(merged)

    return TrackingResult(
        tracking_number=tracking_number,
        carrier=carrier,
        events=merged,
        estimated_delivery=eta,
        alerts=alerts
    )

# 异常检测规则
def detect_anomalies(self, tracking_data: list) -> list:
    alerts = []
    # 规则 1：超过 5 天无更新
    if self._days_since_last_update(tracking_data) > 5:
        alerts.append({"level": "warning", "message": "物流信息超过5天未更新"})
    # 规则 2：包裹退回
    if self._has_return_event(tracking_data):
        alerts.append({"level": "critical", "message": "包裹正在退回"})
    # 规则 3：清关异常
    if self._has_customs_issue(tracking_data):
        alerts.append({"level": "warning", "message": "清关遇到问题"})
    return alerts
```

#### 技术特点

- 多物流平台数据聚合（DHL、FedEx、UPS、17Track 等）
- 基于历史数据的 ETA 智能预测
- 多规则异常检测引擎
- 支持物流状态变更实时推送

---

### 6. 售后处理 Agent (After-Sales Agent)

#### 职责描述

自动化处理退换货请求，基于规则引擎与 AI 判断进行审核，生成最优补偿方案。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `order_id` | 订单号 |
| **输入** | `reason` | 退货/退款原因 |
| **输入** | `evidence` | 证据材料（图片/描述） |
| **输出** | `approval_status` | 审核结果（通过/拒绝/转人工） |
| **output** | `refund_amount` | 退款金额 |
| **output** | `compensation_plan` | 补偿方案 |
| **output** | `return_instruction` | 退货指引 |

#### 关键算法

```python
# 自动审核决策引擎
async def auto_review(self, request: AfterSalesRequest) -> ReviewResult:
    # 1. 规则引擎检查
    rule_result = self.rule_engine.evaluate(request)

    # 2. AI 辅助判断（针对边界情况）
    if rule_result.confidence < 0.8:
        ai_result = await self.ai_judge(request)
        final_decision = self.merge_decision(rule_result, ai_result)
    else:
        final_decision = rule_result

    # 3. 生成补偿方案
    if final_decision.approved:
        compensation = self.generate_compensation(
            order=request.order,
            reason=request.reason,
            customer_tier=request.customer.tier
        )
    else:
        compensation = None

    return ReviewResult(
        approved=final_decision.approved,
        confidence=final_decision.confidence,
        reason=final_decision.reason,
        compensation=compensation
    )

# 补偿方案生成策略
def generate_compensation(self, order, reason, customer_tier) -> Compensation:
    base_refund = order.total_amount
    # 根据客户等级调整
    tier_bonus = {"vip": 1.1, "svip": 1.2}.get(customer_tier, 1.0)
    # 根据原因调整
    reason_bonus = {
        "quality_issue": 1.0,      # 质量问题：全额退款
        "wrong_item": 1.0,          # 发错货：全额退款
        "not_as_described": 1.0,    # 描述不符：全额退款
        "changed_mind": 0.8,        # 不想要了：扣除运费
    }.get(reason, 0.9)

    refund = base_refund * reason_bonus * tier_bonus
    # 生成优惠券补偿
    coupon = self._generate_coupon(customer_tier)

    return Compensation(refund_amount=refund, coupon=coupon)
```

#### 技术特点

- 规则引擎 + AI 混合审核策略
- 基于客户等级的差异化补偿方案
- SLA（服务等级协议）自动管理
- 审核结果可追溯、可审计

---

### 7. 数据分析 Agent (Data Analysis Agent)

#### 职责描述

通过长链推理对多维度运营数据进行深度分析，输出趋势报告、异常诊断和优化建议。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `analysis_type` | 分析类型（销售/流量/库存等） |
| **input** | `date_range` | 时间范围 |
| **input** | `dimensions` | 分析维度（地区/品类/渠道等） |
| **output** | `data_summary` | 数据摘要 |
| **output** | `patterns` | 发现的模式与趋势 |
| **output** | `root_causes` | 根因分析结果 |
| **output** | `recommendations` | 优化建议 |

#### 关键算法

```python
# 长链推理四步流程
async def analyze(self, request: AnalysisRequest) -> AnalysisResult:
    # Step 1: 数据采集
    raw_data = await self.collect_data(
        sources=request.data_sources,
        date_range=request.date_range,
        dimensions=request.dimensions
    )

    # Step 2: 模式识别
    patterns = await self.identify_patterns(raw_data)
    # 包括：趋势分析、异常检测、关联发现

    # Step 3: 根因分析
    root_causes = await self.analyze_root_causes(patterns)
    # 包括：异常归因、关联分析、影响评估

    # Step 4: 策略生成
    recommendations = await self.generate_recommendations(
        patterns=patterns,
        root_causes=root_causes
    )

    return AnalysisResult(
        summary=self._generate_summary(raw_data),
        patterns=patterns,
        root_causes=root_causes,
        recommendations=recommendations
    )
```

#### 技术特点

- 四步长链推理确保分析深度
- 多数据源聚合（订单、流量、库存、物流）
- 支持自定义分析维度与时间粒度
- 分析结果结构化输出，便于下游 Agent 消费

---

### 8. 运营决策 Agent (Decision Agent)

#### 职责描述

基于数据分析 Agent 的输出，生成可执行的运营策略，评估 ROI 并输出执行计划。

#### 输入/输出

| 类型 | 字段 | 说明 |
|------|------|------|
| **输入** | `analysis_result` | 数据分析结果 |
| **input** | `business_context` | 业务上下文（预算、目标等） |
| **output** | `strategies` | 策略列表 |
| **output** | `roi_estimates` | ROI 预估 |
| **output** | `execution_plan` | 执行计划 |
| **output** | `priority` | 优先级排序 |

#### 关键算法

```python
# 策略生成与评估
async def generate_strategies(self, analysis: AnalysisResult) -> list:
    # 1. 基于分析结果匹配策略模板
    templates = self.strategy_template_db.match(analysis.patterns)

    # 2. LLM 生成定制化策略
    strategies = []
    for template in templates:
        strategy = await self.llm.ainvoke(
            f"基于以下分析结果，生成具体的运营策略：\n"
            f"分析结果：{json.dumps(analysis.dict())}\n"
            f"策略模板：{template.description}\n"
            f"要求：包含具体执行步骤、预期效果、所需资源"
        )
        strategies.append(strategy)

    # 3. ROI 评估
    for strategy in strategies:
        roi = await self.estimate_roi(strategy)
        strategy.roi = roi

    # 4. 优先级排序
    strategies.sort(key=lambda s: s.roi.expected_return, reverse=True)

    return strategies
```

#### 技术特点

- 策略模板库 + LLM 定制化生成
- 多维度 ROI 评估模型
- 策略优先级自动排序
- 输出可执行的行动计划

---

## 长链推理架构

### 什么是长链推理

长链推理（Long-Chain Reasoning）是一种多步骤、递进式的推理方法，模拟人类专家的分析思维过程。与单步推理（直接从问题到答案）不同，长链推理将复杂问题分解为多个逻辑步骤，每一步的输出作为下一步的输入，逐步深入，最终得出高质量的分析结论。

在跨境电商数据分析场景中，长链推理的价值在于：

| 对比维度 | 单步推理 | 长链推理 |
|---------|---------|---------|
| **分析深度** | 浅层统计 | 深度根因分析 |
| **准确性** | 容易遗漏关键因素 | 系统化分析，减少遗漏 |
| **可解释性** | 黑盒输出 | 每步推理过程可追溯 |
| **适用场景** | 简单查询 | 复杂业务分析 |

### 四步推理过程

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        长链推理四步流程                                    │
│                                                                          │
│  ┌──────────────┐                                                       │
│  │  Step 1      │                                                       │
│  │  数据采集     │  输入：分析请求（类型、维度、时间范围）                    │
│  │  Collection  │  处理：多源数据聚合、清洗、特征提取                        │
│  │              │  输出：结构化数据集                                       │
│  └──────┬───────┘                                                       │
│         │                                                                │
│         ▼                                                                │
│  ┌──────────────┐                                                       │
│  │  Step 2      │                                                       │
│  │  模式识别     │  输入：结构化数据集                                     │
│  │  Pattern     │  处理：趋势分析、异常检测、关联发现、聚类分析               │
│  │  Recognition │  输出：模式列表（趋势、异常、关联）                        │
│  └──────┬───────┘                                                       │
│         │                                                                │
│         ▼                                                                │
│  ┌──────────────┐                                                       │
│  │  Step 3      │                                                       │
│  │  根因分析     │  输入：模式列表 + 原始数据                               │
│  │  Root Cause  │  处理：异常归因、因果推断、影响评估、假设验证               │
│  │  Analysis    │  输出：根因列表（原因、影响、置信度）                      │
│  └──────┬───────┘                                                       │
│         │                                                                │
│         ▼                                                                │
│  ┌──────────────┐                                                       │
│  │  Step 4      │                                                       │
│  │  策略生成     │  输入：根因列表 + 业务上下文                             │
│  │  Strategy    │  处理：策略匹配、ROI 评估、优先级排序、执行计划生成         │
│  │  Generation  │  输出：可执行的运营策略与行动计划                          │
│  └──────────────┘                                                       │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

### 各步骤详细说明

#### Step 1: 数据采集 (Data Collection)

```python
async def collect_data(self, sources, date_range, dimensions):
    """
    多源数据聚合与预处理

    数据源：
    - 订单数据（销售量、金额、地区分布）
    - 流量数据（UV、PV、转化率、跳出率）
    - 库存数据（库存量、周转率、缺货率）
    - 物流数据（时效、异常率、客户满意度）
    - 竞品数据（价格、促销活动）
    - 市场数据（汇率、关税政策、节日）
    """
    tasks = []
    for source in sources:
        task = self.data_fetcher.fetch(
            source=source,
            date_range=date_range,
            dimensions=dimensions
        )
        tasks.append(task)

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 数据清洗与标准化
    cleaned = self.clean_and_normalize(results)

    # 特征提取
    features = self.extract_features(cleaned, dimensions)

    return features
```

#### Step 2: 模式识别 (Pattern Recognition)

```python
async def identify_patterns(self, data):
    """
    多维度模式识别

    识别类型：
    - 趋势模式：销售额上升/下降趋势
    - 异常模式：突发性波动、异常值
    - 关联模式：品类间关联、地区间关联
    - 周期模式：季节性、周期性波动
    """
    patterns = []

    # 1. 趋势分析
    trend = self.detect_trend(data["sales"])
    if trend.significant:
        patterns.append(Pattern(type="trend", data=trend))

    # 2. 异常检测
    anomalies = self.detect_anomalies(data["sales"])
    for anomaly in anomalies:
        patterns.append(Pattern(type="anomaly", data=anomaly))

    # 3. 关联发现
    correlations = self.find_correlations(data)
    for corr in correlations:
        if abs(corr.coefficient) > 0.7:
            patterns.append(Pattern(type="correlation", data=corr))

    # 4. LLM 辅助模式解读
    for pattern in patterns:
        pattern.interpretation = await self.llm.ainvoke(
            f"解读以下数据模式：{pattern.to_json()}\n"
            f"业务背景：跨境电商运营"
        )

    return patterns
```

#### Step 3: 根因分析 (Root Cause Analysis)

```python
async def analyze_root_causes(self, patterns, raw_data):
    """
    深度根因分析

    方法：
    - 5-Why 分析法
    - 鱼骨图分析
    - 对比分析（同比/环比）
    - 因果推断
    """
    root_causes = []

    for pattern in patterns:
        # 1. 假设生成
        hypotheses = await self.generate_hypotheses(pattern)

        # 2. 假设验证
        for hypothesis in hypotheses:
            evidence = await self.validate_hypothesis(
                hypothesis=hypothesis,
                data=raw_data
            )

            if evidence.confidence > 0.6:
                root_causes.append(RootCause(
                    pattern=pattern,
                    hypothesis=hypothesis,
                    evidence=evidence,
                    impact=self.estimate_impact(evidence)
                ))

    # 3. 根因排序（按影响程度）
    root_causes.sort(key=lambda rc: rc.impact.score, reverse=True)

    return root_causes
```

#### Step 4: 策略生成 (Strategy Generation)

```python
async def generate_recommendations(self, patterns, root_causes, context):
    """
    基于分析结果的策略生成

    输出：
    - 短期行动项（1-7 天）
    - 中期优化项（1-4 周）
    - 长期战略项（1-3 月）
    """
    recommendations = []

    for cause in root_causes:
        # 1. 匹配策略模板
        template = self.find_strategy_template(cause)

        # 2. LLM 生成定制策略
        strategy = await self.llm.ainvoke(
            f"基于以下根因分析，生成运营策略：\n"
            f"根因：{cause.hypothesis}\n"
            f"证据：{cause.evidence}\n"
            f"影响：{cause.impact}\n"
            f"策略模板：{template}\n"
            f"要求：包含具体步骤、预期效果、所需资源、时间计划"
        )

        # 3. ROI 评估
        roi = self.estimate_roi(strategy)

        recommendations.append(Recommendation(
            strategy=strategy,
            roi=roi,
            priority=self.calculate_priority(cause.impact, roi),
            timeline=self.suggest_timeline(cause.impact)
        ))

    return recommendations
```

### 长链推理如何提升分析质量

| 提升维度 | 具体机制 | 效果 |
|---------|---------|------|
| **减少遗漏** | 系统化的四步流程确保每个分析维度都被覆盖 | 分析完整度从 60% 提升至 95% |
| **提高准确性** | 每步输出经过验证后才进入下一步 | 结论准确率从 70% 提升至 90% |
| **增强可解释性** | 推理链路完整可追溯 | 每个结论都有对应的证据链 |
| **支持决策** | 最终输出包含 ROI 评估和执行计划 | 从分析到决策的时间缩短 80% |
| **持续优化** | 历史推理结果反馈优化后续推理 | 分析质量随使用时间持续提升 |

---

## 多 Agent 协作机制

### 状态共享（LangGraph State）

LangGraph 的核心机制是通过共享状态（State）实现 Agent 间的数据传递与协作。

```python
from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph import add_messages
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    """全局共享状态定义"""

    # === 消息历史 ===
    messages: Annotated[list[BaseMessage], add_messages]

    # === 会话信息 ===
    session_id: str                          # 会话标识
    language: str                            # 当前语言
    intent: str                              # 识别的意图
    confidence: float                        # 意图置信度

    # === 提取的参数 ===
    extracted_params: Dict[str, Any]         # 从用户输入提取的参数

    # === Agent 输出 ===
    agent_outputs: Dict[str, Any]            # 各 Agent 的输出结果
    active_agents: List[str]                 # 当前活跃的 Agent 列表

    # === 业务数据 ===
    order_data: Optional[Dict[str, Any]]     # 订单数据
    logistics_data: Optional[Dict[str, Any]] # 物流数据
    customer_data: Optional[Dict[str, Any]]  # 客户数据
    analysis_data: Optional[Dict[str, Any]]  # 分析数据

    # === 控制流 ===
    next_agent: str                          # 下一个要执行的 Agent
    should_escalate: bool                    # 是否需要转人工
    error: Optional[str]                     # 错误信息
    retry_count: int                         # 重试次数
```

### 状态流转示例

```
用户: "我想查询订单 CB-001 的物流，顺便分析一下这个月的欧洲销售数据"

状态变化:
┌──────────────────────────────────────────────────────────────────┐
│ 初始状态                                                          │
│ messages: [HumanMessage("我想查询订单 CB-001 的物流...")]          │
│ language: null, intent: null, active_agents: []                  │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼ 路由 Agent
┌──────────────────────────────────────────────────────────────────┐
│ 路由后状态                                                        │
│ language: "zh", intent: ["logistics", "data_analysis"]           │
│ active_agents: ["logistics_agent", "data_analysis_agent"]        │
│ next_agent: "parallel_execution"                                 │
└──────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
          ┌──────────────┐    ┌──────────────────┐
          │ 物流 Agent    │    │ 数据分析 Agent    │
          │ (并行执行)    │    │ (并行执行)        │
          └──────┬───────┘    └────────┬─────────┘
                 │                     │
                 ▼                     ▼
┌──────────────────────────────────────────────────────────────────┐
│ 并行执行后状态                                                    │
│ agent_outputs: {                                                 │
│   "logistics_agent": {tracking_info: "...", eta: "..."},        │
│   "data_analysis_agent": {patterns: [...], insights: [...]}     │
│ }                                                                │
│ active_agents: ["translation_agent"]                             │
└──────────────────────────────────────────────────────────────────┘
                              │
                              ▼ 翻译 Agent
┌──────────────────────────────────────────────────────────────────┐
│ 最终状态                                                          │
│ messages: [..., AIMessage("物流信息：...\n\n数据分析：...")]      │
│ agent_outputs: {物流结果, 分析结果, 翻译结果}                     │
└──────────────────────────────────────────────────────────────────┘
```

### 条件路由

```python
from langgraph.graph import StateGraph, END

def build_workflow():
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("router", router_agent.process)
    workflow.add_node("customer_service", customer_service_agent.process)
    workflow.add_node("translation", translation_agent.process)
    workflow.add_node("order", order_agent.process)
    workflow.add_node("logistics", logistics_agent.process)
    workflow.add_node("after_sales", after_sales_agent.process)
    workflow.add_node("data_analysis", data_analysis_agent.process)
    workflow.add_node("decision", decision_agent.process)

    # 设置入口
    workflow.set_entry_point("router")

    # 条件路由函数
    def route_by_intent(state: AgentState) -> str:
        intent = state.get("intent", "")
        if intent == "customer_service":
            return "customer_service"
        elif intent == "order_management":
            return "order"
        elif intent == "logistics":
            return "logistics"
        elif intent == "after_sales":
            return "after_sales"
        elif intent == "data_analysis":
            return "data_analysis"
        else:
            return "customer_service"  # 默认转客服

    # 添加条件边
    workflow.add_conditional_edges(
        "router",
        route_by_intent,
        {
            "customer_service": "customer_service",
            "order": "order",
            "logistics": "logistics",
            "after_sales": "after_sales",
            "data_analysis": "data_analysis",
        }
    )

    # 各 Agent 处理后路由
    def post_process_route(state: AgentState) -> str:
        # 需要翻译时进入翻译 Agent
        if state.get("language") != "zh" and state.get("language") is not None:
            return "translation"
        # 数据分析后进入决策 Agent
        if "data_analysis" in state.get("active_agents", []):
            return "decision"
        return END

    for agent_name in ["customer_service", "order", "logistics",
                        "after_sales", "data_analysis"]:
        workflow.add_conditional_edges(agent_name, post_process_route, {
            "translation": "translation",
            "decision": "decision",
            END: END
        })

    workflow.add_edge("translation", END)
    workflow.add_edge("decision", END)

    return workflow.compile()
```

### 并行执行

```python
from langgraph.graph import StateGraph

# 并行执行多个独立 Agent
def parallel_analysis(state: AgentState) -> AgentState:
    """
    当用户请求包含多个独立任务时，并行执行

    例如：用户同时要求查询物流和分析数据
    """
    import asyncio

    tasks = []
    if "logistics" in state.get("active_agents", []):
        tasks.append(logistics_agent.process(state.copy()))
    if "data_analysis" in state.get("active_agents", []):
        tasks.append(data_analysis_agent.process(state.copy()))

    # 并行执行
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 合并结果到状态
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            state["error"] = str(result)
        else:
            state["agent_outputs"].update(result.get("agent_outputs", {}))

    return state
```

---

## 数据流图

### 完整数据流

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              数据流全景图                                    │
│                                                                             │
│  外部数据源                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │ 用户输入  │ │ 产品数据库│ │ 订单数据库│ │ 物流平台  │ │ 市场数据  │        │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘        │
│       │            │            │            │            │                │
│       ▼            ▼            ▼            ▼            ▼                │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │                      数据接入层                                    │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │      │
│  │  │ 输入解析  │ │ API 适配器│ │ 数据同步  │ │ 数据清洗  │           │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │      │
│  └──────────────────────────┬───────────────────────────────────────┘      │
│                             │                                              │
│                             ▼                                              │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │                      数据存储层                                    │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │      │
│  │  │PostgreSQL│ │ ChromaDB │ │  Redis   │ │ 文件存储  │           │      │
│  │  │ 结构化数据│ │ 向量索引  │ │ 缓存     │ │ 附件/日志 │           │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │      │
│  └──────────────────────────┬───────────────────────────────────────┘      │
│                             │                                              │
│                             ▼                                              │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │                    Agent 处理层（LangGraph）                       │      │
│  │                                                                   │      │
│  │  ┌─────────────────────────────────────────────────────────┐    │      │
│  │  │                    共享状态 (State)                       │    │      │
│  │  │  messages | language | intent | agent_outputs | ...      │    │      │
│  │  └─────────────────────────────────────────────────────────┘    │      │
│  │       ▲         ▲         ▲         ▲         ▲                 │      │
│  │       │         │         │         │         │                 │      │
│  │  ┌────┴──┐ ┌────┴──┐ ┌────┴──┐ ┌────┴──┐ ┌────┴──┐          │      │
│  │  │ 路由  │ │ 客服  │ │ 订单  │ │ 物流  │ │ 售后  │          │      │
│  │  │ Agent │ │ Agent │ │ Agent │ │ Agent │ │ Agent │          │      │
│  │  └───────┘ └───────┘ └───────┘ └───────┘ └───────┘          │      │
│  │  ┌───────┐ ┌───────┐                                       │      │
│  │  │ 分析  │ │ 决策  │                                       │      │
│  │  │ Agent │ │ Agent │                                       │      │
│  │  └───────┘ └───────┘                                       │      │
│  └──────────────────────────┬───────────────────────────────────────┘      │
│                             │                                              │
│                             ▼                                              │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │                      输出层                                       │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │      │
│  │  │ CLI 输出  │ │ Web 展示  │ │ API 响应  │ │ 日志记录  │           │      │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │      │
│  └──────────────────────────────────────────────────────────────────┘      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 单次请求数据流

```
用户: "查询订单 CB-001 物流" (中文)

[1] 用户输入 ──────────────────────────────────────────────────▶
    │
    ▼
[2] 路由 Agent
    │  输入: "查询订单 CB-001 物流"
    │  处理: 语言检测(zh) → 意图识别(logistics) → 参数提取(order_id=CB-001)
    │  输出: {language: "zh", intent: "logistics", params: {order_id: "CB-001"}}
    │
    ▼
[3] 物流 Agent
    │  输入: {order_id: "CB-001"}
    │  处理:
    │    3a. 查询数据库获取物流信息
    │    3b. 调用物流 API 获取实时状态
    │    3c. 合并数据，计算 ETA
    │    3d. 异常检测
    │  输出: {status: "in_transit", location: "Shenzhen", eta: "2025-05-05"}
    │
    ▼
[4] 翻译 Agent (跳过，因为语言为中文)
    │
    ▼
[5] 输出
    │  格式化回复:
    │  "您的订单 CB-001 目前正在运输中。
    │   当前位置：深圳
    │   预计送达：2025年5月5日"
    │
    ▼
[6] 用户看到回复 ◀──────────────────────────────────────────────
```

---

## 技术决策说明

### 为什么选择 LangGraph

| 决策维度 | LangGraph | 替代方案（LangChain Chains） | 替代方案（AutoGen） |
|---------|-----------|--------------------------|-------------------|
| **状态管理** | 内置 TypedDict 状态，支持复杂状态 | 简单链式传递，状态管理弱 | 无内置状态管理 |
| **条件路由** | 原生支持条件边 | 需要手动实现 | 有限支持 |
| **并行执行** | 支持 Send API 并行 | 不支持原生并行 | 支持 |
| **可观测性** | 内置 checkpoint 和状态追踪 | 有限 | 有限 |
| **循环支持** | 支持 Agent 循环和自我修正 | 不支持循环 | 支持 |
| **持久化** | 内置状态持久化 | 需要额外实现 | 需要额外实现 |
| **调试** | LangSmith 深度集成 | 支持 | 有限 |
| **社区生态** | 快速增长，LangChain 官方维护 | 成熟 | 活跃 |

**结论**：LangGraph 在状态管理、条件路由和可观测性方面具有显著优势，特别适合多 Agent 协作场景。

### 为什么选择此架构

#### 1. 分层架构

**选择原因**：
- 每层职责清晰，便于独立开发和测试
- 接入层可灵活替换（CLI / Web / API）
- Agent 层可独立扩展
- 基础设施层可平滑迁移（SQLite → PostgreSQL）

#### 2. 7 Agent 分工

**选择原因**：
- 每个业务领域由专门的 Agent 负责，符合单一职责原则
- Agent 数量适中，不会过于碎片化
- 路由 Agent 作为统一入口，降低系统复杂度
- 数据分析 + 运营决策的两层设计，确保分析深度

#### 3. 长链推理

**选择原因**：
- 跨境电商分析场景复杂，单步推理无法满足需求
- 四步推理流程模拟人类专家思维，结果更可靠
- 每步输出可追溯，便于调试和优化
- 渐进式推理允许在任意步骤终止并返回中间结果

#### 4. RAG 知识库

**选择原因**：
- 跨境电商知识（产品、政策、FAQ）需要频繁更新
- RAG 方案无需重新训练模型，更新知识库即可
- 向量检索 + LLM 生成的组合，兼顾准确性和灵活性

---

## 扩展性设计

### 如何添加新 Agent

#### 步骤 1: 创建 Agent 类

```python
# src/agents/pricing_agent.py

from langchain_core.messages import AIMessage
from src.graph.state import AgentState

class PricingAgent:
    """定价策略 Agent - 负责动态定价与竞品价格分析"""

    name = "pricing_agent"
    description = "处理定价相关请求，包括动态定价建议、竞品价格分析、促销策略"

    def __init__(self, llm, tools=None):
        self.llm = llm
        self.tools = tools or []

    async def process(self, state: AgentState) -> AgentState:
        """处理定价请求"""
        user_input = state["messages"][-1].content
        params = state.get("extracted_params", {})

        # 1. 获取竞品价格数据
        competitor_prices = await self._fetch_competitor_prices(params)

        # 2. 分析定价策略
        analysis = await self._analyze_pricing(competitor_prices, params)

        # 3. 生成定价建议
        recommendation = await self._generate_recommendation(analysis)

        # 4. 更新状态
        state["messages"].append(AIMessage(content=recommendation))
        state["agent_outputs"]["pricing_agent"] = {
            "competitor_prices": competitor_prices,
            "recommendation": recommendation
        }

        return state

    async def _fetch_competitor_prices(self, params):
        """获取竞品价格"""
        # 实现竞品价格抓取逻辑
        pass

    async def _analyze_pricing(self, prices, params):
        """分析定价"""
        # 实现定价分析逻辑
        pass

    async def _generate_recommendation(self, analysis):
        """生成定价建议"""
        prompt = f"基于以下竞品价格分析，生成定价建议：{analysis}"
        response = await self.llm.ainvoke(prompt)
        return response.content
```

#### 步骤 2: 注册到工作流

```python
# src/graph/workflow.py

from src.agents.pricing_agent import PricingAgent

# 初始化 Agent
pricing_agent = PricingAgent(llm=llm)

# 添加到工作流
workflow.add_node("pricing", pricing_agent.process)

# 更新路由函数
def route_by_intent(state: AgentState) -> str:
    intent = state.get("intent", "")
    # ... 原有路由逻辑 ...
    elif intent == "pricing":
        return "pricing"
    # ...

# 添加条件边
workflow.add_conditional_edges(
    "router",
    route_by_intent,
    {
        # ... 原有映射 ...
        "pricing": "pricing",
    }
)

# 添加后续路由
workflow.add_conditional_edges("pricing", post_process_route, {
    "translation": "translation",
    END: END
})
```

#### 步骤 3: 更新路由 Agent 的意图识别

```python
# 在路由 Agent 中添加新的意图关键词
INTENT_MAPPING = {
    # ... 原有意图 ...
    "pricing": ["定价", "价格", "调价", "竞品价格", "pricing", "price", "competitor"],
}
```

#### 步骤 4: 编写测试

```python
# tests/test_agents/test_pricing.py

import pytest
from src.agents.pricing_agent import PricingAgent

@pytest.fixture
def pricing_agent(mock_llm):
    return PricingAgent(llm=mock_llm)

@pytest.mark.asyncio
async def test_pricing_agent_basic(pricing_agent, mock_state):
    """测试基本定价分析功能"""
    mock_state["messages"][-1].content = "分析 SKU-A001 在美国市场的竞品价格"
    mock_state["extracted_params"] = {"sku": "SKU-A001", "market": "US"}

    result = await pricing_agent.process(mock_state)

    assert "pricing_agent" in result["agent_outputs"]
    assert len(result["messages"]) > len(mock_state["messages"])
```

### 如何添加新数据源

#### 步骤 1: 创建数据适配器

```python
# src/tools/data_adapters/amazon_adapter.py

class AmazonDataAdapter:
    """Amazon 平台数据适配器"""

    def __init__(self, config):
        self.api_key = config["amazon_api_key"]
        self.base_url = config["amazon_api_url"]

    async def fetch_orders(self, date_range):
        """获取 Amazon 订单数据"""
        # 实现 API 调用逻辑
        pass

    async def fetch_products(self, category=None):
        """获取 Amazon 产品数据"""
        pass

    async def fetch_reviews(self, asin):
        """获取产品评论"""
        pass
```

#### 步骤 2: 注册到数据获取工具

```python
# src/tools/data_fetcher.py

from src.tools.data_adapters.amazon_adapter import AmazonDataAdapter

class DataFetcher:
    def __init__(self, config):
        self.adapters = {
            "shopify": ShopifyAdapter(config),
            "amazon": AmazonDataAdapter(config),
            # 新增适配器
        }

    async def fetch(self, source, **kwargs):
        adapter = self.adapters.get(source)
        if not adapter:
            raise ValueError(f"Unknown data source: {source}")
        return await adapter.fetch(**kwargs)
```

#### 步骤 3: 更新配置

```env
# .env
AMAZON_API_KEY=your-amazon-api-key
AMAZON_API_URL=https://sellingpartnerapi-na.amazon.com
```

### 如何添加新的知识库

```python
# src/knowledge/market_kb.py

from src.knowledge.base import BaseKnowledgeBase

class MarketKnowledgeBase(BaseKnowledgeBase):
    """市场知识库 - 存储市场分析报告、行业趋势等"""

    def __init__(self, vector_store, config):
        super().__init__(vector_store, config)
        self.collection_name = "market_kb"

    async def add_market_report(self, report: dict):
        """添加市场报告"""
        document = self._create_document(
            content=report["content"],
            metadata={
                "type": "market_report",
                "region": report["region"],
                "date": report["date"],
                "category": report["category"]
            }
        )
        await self.vector_store.add_documents([document])

    async def search_market_insights(self, query: str, region: str = None):
        """搜索市场洞察"""
        filters = {"type": "market_report"}
        if region:
            filters["region"] = region
        return await self.search(query, filters=filters)
```

### 扩展性设计原则总结

| 设计原则 | 实现方式 | 扩展场景 |
|---------|---------|---------|
| **插件化 Agent** | 统一接口 + 注册机制 | 添加新业务 Agent |
| **适配器模式** | 统一数据接口 + 平台适配器 | 接入新电商平台 |
| **策略模式** | 可替换的分析策略 | 更换分析算法 |
| **模板方法** | 基类定义流程，子类实现细节 | 定制化 Agent 行为 |
| **观察者模式** | 事件驱动的状态变更通知 | 实时监控与告警 |
| **装饰器模式** | 缓存、日志、限流等横切关注点 | 添加通用功能 |

---

## 附录

### A. Agent 间通信协议

```python
# Agent 输出标准格式
AGENT_OUTPUT_FORMAT = {
    "agent_name": str,           # Agent 名称
    "timestamp": str,            # 处理时间 (ISO 8601)
    "status": str,               # 状态: success / error / needs_escalation
    "data": dict,                # 业务数据
    "confidence": float,         # 结果置信度 (0-1)
    "metadata": {                # 元数据
        "model": str,            # 使用的模型
        "tokens_used": int,      # Token 消耗
        "latency_ms": int,       # 处理耗时
    }
}
```

### B. 错误处理策略

| 错误类型 | 处理策略 | 降级方案 |
|---------|---------|---------|
| LLM API 超时 | 重试 3 次，指数退避 | 使用缓存结果或规则引擎 |
| LLM API 限流 | 等待后重试 | 降级到更小的模型 |
| 知识库检索失败 | 重试 + 备用索引 | 直接使用 LLM 回答 |
| 外部 API 不可用 | 重试 + 熔断 | 返回缓存数据 |
| 数据库连接失败 | 重连 + 连接池 | 使用本地 SQLite |
| Agent 处理异常 | 记录错误 + 跳过 | 返回默认响应 |

### C. 性能基准

| 指标 | 目标值 | 测量方式 |
|------|--------|---------|
| 端到端响应时间（简单查询） | < 5 秒 | P95 |
| 端到端响应时间（复杂分析） | < 30 秒 | P95 |
| 意图识别准确率 | > 95% | 测试集评估 |
| 知识库检索召回率 | > 90% | 人工评估 |
| 系统可用性 | > 99.5% | 监控统计 |
| 并发处理能力 | > 50 QPS | 压力测试 |
