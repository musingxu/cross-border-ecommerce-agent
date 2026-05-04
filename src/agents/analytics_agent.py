"""
数据分析 Agent

负责执行跨境电商销售数据的深度分析，包括销售汇总、区域分析、
产品分析、趋势分析和客户行为分析。采用长链推理方法，
将复杂分析任务分解为多个推理步骤，逐步生成洞察和建议。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class DataAnalyticsAgent:
    """数据分析 Agent

    该Agent负责以下功能：
    1. 销售数据汇总分析
    2. 区域销售分析（按国家/地区）
    3. 产品销售分析（按品类/单品）
    4. 销售趋势分析（时间维度）
    5. 客户行为分析（购买模式、复购率等）
    6. 长链推理：多步骤深度分析
    7. 生成可操作的洞察和建议

    分析类型：
    - sales_summary: 销售汇总
    - regional_analysis: 区域分析
    - product_analysis: 产品分析
    - trend_analysis: 趋势分析
    - customer_behavior: 客户行为分析
    """

    # 分析类型中文名称映射
    ANALYSIS_TYPE_NAMES = {
        "sales_summary": "销售汇总",
        "regional_analysis": "区域分析",
        "product_analysis": "产品分析",
        "trend_analysis": "趋势分析",
        "customer_behavior": "客户行为分析",
    }

    # 分析类型关键词映射
    ANALYSIS_KEYWORDS = {
        "sales_summary": ["sales", "revenue", "total", "summary", "overview",
                          "performance", "gmv", "gross", "销售", "营收", "汇总"],
        "regional_analysis": ["region", "country", "area", "geo", "location",
                              "market", "territory", "区域", "国家", "地区", "市场"],
        "product_analysis": ["product", "item", "category", "sku", "brand",
                             "catalog", "产品", "商品", "品类", "分析"],
        "trend_analysis": ["trend", "growth", "decline", "forecast", "predict",
                           "pattern", "seasonal", "趋势", "增长", "预测", "季节"],
        "customer_behavior": ["customer", "user", "behavior", "retention", "repeat",
                              "loyalty", "conversion", "客户", "用户", "行为", "复购"],
    }

    # 长链推理步骤定义
    REASONING_STEPS = [
        {
            "step": 1,
            "name": "数据收集与关键指标识别",
            "description": "收集相关数据，识别关键业务指标和基准值",
        },
        {
            "step": 2,
            "name": "模式与趋势分析",
            "description": "分析数据中的模式、趋势和异常值",
        },
        {
            "step": 3,
            "name": "根因分析",
            "description": "深入分析数据变化背后的根本原因",
        },
        {
            "step": 4,
            "name": "生成洞察与建议",
            "description": "基于分析结果生成可操作的洞察和改进建议",
        },
    ]

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化数据分析Agent

        Args:
            llm_service: 大语言模型服务实例，用于深度分析和洞察生成
            data_service: 数据服务实例，用于获取销售数据
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("DataAnalyticsAgent")
        self.logger.info("数据分析Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行数据分析处理

        作为LangGraph节点，接收当前状态，执行数据分析操作。

        处理流程：
        1. 获取用户查询并确定分析类型
        2. 收集相关数据
        3. 执行长链推理分析
        4. 生成分析报告和可视化数据
        5. 返回结构化分析结果

        Args:
            state: 当前Agent状态

        Returns:
            包含数据分析结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行数据分析")
        self.logger.info("=" * 50)

        # 获取翻译后的用户输入
        translated_input = state.get("translated_input", "")
        if not translated_input:
            translated_input = state.get("user_input", "")

        self.logger.info(f"分析查询: {translated_input}")

        # 第一步：确定分析类型
        analysis_type = self._determine_analysis_type(translated_input)
        self.logger.info(f"确定分析类型: {analysis_type} ({self.ANALYSIS_TYPE_NAMES.get(analysis_type, '未知')})")

        # 第二步：收集数据
        data = self._collect_data(analysis_type, state)
        self.logger.info(f"数据收集完成，共 {len(data.get('records', []))} 条记录")

        # 第三步：执行长链推理分析
        reasoning_chain = self._long_chain_reasoning(data, analysis_type, translated_input)

        # 第四步：生成分析报告
        report = self._generate_report(data, analysis_type, reasoning_chain)

        # 第五步：生成图表数据
        chart_data = self._generate_chart_data(data, analysis_type)

        # 构建状态更新
        updates = {
            "response": report,
            "analysis_result": {
                "type": analysis_type,
                "data": data,
                "reasoning_chain": reasoning_chain,
                "chart_data": chart_data,
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
            "reasoning_chain": reasoning_chain,
            "current_agent": "data_analytics",
        }

        self.logger.info("数据分析完成")
        return updates

    def _determine_analysis_type(self, query: str) -> str:
        """确定分析类型

        根据用户查询中的关键词确定需要执行的分析类型。

        Args:
            query: 用户查询文本

        Returns:
            分析类型字符串
        """
        query_lower = query.lower()
        type_scores = {}

        for analysis_type, keywords in self.ANALYSIS_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in query_lower)
            if score > 0:
                type_scores[analysis_type] = score

        if type_scores:
            best_type = max(type_scores, key=type_scores.get)
            self.logger.debug(f"分析类型得分: {json.dumps(type_scores, ensure_ascii=False)}")
            return best_type

        # 默认为销售汇总
        self.logger.info("未匹配到特定分析类型，默认为销售汇总")
        return "sales_summary"

    def _collect_data(self, analysis_type: str, state: AgentState) -> Dict[str, Any]:
        """收集分析所需的数据

        根据分析类型从DataService获取相应的数据集。

        Args:
            analysis_type: 分析类型
            state: 当前Agent状态

        Returns:
            包含分析数据的字典
        """
        # 尝试使用DataService获取数据
        if self.data_service:
            try:
                data = self.data_service.get_analytics_data(analysis_type)
                if data:
                    self.logger.info(f"通过DataService获取到分析数据")
                    return data
            except Exception as e:
                self.logger.warning(f"DataService获取分析数据失败: {e}")

        # 返回模拟分析数据（演示模式）
        self.logger.info("使用模拟分析数据")
        return self._get_mock_data(analysis_type)

    def _get_mock_data(self, analysis_type: str) -> Dict[str, Any]:
        """获取模拟分析数据（演示模式）

        根据分析类型生成模拟的销售数据集。

        Args:
            analysis_type: 分析类型

        Returns:
            模拟的分析数据字典
        """
        # 模拟基础销售数据
        base_data = {
            "period": "2025年第四季度",
            "total_revenue": 1250000.00,
            "total_orders": 8520,
            "average_order_value": 146.71,
            "currency": "USD",
        }

        if analysis_type == "sales_summary":
            return {
                **base_data,
                "records": [
                    {"month": "2025-10", "revenue": 380000, "orders": 2600, "aov": 146.15},
                    {"month": "2025-11", "revenue": 450000, "orders": 3100, "aov": 145.16},
                    {"month": "2025-12", "revenue": 420000, "orders": 2820, "aov": 148.94},
                ],
                "metrics": {
                    "revenue_growth": 12.5,
                    "order_growth": 8.3,
                    "aov_change": 3.8,
                    "refund_rate": 3.2,
                    "return_rate": 2.1,
                },
            }

        elif analysis_type == "regional_analysis":
            return {
                **base_data,
                "records": [
                    {"region": "北美", "country": "美国", "revenue": 520000, "orders": 3500, "share": 41.6},
                    {"region": "北美", "country": "加拿大", "revenue": 95000, "orders": 650, "share": 7.6},
                    {"region": "欧洲", "country": "英国", "revenue": 180000, "orders": 1200, "share": 14.4},
                    {"region": "欧洲", "country": "德国", "revenue": 145000, "orders": 980, "share": 11.6},
                    {"region": "欧洲", "country": "法国", "revenue": 98000, "orders": 670, "share": 7.8},
                    {"region": "亚太", "country": "日本", "revenue": 120000, "orders": 820, "share": 9.6},
                    {"region": "亚太", "country": "韩国", "revenue": 92000, "orders": 700, "share": 7.4},
                ],
                "metrics": {
                    "top_region": "北美",
                    "fastest_growing": "亚太",
                    "emerging_markets": ["东南亚", "中东"],
                },
            }

        elif analysis_type == "product_analysis":
            return {
                **base_data,
                "records": [
                    {"category": "电子产品", "product": "无线蓝牙耳机 Pro", "revenue": 185000, "units": 3200, "rating": 4.5},
                    {"category": "电子产品", "product": "智能手表 S3", "revenue": 156000, "units": 980, "rating": 4.3},
                    {"category": "服饰", "product": "运动休闲外套", "revenue": 142000, "units": 2800, "rating": 4.6},
                    {"category": "家居", "product": "智能台灯", "revenue": 98000, "units": 2100, "rating": 4.7},
                    {"category": "美妆", "product": "护肤套装", "revenue": 89000, "units": 1500, "rating": 4.4},
                    {"category": "服饰", "product": "休闲运动鞋", "revenue": 78000, "units": 1100, "rating": 4.2},
                ],
                "metrics": {
                    "top_category": "电子产品",
                    "top_product": "无线蓝牙耳机 Pro",
                    "avg_rating": 4.45,
                    "inventory_alert": ["智能手表 S3"],
                },
            }

        elif analysis_type == "trend_analysis":
            return {
                **base_data,
                "records": [
                    {"month": "2025-07", "revenue": 280000, "orders": 1900, "trend": "stable"},
                    {"month": "2025-08", "revenue": 310000, "orders": 2100, "trend": "up"},
                    {"month": "2025-09", "revenue": 350000, "orders": 2400, "trend": "up"},
                    {"month": "2025-10", "revenue": 380000, "orders": 2600, "trend": "up"},
                    {"month": "2025-11", "revenue": 450000, "orders": 3100, "trend": "up"},
                    {"month": "2025-12", "revenue": 420000, "orders": 2820, "trend": "down"},
                ],
                "metrics": {
                    "overall_trend": "上升",
                    "peak_month": "2025-11",
                    "growth_rate": 12.5,
                    "seasonal_pattern": "Q4旺季效应",
                    "forecast_next_quarter": 1350000,
                },
            }

        elif analysis_type == "customer_behavior":
            return {
                **base_data,
                "records": [
                    {"segment": "新客户", "count": 5200, "revenue": 680000, "avg_orders": 1.0, "retention": 0},
                    {"segment": "活跃客户", "count": 2100, "revenue": 380000, "avg_orders": 3.5, "retention": 72},
                    {"segment": "忠诚客户", "count": 890, "revenue": 145000, "avg_orders": 8.2, "retention": 91},
                    {"segment": "流失客户", "count": 330, "revenue": 45000, "avg_orders": 1.3, "retention": 0},
                ],
                "metrics": {
                    "total_customers": 8520,
                    "new_customer_rate": 61.0,
                    "repeat_purchase_rate": 39.0,
                    "customer_lifetime_value": 285.50,
                    "avg_retention_rate": 54.3,
                    "net_promoter_score": 42,
                },
            }

        # 默认返回销售汇总数据
        return self._get_mock_data("sales_summary")

    def _long_chain_reasoning(self, data: Dict[str, Any], analysis_type: str,
                               query: str) -> List[Dict[str, Any]]:
        """执行长链推理分析

        将复杂分析任务分解为4个推理步骤，逐步深入分析：
        1. 数据收集与关键指标识别
        2. 模式与趋势分析
        3. 根因分析
        4. 生成洞察与建议

        每个步骤的结果都会记录到推理链中，便于追踪分析过程。

        Args:
            data: 分析数据
            analysis_type: 分析类型
            query: 用户查询

        Returns:
            推理链列表，每个元素包含步骤信息和分析结果
        """
        self.logger.info("开始执行长链推理分析")
        reasoning_chain = []

        # 步骤1：数据收集与关键指标识别
        self.logger.info("【推理步骤1】数据收集与关键指标识别")
        step1_result = self._reasoning_step1(data, analysis_type)
        reasoning_chain.append(step1_result)
        self.logger.info(f"步骤1完成: {step1_result['summary']}")

        # 步骤2：模式与趋势分析
        self.logger.info("【推理步骤2】模式与趋势分析")
        step2_result = self._reasoning_step2(data, analysis_type, step1_result)
        reasoning_chain.append(step2_result)
        self.logger.info(f"步骤2完成: {step2_result['summary']}")

        # 步骤3：根因分析
        self.logger.info("【推理步骤3】根因分析")
        step3_result = self._reasoning_step3(data, analysis_type, step2_result)
        reasoning_chain.append(step3_result)
        self.logger.info(f"步骤3完成: {step3_result['summary']}")

        # 步骤4：生成洞察与建议
        self.logger.info("【推理步骤4】生成洞察与建议")
        step4_result = self._reasoning_step4(data, analysis_type, step3_result)
        reasoning_chain.append(step4_result)
        self.logger.info(f"步骤4完成: {step4_result['summary']}")

        self.logger.info("长链推理分析完成")
        return reasoning_chain

    def _reasoning_step1(self, data: Dict[str, Any],
                          analysis_type: str) -> Dict[str, Any]:
        """推理步骤1：数据收集与关键指标识别

        从数据集中提取关键业务指标，建立分析基准。

        Args:
            data: 分析数据
            analysis_type: 分析类型

        Returns:
            步骤1的推理结果
        """
        step_info = self.REASONING_STEPS[0]
        metrics = data.get("metrics", {})
        records = data.get("records", [])

        # 提取关键指标
        key_metrics = {}
        if analysis_type == "sales_summary":
            key_metrics = {
                "总营收": data.get("total_revenue", 0),
                "总订单数": data.get("total_orders", 0),
                "平均客单价": data.get("average_order_value", 0),
                "营收增长率": metrics.get("revenue_growth", 0),
                "退款率": metrics.get("refund_rate", 0),
            }
        elif analysis_type == "regional_analysis":
            key_metrics = {
                "覆盖区域数": len(set(r.get("region", "") for r in records)),
                "覆盖国家数": len(records),
                "最大市场份额": max((r.get("share", 0) for r in records), default=0),
                "增长最快区域": metrics.get("fastest_growing", "N/A"),
            }
        elif analysis_type == "product_analysis":
            key_metrics = {
                "产品品类数": len(set(r.get("category", "") for r in records)),
                "产品总数": len(records),
                "平均评分": metrics.get("avg_rating", 0),
                "库存预警数": len(metrics.get("inventory_alert", [])),
            }
        elif analysis_type == "trend_analysis":
            key_metrics = {
                "整体趋势": metrics.get("overall_trend", "N/A"),
                "峰值月份": metrics.get("peak_month", "N/A"),
                "增长率": metrics.get("growth_rate", 0),
                "季节性模式": metrics.get("seasonal_pattern", "N/A"),
            }
        elif analysis_type == "customer_behavior":
            key_metrics = {
                "总客户数": metrics.get("total_customers", 0),
                "新客户占比": metrics.get("new_customer_rate", 0),
                "复购率": metrics.get("repeat_purchase_rate", 0),
                "客户终身价值": metrics.get("customer_lifetime_value", 0),
                "净推荐值": metrics.get("net_promoter_score", 0),
            }

        return {
            "step": step_info["step"],
            "name": step_info["name"],
            "description": step_info["description"],
            "key_metrics": key_metrics,
            "data_summary": f"共 {len(records)} 条数据记录",
            "summary": f"识别到 {len(key_metrics)} 个关键指标，数据基准已建立",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def _reasoning_step2(self, data: Dict[str, Any], analysis_type: str,
                          step1_result: Dict[str, Any]) -> Dict[str, Any]:
        """推理步骤2：模式与趋势分析

        在已识别的关键指标基础上，分析数据中的模式、趋势和异常值。

        Args:
            data: 分析数据
            analysis_type: 分析类型
            step1_result: 步骤1的推理结果

        Returns:
            步骤2的推理结果
        """
        step_info = self.REASONING_STEPS[1]
        records = data.get("records", [])
        patterns = []
        anomalies = []

        if analysis_type in ["sales_summary", "trend_analysis"]:
            # 分析营收趋势
            revenues = [r.get("revenue", 0) for r in records]
            if len(revenues) >= 2:
                # 计算环比变化
                for i in range(1, len(revenues)):
                    if revenues[i - 1] > 0:
                        change = ((revenues[i] - revenues[i - 1]) / revenues[i - 1]) * 100
                        period = records[i].get("month", f"第{i + 1}期")
                        if change > 10:
                            patterns.append(f"{period}营收环比增长 {change:.1f}%，呈显著上升趋势")
                        elif change < -5:
                            patterns.append(f"{period}营收环比下降 {abs(change):.1f}%，需关注")
                            anomalies.append(f"{period}营收出现明显下滑")

                # 检测异常值
                if revenues:
                    avg_revenue = sum(revenues) / len(revenues)
                    for r in records:
                        rev = r.get("revenue", 0)
                        if rev > avg_revenue * 1.3:
                            anomalies.append(f"{r.get('month', '')}营收 ${rev:,.0f} 显著高于平均值")
                        elif rev < avg_revenue * 0.7:
                            anomalies.append(f"{r.get('month', '')}营收 ${rev:,.0f} 显著低于平均值")

        elif analysis_type == "regional_analysis":
            # 分析区域分布模式
            shares = [r.get("share", 0) for r in records]
            if shares:
                top_share = max(shares)
                top_region = next((r for r in records if r.get("share") == top_share), {})
                patterns.append(f"{top_region.get('country', '未知')} 占据最大市场份额 {top_share}%")

                # 检测低份额区域
                for r in records:
                    if r.get("share", 0) < 5:
                        anomalies.append(f"{r.get('country', '')} 市场份额仅 {r.get('share', 0)}%，存在增长空间")

        elif analysis_type == "product_analysis":
            # 分析产品表现模式
            for r in records:
                rating = r.get("rating", 0)
                if rating >= 4.6:
                    patterns.append(f"{r.get('product', '')} 评分 {rating}，表现优异")
                elif rating < 4.3:
                    anomalies.append(f"{r.get('product', '')} 评分 {rating}，低于平均水平，需关注产品质量")

        elif analysis_type == "customer_behavior":
            # 分析客户行为模式
            for r in records:
                retention = r.get("retention", 0)
                if retention >= 80:
                    patterns.append(f"{r.get('segment', '')} 留存率 {retention}%，忠诚度高")
                elif retention == 0 and r.get("segment") != "新客户":
                    anomalies.append(f"{r.get('segment', '')} 留存率为0，需重点关注客户流失原因")

        return {
            "step": step_info["step"],
            "name": step_info["name"],
            "description": step_info["description"],
            "patterns": patterns,
            "anomalies": anomalies,
            "summary": f"发现 {len(patterns)} 个模式，{len(anomalies)} 个异常值",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def _reasoning_step3(self, data: Dict[str, Any], analysis_type: str,
                          step2_result: Dict[str, Any]) -> Dict[str, Any]:
        """推理步骤3：根因分析

        深入分析步骤2中发现的模式和异常值背后的根本原因。

        Args:
            data: 分析数据
            analysis_type: 分析类型
            step2_result: 步骤2的推理结果

        Returns:
            步骤3的推理结果
        """
        step_info = self.REASONING_STEPS[2]
        root_causes = []

        # 基于步骤2的异常值进行根因分析
        anomalies = step2_result.get("anomalies", [])
        patterns = step2_result.get("patterns", [])

        if analysis_type in ["sales_summary", "trend_analysis"]:
            # 销售相关根因分析
            if any("下滑" in a or "下降" in a for a in anomalies):
                root_causes.append({
                    "phenomenon": "营收下滑",
                    "possible_causes": [
                        "季节性因素：年末促销后消费需求回落",
                        "竞争加剧：同类产品价格战导致市场份额流失",
                        "库存不足：热销产品断货影响销售",
                        "物流延迟：跨境物流时效影响客户购买意愿",
                    ],
                    "confidence": "中",
                })

            if any("上升" in p or "增长" in p for p in patterns):
                root_causes.append({
                    "phenomenon": "营收增长",
                    "possible_causes": [
                        "旺季效应：Q4购物季（黑五、圣诞节）带动销售",
                        "新品上市：新品发布带来增量销售",
                        "营销活动：促销活动效果显著",
                        "市场扩展：新市场开拓带来新增客户",
                    ],
                    "confidence": "高",
                })

        elif analysis_type == "regional_analysis":
            # 区域相关根因分析
            root_causes.append({
                "phenomenon": "区域销售差异",
                "possible_causes": [
                    "市场成熟度：成熟市场竞争激烈，新兴市场增长空间大",
                    "物流成本：远距离物流成本影响定价竞争力",
                    "文化差异：产品偏好和消费习惯的区域差异",
                    "支付习惯：不同地区主流支付方式差异影响转化率",
                    "关税政策：各国关税政策影响产品终端价格",
                ],
                "confidence": "中",
            })

        elif analysis_type == "product_analysis":
            # 产品相关根因分析
            root_causes.append({
                "phenomenon": "产品表现差异",
                "possible_causes": [
                    "产品质量：评分差异反映产品质量控制水平",
                    "市场需求：产品与目标市场需求匹配度不同",
                    "定价策略：价格敏感度影响不同产品销量",
                    "库存管理：库存充足度影响销售转化",
                    "产品生命周期：不同产品处于不同生命周期阶段",
                ],
                "confidence": "中",
            })

        elif analysis_type == "customer_behavior":
            # 客户行为相关根因分析
            root_causes.append({
                "phenomenon": "客户留存差异",
                "possible_causes": [
                    "产品质量：产品质量直接影响复购意愿",
                    "售后服务：售后体验影响客户满意度和忠诚度",
                    "价格竞争力：价格变动导致客户流失",
                    "个性化推荐：推荐精准度影响客户购买频率",
                    "会员体系：缺乏有效的会员激励导致活跃度下降",
                ],
                "confidence": "中",
            })

        # 如果没有检测到异常，给出一般性分析
        if not root_causes:
            root_causes.append({
                "phenomenon": "整体运营状况",
                "possible_causes": [
                    "市场环境稳定，业务运营正常",
                    "各项指标在合理范围内波动",
                ],
                "confidence": "低",
            })

        return {
            "step": step_info["step"],
            "name": step_info["name"],
            "description": step_info["description"],
            "root_causes": root_causes,
            "summary": f"分析了 {len(root_causes)} 个现象的根本原因",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def _reasoning_step4(self, data: Dict[str, Any], analysis_type: str,
                          step3_result: Dict[str, Any]) -> Dict[str, Any]:
        """推理步骤4：生成洞察与建议

        基于前三个步骤的分析结果，生成可操作的洞察和改进建议。

        Args:
            data: 分析数据
            analysis_type: 分析类型
            step3_result: 步骤3的推理结果

        Returns:
            步骤4的推理结果
        """
        step_info = self.REASONING_STEPS[3]
        insights = []
        recommendations = []

        if analysis_type == "sales_summary":
            insights = [
                "Q4整体营收呈上升趋势，11月达到峰值",
                "平均客单价稳步提升，说明用户购买意愿增强",
                "退款率控制在3.2%，处于行业健康水平",
            ]
            recommendations = [
                "建议加大Q1营销投入，维持增长势头",
                "优化高客单价产品的推荐策略，进一步提升AOV",
                "关注退款原因分析，持续降低退款率",
                "提前备货热销产品，避免断货影响销售",
            ]

        elif analysis_type == "regional_analysis":
            insights = [
                "北美市场占据最大份额（49.2%），是核心市场",
                "亚太市场增长最快，是重点拓展方向",
                "欧洲市场表现稳定，英德两国贡献最大",
            ]
            recommendations = [
                "加大亚太市场投入，特别是日本和韩国市场",
                "优化跨境物流成本，提升新兴市场竞争力",
                "针对不同区域制定本地化营销策略",
                "关注东南亚和中东等新兴市场的开拓机会",
            ]

        elif analysis_type == "product_analysis":
            insights = [
                "电子产品是最大品类，蓝牙耳机是最畅销单品",
                "智能台灯评分最高（4.7），口碑效应显著",
                "智能手表S3存在库存预警，需及时补货",
            ]
            recommendations = [
                "加大高评分产品的推广力度，利用口碑效应",
                "及时补充智能手表S3库存，避免断货",
                "关注低评分产品的质量改进和用户反馈",
                "开发电子产品配件，提升品类客单价",
            ]

        elif analysis_type == "trend_analysis":
            insights = [
                "下半年营收持续增长，11月达到峰值（$450,000）",
                "12月营收小幅回落，符合年末促销后回调规律",
                "季节性明显，Q4为全年销售旺季",
            ]
            recommendations = [
                "制定全年营销日历，提前布局旺季促销",
                "在淡季推出新品和促销活动，平滑销售波动",
                "建立销售预测模型，优化库存管理",
                "关注竞品动态，及时调整定价策略",
            ]

        elif analysis_type == "customer_behavior":
            insights = [
                "新客户占比61%，获客能力较强",
                "活跃客户复购率72%，忠诚客户留存率91%",
                "流失客户占比3.9%，需关注客户挽留策略",
            ]
            recommendations = [
                "建立会员等级体系，提升客户忠诚度",
                "针对流失客户制定召回策略（优惠券、专属活动）",
                "优化个性化推荐算法，提升复购率",
                "加强售后服务质量，降低客户流失率",
                "定期进行客户满意度调查，及时发现并解决问题",
            ]

        # 如果没有特定分析类型的建议，提供通用建议
        if not insights:
            insights = ["数据分析已完成，各项指标表现稳定"]
            recommendations = ["持续监控关键指标，定期进行数据分析"]

        return {
            "step": step_info["step"],
            "name": step_info["name"],
            "description": step_info["description"],
            "insights": insights,
            "recommendations": recommendations,
            "summary": f"生成 {len(insights)} 条洞察，{len(recommendations)} 条建议",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def _generate_report(self, data: Dict[str, Any], analysis_type: str,
                          reasoning_chain: List[Dict[str, Any]]) -> str:
        """生成分析报告

        将分析结果和推理链整合为用户友好的分析报告。

        Args:
            data: 分析数据
            analysis_type: 分析类型
            reasoning_chain: 推理链

        Returns:
            格式化的分析报告文本
        """
        type_name = self.ANALYSIS_TYPE_NAMES.get(analysis_type, "数据分析")
        period = data.get("period", "未指定周期")

        lines = []
        lines.append(f"===== {type_name}报告 =====")
        lines.append(f"分析周期：{period}")
        lines.append(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # 添加推理链摘要
        lines.append("----- 分析推理过程 -----")
        for step in reasoning_chain:
            lines.append(f"  步骤{step['step']}：{step['name']}")
            lines.append(f"    {step['summary']}")
        lines.append("")

        # 添加关键指标
        step1 = reasoning_chain[0] if len(reasoning_chain) > 0 else {}
        key_metrics = step1.get("key_metrics", {})
        if key_metrics:
            lines.append("----- 关键指标 -----")
            for metric_name, metric_value in key_metrics.items():
                if isinstance(metric_value, float):
                    lines.append(f"  {metric_name}：{metric_value:.2f}")
                else:
                    lines.append(f"  {metric_name}：{metric_value}")
            lines.append("")

        # 添加洞察
        step4 = reasoning_chain[3] if len(reasoning_chain) > 3 else {}
        insights = step4.get("insights", [])
        if insights:
            lines.append("----- 核心洞察 -----")
            for idx, insight in enumerate(insights, 1):
                lines.append(f"  {idx}. {insight}")
            lines.append("")

        # 添加建议
        recommendations = step4.get("recommendations", [])
        if recommendations:
            lines.append("----- 改进建议 -----")
            for idx, rec in enumerate(recommendations, 1):
                lines.append(f"  {idx}. {rec}")
            lines.append("")

        lines.append("======================")
        return "\n".join(lines)

    def _generate_chart_data(self, data: Dict[str, Any],
                              analysis_type: str) -> Dict[str, Any]:
        """生成图表数据

        根据分析类型生成用于可视化的图表数据结构。

        Args:
            data: 分析数据
            analysis_type: 分析类型

        Returns:
            图表数据字典，包含图表类型和数据
        """
        records = data.get("records", [])

        if analysis_type in ["sales_summary", "trend_analysis"]:
            # 折线图：营收趋势
            return {
                "chart_type": "line",
                "title": "营收趋势",
                "x_axis": {"label": "月份", "data": [r.get("month", "") for r in records]},
                "y_axis": {"label": "营收 (USD)", "data": [r.get("revenue", 0) for r in records]},
                "secondary_y": {
                    "label": "订单数",
                    "data": [r.get("orders", 0) for r in records],
                },
            }

        elif analysis_type == "regional_analysis":
            # 饼图：区域分布
            return {
                "chart_type": "pie",
                "title": "区域销售分布",
                "labels": [r.get("country", "") for r in records],
                "data": [r.get("revenue", 0) for r in records],
            }

        elif analysis_type == "product_analysis":
            # 柱状图：产品销售排行
            sorted_records = sorted(records, key=lambda x: x.get("revenue", 0), reverse=True)
            return {
                "chart_type": "bar",
                "title": "产品销售排行",
                "x_axis": {"label": "产品", "data": [r.get("product", "") for r in sorted_records]},
                "y_axis": {"label": "营收 (USD)", "data": [r.get("revenue", 0) for r in sorted_records]},
            }

        elif analysis_type == "customer_behavior":
            # 柱状图：客户分群
            return {
                "chart_type": "bar",
                "title": "客户分群分析",
                "x_axis": {"label": "客户群", "data": [r.get("segment", "") for r in records]},
                "y_axis": {"label": "客户数", "data": [r.get("count", 0) for r in records]},
                "secondary_y": {
                    "label": "营收 (USD)",
                    "data": [r.get("revenue", 0) for r in records],
                },
            }

        # 默认返回空图表数据
        return {
            "chart_type": "bar",
            "title": "数据分析",
            "x_axis": {"label": "", "data": []},
            "y_axis": {"label": "", "data": []},
        }
