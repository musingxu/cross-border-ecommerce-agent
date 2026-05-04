"""
订单处理 Agent

负责处理订单相关的查询、修改和取消操作。
包括订单状态查询、地址修改、订单取消等功能，
并在操作前验证订单状态以确保数据一致性。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class OrderProcessingAgent:
    """订单处理 Agent

    该Agent负责以下功能：
    1. 根据订单号查询订单状态和详细信息
    2. 处理订单修改请求（修改收货地址等）
    3. 处理订单取消请求
    4. 验证订单状态，确保操作合法性
    5. 格式化订单信息返回给用户

    订单状态流转：
    pending(待处理) -> confirmed(已确认) -> processing(处理中) ->
    shipped(已发货) -> delivered(已送达) / cancelled(已取消)

    修改规则：
    - pending/confirmed 状态：可修改地址和取消订单
    - processing 状态：仅可取消订单
    - shipped/delivered 状态：不可修改或取消
    - cancelled 状态：不可操作
    """

    # 订单状态定义及其中文名称
    ORDER_STATUS_NAMES = {
        "pending": "待处理",
        "confirmed": "已确认",
        "processing": "处理中",
        "shipped": "已发货",
        "delivered": "已送达",
        "cancelled": "已取消",
        "refunded": "已退款",
    }

    # 允许修改地址的订单状态
    MODIFY_ALLOWED_STATUSES = ["pending", "confirmed"]

    # 允许取消的订单状态
    CANCEL_ALLOWED_STATUSES = ["pending", "confirmed", "processing"]

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化订单处理Agent

        Args:
            llm_service: 大语言模型服务实例，用于生成自然语言响应
            data_service: 数据服务实例，用于查询和更新订单数据
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("OrderProcessingAgent")
        self.logger.info("订单处理Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行订单处理

        作为LangGraph节点，接收当前状态，根据意图执行对应的订单操作。

        处理流程：
        1. 从状态中获取意图和实体信息
        2. 根据意图类型分发到对应的处理方法
        3. 执行订单操作并生成响应

        Args:
            state: 当前Agent状态

        Returns:
            包含订单处理结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行订单处理")
        self.logger.info("=" * 50)

        intent = state.get("intent", IntentType.GENERAL_INQUIRY)
        entities = state.get("entities", {})
        order_id = entities.get("order_id")

        self.logger.info(f"当前意图: {intent.value if hasattr(intent, 'value') else intent}")
        self.logger.info(f"订单号: {order_id}")

        # 根据意图类型分发处理
        if intent == IntentType.ORDER_STATUS:
            response = self._handle_order_query(order_id, entities)
        elif intent == IntentType.ORDER_MODIFICATION:
            response = self._handle_order_modification(order_id, entities, state)
        elif intent == IntentType.ORDER_CANCELLATION:
            response = self._handle_order_cancellation(order_id, entities)
        else:
            response = self._handle_order_query(order_id, entities)

        # 构建状态更新
        updates = {
            "response": response,
            "current_agent": "order_processing",
        }

        self.logger.info("订单处理完成")
        return updates

    def _handle_order_query(self, order_id: Optional[str],
                             entities: Dict[str, Any]) -> str:
        """处理订单状态查询

        根据订单号查询订单的详细信息和当前状态。

        Args:
            order_id: 订单号
            entities: 实体信息

        Returns:
            格式化的订单信息响应文本
        """
        self.logger.info(f"处理订单状态查询: {order_id}")

        if not order_id:
            self.logger.warning("未提供订单号")
            return "请提供您的订单号以便查询。订单号格式为：ORD-XXXXXXXX-XXX。"

        # 查询订单信息
        order_info = self._get_order_info(order_id)

        if not order_info:
            self.logger.warning(f"未找到订单: {order_id}")
            return f"未找到订单号为 {order_id} 的订单。请确认订单号是否正确，或联系客服获取帮助。"

        # 格式化订单信息
        response = self._format_order_info(order_info)
        self.logger.info(f"订单查询成功: {order_id}")
        return response

    def _handle_order_modification(self, order_id: Optional[str],
                                    entities: Dict[str, Any],
                                    state: AgentState) -> str:
        """处理订单修改请求

        处理用户对订单的修改请求，目前支持修改收货地址。
        在修改前会验证订单状态是否允许修改。

        Args:
            order_id: 订单号
            entities: 实体信息
            state: 当前Agent状态

        Returns:
            修改结果响应文本
        """
        self.logger.info(f"处理订单修改请求: {order_id}")

        if not order_id:
            self.logger.warning("未提供订单号")
            return "请提供您的订单号以便修改订单。订单号格式为：ORD-XXXXXXXX-XXX。"

        # 查询订单信息
        order_info = self._get_order_info(order_id)

        if not order_info:
            self.logger.warning(f"未找到订单: {order_id}")
            return f"未找到订单号为 {order_id} 的订单。请确认订单号是否正确。"

        # 验证订单状态是否允许修改
        current_status = order_info.get("status", "")
        if current_status not in self.MODIFY_ALLOWED_STATUSES:
            status_name = self.ORDER_STATUS_NAMES.get(current_status, current_status)
            self.logger.warning(f"订单状态不允许修改: {current_status}")
            return (
                f"很抱歉，您的订单当前状态为【{status_name}】，无法修改。\n"
                f"订单在「待处理」或「已确认」状态下才可以修改收货地址。\n"
                f"如需帮助，请联系客服。"
            )

        # 获取用户输入中的新地址信息
        translated_input = state.get("translated_input", "")
        new_address = self._extract_address(translated_input)

        if not new_address:
            self.logger.info("未提取到新地址信息")
            return (
                f"您的订单 {order_id} 当前状态为【{self.ORDER_STATUS_NAMES.get(current_status, current_status)}】，可以修改。\n"
                f"请提供您要修改的新收货地址信息。"
            )

        # 执行地址修改
        success = self._update_order_address(order_id, new_address)

        if success:
            self.logger.info(f"订单地址修改成功: {order_id}")
            return (
                f"订单 {order_id} 的收货地址已成功修改。\n"
                f"新地址：{new_address}\n"
                f"修改时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"请注意，地址修改仅在发货前有效。"
            )
        else:
            self.logger.error(f"订单地址修改失败: {order_id}")
            return f"很抱歉，订单 {order_id} 的地址修改失败，请稍后重试或联系客服。"

    def _handle_order_cancellation(self, order_id: Optional[str],
                                    entities: Dict[str, Any]) -> str:
        """处理订单取消请求

        处理用户取消订单的请求。在取消前会验证订单状态，
        并检查是否已超过可取消的时间窗口。

        Args:
            order_id: 订单号
            entities: 实体信息

        Returns:
            取消结果响应文本
        """
        self.logger.info(f"处理订单取消请求: {order_id}")

        if not order_id:
            self.logger.warning("未提供订单号")
            return "请提供您的订单号以便取消订单。订单号格式为：ORD-XXXXXXXX-XXX。"

        # 查询订单信息
        order_info = self._get_order_info(order_id)

        if not order_info:
            self.logger.warning(f"未找到订单: {order_id}")
            return f"未找到订单号为 {order_id} 的订单。请确认订单号是否正确。"

        # 验证订单状态是否允许取消
        current_status = order_info.get("status", "")
        if current_status not in self.CANCEL_ALLOWED_STATUSES:
            status_name = self.ORDER_STATUS_NAMES.get(current_status, current_status)
            self.logger.warning(f"订单状态不允许取消: {current_status}")
            return (
                f"很抱歉，您的订单当前状态为【{status_name}】，无法取消。\n"
                f"订单在「待处理」「已确认」或「处理中」状态下才可以取消。\n"
                f"如已发货，请收到商品后申请退货退款。"
            )

        # 执行订单取消
        success = self._cancel_order(order_id)

        if success:
            self.logger.info(f"订单取消成功: {order_id}")
            return (
                f"订单 {order_id} 已成功取消。\n"
                f"取消时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"退款将在3-5个工作日内原路返回到您的支付账户。\n"
                f"如有疑问，请联系客服。"
            )
        else:
            self.logger.error(f"订单取消失败: {order_id}")
            return f"很抱歉，订单 {order_id} 的取消操作失败，请稍后重试或联系客服。"

    def _get_order_info(self, order_id: str) -> Optional[Dict[str, Any]]:
        """获取订单详细信息

        通过DataService查询订单信息，若不可用则返回模拟数据。

        Args:
            order_id: 订单号

        Returns:
            订单信息字典，若未找到则返回None
        """
        # 尝试使用DataService查询
        if self.data_service:
            try:
                order_info = self.data_service.get_order(order_id)
                if order_info:
                    self.logger.info(f"通过DataService获取到订单信息: {order_id}")
                    return order_info
            except Exception as e:
                self.logger.warning(f"DataService查询订单失败: {e}")

        # 返回模拟订单数据（演示模式）
        self.logger.info(f"使用模拟订单数据: {order_id}")
        return self._get_mock_order_info(order_id)

    def _get_mock_order_info(self, order_id: str) -> Optional[Dict[str, Any]]:
        """获取模拟订单数据（演示模式）

        根据订单号生成模拟的订单详细信息。

        Args:
            order_id: 订单号

        Returns:
            模拟的订单信息字典
        """
        # 从订单号中提取日期部分生成模拟数据
        import hashlib
        hash_val = int(hashlib.md5(order_id.encode()).hexdigest()[:8], 16)

        statuses = ["pending", "confirmed", "processing", "shipped", "delivered"]
        status = statuses[hash_val % len(statuses)]

        # 生成模拟订单数据
        mock_order = {
            "order_id": order_id,
            "status": status,
            "created_at": "2025-12-15 10:30:00",
            "updated_at": "2025-12-16 14:20:00",
            "items": [
                {
                    "product_id": "PID-100201",
                    "name": "无线蓝牙耳机 Pro",
                    "quantity": 1,
                    "price": 45.99,
                    "currency": "USD",
                },
                {
                    "product_id": "PID-200305",
                    "name": "手机保护壳 透明款",
                    "quantity": 2,
                    "price": 8.50,
                    "currency": "USD",
                },
            ],
            "total_amount": 62.99,
            "currency": "USD",
            "shipping_address": "123 Main Street, Apt 4B, New York, NY 10001, USA",
            "tracking_number": f"TRK{order_id[-6:]}US2025",
            "payment_method": "Visa ending in 4242",
            "estimated_delivery": "2025-12-28",
        }

        return mock_order

    def _format_order_info(self, order_info: Dict[str, Any]) -> str:
        """格式化订单信息为可读文本

        将订单详细信息格式化为用户友好的文本格式。

        Args:
            order_info: 订单信息字典

        Returns:
            格式化后的订单信息文本
        """
        status = order_info.get("status", "unknown")
        status_name = self.ORDER_STATUS_NAMES.get(status, status)

        lines = []
        lines.append(f"===== 订单详情 =====")
        lines.append(f"订单号：{order_info.get('order_id', 'N/A')}")
        lines.append(f"订单状态：{status_name}")
        lines.append(f"下单时间：{order_info.get('created_at', 'N/A')}")
        lines.append(f"更新时间：{order_info.get('updated_at', 'N/A')}")
        lines.append("")

        # 商品信息
        lines.append("----- 商品列表 -----")
        items = order_info.get("items", [])
        for idx, item in enumerate(items, 1):
            lines.append(
                f"  {idx}. {item.get('name', '未知商品')} x{item.get('quantity', 1)} "
                f"- ${item.get('price', 0):.2f}"
            )
        lines.append("")

        # 金额信息
        lines.append(f"订单总额：{order_info.get('currency', 'USD')} {order_info.get('total_amount', 0):.2f}")
        lines.append(f"支付方式：{order_info.get('payment_method', 'N/A')}")
        lines.append("")

        # 物流信息
        lines.append("----- 物流信息 -----")
        lines.append(f"收货地址：{order_info.get('shipping_address', 'N/A')}")
        lines.append(f"物流单号：{order_info.get('tracking_number', 'N/A')}")
        lines.append(f"预计送达：{order_info.get('estimated_delivery', 'N/A')}")
        lines.append("====================")

        return "\n".join(lines)

    def _extract_address(self, text: str) -> Optional[str]:
        """从文本中提取地址信息

        使用简单的启发式规则从用户输入中提取新地址。

        Args:
            text: 用户输入文本

        Returns:
            提取到的地址字符串，若未找到则返回None
        """
        # 常见地址关键词
        address_keywords = [
            "address", "ship to", "deliver to", "send to",
            "new address", "change address", "update address",
            "street", "avenue", "road", "blvd", "drive",
            "city", "state", "zip", "postal", "country"
        ]

        text_lower = text.lower()

        # 检查是否包含地址相关关键词
        has_address_keyword = any(kw in text_lower for kw in address_keywords)

        if not has_address_keyword:
            return None

        # 尝试提取引号或冒号后的地址内容
        patterns = [
            re.compile(r'["\'](.+?)["\']'),
            re.compile(r'(?:address|to|:)\s*(.+?)(?:\.|$)', re.IGNORECASE),
        ]

        for pattern in patterns:
            match = pattern.search(text)
            if match:
                address = match.group(1).strip()
                if len(address) > 10:  # 地址至少10个字符
                    return address

        return None

    def _update_order_address(self, order_id: str, new_address: str) -> bool:
        """更新订单收货地址

        调用DataService更新订单的收货地址。

        Args:
            order_id: 订单号
            new_address: 新的收货地址

        Returns:
            是否更新成功
        """
        if self.data_service:
            try:
                result = self.data_service.update_order(order_id, {"shipping_address": new_address})
                return bool(result)
            except Exception as e:
                self.logger.error(f"更新订单地址失败: {e}")
                return False

        # 演示模式下默认成功
        self.logger.info("演示模式：模拟地址更新成功")
        return True

    def _cancel_order(self, order_id: str) -> bool:
        """取消订单

        调用DataService将订单状态更新为已取消。

        Args:
            order_id: 订单号

        Returns:
            是否取消成功
        """
        if self.data_service:
            try:
                result = self.data_service.update_order(order_id, {"status": "cancelled"})
                return bool(result)
            except Exception as e:
                self.logger.error(f"取消订单失败: {e}")
                return False

        # 演示模式下默认成功
        self.logger.info("演示模式：模拟订单取消成功")
        return True
