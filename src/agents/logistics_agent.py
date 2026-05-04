"""
物流跟踪 Agent

负责查询和展示物流追踪信息，包括物流事件时间线、
异常检测、预计送达时间等功能，为用户提供全面的物流状态信息。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class LogisticsTrackingAgent:
    """物流跟踪 Agent

    该Agent负责以下功能：
    1. 根据物流追踪号或订单号查询物流状态
    2. 展示物流事件时间线
    3. 检测物流异常（延误、异常事件等）
    4. 提供预计送达时间信息
    5. 格式化物流信息以便用户查看

    物流状态定义：
    - pending: 等待揽收
    - picked_up: 已揽收
    - in_transit: 运输中
    - customs_clearance: 清关中
    - out_for_delivery: 派送中
    - delivered: 已送达
    - exception: 异常
    - returned: 退回
    """

    # 物流状态中文名称映射
    STATUS_NAMES = {
        "pending": "等待揽收",
        "picked_up": "已揽收",
        "in_transit": "运输中",
        "customs_clearance": "清关中",
        "out_for_delivery": "派送中",
        "delivered": "已送达",
        "exception": "异常",
        "returned": "退回",
    }

    # 物流状态图标映射（用于文本展示）
    STATUS_ICONS = {
        "pending": "[ ]",
        "picked_up": "[>]",
        "in_transit": "[>>]",
        "customs_clearance": "[##]",
        "out_for_delivery": "[>>>]",
        "delivered": "[OK]",
        "exception": "[!!]",
        "returned": "[<<]",
    }

    # 异常关键词列表
    ANOMALY_KEYWORDS = [
        "delay", "delayed", "exception", "failed", "lost", "damaged",
        "returned", "hold", "customs issue", "address issue",
        "延误", "异常", "失败", "丢失", "损坏", "扣留", "地址问题"
    ]

    # 物流状态优先级（用于判断当前最新状态）
    STATUS_PRIORITY = {
        "pending": 0,
        "picked_up": 1,
        "in_transit": 2,
        "customs_clearance": 3,
        "out_for_delivery": 4,
        "delivered": 5,
        "exception": -1,
        "returned": -2,
    }

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化物流跟踪Agent

        Args:
            llm_service: 大语言模型服务实例，用于生成自然语言响应
            data_service: 数据服务实例，用于查询物流数据
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("LogisticsTrackingAgent")
        self.logger.info("物流跟踪Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行物流跟踪处理

        作为LangGraph节点，接收当前状态，执行物流跟踪查询。

        处理流程：
        1. 从状态中获取追踪号或订单号
        2. 查询物流信息
        3. 检测物流异常
        4. 格式化物流时间线
        5. 生成用户友好的响应

        Args:
            state: 当前Agent状态

        Returns:
            包含物流跟踪结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行物流跟踪")
        self.logger.info("=" * 50)

        entities = state.get("entities", {})
        tracking_number = entities.get("tracking_number")
        order_id = entities.get("order_id")

        self.logger.info(f"物流追踪号: {tracking_number}")
        self.logger.info(f"订单号: {order_id}")

        # 如果没有直接的追踪号，尝试通过订单号获取
        if not tracking_number and order_id:
            self.logger.info(f"未提供追踪号，尝试通过订单号 {order_id} 获取")
            tracking_number = self._get_tracking_by_order(order_id)

        if not tracking_number:
            self.logger.warning("未提供物流追踪号或订单号")
            response = (
                "请提供您的物流追踪号或订单号以便查询物流信息。\n"
                "物流追踪号格式示例：TRK + 字母数字组合\n"
                "订单号格式示例：ORD-XXXXXXXX-XXX"
            )
            return {
                "response": response,
                "current_agent": "logistics_tracking",
            }

        # 查询物流信息
        tracking_info = self._get_tracking_info(tracking_number)

        if not tracking_info:
            self.logger.warning(f"未找到物流信息: {tracking_number}")
            response = f"未找到物流追踪号 {tracking_number} 的物流信息。请确认追踪号是否正确。"
            return {
                "response": response,
                "current_agent": "logistics_tracking",
            }

        # 检测物流异常
        anomalies = self._detect_anomalies(tracking_info)

        # 格式化物流信息
        response = self._format_tracking_info(tracking_info, anomalies)

        self.logger.info("物流跟踪处理完成")

        # 构建状态更新
        updates = {
            "response": response,
            "tracking_info": tracking_info,
            "current_agent": "logistics_tracking",
        }

        return updates

    def _get_tracking_by_order(self, order_id: str) -> Optional[str]:
        """通过订单号获取物流追踪号

        Args:
            order_id: 订单号

        Returns:
            物流追踪号，若未找到则返回None
        """
        if self.data_service:
            try:
                order_info = self.data_service.get_order(order_id)
                if order_info:
                    tracking = order_info.get("tracking_number")
                    self.logger.info(f"通过订单号获取到追踪号: {tracking}")
                    return tracking
            except Exception as e:
                self.logger.warning(f"通过订单号查询追踪号失败: {e}")

        # 演示模式：根据订单号生成模拟追踪号
        mock_tracking = f"TRK{order_id[-6:].upper()}US2025"
        self.logger.info(f"使用模拟追踪号: {mock_tracking}")
        return mock_tracking

    def _get_tracking_info(self, tracking_number: str) -> Optional[Dict[str, Any]]:
        """获取物流追踪信息

        通过DataService查询物流追踪详情，若不可用则返回模拟数据。

        Args:
            tracking_number: 物流追踪号

        Returns:
            物流追踪信息字典，若未找到则返回None
        """
        # 尝试使用DataService查询
        if self.data_service:
            try:
                tracking_info = self.data_service.get_tracking(tracking_number)
                if tracking_info:
                    self.logger.info(f"通过DataService获取到物流信息: {tracking_number}")
                    return tracking_info
            except Exception as e:
                self.logger.warning(f"DataService查询物流信息失败: {e}")

        # 返回模拟物流数据（演示模式）
        self.logger.info(f"使用模拟物流数据: {tracking_number}")
        return self._get_mock_tracking_info(tracking_number)

    def _get_mock_tracking_info(self, tracking_number: str) -> Dict[str, Any]:
        """获取模拟物流追踪数据（演示模式）

        根据追踪号生成包含完整时间线的模拟物流信息。

        Args:
            tracking_number: 物流追踪号

        Returns:
            模拟的物流追踪信息字典
        """
        import hashlib
        hash_val = int(hashlib.md5(tracking_number.encode()).hexdigest()[:8], 16)

        # 根据哈希值确定物流状态
        status_options = ["in_transit", "customs_clearance", "out_for_delivery", "delivered"]
        current_status = status_options[hash_val % len(status_options)]

        # 生成模拟物流事件时间线
        base_date = datetime(2025, 12, 15, 10, 0, 0)
        events = [
            {
                "time": base_date.strftime("%Y-%m-%d %H:%M"),
                "status": "pending",
                "location": "深圳仓库",
                "description": "包裹已创建，等待揽收",
            },
            {
                "time": (base_date + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M"),
                "status": "picked_up",
                "location": "深圳集散中心",
                "description": "快递员已揽收包裹",
            },
            {
                "time": (base_date + timedelta(hours=12)).strftime("%Y-%m-%d %H:%M"),
                "status": "in_transit",
                "location": "国际转运中心（香港）",
                "description": "包裹已发出，运往目的地国家",
            },
        ]

        # 根据当前状态添加更多事件
        if current_status in ["customs_clearance", "out_for_delivery", "delivered"]:
            events.append({
                "time": (base_date + timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
                "status": "customs_clearance",
                "location": "纽约海关",
                "description": "包裹正在清关中，请耐心等待",
            })

        if current_status in ["out_for_delivery", "delivered"]:
            events.append({
                "time": (base_date + timedelta(days=3, hours=6)).strftime("%Y-%m-%d %H:%M"),
                "status": "out_for_delivery",
                "location": "纽约本地配送站",
                "description": "包裹已到达本地配送站，正在安排派送",
            })

        if current_status == "delivered":
            events.append({
                "time": (base_date + timedelta(days=3, hours=10)).strftime("%Y-%m-%d %H:%M"),
                "status": "delivered",
                "location": "收货地址",
                "description": "包裹已成功送达，签收人：本人",
            })

        # 计算预计送达时间
        if current_status == "delivered":
            estimated_delivery = events[-1]["time"]
        else:
            estimated_delivery = (base_date + timedelta(days=5)).strftime("%Y-%m-%d")

        tracking_info = {
            "tracking_number": tracking_number,
            "current_status": current_status,
            "origin": "深圳，中国",
            "destination": "纽约，美国",
            "carrier": "Global Express International",
            "estimated_delivery": estimated_delivery,
            "events": events,
            "weight": "0.5 kg",
            "package_size": "25 x 15 x 10 cm",
        }

        return tracking_info

    def _detect_anomalies(self, tracking_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """检测物流异常

        分析物流事件时间线，检测是否存在延误、异常事件等问题。

        检测规则：
        1. 检查当前状态是否为异常状态
        2. 检查事件描述中是否包含异常关键词
        3. 检查相邻事件之间的时间间隔是否过长（可能表示延误）

        Args:
            tracking_info: 物流追踪信息

        Returns:
            检测到的异常列表
        """
        anomalies = []
        events = tracking_info.get("events", [])
        current_status = tracking_info.get("current_status", "")

        # 检查当前状态是否为异常
        if current_status == "exception":
            anomalies.append({
                "type": "物流异常",
                "severity": "高",
                "description": "物流状态标记为异常，请联系物流公司或客服获取详细信息。",
            })
            self.logger.warning(f"检测到物流异常状态: {tracking_info.get('tracking_number')}")

        if current_status == "returned":
            anomalies.append({
                "type": "包裹退回",
                "severity": "高",
                "description": "包裹已被退回发件人，请确认收货地址是否正确。",
            })
            self.logger.warning(f"检测到包裹退回: {tracking_info.get('tracking_number')}")

        # 检查事件描述中的异常关键词
        for event in events:
            description = event.get("description", "").lower()
            for keyword in self.ANOMALY_KEYWORDS:
                if keyword in description:
                    anomalies.append({
                        "type": "异常事件",
                        "severity": "中",
                        "description": f"在 {event.get('location', '未知位置')} 检测到异常：{event.get('description', '')}",
                    })
                    self.logger.info(f"检测到异常关键词 '{keyword}' 在事件: {event.get('description')}")
                    break  # 每个事件只报告一次

        # 检查时间间隔是否过长（超过48小时无更新视为延误）
        if len(events) >= 2:
            for i in range(1, len(events)):
                try:
                    prev_time = datetime.strptime(events[i - 1]["time"], "%Y-%m-%d %H:%M")
                    curr_time = datetime.strptime(events[i]["time"], "%Y-%m-%d %H:%M")
                    gap_hours = (curr_time - prev_time).total_seconds() / 3600

                    if gap_hours > 48:
                        anomalies.append({
                            "type": "物流延误",
                            "severity": "中",
                            "description": (
                                f"从 {events[i-1].get('location', '')} 到 "
                                f"{events[i].get('location', '')} 的运输间隔为 "
                                f"{gap_hours:.0f} 小时，可能存在延误。"
                            ),
                        })
                        self.logger.info(f"检测到物流延误: {gap_hours:.0f}小时无更新")
                except (ValueError, KeyError) as e:
                    self.logger.debug(f"解析事件时间失败: {e}")

        # 检查是否超过预计送达时间
        estimated = tracking_info.get("estimated_delivery", "")
        if estimated and current_status not in ["delivered", "returned"]:
            try:
                est_date = datetime.strptime(estimated, "%Y-%m-%d")
                if datetime.now() > est_date:
                    anomalies.append({
                        "type": "超时未送达",
                        "severity": "高",
                        "description": f"包裹已超过预计送达时间（{estimated}），请关注物流更新或联系客服。",
                    })
                    self.logger.warning(f"检测到超时未送达: 预计 {estimated}")
            except ValueError:
                pass

        if not anomalies:
            self.logger.info("未检测到物流异常")

        return anomalies

    def _format_tracking_info(self, tracking_info: Dict[str, Any],
                               anomalies: List[Dict[str, Any]]) -> str:
        """格式化物流跟踪信息为可读文本

        将物流信息格式化为用户友好的文本格式，包括基本信息、
        事件时间线和异常提醒。

        Args:
            tracking_info: 物流追踪信息
            anomalies: 检测到的异常列表

        Returns:
            格式化后的物流信息文本
        """
        current_status = tracking_info.get("current_status", "unknown")
        status_name = self.STATUS_NAMES.get(current_status, current_status)
        status_icon = self.STATUS_ICONS.get(current_status, "[?]")

        lines = []
        lines.append(f"===== 物流追踪信息 =====")
        lines.append(f"追踪号：{tracking_info.get('tracking_number', 'N/A')}")
        lines.append(f"当前状态：{status_icon} {status_name}")
        lines.append(f"承运商：{tracking_info.get('carrier', 'N/A')}")
        lines.append(f"始发地：{tracking_info.get('origin', 'N/A')}")
        lines.append(f"目的地：{tracking_info.get('destination', 'N/A')}")
        lines.append(f"预计送达：{tracking_info.get('estimated_delivery', 'N/A')}")
        lines.append(f"包裹重量：{tracking_info.get('weight', 'N/A')}")
        lines.append(f"包裹尺寸：{tracking_info.get('package_size', 'N/A')}")
        lines.append("")

        # 物流事件时间线
        lines.append("----- 物流时间线 -----")
        events = tracking_info.get("events", [])
        for idx, event in enumerate(events):
            event_status = event.get("status", "")
            event_icon = self.STATUS_ICONS.get(event_status, "[?]")
            event_status_name = self.STATUS_NAMES.get(event_status, event_status)
            lines.append(
                f"  {event_icon} [{event.get('time', 'N/A')}] {event_status_name}"
            )
            lines.append(f"      地点：{event.get('location', 'N/A')}")
            lines.append(f"      详情：{event.get('description', 'N/A')}")
            if idx < len(events) - 1:
                lines.append("      |")
                lines.append("      v")
        lines.append("")

        # 异常提醒
        if anomalies:
            lines.append("----- 异常提醒 -----")
            for anomaly in anomalies:
                severity = anomaly.get("severity", "中")
                severity_marker = "!!!" if severity == "高" else "!"
                lines.append(f"  {severity_marker} [{anomaly.get('type', '异常')}] {anomaly.get('description', '')}")
            lines.append("")
            lines.append("如需帮助，请联系客服获取更多信息。")
        else:
            lines.append("物流状态正常，无异常。")

        lines.append("======================")
        return "\n".join(lines)

    def _estimate_delivery(self, tracking_info: Dict[str, Any]) -> str:
        """估算送达时间

        根据当前物流状态和历史数据估算包裹送达时间。

        Args:
            tracking_info: 物流追踪信息

        Returns:
            估算的送达时间描述
        """
        current_status = tracking_info.get("current_status", "")
        events = tracking_info.get("events", [])

        if current_status == "delivered":
            return "包裹已送达。"

        if current_status == "out_for_delivery":
            return "包裹正在派送中，预计今天送达。"

        if current_status == "customs_clearance":
            return "包裹正在清关，清关完成后通常1-2天送达。"

        if current_status == "in_transit":
            # 根据事件计算已运输天数
            if len(events) >= 2:
                try:
                    first_event_time = datetime.strptime(events[0]["time"], "%Y-%m-%d %H:%M")
                    days_in_transit = (datetime.now() - first_event_time).days
                    remaining_days = max(7 - days_in_transit, 1)
                    return f"包裹已运输 {days_in_transit} 天，预计还需 {remaining_days} 天送达。"
                except ValueError:
                    pass
            return "包裹正在运输中，预计3-7天送达。"

        if current_status == "picked_up":
            return "包裹已揽收，预计5-10天送达。"

        return "请等待物流更新。"
