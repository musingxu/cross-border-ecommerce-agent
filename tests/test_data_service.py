"""
数据服务测试
测试 DataService 的数据加载和查询功能
"""

import pytest


class TestDataService:
    """数据服务测试类"""

    def test_load_products(self, data_service):
        """测试产品数据加载"""
        products = data_service.products
        assert len(products) == 5
        assert products[0]["product_id"] == "P001"

    def test_get_product_by_id(self, data_service, sample_product_id):
        """测试根据 ID 获取产品"""
        product = data_service.get_product(sample_product_id)
        assert product is not None
        assert product["product_id"] == sample_product_id
        assert product["name_en"] == "Wireless Bluetooth Earbuds Pro"

    def test_get_product_not_found(self, data_service):
        """测试获取不存在的产品"""
        product = data_service.get_product("P999")
        assert product is None

    def test_search_products(self, data_service):
        """测试产品搜索"""
        results = data_service.search_products("earbuds")
        assert len(results) >= 1

    def test_load_orders(self, data_service):
        """测试订单数据加载"""
        orders = data_service.orders
        assert len(orders) == 6

    def test_get_order_by_id(self, data_service, sample_order_id):
        """测试根据 ID 获取订单"""
        order = data_service.get_order(sample_order_id)
        assert order is not None
        assert order["order_id"] == sample_order_id
        assert order["status"] == "shipped"

    def test_get_orders_by_customer(self, data_service, sample_customer_id):
        """测试根据客户 ID 获取订单"""
        orders = data_service.get_orders_by_customer(sample_customer_id)
        assert len(orders) >= 1

    def test_load_customers(self, data_service):
        """测试客户数据加载"""
        customers = data_service.customers
        assert len(customers) == 6

    def test_get_customer_by_id(self, data_service, sample_customer_id):
        """测试根据 ID 获取客户"""
        customer = data_service.get_customer(sample_customer_id)
        assert customer is not None
        assert customer["name"] == "田中太郎"
        assert customer["language"] == "ja"

    def test_load_shipments(self, data_service):
        """测试物流数据加载"""
        shipments = data_service.shipments
        assert len(shipments) == 3

    def test_get_shipment_by_tracking(self, data_service, sample_tracking_number):
        """测试根据追踪号获取物流"""
        shipment = data_service.get_shipment(sample_tracking_number)
        assert shipment is not None
        assert shipment["tracking_number"] == sample_tracking_number

    def test_get_shipment_by_order(self, data_service, sample_order_id):
        """测试根据订单号获取物流"""
        shipment = data_service.get_shipment_by_order(sample_order_id)
        assert shipment is not None

    def test_get_anomalous_shipments(self, data_service):
        """测试获取异常物流"""
        anomalous = data_service.get_anomalous_shipments()
        assert len(anomalous) >= 1

    def test_search_knowledge(self, data_service):
        """测试知识库搜索"""
        results = data_service.search_knowledge("shipping")
        assert len(results) >= 1

    def test_search_knowledge_with_category(self, data_service):
        """测试带分类的知识库搜索"""
        results = data_service.search_knowledge("return", category="return_policy")
        assert len(results) >= 1

    def test_load_sales_analytics(self, data_service):
        """测试销售分析数据加载"""
        analytics = data_service.sales_analytics
        assert "summary" in analytics
        assert analytics["summary"]["total_revenue"] > 0

    def test_get_sales_summary(self, data_service):
        """测试获取销售摘要"""
        summary = data_service.get_sales_summary()
        assert "total_revenue" in summary
        assert "total_orders" in summary

    def test_extract_order_id(self, data_service):
        """测试订单号提取"""
        text = "我想查询订单 ORD-20250420-001 的状态"
        order_id = data_service.extract_order_id(text)
        assert order_id == "ORD-20250420-001"

    def test_extract_tracking_number(self, data_service):
        """测试物流单号提取"""
        text = "我的包裹 JP-EXP-20250420-12345 到哪了"
        tracking = data_service.extract_tracking_number(text)
        assert tracking == "JP-EXP-20250420-12345"
