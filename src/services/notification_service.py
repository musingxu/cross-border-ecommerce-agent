"""
通知服务模块
处理用户通知和消息推送
"""

import json
from typing import Optional, List, Dict, Any
from datetime import datetime

from ..utils.logger import setup_logger

logger = setup_logger("notification_service")


class NotificationService:
    """
    通知服务类
    处理物流异常通知、订单状态变更通知、售后处理通知等
    """

    def __init__(self):
        self._notification_history: List[Dict] = []

    def send_notification(
        self,
        customer_id: str,
        notification_type: str,
        title: str,
        content: str,
        channel: str = "in_app",
        metadata: Optional[Dict] = None,
    ) -> Dict:
        """
        发送通知

        Args:
            customer_id: 客户 ID
            notification_type: 通知类型 (logistics_update, order_update, refund_update, etc.)
            title: 通知标题
            content: 通知内容
            channel: 通知渠道 (in_app, email, sms)
            metadata: 附加元数据

        Returns:
            通知记录
        """
        notification = {
            "notification_id": f"NOTIF-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "customer_id": customer_id,
            "type": notification_type,
            "title": title,
            "content": content,
            "channel": channel,
            "metadata": metadata or {},
            "status": "sent",
            "created_at": datetime.now().isoformat(),
        }

        self._notification_history.append(notification)
        logger.info(f"通知已发送: [{notification_type}] {title} -> {customer_id}")

        return notification

    def send_logistics_anomaly_alert(
        self,
        customer_id: str,
        tracking_number: str,
        anomaly_type: str,
        description: str,
    ) -> Dict:
        """发送物流异常告警"""
        return self.send_notification(
            customer_id=customer_id,
            notification_type="logistics_anomaly",
            title="物流异常提醒",
            content=f"您的包裹 {tracking_number} 出现异常：{anomaly_type}。{description}",
            channel="in_app",
            metadata={
                "tracking_number": tracking_number,
                "anomaly_type": anomaly_type,
            },
        )

    def send_order_status_update(
        self,
        customer_id: str,
        order_id: str,
        old_status: str,
        new_status: str,
    ) -> Dict:
        """发送订单状态变更通知"""
        status_names = {
            "pending": "待处理",
            "processing": "处理中",
            "shipped": "已发货",
            "delivered": "已送达",
            "cancelled": "已取消",
            "refunded": "已退款",
        }

        return self.send_notification(
            customer_id=customer_id,
            notification_type="order_update",
            title="订单状态更新",
            content=f"您的订单 {order_id} 状态已从 {status_names.get(old_status, old_status)} 变更为 {status_names.get(new_status, new_status)}。",
            channel="in_app",
            metadata={
                "order_id": order_id,
                "old_status": old_status,
                "new_status": new_status,
            },
        )

    def send_refund_update(
        self,
        customer_id: str,
        order_id: str,
        refund_status: str,
        amount: Optional[float] = None,
        reason: Optional[str] = None,
    ) -> Dict:
        """发送退款进度通知"""
        status_messages = {
            "requested": "您的退款申请已提交，正在审核中。",
            "approved": "您的退款申请已批准，退款将在5-7个工作日内到账。",
            "completed": f"退款已完成，金额 {amount} USD 已退回您的支付账户。",
            "rejected": f"退款申请未通过。原因：{reason}",
        }

        return self.send_notification(
            customer_id=customer_id,
            notification_type="refund_update",
            title="退款进度更新",
            content=status_messages.get(refund_status, "退款状态已更新。"),
            channel="in_app",
            metadata={
                "order_id": order_id,
                "refund_status": refund_status,
                "amount": amount,
            },
        )

    def get_notification_history(self, customer_id: Optional[str] = None) -> List[Dict]:
        """获取通知历史"""
        if customer_id:
            return [n for n in self._notification_history if n.get("customer_id") == customer_id]
        return self._notification_history
