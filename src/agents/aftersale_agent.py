"""
售后处理 Agent

负责处理退款和退货申请，包括退款资格验证、自动审批、
人工审核升级等功能。确保售后流程规范、高效。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class AfterSaleProcessingAgent:
    """售后处理 Agent

    该Agent负责以下功能：
    1. 处理退款申请（验证资格、计算退款金额、执行退款）
    2. 处理退货申请（验证退货条件、生成退货标签）
    3. 自动审批小额退款（50美元以下）
    4. 大额退款升级人工审核
    5. 检查退货政策合规性
    6. 更新退款/退货状态

    退款规则：
    - 退款金额 <= $50：自动审批
    - 退款金额 > $50：升级人工审核
    - 退货窗口：收到商品后30天内
    - 订单状态要求：已送达或已完成的订单才能申请售后

    退货政策：
    - 商品需保持原包装完好
    - 不影响二次销售
    - 定制商品、内衣等特殊商品不支持退货
    - 质量问题由卖家承担运费
    """

    # 自动审批金额上限（美元）
    AUTO_APPROVAL_LIMIT = 50.0

    # 退货窗口天数
    RETURN_WINDOW_DAYS = 30

    # 不支持退货的商品类别
    NON_RETURNABLE_CATEGORIES = [
        "customized", "underwear", "swimwear", "personal_care",
        "digital", "consumable", "perishable"
    ]

    # 不支持退货的商品类别中文名称
    NON_RETURNABLE_CATEGORY_NAMES = {
        "customized": "定制商品",
        "underwear": "内衣",
        "swimwear": "泳装",
        "personal_care": "个人护理用品",
        "digital": "数字商品",
        "consumable": "消耗品",
        "perishable": "易腐商品",
    }

    # 退款状态定义
    REFUND_STATUS_NAMES = {
        "pending": "待审核",
        "auto_approved": "自动审批通过",
        "manual_review": "人工审核中",
        "approved": "已审批",
        "processing": "退款处理中",
        "completed": "退款完成",
        "rejected": "已拒绝",
    }

    # 退货状态定义
    RETURN_STATUS_NAMES = {
        "pending": "待审核",
        "approved": "已审批",
        "waiting_for_return": "等待退货",
        "received": "已收到退货",
        "inspecting": "质检中",
        "completed": "退货完成",
        "rejected": "已拒绝",
    }

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化售后处理Agent

        Args:
            llm_service: 大语言模型服务实例，用于生成自然语言响应
            data_service: 数据服务实例，用于查询和更新售后数据
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("AfterSaleProcessingAgent")
        self.logger.info("售后处理Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行售后处理

        作为LangGraph节点，接收当前状态，根据意图执行对应的售后操作。

        处理流程：
        1. 从状态中获取意图和实体信息
        2. 根据意图类型分发到退款或退货处理
        3. 验证售后资格
        4. 执行售后操作并生成响应

        Args:
            state: 当前Agent状态

        Returns:
            包含售后处理结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行售后处理")
        self.logger.info("=" * 50)

        intent = state.get("intent", IntentType.GENERAL_INQUIRY)
        entities = state.get("entities", {})
        order_id = entities.get("order_id")
        amount = entities.get("amount")

        self.logger.info(f"当前意图: {intent.value if hasattr(intent, 'value') else intent}")
        self.logger.info(f"订单号: {order_id}")
        self.logger.info(f"退款金额: {amount}")

        # 根据意图类型分发处理
        if intent == IntentType.REFUND_REQUEST:
            response = self._handle_refund_request(order_id, amount, entities, state)
        elif intent == IntentType.RETURN_REQUEST:
            response = self._handle_return_request(order_id, entities, state)
        elif intent == IntentType.COMPLAINT:
            response = self._handle_complaint(order_id, entities, state)
        else:
            response = self._handle_aftersale_inquiry(order_id, entities)

        # 构建状态更新
        updates = {
            "response": response,
            "current_agent": "aftersale_processing",
        }

        self.logger.info("售后处理完成")
        return updates

    def _handle_refund_request(self, order_id: Optional[str], amount: Optional[float],
                                entities: Dict[str, Any], state: AgentState) -> str:
        """处理退款申请

        完整的退款处理流程：
        1. 验证订单信息
        2. 检查退款资格（订单状态、退货窗口）
        3. 根据金额决定自动审批或人工审核
        4. 执行退款操作

        Args:
            order_id: 订单号
            amount: 退款金额
            entities: 实体信息
            state: 当前Agent状态

        Returns:
            退款处理结果响应文本
        """
        self.logger.info(f"处理退款申请: 订单={order_id}, 金额={amount}")

        if not order_id:
            self.logger.warning("未提供订单号")
            return "请提供您的订单号以便处理退款申请。订单号格式为：ORD-XXXXXXXX-XXX。"

        # 第一步：查询订单信息
        order_info = self._get_order_info(order_id)
        if not order_info:
            self.logger.warning(f"未找到订单: {order_id}")
            return f"未找到订单号为 {order_id} 的订单。请确认订单号是否正确。"

        # 第二步：验证退款资格
        eligibility = self._check_refund_eligibility(order_info)
        if not eligibility["eligible"]:
            self.logger.warning(f"退款资格验证失败: {eligibility['reason']}")
            return f"很抱歉，您的退款申请无法处理。原因：{eligibility['reason']}"

        # 第三步：确定退款金额
        refund_amount = amount if amount else order_info.get("total_amount", 0)
        self.logger.info(f"确定退款金额: ${refund_amount:.2f}")

        # 第四步：根据金额决定审批方式
        if refund_amount <= self.AUTO_APPROVAL_LIMIT:
            response = self._auto_approve_refund(order_id, refund_amount, order_info)
        else:
            response = self._escalate_for_manual_review(order_id, refund_amount, order_info)

        return response

    def _handle_return_request(self, order_id: Optional[str],
                                entities: Dict[str, Any],
                                state: AgentState) -> str:
        """处理退货申请

        完整的退货处理流程：
        1. 验证订单信息
        2. 检查退货资格（订单状态、退货窗口、商品类别）
        3. 生成退货指引

        Args:
            order_id: 订单号
            entities: 实体信息
            state: 当前Agent状态

        Returns:
            退货处理结果响应文本
        """
        self.logger.info(f"处理退货申请: 订单={order_id}")

        if not order_id:
            self.logger.warning("未提供订单号")
            return "请提供您的订单号以便处理退货申请。订单号格式为：ORD-XXXXXXXX-XXX。"

        # 第一步：查询订单信息
        order_info = self._get_order_info(order_id)
        if not order_info:
            self.logger.warning(f"未找到订单: {order_id}")
            return f"未找到订单号为 {order_id} 的订单。请确认订单号是否正确。"

        # 第二步：验证退货资格
        eligibility = self._check_return_eligibility(order_info)
        if not eligibility["eligible"]:
            self.logger.warning(f"退货资格验证失败: {eligibility['reason']}")
            return f"很抱歉，您的退货申请无法处理。原因：{eligibility['reason']}"

        # 第三步：检查商品是否支持退货
        non_returnable = self._check_non_returnable_items(order_info)
        if non_returnable:
            items_str = "、".join(non_returnable)
            self.logger.info(f"部分商品不支持退货: {items_str}")
            return (
                f"您的订单中包含不支持退货的商品：{items_str}。\n"
                f"其他商品可以正常申请退货。如需帮助，请联系客服。"
            )

        # 第四步：生成退货指引
        response = self._generate_return_guide(order_id, order_info)
        return response

    def _handle_complaint(self, order_id: Optional[str],
                           entities: Dict[str, Any],
                           state: AgentState) -> str:
        """处理投诉

        记录用户投诉并生成处理建议。

        Args:
            order_id: 订单号
            entities: 实体信息
            state: 当前Agent状态

        Returns:
            投诉处理响应文本
        """
        self.logger.info(f"处理投诉: 订单={order_id}")

        translated_input = state.get("translated_input", "")

        # 记录投诉信息
        complaint_record = {
            "order_id": order_id,
            "content": translated_input,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "pending",
        }
        self.logger.info(f"投诉记录: {json.dumps(complaint_record, ensure_ascii=False)}")

        response = (
            f"感谢您的反馈，我们已记录您的投诉。\n"
            f"投诉编号：CMP-{datetime.now().strftime('%Y%m%d%H%M%S')}\n"
            f"记录时间：{complaint_record['created_at']}\n\n"
            f"我们的客服团队将在24小时内处理您的投诉，并通过邮件通知您处理结果。\n"
            f"如需紧急处理，请联系在线客服或拨打客服热线。\n\n"
            f"给您带来不便，我们深表歉意。"
        )

        return response

    def _handle_aftersale_inquiry(self, order_id: Optional[str],
                                   entities: Dict[str, Any]) -> str:
        """处理售后咨询

        当用户意图为一般咨询但涉及售后相关内容时，提供售后政策信息。

        Args:
            order_id: 订单号
            entities: 实体信息

        Returns:
            售后政策信息响应文本
        """
        self.logger.info("处理售后咨询")

        response = (
            "===== 售后服务政策 =====\n\n"
            "【退款政策】\n"
            f"- 退款金额不超过 ${self.AUTO_APPROVAL_LIMIT:.0f} 的申请可自动审批\n"
            f"- 超过 ${self.AUTO_APPROVAL_LIMIT:.0f} 的退款需要人工审核\n"
            "- 退款将在审核通过后5-10个工作日内原路返回\n\n"
            "【退货政策】\n"
            f"- 自收到商品之日起 {self.RETURN_WINDOW_DAYS} 天内可申请退货\n"
            "- 商品需保持原包装完好，不影响二次销售\n"
            "- 质量问题由卖家承担运费\n\n"
            "【不支持退货的商品】\n"
            "- 定制商品、内衣、泳装、个人护理用品\n"
            "- 数字商品、消耗品、易腐商品\n\n"
            "如需申请退款或退货，请提供您的订单号。"
        )

        return response

    def _check_refund_eligibility(self, order_info: Dict[str, Any]) -> Dict[str, Any]:
        """验证退款资格

        检查订单是否满足退款条件：
        1. 订单状态必须为已送达或已完成
        2. 必须在退货窗口期内

        Args:
            order_info: 订单信息

        Returns:
            包含 eligible（是否合格）和 reason（原因）的字典
        """
        # 检查订单状态
        status = order_info.get("status", "")
        if status in ["cancelled", "refunded"]:
            return {
                "eligible": False,
                "reason": f"订单状态为「{status}」，无法申请退款。",
            }

        if status not in ["delivered", "completed"]:
            return {
                "eligible": False,
                "reason": f"订单状态为「{status}」，只有已送达的订单才能申请退款。",
            }

        # 检查退货窗口
        delivered_date_str = order_info.get("delivered_at") or order_info.get("updated_at", "")
        if delivered_date_str:
            try:
                delivered_date = datetime.strptime(delivered_date_str, "%Y-%m-%d %H:%M:%S")
                days_since_delivery = (datetime.now() - delivered_date).days

                if days_since_delivery > self.RETURN_WINDOW_DAYS:
                    return {
                        "eligible": False,
                        "reason": f"已超过退货窗口期（{self.RETURN_WINDOW_DAYS}天），"
                                  f"商品已签收 {days_since_delivery} 天。",
                    }
            except ValueError:
                self.logger.warning(f"解析送达日期失败: {delivered_date_str}")

        return {"eligible": True, "reason": ""}

    def _check_return_eligibility(self, order_info: Dict[str, Any]) -> Dict[str, Any]:
        """验证退货资格

        检查订单是否满足退货条件，与退款资格检查类似但更严格。

        Args:
            order_info: 订单信息

        Returns:
            包含 eligible（是否合格）和 reason（原因）的字典
        """
        # 先检查退款资格
        eligibility = self._check_refund_eligibility(order_info)
        if not eligibility["eligible"]:
            return eligibility

        return {"eligible": True, "reason": ""}

    def _check_non_returnable_items(self, order_info: Dict[str, Any]) -> List[str]:
        """检查订单中是否包含不支持退货的商品

        Args:
            order_info: 订单信息

        Returns:
            不支持退货的商品名称列表
        """
        non_returnable = []
        items = order_info.get("items", [])

        for item in items:
            category = item.get("category", "").lower()
            if category in self.NON_RETURNABLE_CATEGORIES:
                name = self.NON_RETURNABLE_CATEGORY_NAMES.get(category, item.get("name", "未知商品"))
                non_returnable.append(name)

        return non_returnable

    def _auto_approve_refund(self, order_id: str, amount: float,
                              order_info: Dict[str, Any]) -> str:
        """自动审批退款

        对不超过自动审批限额的退款进行自动处理。

        Args:
            order_id: 订单号
            amount: 退款金额
            order_info: 订单信息

        Returns:
            自动审批结果响应文本
        """
        self.logger.info(f"自动审批退款: {order_id}, 金额: ${amount:.2f}")

        # 执行退款操作
        success = self._process_refund(order_id, amount, "auto_approved")

        if success:
            self.logger.info(f"退款自动审批成功: {order_id}")
            refund_id = f"REF-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            return (
                f"您的退款申请已自动审批通过。\n\n"
                f"退款详情：\n"
                f"- 退款编号：{refund_id}\n"
                f"- 订单号：{order_id}\n"
                f"- 退款金额：${amount:.2f}\n"
                f"- 退款方式：原路返回\n"
                f"- 预计到账：5-10个工作日\n\n"
                f"退款将在审核通过后5-10个工作日内返回到您的原始支付账户。\n"
                f"如有疑问，请联系客服。"
            )
        else:
            self.logger.error(f"退款处理失败: {order_id}")
            return f"很抱歉，退款处理失败。请稍后重试或联系客服。"

    def _escalate_for_manual_review(self, order_id: str, amount: float,
                                     order_info: Dict[str, Any]) -> str:
        """升级为人工审核

        对超过自动审批限额的退款提交人工审核。

        Args:
            order_id: 订单号
            amount: 退款金额
            order_info: 订单信息

        Returns:
            人工审核提交结果响应文本
        """
        self.logger.info(f"退款升级人工审核: {order_id}, 金额: ${amount:.2f}")

        # 记录退款申请
        success = self._process_refund(order_id, amount, "manual_review")

        if success:
            refund_id = f"REF-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            return (
                f"您的退款申请已提交，正在等待人工审核。\n\n"
                f"退款详情：\n"
                f"- 退款编号：{refund_id}\n"
                f"- 订单号：{order_id}\n"
                f"- 退款金额：${amount:.2f}\n"
                f"- 审核状态：人工审核中\n\n"
                f"由于退款金额超过 ${self.AUTO_APPROVAL_LIMIT:.0f}，"
                f"需要人工审核确认。\n"
                f"审核结果将在1-3个工作日内通过邮件通知您。\n"
                f"如有紧急需求，请联系在线客服。"
            )
        else:
            self.logger.error(f"退款申请提交失败: {order_id}")
            return f"很抱歉，退款申请提交失败。请稍后重试或联系客服。"

    def _generate_return_guide(self, order_id: str,
                                order_info: Dict[str, Any]) -> str:
        """生成退货指引

        为用户生成详细的退货操作指引。

        Args:
            order_id: 订单号
            order_info: 订单信息

        Returns:
            退货指引响应文本
        """
        self.logger.info(f"生成退货指引: {order_id}")

        return_label = f"RL-{order_id[-11:]}"
        return_address = "Returns Center, 123 Commerce Blvd, Suite 100, Los Angeles, CA 90001"

        items = order_info.get("items", [])
        item_list = "\n".join([
            f"  - {item.get('name', '未知商品')} x{item.get('quantity', 1)}"
            for item in items
        ])

        return (
            f"您的退货申请已通过，请按照以下指引操作：\n\n"
            f"===== 退货指引 =====\n\n"
            f"1. 退货编号：{return_label}\n\n"
            f"2. 退货商品：\n{item_list}\n\n"
            f"3. 包装要求：\n"
            f"   - 请使用原包装或合适的包装材料\n"
            f"   - 确保商品完好，配件齐全\n"
            f"   - 在包裹外贴上退货标签\n\n"
            f"4. 退货地址：\n"
            f"   {return_address}\n\n"
            f"5. 退货物流：\n"
            f"   - 请使用有追踪号的快递服务\n"
            f"   - 退货运费由您承担（质量问题除外）\n"
            f"   - 请保留快递回执作为凭证\n\n"
            f"6. 处理时效：\n"
            f"   - 收到退货后1-3个工作日完成质检\n"
            f"   - 质检通过后5-10个工作日退款\n\n"
            f"如需帮助，请联系客服。"
        )

    def _get_order_info(self, order_id: str) -> Optional[Dict[str, Any]]:
        """获取订单详细信息

        通过DataService查询订单信息，若不可用则返回模拟数据。

        Args:
            order_id: 订单号

        Returns:
            订单信息字典，若未找到则返回None
        """
        if self.data_service:
            try:
                order_info = self.data_service.get_order(order_id)
                if order_info:
                    return order_info
            except Exception as e:
                self.logger.warning(f"DataService查询订单失败: {e}")

        # 返回模拟订单数据（演示模式）
        return self._get_mock_order_info(order_id)

    def _get_mock_order_info(self, order_id: str) -> Dict[str, Any]:
        """获取模拟订单数据（演示模式）

        生成已送达状态的模拟订单数据，用于售后处理演示。

        Args:
            order_id: 订单号

        Returns:
            模拟的订单信息字典
        """
        return {
            "order_id": order_id,
            "status": "delivered",
            "created_at": "2025-11-20 10:30:00",
            "updated_at": "2025-12-01 14:20:00",
            "delivered_at": "2025-12-01 14:20:00",
            "items": [
                {
                    "product_id": "PID-100201",
                    "name": "无线蓝牙耳机 Pro",
                    "quantity": 1,
                    "price": 45.99,
                    "category": "electronics",
                },
            ],
            "total_amount": 45.99,
            "currency": "USD",
            "payment_method": "Visa ending in 4242",
        }

    def _process_refund(self, order_id: str, amount: float,
                         status: str) -> bool:
        """执行退款操作

        调用DataService记录退款信息。

        Args:
            order_id: 订单号
            amount: 退款金额
            status: 退款状态

        Returns:
            是否操作成功
        """
        if self.data_service:
            try:
                refund_data = {
                    "order_id": order_id,
                    "amount": amount,
                    "status": status,
                    "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                result = self.data_service.create_refund(refund_data)
                return bool(result)
            except Exception as e:
                self.logger.error(f"创建退款记录失败: {e}")
                return False

        # 演示模式下默认成功
        self.logger.info("演示模式：模拟退款操作成功")
        return True
