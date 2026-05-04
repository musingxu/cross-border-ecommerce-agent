"""
Agent 测试
测试各个 Agent 的处理逻辑
"""

import pytest


class TestTranslatorAgent:
    """翻译 Agent 测试"""

    def test_detect_english(self, workflow):
        """测试英语检测"""
        agent = workflow.translator
        state = workflow.translator({
            "user_input": "Where is my order?",
            "detected_language": "",
            "translated_input": "",
            "translated_output": "",
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert state["detected_language"] == "en"

    def test_detect_chinese(self, workflow):
        """测试中文检测"""
        state = workflow.translator({
            "user_input": "我的订单在哪里？",
            "detected_language": "",
            "translated_input": "",
            "translated_output": "",
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert state["detected_language"] == "zh"

    def test_detect_japanese(self, workflow):
        """测试日语检测"""
        state = workflow.translator({
            "user_input": "注文の状況を教えてください",
            "detected_language": "",
            "translated_input": "",
            "translated_output": "",
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert state["detected_language"] == "ja"

    def test_preserve_order_id(self, workflow):
        """测试保留订单号"""
        state = workflow.translator({
            "user_input": "查询订单 ORD-20250420-001 的状态",
            "detected_language": "",
            "translated_input": "",
            "translated_output": "",
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert "ORD-20250420-001" in state.get("translated_input", "") or "ORD-20250420-001" in state.get("user_input", "")


class TestIntentAgent:
    """意图识别 Agent 测试"""

    def test_detect_order_status_intent(self, workflow):
        """测试订单状态意图识别"""
        state = workflow.intent_agent({
            "user_input": "Where is my order?",
            "translated_input": "Where is my order?",
            "detected_language": "en",
            "intent": None,
            "intent_confidence": 0.0,
            "entities": {},
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert state["intent"] is not None
        assert state["intent_confidence"] > 0

    def test_detect_refund_intent(self, workflow):
        """测试退款意图识别"""
        state = workflow.intent_agent({
            "user_input": "I want a refund",
            "translated_input": "I want a refund",
            "detected_language": "en",
            "intent": None,
            "intent_confidence": 0.0,
            "entities": {},
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert state["intent"] is not None

    def test_extract_order_entity(self, workflow):
        """测试订单号实体提取"""
        state = workflow.intent_agent({
            "user_input": "查询订单 ORD-20250420-001",
            "translated_input": "check order ORD-20250420-001",
            "detected_language": "zh",
            "intent": None,
            "intent_confidence": 0.0,
            "entities": {},
            "agent_responses": [],
            "reasoning_chain": [],
        })
        assert "order_id" in state.get("entities", {})


class TestWorkflowIntegration:
    """工作流集成测试"""

    def test_process_english_query(self, workflow):
        """测试英文查询处理"""
        result = workflow.process("Where is my order ORD-20250420-001?")
        assert result["status"] == "success"
        assert result["response"] is not None
        assert result["language"] == "en"
        assert result["intent"] is not None

    def test_process_chinese_query(self, workflow):
        """测试中文查询处理"""
        result = workflow.process("配送需要多长时间？")
        assert result["status"] == "success"
        assert result["response"] is not None
        assert result["language"] == "zh"

    def test_process_logistics_query(self, workflow):
        """测试物流查询"""
        result = workflow.process("Track my shipment JP-EXP-20250420-12345")
        assert result["status"] == "success"
        assert result["intent"] is not None

    def test_process_refund_query(self, workflow):
        """测试退款查询"""
        result = workflow.process("I want to refund my order ORD-20250418-002")
        assert result["status"] == "success"

    def test_process_data_analysis(self, workflow):
        """测试数据分析"""
        result = workflow.process("Generate a sales analysis report")
        assert result["status"] == "success"

    def test_execution_time(self, workflow):
        """测试执行时间合理"""
        result = workflow.process("Hello")
        assert result["execution_time"] >= 0

    def test_workflow_visualization(self, workflow):
        """测试工作流可视化"""
        viz = workflow.get_workflow_visualization()
        assert len(viz) > 0
        assert "翻译" in viz or "Agent" in viz

    def test_agent_info(self, workflow):
        """测试 Agent 信息"""
        agents = workflow.get_agent_info()
        assert len(agents) == 7
        assert any(a["type"] == "TranslatorAgent" for a in agents)
