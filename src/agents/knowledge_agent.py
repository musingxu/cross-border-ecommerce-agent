"""
知识库检索 Agent

负责根据用户查询从知识库中检索相关文章和信息，
支持分类过滤和相关性评分，为其他Agent提供上下文支持。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class KnowledgeRetrievalAgent:
    """知识库检索 Agent

    该Agent负责以下功能：
    1. 根据用户查询从知识库中搜索相关文章
    2. 支持按分类过滤检索结果
    3. 计算并返回相关性评分
    4. 格式化检索结果供其他Agent使用
    5. 为后续处理提供上下文信息

    知识库分类：
    - product: 产品相关（规格、功能、使用说明等）
    - order: 订单相关（下单流程、修改规则等）
    - logistics: 物流相关（配送范围、时效、费用等）
    - payment: 支付相关（支付方式、汇率、手续费等）
    - aftersale: 售后相关（退换货政策、保修条款等）
    - policy: 平台政策（用户协议、隐私政策等）
    """

    # 意图到知识库分类的映射
    INTENT_TO_CATEGORY = {
        IntentType.GENERAL_INQUIRY: None,           # 搜索所有分类
        IntentType.PRODUCT_INQUIRY: "product",       # 产品分类
        IntentType.ORDER_STATUS: "order",            # 订单分类
        IntentType.ORDER_MODIFICATION: "order",      # 订单分类
        IntentType.ORDER_CANCELLATION: "order",      # 订单分类
        IntentType.LOGISTICS_TRACKING: "logistics",  # 物流分类
        IntentType.REFUND_REQUEST: "aftersale",      # 售后分类
        IntentType.RETURN_REQUEST: "aftersale",      # 售后分类
        IntentType.COMPLAINT: "aftersale",           # 售后分类
        IntentType.DATA_ANALYSIS: None,              # 不需要知识库
    }

    # 分类中文名称映射
    CATEGORY_NAMES = {
        "product": "产品",
        "order": "订单",
        "logistics": "物流",
        "payment": "支付",
        "aftersale": "售后",
        "policy": "平台政策",
    }

    # 查询扩展关键词（用于增强检索效果）
    QUERY_EXPANSION = {
        "product": ["规格", "参数", "功能", "使用方法", "说明书", "材质", "尺寸", "颜色"],
        "order": ["下单", "订单状态", "修改订单", "取消订单", "订单查询", "订单详情"],
        "logistics": ["配送", "快递", "运费", "到货时间", "物流查询", "国际物流", "清关"],
        "payment": ["支付方式", "汇率", "手续费", "退款", "发票", "账单"],
        "aftersale": ["退货", "换货", "退款政策", "保修", "投诉", "售后", "质量"],
        "policy": ["协议", "条款", "隐私", "规则", "政策"],
    }

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化知识库检索Agent

        Args:
            llm_service: 大语言模型服务实例，用于查询改写和结果摘要
            data_service: 数据服务实例，用于访问知识库数据
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("KnowledgeRetrievalAgent")
        self.logger.info("知识库检索Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行知识库检索处理

        作为LangGraph节点，接收当前状态，执行知识库检索，返回状态更新。

        处理流程：
        1. 获取翻译后的用户查询
        2. 根据意图确定搜索分类
        3. 扩展查询关键词
        4. 调用DataService搜索知识库
        5. 格式化检索结果
        6. 生成知识库上下文供后续Agent使用

        Args:
            state: 当前Agent状态

        Returns:
            包含知识库检索结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行知识库检索")
        self.logger.info("=" * 50)

        # 获取翻译后的用户输入
        translated_input = state.get("translated_input", "")
        if not translated_input:
            translated_input = state.get("user_input", "")

        intent = state.get("intent", IntentType.GENERAL_INQUIRY)
        entities = state.get("entities", {})

        self.logger.info(f"检索查询: {translated_input}")
        self.logger.info(f"当前意图: {intent.value if hasattr(intent, 'value') else intent}")

        # 第一步：确定搜索分类
        category = self.INTENT_TO_CATEGORY.get(intent)
        if category:
            self.logger.info(f"根据意图确定搜索分类: {category} ({self.CATEGORY_NAMES.get(category, category)})")
        else:
            self.logger.info("未指定特定分类，将搜索所有分类")

        # 第二步：构建增强查询
        enhanced_query = self._build_enhanced_query(translated_input, category, entities)
        self.logger.info(f"增强查询: {enhanced_query}")

        # 第三步：搜索知识库
        search_results = self._search_knowledge(enhanced_query, category)
        self.logger.info(f"检索到 {len(search_results)} 条相关结果")

        # 第四步：格式化检索结果
        formatted_results = self._format_results(search_results)

        # 第五步：生成知识库上下文
        knowledge_context = self._build_knowledge_context(search_results, intent)

        # 构建状态更新
        updates = {
            "knowledge_results": search_results,
            "knowledge_context": knowledge_context,
            "current_agent": "knowledge_retrieval",
        }

        self.logger.info("知识库检索完成")
        return updates

    def _build_enhanced_query(self, query: str, category: Optional[str],
                               entities: Dict[str, Any]) -> str:
        """构建增强查询

        通过添加分类相关的扩展关键词来增强原始查询，提高检索召回率。

        Args:
            query: 原始用户查询
            category: 知识库分类
            entities: 已提取的实体信息

        Returns:
            增强后的查询字符串
        """
        enhanced_parts = [query]

        # 添加分类相关的扩展关键词
        if category and category in self.QUERY_EXPANSION:
            expansion_keywords = self.QUERY_EXPANSION[category]
            # 选择与原始查询最相关的扩展词（简单的前缀匹配）
            query_lower = query.lower()
            relevant_expansions = [
                kw for kw in expansion_keywords
                if any(word in query_lower for word in query_lower.split() if len(word) > 2)
            ]
            if relevant_expansions:
                enhanced_parts.extend(relevant_expansions[:3])  # 最多添加3个扩展词

        # 添加实体信息到查询中
        if "product_id" in entities:
            enhanced_parts.append(str(entities["product_id"]))
        if "order_id" in entities:
            enhanced_parts.append(str(entities["order_id"]))

        return " ".join(enhanced_parts)

    def _search_knowledge(self, query: str, category: Optional[str]) -> List[Dict[str, Any]]:
        """搜索知识库

        调用DataService的search_knowledge方法进行知识库检索。
        如果DataService不可用，返回模拟数据。

        Args:
            query: 搜索查询
            category: 知识库分类过滤

        Returns:
            检索结果列表，每条结果包含标题、内容、分类和相关性评分
        """
        # 尝试使用DataService进行检索
        if self.data_service:
            try:
                results = self.data_service.search_knowledge(query, category=category)
                if results:
                    self.logger.info(f"通过DataService检索到 {len(results)} 条结果")
                    return results
            except Exception as e:
                self.logger.warning(f"DataService检索失败: {e}")

        # 返回模拟检索结果（演示模式）
        self.logger.info("使用模拟知识库数据")
        return self._get_mock_knowledge_results(query, category)

    def _get_mock_knowledge_results(self, query: str,
                                      category: Optional[str]) -> List[Dict[str, Any]]:
        """获取模拟知识库检索结果（演示模式）

        根据查询内容和分类返回预设的模拟知识库文章。

        Args:
            query: 搜索查询
            category: 知识库分类

        Returns:
            模拟的检索结果列表
        """
        query_lower = query.lower()
        results = []

        # 根据查询内容匹配模拟文章
        mock_articles = [
            {
                "id": "KB001",
                "title": "跨境物流配送时效说明",
                "content": "标准国际配送时效为7-15个工作日，加急配送为3-5个工作日。配送费用根据目的地和包裹重量计算。偏远地区可能需要额外1-3个工作日。",
                "category": "logistics",
                "relevance_score": 0.92,
                "tags": ["物流", "配送", "时效"],
            },
            {
                "id": "KB002",
                "title": "退换货政策",
                "content": "自收到商品之日起30天内可申请退换货。商品需保持原包装完好，不影响二次销售。定制商品、内衣等特殊商品不支持退货。退货运费由买家承担，如商品存在质量问题则由卖家承担。",
                "category": "aftersale",
                "relevance_score": 0.88,
                "tags": ["退货", "换货", "政策"],
            },
            {
                "id": "KB003",
                "title": "退款流程说明",
                "content": "退款申请提交后，系统将在1-3个工作日内审核。审核通过后，退款将在5-10个工作日内原路返回。退款金额不超过50美元的申请可自动审批通过。超过50美元的退款需要人工审核。",
                "category": "aftersale",
                "relevance_score": 0.85,
                "tags": ["退款", "流程", "审核"],
            },
            {
                "id": "KB004",
                "title": "订单修改规则",
                "content": "订单在发货前可以修改收货地址和联系方式。已发货的订单无法修改地址，但可以联系物流公司进行拦截或转寄。订单取消请在发货前操作，已发货订单需走退货流程。",
                "category": "order",
                "relevance_score": 0.83,
                "tags": ["订单", "修改", "规则"],
            },
            {
                "id": "KB005",
                "title": "国际支付方式说明",
                "content": "支持Visa、Mastercard、PayPal、Alipay等国际主流支付方式。支付时将按实时汇率转换为美元结算。部分银行可能收取跨境支付手续费，具体请咨询发卡行。",
                "category": "payment",
                "relevance_score": 0.80,
                "tags": ["支付", "汇率", "手续费"],
            },
            {
                "id": "KB006",
                "title": "产品保修条款",
                "content": "电子产品享受12个月保修期，自购买日期起计算。保修范围包括非人为因素导致的质量问题。保修期内免费维修或更换，运费由平台承担。人为损坏不在保修范围内。",
                "category": "product",
                "relevance_score": 0.78,
                "tags": ["保修", "产品", "维修"],
            },
            {
                "id": "KB007",
                "title": "海关清关须知",
                "content": "跨境商品可能需要缴纳关税，具体税率根据目的地国家规定。部分国家设有免税额度，如美国个人进口免税额度为800美元。清关时间通常为1-3个工作日，节假日可能延长。",
                "category": "logistics",
                "relevance_score": 0.75,
                "tags": ["海关", "清关", "关税"],
            },
            {
                "id": "KB008",
                "title": "常见问题解答",
                "content": "Q: 如何查看订单状态？A: 登录账户后在'我的订单'中查看。Q: 商品与描述不符怎么办？A: 可在收到商品后30天内申请退货。Q: 如何联系客服？A: 通过在线聊天、邮件或电话联系我们。",
                "category": "policy",
                "relevance_score": 0.70,
                "tags": ["常见问题", "FAQ", "客服"],
            },
        ]

        # 根据查询关键词和分类过滤结果
        for article in mock_articles:
            # 如果指定了分类，只返回对应分类的文章
            if category and article["category"] != category:
                continue

            # 计算简单的文本相关性
            title_relevant = any(
                word in article["title"].lower()
                for word in query_lower.split() if len(word) > 2
            )
            content_relevant = any(
                word in article["content"].lower()
                for word in query_lower.split() if len(word) > 2
            )
            tag_relevant = any(
                word in " ".join(article["tags"]).lower()
                for word in query_lower.split() if len(word) > 2
            )

            if title_relevant or content_relevant or tag_relevant:
                # 根据匹配程度调整相关性评分
                score = article["relevance_score"]
                if title_relevant:
                    score = min(score + 0.05, 1.0)
                results.append(article)

        # 如果没有匹配结果，返回默认的前3条
        if not results:
            results = mock_articles[:3]
            self.logger.info("未找到高度相关的知识库文章，返回默认推荐")

        # 按相关性评分排序
        results.sort(key=lambda x: x["relevance_score"], reverse=True)

        return results[:5]  # 最多返回5条结果

    def _format_results(self, results: List[Dict[str, Any]]) -> str:
        """格式化检索结果为可读文本

        将检索结果格式化为结构化的文本，便于展示和后续处理。

        Args:
            results: 检索结果列表

        Returns:
            格式化后的结果文本
        """
        if not results:
            return "未找到相关的知识库文章。"

        formatted_lines = []
        formatted_lines.append(f"为您找到 {len(results)} 条相关知识库文章：\n")

        for idx, result in enumerate(results, 1):
            category_name = self.CATEGORY_NAMES.get(
                result.get("category", ""), result.get("category", "未分类")
            )
            relevance = result.get("relevance_score", 0)
            formatted_lines.append(
                f"{idx}. 【{category_name}】{result.get('title', '无标题')} "
                f"(相关度: {relevance:.0%})"
            )
            content = result.get("content", "")
            if len(content) > 150:
                content = content[:150] + "..."
            formatted_lines.append(f"   {content}")
            formatted_lines.append("")

        return "\n".join(formatted_lines)

    def _build_knowledge_context(self, results: List[Dict[str, Any]],
                                  intent: Any) -> str:
        """构建知识库上下文

        将检索结果整合为上下文字符串，供其他Agent（如响应生成Agent）使用。

        Args:
            results: 检索结果列表
            intent: 当前意图类型

        Returns:
            知识库上下文字符串
        """
        if not results:
            return ""

        context_parts = ["【知识库参考信息】"]

        for result in results:
            context_parts.append(f"- {result.get('title', '')}: {result.get('content', '')}")

        return "\n".join(context_parts)
