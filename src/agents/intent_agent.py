"""
意图识别 Agent

负责从用户翻译后的文本中识别意图类型，提取关键实体信息，
并返回意图分类结果和置信度评分。支持基于关键词的演示模式。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class IntentRecognitionAgent:
    """意图识别 Agent

    该Agent负责以下功能：
    1. 从翻译后的用户文本中识别意图类型
    2. 提取关键实体信息（订单号、追踪号、产品ID、金额、邮箱等）
    3. 计算意图识别的置信度评分
    4. 将识别结果映射到后续工作流步骤

    支持的意图类型：
    - general_inquiry: 一般咨询
    - product_inquiry: 产品咨询
    - order_status: 订单状态查询
    - order_modification: 订单修改
    - order_cancellation: 订单取消
    - logistics_tracking: 物流追踪
    - refund_request: 退款申请
    - return_request: 退货申请
    - complaint: 投诉
    - data_analysis: 数据分析
    """

    # 意图关键词映射表
    INTENT_KEYWORDS = {
        IntentType.GENERAL_INQUIRY: [
            "hello", "hi", "help", "how", "what", "contact", "support",
            "information", "guide", "faq", "question", "assist"
        ],
        IntentType.PRODUCT_INQUIRY: [
            "product", "item", "detail", "specification", "size", "color",
            "material", "stock", "availability", "price", "catalog",
            "description", "feature", "review", "rating"
        ],
        IntentType.ORDER_STATUS: [
            "order status", "where is my order", "order progress",
            "order detail", "check order", "my order", "order info",
            "order information", "order lookup", "find order"
        ],
        IntentType.ORDER_MODIFICATION: [
            "change address", "modify order", "update order", "edit order",
            "change shipping", "update address", "modify shipping",
            "change delivery", "update delivery"
        ],
        IntentType.ORDER_CANCELLATION: [
            "cancel order", "cancellation", "stop order", "abort order",
            "i want to cancel", "please cancel", "cancel my"
        ],
        IntentType.LOGISTICS_TRACKING: [
            "tracking", "track", "shipment", "delivery", "shipping status",
            "where is my package", "track my order", "delivery status",
            "shipping update", "parcel", "package status", "courier"
        ],
        IntentType.REFUND_REQUEST: [
            "refund", "money back", "get refund", "refund request",
            "partial refund", "full refund", "refund amount", "chargeback"
        ],
        IntentType.RETURN_REQUEST: [
            "return", "return item", "send back", "return product",
            "return goods", "exchange", "return policy", "return label",
            "return request"
        ],
        IntentType.COMPLAINT: [
            "complaint", "complain", "bad service", "terrible", "awful",
            "unacceptable", "disappointed", "angry", "frustrated",
            "poor quality", "damaged", "broken", "wrong item",
            "not received", "missing", "defective"
        ],
        IntentType.DATA_ANALYSIS: [
            "analysis", "analytics", "report", "statistics", "data",
            "sales data", "revenue", "trend", "performance", "metric",
            "dashboard", "chart", "graph", "summary", "insight"
        ],
    }

    # 实体提取的正则表达式模式
    ENTITY_PATTERNS = {
        "order_id": re.compile(r'\b(ORD-\d{8}-\d{3})\b'),
        "tracking_number": re.compile(r'\b(TRK[A-Z0-9]{10,})\b'),
        "product_id": re.compile(r'\b(PID-\d{6})\b'),
        "amount": re.compile(r'\$\s*(\d+\.?\d*)'),
        "email": re.compile(r'\b([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})\b', re.IGNORECASE),
        "phone": re.compile(r'\b(\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9})\b'),
        "date": re.compile(r'\b(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b'),
    }

    # 意图到工作流步骤的映射
    INTENT_TO_WORKFLOW = {
        IntentType.GENERAL_INQUIRY: "knowledge_retrieval",
        IntentType.PRODUCT_INQUIRY: "knowledge_retrieval",
        IntentType.ORDER_STATUS: "order_processing",
        IntentType.ORDER_MODIFICATION: "order_processing",
        IntentType.ORDER_CANCELLATION: "order_processing",
        IntentType.LOGISTICS_TRACKING: "logistics_tracking",
        IntentType.REFUND_REQUEST: "aftersale_processing",
        IntentType.RETURN_REQUEST: "aftersale_processing",
        IntentType.COMPLAINT: "aftersale_processing",
        IntentType.DATA_ANALYSIS: "data_analytics",
    }

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化意图识别Agent

        Args:
            llm_service: 大语言模型服务实例，用于高级意图识别
            data_service: 数据服务实例，用于获取历史数据辅助识别
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("IntentRecognitionAgent")
        self.logger.info("意图识别Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行意图识别处理

        作为LangGraph节点，接收当前状态，执行意图识别，返回状态更新。

        处理流程：
        1. 获取翻译后的用户输入
        2. 提取文本中的实体信息
        3. 识别用户意图类型
        4. 计算置信度评分
        5. 确定后续工作流步骤

        Args:
            state: 当前Agent状态

        Returns:
            包含意图识别结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行意图识别")
        self.logger.info("=" * 50)

        # 获取翻译后的用户输入
        translated_input = state.get("translated_input", "")
        if not translated_input:
            translated_input = state.get("user_input", "")

        self.logger.info(f"待分析文本: {translated_input}")

        # 第一步：提取实体信息
        entities = self._extract_entities(translated_input)
        self.logger.info(f"提取到的实体信息: {json.dumps(entities, ensure_ascii=False)}")

        # 第二步：识别意图
        intent, confidence = self._recognize_intent(translated_input, entities)
        self.logger.info(f"识别到的意图: {intent.value}, 置信度: {confidence:.2f}")

        # 第三步：确定后续工作流步骤
        next_step = self.INTENT_TO_WORKFLOW.get(intent, "knowledge_retrieval")
        self.logger.info(f"后续工作流步骤: {next_step}")

        # 构建状态更新
        updates = {
            "intent": intent,
            "intent_confidence": confidence,
            "entities": entities,
            "next_step": next_step,
            "current_agent": "intent_recognition",
        }

        self.logger.info("意图识别完成")
        return updates

    def _extract_entities(self, text: str) -> Dict[str, Any]:
        """从文本中提取实体信息

        使用正则表达式匹配提取订单号、追踪号、产品ID、金额、邮箱等实体。

        Args:
            text: 待提取实体的文本

        Returns:
            包含所有提取到的实体的字典
        """
        entities = {}

        for entity_name, pattern in self.ENTITY_PATTERNS.items():
            matches = pattern.findall(text)
            if matches:
                # 对于金额，取第一个匹配值并转换为浮点数
                if entity_name == "amount":
                    try:
                        entities[entity_name] = float(matches[0])
                    except (ValueError, IndexError):
                        entities[entity_name] = matches[0]
                else:
                    # 对于其他实体，取第一个匹配值
                    entities[entity_name] = matches[0]
                self.logger.debug(f"提取到实体 {entity_name}: {entities[entity_name]}")

        return entities

    def _recognize_intent(self, text: str, entities: Dict[str, Any]) -> tuple:
        """识别用户意图

        优先使用LLM服务进行意图识别，若无API密钥则使用基于关键词的匹配方式。

        Args:
            text: 翻译后的用户文本
            entities: 已提取的实体信息

        Returns:
            元组 (意图类型, 置信度评分)
        """
        # 尝试使用LLM服务进行意图识别
        if self.llm_service and hasattr(self.llm_service, 'is_available') and self.llm_service.is_available():
            try:
                return self._llm_recognize_intent(text, entities)
            except Exception as e:
                self.logger.warning(f"LLM意图识别失败，回退到关键词匹配: {e}")

        # 使用关键词匹配进行意图识别（演示模式）
        return self._keyword_recognize_intent(text, entities)

    def _keyword_recognize_intent(self, text: str, entities: Dict[str, Any]) -> tuple:
        """基于关键词匹配的意图识别（演示模式）

        通过统计文本中各意图关键词的出现频率来确定意图类型。
        同时结合已提取的实体信息进行辅助判断。

        Args:
            text: 翻译后的用户文本
            entities: 已提取的实体信息

        Returns:
            元组 (意图类型, 置信度评分)
        """
        text_lower = text.lower()
        intent_scores = {}

        # 计算每个意图的关键词匹配得分
        for intent_type, keywords in self.INTENT_KEYWORDS.items():
            score = 0
            matched_keywords = []
            for keyword in keywords:
                if keyword in text_lower:
                    # 根据关键词长度加权，更长的关键词权重更高
                    weight = len(keyword.split())
                    score += weight
                    matched_keywords.append(keyword)
            if score > 0:
                intent_scores[intent_type] = {
                    "score": score,
                    "matched_keywords": matched_keywords
                }

        # 基于实体信息进行意图增强判断
        if "order_id" in entities:
            # 如果包含订单号，增强订单相关意图的得分
            for order_intent in [IntentType.ORDER_STATUS, IntentType.ORDER_MODIFICATION,
                                  IntentType.ORDER_CANCELLATION]:
                if order_intent in intent_scores:
                    intent_scores[order_intent]["score"] += 3
                else:
                    intent_scores[order_intent] = {"score": 3, "matched_keywords": []}

        if "tracking_number" in entities:
            # 如果包含追踪号，增强物流追踪意图的得分
            if IntentType.LOGISTICS_TRACKING in intent_scores:
                intent_scores[IntentType.LOGISTICS_TRACKING]["score"] += 5
            else:
                intent_scores[IntentType.LOGISTICS_TRACKING] = {"score": 5, "matched_keywords": []}

        if "amount" in entities:
            # 如果包含金额，增强退款相关意图的得分
            for refund_intent in [IntentType.REFUND_REQUEST, IntentType.RETURN_REQUEST]:
                if refund_intent in intent_scores:
                    intent_scores[refund_intent]["score"] += 2
                else:
                    intent_scores[refund_intent] = {"score": 2, "matched_keywords": []}

        # 如果没有匹配到任何意图，默认为一般咨询
        if not intent_scores:
            self.logger.info("未匹配到任何意图关键词，默认为一般咨询")
            return (IntentType.GENERAL_INQUIRY, 0.3)

        # 选择得分最高的意图
        best_intent = max(intent_scores, key=lambda k: intent_scores[k]["score"])
        best_score = intent_scores[best_intent]["score"]

        # 计算置信度（归一化到0-1范围）
        total_score = sum(info["score"] for info in intent_scores.values())
        confidence = min(best_score / max(total_score * 0.6, 1), 1.0)

        # 如果最高分和次高分差距很小，降低置信度
        sorted_scores = sorted(intent_scores.values(), key=lambda x: x["score"], reverse=True)
        if len(sorted_scores) > 1:
            gap = sorted_scores[0]["score"] - sorted_scores[1]["score"]
            if gap < 2:
                confidence *= 0.7
                self.logger.debug(f"意图得分差距较小({gap})，降低置信度")

        self.logger.debug(f"意图得分详情: {json.dumps({k.value: v for k, v in intent_scores.items()}, ensure_ascii=False)}")

        return (best_intent, round(confidence, 2))

    def _llm_recognize_intent(self, text: str, entities: Dict[str, Any]) -> tuple:
        """使用LLM服务进行意图识别

        构建结构化提示词，让LLM分析用户意图并返回JSON格式的结果。

        Args:
            text: 翻译后的用户文本
            entities: 已提取的实体信息

        Returns:
            元组 (意图类型, 置信度评分)
        """
        self.logger.info("使用LLM服务进行意图识别")

        # 构建意图类型列表
        intent_list = "\n".join([f"- {intent.value}: {intent.name}" for intent in IntentType])

        prompt = (
            f"请分析以下用户消息的意图。\n\n"
            f"支持的意图类型：\n{intent_list}\n\n"
            f"已提取的实体信息：\n{json.dumps(entities, ensure_ascii=False)}\n\n"
            f"用户消息：{text}\n\n"
            f"请以JSON格式返回结果，包含以下字段：\n"
            f"- intent: 意图类型（使用上述value值）\n"
            f"- confidence: 置信度（0到1之间的浮点数）\n"
            f"- reason: 判断理由\n\n"
            f"只返回JSON，不要包含其他内容。"
        )

        response = self.llm_service.chat(prompt)

        try:
            result = json.loads(response)
            intent = IntentType(result.get("intent", "general_inquiry"))
            confidence = float(result.get("confidence", 0.5))
            reason = result.get("reason", "")

            self.logger.info(f"LLM识别结果: intent={intent.value}, confidence={confidence}, reason={reason}")
            return (intent, min(max(confidence, 0.0), 1.0))
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            self.logger.warning(f"解析LLM响应失败: {e}")
            # 回退到关键词匹配
            return self._keyword_recognize_intent(text, entities)

    def _get_intent_description(self, intent: IntentType) -> str:
        """获取意图类型的中文描述

        Args:
            intent: 意图类型枚举

        Returns:
            意图的中文描述
        """
        descriptions = {
            IntentType.GENERAL_INQUIRY: "一般咨询",
            IntentType.PRODUCT_INQUIRY: "产品咨询",
            IntentType.ORDER_STATUS: "订单状态查询",
            IntentType.ORDER_MODIFICATION: "订单修改",
            IntentType.ORDER_CANCELLATION: "订单取消",
            IntentType.LOGISTICS_TRACKING: "物流追踪",
            IntentType.REFUND_REQUEST: "退款申请",
            IntentType.RETURN_REQUEST: "退货申请",
            IntentType.COMPLAINT: "投诉",
            IntentType.DATA_ANALYSIS: "数据分析",
        }
        return descriptions.get(intent, "未知意图")
