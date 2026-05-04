"""
数据服务模块
管理产品、订单、客户、物流等数据的读取和操作
"""

import json
from typing import Optional, List, Dict, Any
from pathlib import Path

from ..utils.config import get_config, Config
from ..utils.logger import setup_logger

logger = setup_logger("data_service")


class DataService:
    """
    数据服务类
    负责加载和管理演示数据，提供数据查询接口
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self._data_dir = self.config.data_dir

        # 数据缓存
        self._products: Optional[List[Dict]] = None
        self._orders: Optional[List[Dict]] = None
        self._customers: Optional[List[Dict]] = None
        self._shipments: Optional[List[Dict]] = None
        self._knowledge_base: Optional[List[Dict]] = None
        self._sales_analytics: Optional[Dict] = None

    def _load_json(self, filename: str) -> Any:
        """加载 JSON 数据文件"""
        filepath = self._data_dir / filename
        if not filepath.exists():
            logger.warning(f"数据文件不存在: {filepath}")
            return None

        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    # ==================== 产品数据 ====================

    @property
    def products(self) -> List[Dict]:
        if self._products is None:
            data = self._load_json("products.json")
            self._products = data.get("products", []) if data else []
        return self._products

    def get_product(self, product_id: str) -> Optional[Dict]:
        """根据产品 ID 获取产品信息"""
        for product in self.products:
            if product.get("product_id") == product_id:
                return product
        return None

    def search_products(self, keyword: str, language: str = "en") -> List[Dict]:
        """搜索产品"""
        results = []
        keyword_lower = keyword.lower()
        name_field = f"name_{language}" if f"name_{language}" in (self.products[0] if self.products else {}) else "name_en"

        for product in self.products:
            name = product.get(name_field, product.get("name_en", "")).lower()
            desc = product.get(f"description_{language}", product.get("description_en", "")).lower()
            if keyword_lower in name or keyword_lower in desc:
                results.append(product)
        return results

    def get_products_by_category(self, category: str) -> List[Dict]:
        """按类别获取产品"""
        return [p for p in self.products if p.get("category") == category]

    # ==================== 订单数据 ====================

    @property
    def orders(self) -> List[Dict]:
        if self._orders is None:
            data = self._load_json("orders.json")
            self._orders = data.get("orders", []) if data else []
        return self._orders

    def get_order(self, order_id: str) -> Optional[Dict]:
        """根据订单 ID 获取订单信息"""
        for order in self.orders:
            if order.get("order_id") == order_id:
                return order
        return None

    def get_orders_by_customer(self, customer_id: str) -> List[Dict]:
        """根据客户 ID 获取订单列表"""
        return [o for o in self.orders if o.get("customer_id") == customer_id]

    def get_orders_by_status(self, status: str) -> List[Dict]:
        """根据状态获取订单列表"""
        return [o for o in self.orders if o.get("status") == status]

    def update_order_status(self, order_id: str, new_status: str, **kwargs) -> bool:
        """更新订单状态"""
        for order in self.orders:
            if order.get("order_id") == order_id:
                order["status"] = new_status
                order["updated_at"] = kwargs.get("updated_at", "")
                logger.info(f"订单 {order_id} 状态更新为: {new_status}")
                return True
        return False

    # ==================== 客户数据 ====================

    @property
    def customers(self) -> List[Dict]:
        if self._customers is None:
            data = self._load_json("customers.json")
            self._customers = data.get("customers", []) if data else []
        return self._customers

    def get_customer(self, customer_id: str) -> Optional[Dict]:
        """根据客户 ID 获取客户信息"""
        for customer in self.customers:
            if customer.get("customer_id") == customer_id:
                return customer
        return None

    def get_customer_by_email(self, email: str) -> Optional[Dict]:
        """根据邮箱获取客户信息"""
        for customer in self.customers:
            if customer.get("email") == email:
                return customer
        return None

    # ==================== 物流数据 ====================

    @property
    def shipments(self) -> List[Dict]:
        if self._shipments is None:
            data = self._load_json("shipments.json")
            self._shipments = data.get("shipments", []) if data else []
        return self._shipments

    def get_shipment(self, tracking_number: str) -> Optional[Dict]:
        """根据物流单号获取物流信息"""
        for shipment in self.shipments:
            if shipment.get("tracking_number") == tracking_number:
                return shipment
        return None

    def get_shipment_by_order(self, order_id: str) -> Optional[Dict]:
        """根据订单 ID 获取物流信息"""
        for shipment in self.shipments:
            if shipment.get("order_id") == order_id:
                return shipment
        return None

    def get_anomalous_shipments(self) -> List[Dict]:
        """获取有异常的物流"""
        return [s for s in self.shipments if s.get("anomalies")]

    # ==================== 知识库数据 ====================

    @property
    def knowledge_base(self) -> List[Dict]:
        if self._knowledge_base is None:
            data = self._load_json("knowledge_base.json")
            self._knowledge_base = data.get("knowledge_base", []) if data else []
        return self._knowledge_base

    def search_knowledge(self, query: str, category: Optional[str] = None) -> List[Dict]:
        """
        搜索知识库
        使用简单的关键词匹配（Demo 模式）
        生产环境应使用向量数据库
        """
        results = []
        query_lower = query.lower()

        for article in self.knowledge_base:
            # 类别过滤
            if category and article.get("category") != category:
                continue

            # 关键词匹配
            score = 0.0
            for pattern in article.get("question_patterns", []):
                if query_lower in pattern.lower():
                    score += 0.5
                # 简单的词级匹配
                query_words = set(query_lower.split())
                pattern_words = set(pattern.lower().split())
                common_words = query_words & pattern_words
                if common_words:
                    score += len(common_words) / max(len(query_words), 1) * 0.3

            if score > 0.1:
                results.append({**article, "relevance_score": min(score, 1.0)})

        # 按相关度排序
        results.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        return results[:5]  # 返回前5个结果

    # ==================== 销售分析数据 ====================

    @property
    def sales_analytics(self) -> Dict:
        if self._sales_analytics is None:
            data = self._load_json("sales_analytics.json")
            self._sales_analytics = data.get("sales_analytics", {}) if data else {}
        return self._sales_analytics

    def get_sales_summary(self) -> Dict:
        """获取销售摘要"""
        return self.sales_analytics.get("summary", {})

    def get_sales_by_region(self) -> List[Dict]:
        """获取按区域划分的销售数据"""
        return self.sales_analytics.get("by_region", [])

    def get_sales_by_product(self) -> List[Dict]:
        """获取按产品划分的销售数据"""
        return self.sales_analytics.get("by_product", [])

    def get_daily_trend(self) -> List[Dict]:
        """获取每日销售趋势"""
        return self.sales_analytics.get("daily_trend", [])

    def get_customer_behavior(self) -> Dict:
        """获取客户行为数据"""
        return self.sales_analytics.get("customer_behavior", {})

    def get_insights(self) -> List[str]:
        """获取数据洞察"""
        return self.sales_analytics.get("insights", [])

    # ==================== 实体提取辅助 ====================

    def extract_order_id(self, text: str) -> Optional[str]:
        """从文本中提取订单号"""
        import re
        patterns = [
            r'ORD-\d{8}-\d{3}',  # ORD-20250420-001
            r'ord-\d{8}-\d{3}',
            r'\bORD\b[-\s]\d+',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0).upper()
        return None

    def extract_tracking_number(self, text: str) -> Optional[str]:
        """从文本中提取物流单号"""
        import re
        patterns = [
            r'[A-Z]{2}-[A-Z]{3}-\d{8}-\d+',  # JP-EXP-20250420-12345
            r'[A-Z]{2}-[A-Z]{3}-\d+',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return None
