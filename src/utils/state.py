"""
状态定义模块
定义 Agent 工作流中使用的所有状态类型
"""

from typing import TypedDict, Optional, Any, Annotated
from operator import add
from enum import Enum
from datetime import datetime


class IntentType(str, Enum):
    """用户意图类型"""
    GENERAL_INQUIRY = "general_inquiry"          # 一般咨询
    PRODUCT_INQUIRY = "product_inquiry"          # 产品咨询
    ORDER_STATUS = "order_status"                # 订单状态查询
    ORDER_MODIFICATION = "order_modification"    # 订单修改
    ORDER_CANCELLATION = "order_cancellation"    # 取消订单
    LOGISTICS_TRACKING = "logistics_tracking"    # 物流跟踪
    REFUND_REQUEST = "refund_request"            # 退款申请
    RETURN_REQUEST = "return_request"            # 退货申请
    COMPLAINT = "complaint"                      # 投诉
    DATA_ANALYSIS = "data_analysis"              # 数据分析
    UNKNOWN = "unknown"                          # 未知意图


class AgentType(str, Enum):
    """Agent 类型"""
    TRANSLATOR = "translator"
    INTENT_RECOGNITION = "intent_recognition"
    KNOWLEDGE_RETRIEVAL = "knowledge_retrieval"
    ORDER_PROCESSING = "order_processing"
    LOGISTICS_TRACKING = "logistics_tracking"
    AFTER_SALE = "after_sale"
    DATA_ANALYTICS = "data_analytics"


class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class ShipmentStatus(str, Enum):
    """物流状态"""
    PENDING = "pending"
    PICKED_UP = "picked_up"
    IN_TRANSIT = "in_transit"
    CUSTOMS_CLEARANCE = "customs_clearance"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    EXCEPTION = "exception"
    RETURNED = "returned"


class RefundStatus(str, Enum):
    """退款状态"""
    REQUESTED = "requested"
    APPROVED = "approved"
    PROCESSING = "processing"
    COMPLETED = "completed"
    REJECTED = "rejected"


class AgentState(TypedDict):
    """
    Agent 工作流全局状态
    所有 Agent 共享此状态，通过 LangGraph 传递
    """
    # 用户输入
    user_input: str                              # 用户原始输入
    detected_language: str                       # 检测到的语言
    translated_input: str                        # 翻译后的输入（统一为英文）
    translated_output: str                       # 翻译后的输出（翻译回用户语言）

    # 意图识别
    intent: Optional[str]                        # 识别的意图类型
    intent_confidence: float                     # 意图识别置信度
    entities: dict                               # 提取的实体（订单号、产品ID等）

    # 知识库检索
    knowledge_results: list                      # 知识库检索结果
    relevant_context: str                        # 相关上下文信息

    # 订单处理
    order_data: Optional[dict]                   # 订单数据
    order_action: Optional[str]                  # 订单操作（修改/取消等）
    order_result: Optional[dict]                 # 订单处理结果

    # 物流跟踪
    shipment_data: Optional[dict]                # 物流数据
    tracking_events: list                        # 物流事件列表
    shipment_anomalies: list                     # 物流异常

    # 售后处理
    refund_data: Optional[dict]                  # 退款数据
    refund_status: Optional[str]                 # 退款状态
    aftersale_result: Optional[dict]             # 售后处理结果

    # 数据分析
    analytics_query: Optional[str]               # 分析查询
    analytics_result: Optional[dict]             # 分析结果
    insights: list                               # 洞察建议

    # 工作流控制
    active_agents: list                          # 活跃的 Agent 列表
    agent_responses: Annotated[list, add]        # 各 Agent 的响应（累加）
    reasoning_chain: Annotated[list, add]        # 长链推理过程（累加）
    current_step: str                            # 当前执行步骤
    next_step: Optional[str]                     # 下一步
    is_complete: bool                            # 是否完成
    error: Optional[str]                         # 错误信息

    # 元数据
    customer_id: Optional[str]                   # 客户 ID
    session_id: Optional[str]                    # 会话 ID
    timestamp: str                               # 时间戳
    current_agent: Optional[str]                 # 当前执行的 Agent


class ConversationState(TypedDict):
    """对话状态（用于多轮对话）"""
    session_id: str
    customer_id: Optional[str]
    language: str
    history: list                                # 对话历史
    current_state: AgentState
    created_at: str
    updated_at: str


def create_initial_state(
    user_input: str,
    customer_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> AgentState:
    """
    创建初始 Agent 状态

    Args:
        user_input: 用户输入文本
        customer_id: 客户 ID（可选）
        session_id: 会话 ID（可选）

    Returns:
        初始化的 AgentState
    """
    return AgentState(
        user_input=user_input,
        detected_language="",
        translated_input="",
        translated_output="",
        intent=None,
        intent_confidence=0.0,
        entities={},
        knowledge_results=[],
        relevant_context="",
        order_data=None,
        order_action=None,
        order_result=None,
        shipment_data=None,
        tracking_events=[],
        shipment_anomalies=[],
        refund_data=None,
        refund_status=None,
        aftersale_result=None,
        analytics_query=None,
        analytics_result=None,
        insights=[],
        active_agents=[],
        agent_responses=[],
        reasoning_chain=[],
        current_step="start",
        next_step="translate",
        is_complete=False,
        error=None,
        customer_id=customer_id,
        session_id=session_id or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}",
        timestamp=datetime.now().isoformat(),
        current_agent=None,
    )
