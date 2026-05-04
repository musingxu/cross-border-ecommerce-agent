"""
LLM 服务模块
封装大语言模型调用，支持 OpenAI 兼容 API
"""

import json
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from ..utils.config import get_config, Config
from ..utils.logger import setup_logger

logger = setup_logger("llm_service")


@dataclass
class LLMResponse:
    """LLM 响应"""
    content: str
    model: str
    usage: Dict[str, int]
    finish_reason: str
    raw_response: Optional[Dict] = None


class LLMService:
    """
    LLM 服务类
    封装大语言模型 API 调用，提供统一的接口
    支持 OpenAI 兼容 API（包括 Azure OpenAI、本地部署等）
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self._client = None
        self._initialized = False

    def _initialize_client(self):
        """延迟初始化 LLM 客户端"""
        if self._initialized:
            return

        try:
            from openai import OpenAI

            if not self.config.llm.api_key:
                logger.warning("OPENAI_API_KEY 未设置，将使用模拟模式")
                self._initialized = True
                return

            self._client = OpenAI(
                api_key=self.config.llm.api_key,
                base_url=self.config.llm.api_base,
                timeout=self.config.llm.timeout,
            )
            self._initialized = True
            logger.info(f"LLM 客户端初始化成功: {self.config.llm.api_base}")

        except ImportError:
            logger.warning("openai 包未安装，将使用模拟模式")
            self._initialized = True
        except Exception as e:
            logger.error(f"LLM 客户端初始化失败: {e}")
            self._initialized = True

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict] = None,
    ) -> LLMResponse:
        """
        发送聊天请求

        Args:
            messages: 消息列表 [{"role": "user/assistant/system", "content": "..."}]
            temperature: 采样温度
            max_tokens: 最大 token 数
            response_format: 响应格式（如 {"type": "json_object"}）

        Returns:
            LLMResponse 对象
        """
        self._initialize_client()

        if self._client is None:
            return self._mock_response(messages)

        try:
            kwargs = {
                "model": self.config.llm.model_name,
                "messages": messages,
                "temperature": temperature or self.config.llm.temperature,
                "max_tokens": max_tokens or self.config.llm.max_tokens,
            }
            if response_format:
                kwargs["response_format"] = response_format

            response = self._client.chat.completions.create(**kwargs)
            choice = response.choices[0]

            return LLMResponse(
                content=choice.message.content,
                model=response.model,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                },
                finish_reason=choice.finish_reason,
            )

        except Exception as e:
            logger.error(f"LLM 调用失败: {e}")
            return self._mock_response(messages)

    def _mock_response(self, messages: List[Dict[str, str]]) -> LLMResponse:
        """
        模拟 LLM 响应（用于 Demo 模式）
        在没有 API Key 的情况下提供基本功能
        """
        logger.info("使用模拟 LLM 响应")

        last_message = messages[-1]["content"] if messages else ""

        # 基于关键词的简单模拟响应
        content = self._generate_mock_content(last_message)

        return LLMResponse(
            content=content,
            model="mock-model",
            usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            finish_reason="stop",
        )

    def _generate_mock_content(self, user_input: str) -> str:
        """生成模拟响应内容"""
        input_lower = user_input.lower()

        if "translate" in input_lower or "翻译" in input_lower:
            return json.dumps({
                "translated_text": user_input,
                "source_language": "auto",
                "target_language": "en",
                "confidence": 0.95
            })
        elif "intent" in input_lower or "意图" in input_lower:
            return json.dumps({
                "intent": "general_inquiry",
                "confidence": 0.85,
                "entities": {}
            })
        elif "refund" in input_lower or "退款" in input_lower:
            return json.dumps({
                "action": "refund_approved",
                "reason": "Product quality issue",
                "amount": 49.99,
                "status": "approved"
            })
        else:
            return json.dumps({
                "response": "感谢您的咨询，我已收到您的消息，正在为您处理。",
                "action_taken": "general_response"
            })

    def analyze_with_chain_of_thought(
        self,
        question: str,
        context: str,
        steps: int = 3,
    ) -> str:
        """
        长链推理分析
        通过多步骤推理链深入分析问题

        Args:
            question: 待分析的问题
            context: 相关上下文
            steps: 推理步骤数

        Returns:
            分析结果
        """
        self._initialize_client()

        system_prompt = f"""你是一个专业的跨境电商运营分析师。
请通过 {steps} 个推理步骤来分析以下问题，每个步骤都要基于前一步的结论。

推理步骤要求：
1. 第一步：识别问题中的关键信息和数据点
2. 第二步：分析关键信息之间的关联和趋势
3. 第三步：基于分析得出结论和建议

请以 JSON 格式输出，包含 reasoning_steps 和 conclusion 字段。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"上下文信息：\n{context}\n\n问题：{question}"}
        ]

        response = self.chat(messages, temperature=0.2)
        return response.content
