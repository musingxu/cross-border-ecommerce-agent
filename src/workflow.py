"""
LangGraph 工作流编排模块
实现多 Agent 协同工作流 + 长链推理架构
"""

import json
from typing import Dict, Any, Optional, List
from datetime import datetime

from langgraph.graph import StateGraph, END

from .utils.state import AgentState, IntentType, create_initial_state
from .utils.config import get_config
from .utils.logger import setup_logger
from .services.llm_service import LLMService
from .services.data_service import DataService
from .services.notification_service import NotificationService
from .agents.translator_agent import TranslatorAgent
from .agents.intent_agent import IntentRecognitionAgent
from .agents.knowledge_agent import KnowledgeRetrievalAgent
from .agents.order_agent import OrderProcessingAgent
from .agents.logistics_agent import LogisticsTrackingAgent
from .agents.aftersale_agent import AfterSaleProcessingAgent
from .agents.analytics_agent import DataAnalyticsAgent

logger = setup_logger("workflow")


class ECommerceAgentWorkflow:
    """
    跨境电商全链路智能运营 Agent 工作流

    架构特点：
    1. 7 个专业 Agent 协同工作
    2. 长链推理支持（多步骤深度分析）
    3. 条件路由（基于意图动态选择 Agent）
    4. 并行执行（知识库检索与意图识别可并行）

    工作流：
    用户输入 -> 语言检测/翻译 -> 意图识别 -> [条件路由] ->
      - 一般咨询: 知识库检索 -> 生成回复
      - 订单相关: 订单处理 -> 生成回复
      - 物流查询: 物流跟踪 -> 生成回复
      - 售后请求: 售后处理 -> 生成回复
      - 数据分析: 长链推理分析 -> 生成回复
    -> 翻译回复 -> 输出
    """

    def __init__(self):
        self.config = get_config()
        self.llm_service = LLMService(self.config)
        self.data_service = DataService(self.config)
        self.notification_service = NotificationService()

        # 初始化所有 Agent
        self.translator = TranslatorAgent(self.llm_service, self.data_service)
        self.intent_agent = IntentRecognitionAgent(self.llm_service, self.data_service)
        self.knowledge_agent = KnowledgeRetrievalAgent(self.llm_service, self.data_service)
        self.order_agent = OrderProcessingAgent(self.llm_service, self.data_service)
        self.logistics_agent = LogisticsTrackingAgent(self.llm_service, self.data_service)
        self.aftersale_agent = AfterSaleProcessingAgent(self.llm_service, self.data_service)
        self.analytics_agent = DataAnalyticsAgent(self.llm_service, self.data_service)

        # 构建工作流图
        self.graph = self._build_graph()
        logger.info("跨境电商 Agent 工作流初始化完成")

    def _build_graph(self):
        """
        构建 LangGraph 工作流图

        工作流节点：
        - translate_input: 翻译用户输入
        - recognize_intent: 识别用户意图
        - route_by_intent: 根据意图路由（条件边）
        - retrieve_knowledge: 知识库检索
        - process_order: 订单处理
        - track_logistics: 物流跟踪
        - process_aftersale: 售后处理
        - analyze_data: 数据分析（含长链推理）
        - generate_response: 生成最终回复
        - translate_output: 翻译输出回复
        """
        workflow = StateGraph(AgentState)

        # 添加节点
        workflow.add_node("translate_input", self._translate_input_node)
        workflow.add_node("recognize_intent", self._recognize_intent_node)
        workflow.add_node("retrieve_knowledge", self._retrieve_knowledge_node)
        workflow.add_node("process_order", self._process_order_node)
        workflow.add_node("track_logistics", self._track_logistics_node)
        workflow.add_node("process_aftersale", self._process_aftersale_node)
        workflow.add_node("analyze_data", self._analyze_data_node)
        workflow.add_node("generate_response", self._generate_response_node)
        workflow.add_node("translate_output", self._translate_output_node)

        # 设置入口点
        workflow.set_entry_point("translate_input")

        # 添加边
        workflow.add_edge("translate_input", "recognize_intent")
        workflow.add_conditional_edges(
            "recognize_intent",
            self._route_by_intent,
            {
                "knowledge": "retrieve_knowledge",
                "order": "process_order",
                "logistics": "track_logistics",
                "aftersale": "process_aftersale",
                "analytics": "analyze_data",
                "general": "generate_response",
            }
        )

        # 各处理节点汇聚到回复生成
        workflow.add_edge("retrieve_knowledge", "generate_response")
        workflow.add_edge("process_order", "generate_response")
        workflow.add_edge("track_logistics", "generate_response")
        workflow.add_edge("process_aftersale", "generate_response")
        workflow.add_edge("analyze_data", "generate_response")

        # 生成回复后翻译输出
        workflow.add_edge("generate_response", "translate_output")
        workflow.add_edge("translate_output", END)

        return workflow.compile()

    def _route_by_intent(self, state: AgentState) -> str:
        """
        根据意图路由到对应的 Agent

        路由规则：
        - general_inquiry / product_inquiry -> knowledge (知识库检索)
        - order_status / order_modification / order_cancellation -> order (订单处理)
        - logistics_tracking -> logistics (物流跟踪)
        - refund_request / return_request / complaint -> aftersale (售后处理)
        - data_analysis -> analytics (数据分析)
        - unknown -> general (通用回复)
        """
        intent = state.get("intent", "unknown")

        routing_map = {
            IntentType.GENERAL_INQUIRY: "knowledge",
            IntentType.PRODUCT_INQUIRY: "knowledge",
            IntentType.ORDER_STATUS: "order",
            IntentType.ORDER_MODIFICATION: "order",
            IntentType.ORDER_CANCELLATION: "order",
            IntentType.LOGISTICS_TRACKING: "logistics",
            IntentType.REFUND_REQUEST: "aftersale",
            IntentType.RETURN_REQUEST: "aftersale",
            IntentType.COMPLAINT: "aftersale",
            IntentType.DATA_ANALYSIS: "analytics",
            IntentType.UNKNOWN: "general",
        }

        route = routing_map.get(intent, "general")
        logger.info(f"意图路由: {intent} -> {route}")
        return route

    # ==================== 节点实现 ====================

    def _translate_input_node(self, state: AgentState) -> Dict[str, Any]:
        """翻译输入节点"""
        logger.info(f"[翻译Agent] 处理用户输入: {state['user_input'][:50]}...")
        result = self.translator(state)
        logger.info(f"[翻译Agent] 检测语言: {result.get('detected_language', 'N/A')}")
        return result

    def _recognize_intent_node(self, state: AgentState) -> Dict[str, Any]:
        """意图识别节点"""
        logger.info(f"[意图识别Agent] 分析翻译后文本...")
        result = self.intent_agent(state)
        logger.info(f"[意图识别Agent] 识别意图: {result.get('intent', 'N/A')} (置信度: {result.get('intent_confidence', 0):.2f})")
        return result

    def _retrieve_knowledge_node(self, state: AgentState) -> Dict[str, Any]:
        """知识库检索节点"""
        logger.info(f"[知识库Agent] 检索相关知识...")
        result = self.knowledge_agent(state)
        logger.info(f"[知识库Agent] 检索到 {len(result.get('knowledge_results', []))} 条相关知识")
        return result

    def _process_order_node(self, state: AgentState) -> Dict[str, Any]:
        """订单处理节点"""
        logger.info(f"[订单处理Agent] 处理订单请求...")
        result = self.order_agent(state)
        logger.info(f"[订单处理Agent] 处理完成")
        return result

    def _track_logistics_node(self, state: AgentState) -> Dict[str, Any]:
        """物流跟踪节点"""
        logger.info(f"[物流跟踪Agent] 查询物流信息...")
        result = self.logistics_agent(state)
        logger.info(f"[物流跟踪Agent] 查询完成")
        return result

    def _process_aftersale_node(self, state: AgentState) -> Dict[str, Any]:
        """售后处理节点"""
        logger.info(f"[售后处理Agent] 处理售后请求...")
        result = self.aftersale_agent(state)
        logger.info(f"[售后处理Agent] 处理完成")
        return result

    def _analyze_data_node(self, state: AgentState) -> Dict[str, Any]:
        """数据分析节点（含长链推理）"""
        logger.info(f"[数据分析Agent] 启动长链推理分析...")
        result = self.analytics_agent(state)
        reasoning_steps = result.get("reasoning_chain", [])
        logger.info(f"[数据分析Agent] 长链推理完成，共 {len(reasoning_steps)} 步推理")
        return result

    def _generate_response_node(self, state: AgentState) -> Dict[str, Any]:
        """
        生成最终回复节点
        整合所有 Agent 的处理结果，生成统一的回复
        """
        logger.info(f"[回复生成] 整合 Agent 结果生成回复...")

        intent = state.get("intent", "unknown")
        agent_responses = state.get("agent_responses", [])
        knowledge_results = state.get("knowledge_results", [])
        order_result = state.get("order_result")
        shipment_data = state.get("shipment_data")
        aftersale_result = state.get("aftersale_result")
        analytics_result = state.get("analytics_result")
        insights = state.get("insights", [])

        response_parts = []

        # 根据意图组装回复
        if intent in [IntentType.GENERAL_INQUIRY, IntentType.PRODUCT_INQUIRY]:
            if knowledge_results:
                best_match = knowledge_results[0]
                answer = best_match.get("answer_en", best_match.get("answer_zh", ""))
                response_parts.append(f"📋 **知识库回复**:\n{answer}")
            else:
                response_parts.append("感谢您的咨询。我已记录您的问题，我们的专业团队将尽快为您解答。")

        elif intent in [IntentType.ORDER_STATUS, IntentType.ORDER_MODIFICATION, IntentType.ORDER_CANCELLATION]:
            if order_result:
                response_parts.append(f"📦 **订单处理结果**:\n{json.dumps(order_result, ensure_ascii=False, indent=2)}")
            else:
                response_parts.append("未能找到相关订单信息，请确认订单号是否正确。")

        elif intent == IntentType.LOGISTICS_TRACKING:
            if shipment_data:
                tracking = shipment_data.get("tracking_number", "N/A")
                status = shipment_data.get("status", "N/A")
                events = shipment_data.get("tracking_events", [])
                response_parts.append(f"🚚 **物流跟踪信息**:\n")
                response_parts.append(f"  追踪号: {tracking}")
                response_parts.append(f"  当前状态: {status}")
                response_parts.append(f"  最新动态:")
                for event in events[-3:]:
                    response_parts.append(f"    - [{event.get('timestamp', '')}] {event.get('description', '')}")

                if state.get("shipment_anomalies"):
                    response_parts.append(f"\n⚠️ **异常提醒**:")
                    for anomaly in state["shipment_anomalies"]:
                        response_parts.append(f"  - {anomaly}")
            else:
                response_parts.append("未能找到物流信息，请确认追踪号或订单号是否正确。")

        elif intent in [IntentType.REFUND_REQUEST, IntentType.RETURN_REQUEST, IntentType.COMPLAINT]:
            if aftersale_result:
                response_parts.append(f"🔄 **售后处理结果**:\n{json.dumps(aftersale_result, ensure_ascii=False, indent=2)}")
            else:
                response_parts.append("我们已收到您的请求，正在处理中。")

        elif intent == IntentType.DATA_ANALYSIS:
            if analytics_result:
                response_parts.append(f"📊 **数据分析报告**:\n")
                if analytics_result.get("summary"):
                    response_parts.append(f"\n**摘要**:\n{analytics_result['summary']}")
                if insights:
                    response_parts.append(f"\n**关键洞察**:")
                    for i, insight in enumerate(insights, 1):
                        response_parts.append(f"  {i}. {insight}")
                if state.get("reasoning_chain"):
                    response_parts.append(f"\n**推理过程** (共 {len(state['reasoning_chain'])} 步):")
                    for step in state["reasoning_chain"]:
                        response_parts.append(f"  - {step.get('step_name', '')}: {step.get('summary', '')}")
            else:
                response_parts.append("数据分析完成，请查看详细报告。")

        else:
            response_parts.append("感谢您的消息。请问还有什么可以帮助您的吗？")

        # 添加 Agent 响应记录
        full_response = "\n".join(response_parts)

        return {
            "agent_responses": [f"[回复生成] {datetime.now().isoformat()}: 生成最终回复"],
            "relevant_context": full_response,
            "current_step": "response_generated",
            "is_complete": False,
        }

    def _translate_output_node(self, state: AgentState) -> Dict[str, Any]:
        """翻译输出节点"""
        logger.info(f"[翻译Agent] 翻译回复到用户语言: {state.get('detected_language', 'en')}")

        response = state.get("relevant_context", "")
        detected_language = state.get("detected_language", "en")

        # 如果用户语言是英语或已经是内部语言，不需要翻译
        if detected_language in ["en", ""]:
            translated_output = response
        else:
            # 使用翻译 Agent 的反向翻译功能
            translated_output = self.translator.translate_back(response, detected_language)

        return {
            "translated_output": translated_output,
            "current_step": "completed",
            "is_complete": True,
        }

    # ==================== 公共接口 ====================

    def process(self, user_input: str, customer_id: Optional[str] = None) -> Dict[str, Any]:
        """
        处理用户输入的主入口

        Args:
            user_input: 用户输入文本
            customer_id: 客户 ID（可选）

        Returns:
            处理结果字典，包含：
            - response: 最终回复
            - intent: 识别的意图
            - language: 检测的语言
            - agents_used: 使用的 Agent 列表
            - reasoning_chain: 推理链（如有）
            - execution_time: 执行时间
        """
        start_time = datetime.now()
        logger.info(f"=" * 60)
        logger.info(f"开始处理用户请求: {user_input[:80]}...")
        logger.info(f"=" * 60)

        # 创建初始状态
        initial_state = create_initial_state(
            user_input=user_input,
            customer_id=customer_id,
        )

        try:
            # 执行工作流
            final_state = self.graph.invoke(initial_state)

            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()

            result = {
                "response": final_state.get("translated_output", final_state.get("relevant_context", "")),
                "intent": final_state.get("intent", "unknown"),
                "language": final_state.get("detected_language", "unknown"),
                "confidence": final_state.get("intent_confidence", 0.0),
                "agents_used": list(set(
                    resp.split(":")[0].strip().replace("[", "").replace("]", "")
                    for resp in final_state.get("agent_responses", [])
                    if ":" in resp
                )),
                "reasoning_chain": final_state.get("reasoning_chain", []),
                "entities": final_state.get("entities", {}),
                "execution_time": round(execution_time, 3),
                "status": "success",
            }

            logger.info(f"请求处理完成，耗时 {execution_time:.3f}s")
            logger.info(f"识别意图: {result['intent']}, 语言: {result['language']}")
            return result

        except Exception as e:
            logger.error(f"工作流执行异常: {e}", exc_info=True)
            return {
                "response": f"抱歉，处理您的请求时出现错误：{str(e)}。请稍后重试。",
                "intent": "error",
                "language": "unknown",
                "confidence": 0.0,
                "agents_used": [],
                "reasoning_chain": [],
                "entities": {},
                "execution_time": 0.0,
                "status": "error",
                "error": str(e),
            }

    def get_workflow_visualization(self) -> str:
        """
        获取工作流可视化描述

        Returns:
            工作流的文本描述
        """
        return """
╔══════════════════════════════════════════════════════════════╗
║     跨境电商全链路智能运营 Agent 工作流架构                    ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  ┌─────────────┐                                             ║
║  │  用户输入    │                                             ║
║  └──────┬──────┘                                             ║
║         ▼                                                    ║
║  ┌─────────────────┐                                         ║
║  │ 🌐 翻译 Agent    │  检测语言 → 翻译为英文                   ║
║  │ (Translator)     │  支持15种语言                           ║
║  └──────┬──────────┘                                         ║
║         ▼                                                    ║
║  ┌─────────────────┐                                         ║
║  │ 🎯 意图识别 Agent │  识别意图 + 提取实体                    ║
║  │ (Intent)         │  10种意图类型                           ║
║  └──────┬──────────┘                                         ║
║         ▼                                                    ║
║  ┌──────────────────────────────────────────┐                ║
║  │          条件路由 (Conditional Router)     │                ║
║  └──┬─────┬─────┬─────┬─────┬─────┬─────────┘                ║
║     ▼     ▼     ▼     ▼     ▼     ▼                          ║
║  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐                  ║
║  │知识│ │订单│ │物流│ │售后│ │分析│ │通用│                  ║
║  │库  │ │处理│ │跟踪│ │处理│ │    │ │回复│                  ║
║  └─┬──┘ └─┬──┘ └─┬──┘ └─┬──┘ └─┬──┘ └─┬──┘                  ║
║    └──────┴──────┴──────┴──────┴──────┘                       ║
║                    ▼                                          ║
║         ┌─────────────────┐                                   ║
║         │ 📝 回复生成      │  整合所有Agent结果                  ║
║         │ (Response Gen)  │                                   ║
║         └──────┬──────────┘                                   ║
║                ▼                                              ║
║         ┌─────────────────┐                                   ║
║         │ 🌐 翻译输出      │  翻译回用户语言                     ║
║         │ (Translator)    │                                   ║
║         └──────┬──────────┘                                   ║
║                ▼                                              ║
║         ┌─────────────────┐                                   ║
║         │  最终回复输出     │                                   ║
║         └─────────────────┘                                   ║
║                                                              ║
║  ─────────────────────────────────────────                    ║
║  📊 数据分析 Agent 内部长链推理流程:                            ║
║                                                              ║
║  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌────────┐  ║
║  │ 步骤1:    │ →  │ 步骤2:    │ →  │ 步骤3:    │ →  │ 步骤4: │  ║
║  │ 数据收集  │    │ 模式分析  │    │ 根因分析  │    │ 洞察生成│  ║
║  │ 指标识别  │    │ 趋势发现  │    │ 原因推断  │    │ 建议输出│  ║
║  └──────────┘    └──────────┘    └──────────┘    └────────┘  ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""

    def get_agent_info(self) -> List[Dict[str, str]]:
        """获取所有 Agent 的信息"""
        return [
            {"name": "多语言翻译 Agent", "type": "TranslatorAgent", "description": "支持15种语言的实时互译，保留专业术语准确性"},
            {"name": "意图识别 Agent", "type": "IntentRecognitionAgent", "description": "精准识别用户咨询、下单、物流查询、售后退款等意图"},
            {"name": "知识库检索 Agent", "type": "KnowledgeRetrievalAgent", "description": "检索产品信息、物流政策、售后规则等知识库内容"},
            {"name": "订单处理 Agent", "type": "OrderProcessingAgent", "description": "自动处理订单修改、地址变更、取消订单等请求"},
            {"name": "物流跟踪 Agent", "type": "LogisticsTrackingAgent", "description": "实时跟踪物流状态，主动推送异常信息给用户"},
            {"name": "售后处理 Agent", "type": "AfterSaleProcessingAgent", "description": "自动审核退款申请，处理退换货流程"},
            {"name": "数据分析 Agent", "type": "DataAnalyticsAgent", "description": "通过长链推理分析用户行为和销售数据，生成选品建议和营销方案"},
        ]
