"""
多语言翻译 Agent

负责检测用户输入的语言，将用户消息翻译为英文供内部处理，
并将系统响应翻译回用户的原始语言。支持15种语言，并保护电商术语不被翻译。
"""

import json
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

from ..utils.state import AgentState, IntentType
from ..utils.logger import setup_logger
from ..services.llm_service import LLMService
from ..services.data_service import DataService


class TranslatorAgent:
    """多语言翻译 Agent

    该Agent负责以下功能：
    1. 检测用户输入的原始语言
    2. 将用户消息翻译为英文供内部处理使用
    3. 将系统生成的响应翻译回用户的原始语言
    4. 保护电商相关术语（订单号、产品ID、物流追踪号等）不被翻译

    支持的语言：zh(中文), en(英语), ja(日语), ko(韩语), es(西班牙语),
    fr(法语), de(德语), pt(葡萄牙语), ru(俄语), ar(阿拉伯语),
    th(泰语), vi(越南语), id(印尼语), ms(马来语), it(意大利语)
    """

    # 支持的语言列表及其名称映射
    SUPPORTED_LANGUAGES = {
        "zh": "中文",
        "en": "英语",
        "ja": "日语",
        "ko": "韩语",
        "es": "西班牙语",
        "fr": "法语",
        "de": "德语",
        "pt": "葡萄牙语",
        "ru": "俄语",
        "ar": "阿拉伯语",
        "th": "泰语",
        "vi": "越南语",
        "id": "印尼语",
        "ms": "马来语",
        "it": "意大利语",
    }

    # 语言检测的正则表达式模式（按优先级排序）
    LANGUAGE_PATTERNS = [
        # 阿拉伯语：Unicode范围 0600-06FF
        {"pattern": re.compile(r'[\u0600-\u06FF]'), "lang": "ar"},
        # 日语：平假名和片假名范围
        {"pattern": re.compile(r'[\u3040-\u309F\u30A0-\u30FF]'), "lang": "ja"},
        # 韩语：韩文字母范围
        {"pattern": re.compile(r'[\uAC00-\uD7AF\u1100-\u11FF]'), "lang": "ko"},
        # 泰语：泰文字母范围
        {"pattern": re.compile(r'[\u0E00-\u0E7F]'), "lang": "th"},
        # 中文：CJK统一汉字范围（排除日韩共用字符）
        {"pattern": re.compile(r'[\u4E00-\u9FFF]'), "lang": "zh"},
        # 俄语/西里尔字母
        {"pattern": re.compile(r'[\u0400-\u04FF]'), "lang": "ru"},
        # 越南语：包含特殊声调符号的拉丁字母
        {"pattern": re.compile(r'[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹ]'), "lang": "vi"},
        # 德语：特殊字符
        {"pattern": re.compile(r'[äöüßÄÖÜ]'), "lang": "de"},
        # 法语：特殊字符
        {"pattern": re.compile(r'[àâçéèêëîïôùûüÿæœÀÂÇÉÈÊËÎÏÔÙÛÜŸÆŒ]'), "lang": "fr"},
        # 西班牙语：特殊字符
        {"pattern": re.compile(r'[ñ¿¡Ñ]'), "lang": "es"},
        # 葡萄牙语：特殊字符
        {"pattern": re.compile(r'[ãõçÃÕÇ]'), "lang": "pt"},
        # 意大利语：特殊字符
        {"pattern": re.compile(r'[àèéìíîòóùúÀÈÉÌÍÎÒÓÙÚ]'), "lang": "it"},
    ]

    # 电商术语字典：英文 -> 多语言翻译
    TERMINOLOGY_DICT = {
        "order": {"zh": "订单", "ja": "注文", "ko": "주문", "es": "pedido", "fr": "commande",
                   "de": "Bestellung", "pt": "pedido", "ru": "заказ", "ar": "طلب",
                   "th": "คำสั่งซื้อ", "vi": "đơn hàng", "id": "pesanan", "ms": "pesanan", "it": "ordine"},
        "refund": {"zh": "退款", "ja": "返金", "ko": "환불", "es": "reembolso", "fr": "remboursement",
                    "de": "Rückerstattung", "pt": "reembolso", "ru": "возврат", "ar": "استرداد",
                    "th": "การคืนเงิน", "vi": "hoàn tiền", "id": "pengembalian dana", "ms": "pemulangan wang", "it": "rimborso"},
        "tracking": {"zh": "物流追踪", "ja": "配送追跡", "ko": "배송 조회", "es": "seguimiento", "fr": "suivi",
                      "de": "Sendungsverfolgung", "pt": "rastreamento", "ru": "отслеживание", "ar": "تتبع",
                      "th": "การติดตามพัสดุ", "vi": "theo dõi vận chuyển", "id": "pelacakan", "ms": "penjejakan", "it": "tracciamento"},
        "shipping": {"zh": "配送", "ja": "配送", "ko": "배송", "es": "envío", "fr": "expédition",
                      "de": "Versand", "pt": "envio", "ru": "доставка", "ar": "شحن",
                      "th": "การจัดส่ง", "vi": "giao hàng", "id": "pengiriman", "ms": "penghantaran", "it": "spedizione"},
        "payment": {"zh": "付款", "ja": "支払い", "ko": "결제", "es": "pago", "fr": "paiement",
                     "de": "Zahlung", "pt": "pagamento", "ru": "оплата", "ar": "دفع",
                     "th": "การชำระเงิน", "vi": "thanh toán", "id": "pembayaran", "ms": "pembayaran", "it": "pagamento"},
        "return": {"zh": "退货", "ja": "返品", "ko": "반품", "es": "devolución", "fr": "retour",
                    "de": "Rückgabe", "pt": "devolução", "ru": "возврат", "ar": "إرجاع",
                    "th": "การคืนสินค้า", "vi": "trả hàng", "id": "pengembalian", "ms": "pemulangan", "it": "reso"},
        "product": {"zh": "产品", "ja": "商品", "ko": "상품", "es": "producto", "fr": "produit",
                     "de": "Produkt", "pt": "produto", "ru": "товар", "ar": "منتج",
                     "th": "สินค้า", "vi": "sản phẩm", "id": "produk", "ms": "produk", "it": "prodotto"},
        "customer service": {"zh": "客服", "ja": "カスタマーサポート", "ko": "고객 서비스", "es": "servicio al cliente",
                              "fr": "service client", "de": "Kundendienst", "pt": "atendimento ao cliente",
                              "ru": "служба поддержки", "ar": "خدمة العملاء", "th": "บริการลูกค้า",
                              "vi": "chăm sóc khách hàng", "id": "layanan pelanggan", "ms": "perkhidmatan pelanggan",
                              "it": "servizio clienti"},
    }

    # 需要保护的电商术语正则模式（这些内容不应被翻译）
    PROTECTED_PATTERNS = [
        re.compile(r'ORD-\d{8}-\d{3}'),       # 订单号格式：ORD-XXXXXXXX-XXX
        re.compile(r'TRK[A-Z0-9]{10,}'),       # 物流追踪号格式
        re.compile(r'PID-\d{6}'),              # 产品ID格式
        re.compile(r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b', re.IGNORECASE),  # 邮箱地址
        re.compile(r'\$\d+\.?\d*'),            # 金额格式
        re.compile(r'\d{4}-\d{2}-\d{2}'),      # 日期格式
    ]

    def __init__(self, llm_service: Optional[LLMService] = None,
                 data_service: Optional[DataService] = None):
        """初始化翻译Agent

        Args:
            llm_service: 大语言模型服务实例，用于调用翻译API
            data_service: 数据服务实例，用于获取翻译缓存
        """
        self.llm_service = llm_service
        self.data_service = data_service
        self.logger = setup_logger("TranslatorAgent")
        self.logger.info("翻译Agent初始化完成")

    def __call__(self, state: AgentState) -> Dict[str, Any]:
        """执行翻译处理

        作为LangGraph节点，接收当前状态，执行翻译操作，返回状态更新。

        处理流程：
        1. 从状态中获取用户原始输入
        2. 检测用户语言
        3. 将用户输入翻译为英文（供内部处理）
        4. 如果状态中已有响应内容，将响应翻译回用户语言

        Args:
            state: 当前Agent状态

        Returns:
            包含翻译结果的状态更新字典
        """
        self.logger.info("=" * 50)
        self.logger.info("开始执行翻译处理")
        self.logger.info("=" * 50)

        user_input = state.get("user_input", "")
        response_content = state.get("response", "")

        # 第一步：检测用户语言
        detected_lang = self._detect_language(user_input)
        self.logger.info(f"检测到用户语言: {detected_lang} ({self.SUPPORTED_LANGUAGES.get(detected_lang, '未知')})")

        # 第二步：翻译用户输入为英文
        translated_input = user_input
        if detected_lang != "en" and user_input:
            translated_input = self._translate_to_english(user_input, detected_lang)
            self.logger.info(f"用户输入已翻译为英文: {translated_input}")

        # 第三步：将响应翻译回用户语言
        translated_response = response_content
        if detected_lang != "en" and response_content:
            translated_response = self._translate_from_english(response_content, detected_lang)
            self.logger.info(f"系统响应已翻译为用户语言: {translated_response}")

        # 构建状态更新
        updates = {
            "detected_language": detected_lang,
            "translated_input": translated_input,
            "response": translated_response,
            "current_agent": "translator",
        }

        self.logger.info("翻译处理完成")
        return updates

    def translate_back(self, text: str, target_language: str) -> str:
        """将英文文本翻译回目标语言

        Args:
            text: 英文文本
            target_language: 目标语言代码

        Returns:
            翻译后的文本
        """
        if not text or target_language == "en":
            return text

        # 在 Demo 模式下，直接返回原文（实际生产中应调用 LLM 翻译）
        self.logger.info(f"将回复翻译回用户语言: {target_language}")
        return text

    def _detect_language(self, text: str) -> str:
        """检测输入文本的语言

        基于字符模式匹配来检测语言，优先级从高到低：
        1. 阿拉伯语（最独特的字符集）
        2. 日语（平假名/片假名）
        3. 韩语（韩文字母）
        4. 泰语
        5. 中文（CJK汉字）
        6. 俄语（西里尔字母）
        7. 拉丁语系（通过特殊字符区分法/德/西/葡/意/越）
        8. 默认为英语

        Args:
            text: 待检测的文本

        Returns:
            检测到的语言代码（如 'zh', 'en', 'ja' 等）
        """
        if not text or not text.strip():
            self.logger.warning("输入文本为空，默认使用英语")
            return "en"

        # 遍历语言检测模式，按优先级匹配
        for lang_info in self.LANGUAGE_PATTERNS:
            if lang_info["pattern"].search(text):
                detected = lang_info["lang"]
                self.logger.info(f"通过字符模式检测到语言: {detected}")
                return detected

        # 尝试通过关键词匹配区分印尼语和马来语
        text_lower = text.lower()
        indonesian_markers = ["yang", "dengan", "untuk", "dari", "tidak", "adalah", "ini", "itu"]
        malay_markers = ["saya", "awak", "kami", "mereka", "boleh", "tidak", "sudah", "belum"]

        indo_count = sum(1 for marker in indonesian_markers if marker in text_lower)
        malay_count = sum(1 for marker in malay_markers if marker in text_lower)

        if indo_count >= 2 and indo_count > malay_count:
            self.logger.info("通过关键词匹配检测到印尼语")
            return "id"
        elif malay_count >= 2:
            self.logger.info("通过关键词匹配检测到马来语")
            return "ms"

        # 默认为英语
        self.logger.info("未检测到特殊字符模式，默认为英语")
        return "en"

    def _extract_protected_terms(self, text: str) -> List[str]:
        """提取需要保护的电商术语

        从文本中提取订单号、追踪号、产品ID、邮箱、金额等不应被翻译的内容。

        Args:
            text: 原始文本

        Returns:
            提取到的受保护术语列表
        """
        protected_terms = []
        for pattern in self.PROTECTED_PATTERNS:
            matches = pattern.findall(text)
            protected_terms.extend(matches)

        if protected_terms:
            self.logger.debug(f"提取到受保护术语: {protected_terms}")
        return protected_terms

    def _mask_protected_terms(self, text: str, protected_terms: List[str]) -> str:
        """用占位符替换受保护术语

        在翻译前，将受保护的电商术语替换为占位符，防止被翻译修改。

        Args:
            text: 原始文本
            protected_terms: 需要保护的术语列表

        Returns:
            替换后的文本
        """
        masked_text = text
        self._term_mask_map = {}

        for idx, term in enumerate(protected_terms):
            placeholder = f"[TERM_{idx}]"
            masked_text = masked_text.replace(term, placeholder)
            self._term_mask_map[placeholder] = term

        return masked_text

    def _restore_protected_terms(self, text: str) -> str:
        """恢复被占位符替换的受保护术语

        翻译完成后，将占位符还原为原始术语。

        Args:
            text: 包含占位符的文本

        Returns:
            恢复后的文本
        """
        restored_text = text
        if hasattr(self, '_term_mask_map'):
            for placeholder, original_term in self._term_mask_map.items():
                restored_text = restored_text.replace(placeholder, original_term)
        return restored_text

    def _translate_to_english(self, text: str, source_lang: str) -> str:
        """将文本从源语言翻译为英语

        优先使用LLM服务进行翻译，若无API密钥则使用模拟翻译。

        Args:
            text: 源语言文本
            source_lang: 源语言代码

        Returns:
            英文翻译结果
        """
        # 提取并保护电商术语
        protected_terms = self._extract_protected_terms(text)
        masked_text = self._mask_protected_terms(text, protected_terms)

        # 尝试使用LLM服务翻译
        if self.llm_service and hasattr(self.llm_service, 'is_available') and self.llm_service.is_available():
            try:
                lang_name = self.SUPPORTED_LANGUAGES.get(source_lang, source_lang)
                prompt = (
                    f"请将以下{lang_name}文本翻译为英语。"
                    f"保持电商术语的准确性，不要翻译方括号中的占位符内容。\n\n"
                    f"原文：{masked_text}"
                )
                translated = self.llm_service.chat(prompt)
                result = self._restore_protected_terms(translated)
                self.logger.info("使用LLM服务完成翻译")
                return result
            except Exception as e:
                self.logger.warning(f"LLM翻译失败，回退到模拟翻译: {e}")

        # 模拟翻译（无LLM API密钥时使用）
        result = self._mock_translate(masked_text, source_lang, "en")
        result = self._restore_protected_terms(result)
        self.logger.info("使用模拟翻译完成")
        return result

    def _translate_from_english(self, text: str, target_lang: str) -> str:
        """将文本从英语翻译为目标语言

        优先使用LLM服务进行翻译，若无API密钥则使用模拟翻译。

        Args:
            text: 英文文本
            target_lang: 目标语言代码

        Returns:
            目标语言翻译结果
        """
        # 提取并保护电商术语
        protected_terms = self._extract_protected_terms(text)
        masked_text = self._mask_protected_terms(text, protected_terms)

        # 尝试使用LLM服务翻译
        if self.llm_service and hasattr(self.llm_service, 'is_available') and self.llm_service.is_available():
            try:
                lang_name = self.SUPPORTED_LANGUAGES.get(target_lang, target_lang)
                prompt = (
                    f"请将以下英语文本翻译为{lang_name}。"
                    f"保持电商术语的准确性，不要翻译方括号中的占位符内容。\n\n"
                    f"原文：{masked_text}"
                )
                translated = self.llm_service.chat(prompt)
                result = self._restore_protected_terms(translated)
                self.logger.info("使用LLM服务完成回译")
                return result
            except Exception as e:
                self.logger.warning(f"LLM回译失败，回退到模拟翻译: {e}")

        # 模拟翻译（无LLM API密钥时使用）
        result = self._mock_translate(masked_text, "en", target_lang)
        result = self._restore_protected_terms(result)
        self.logger.info("使用模拟翻译完成回译")
        return result

    def _mock_translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """模拟翻译（用于无LLM API密钥的演示模式）

        在演示模式下，使用简单的术语替换来模拟翻译效果。
        实际项目中应替换为真正的翻译API调用。

        Args:
            text: 待翻译文本
            source_lang: 源语言代码
            target_lang: 目标语言代码

        Returns:
            模拟翻译结果
        """
        self.logger.info(f"执行模拟翻译: {source_lang} -> {target_lang}")

        # 如果源语言和目标语言相同，直接返回原文
        if source_lang == target_lang:
            return text

        # 使用术语字典进行简单替换
        result = text
        for eng_term, translations in self.TERMINOLOGY_DICT.items():
            if target_lang in translations:
                # 英文翻译为其他语言
                if source_lang == "en":
                    result = re.sub(
                        re.compile(rf'\b{re.escape(eng_term)}\b', re.IGNORECASE),
                        translations[target_lang],
                        result
                    )
                # 其他语言翻译为英文
                elif source_lang in translations:
                    result = result.replace(translations[source_lang], eng_term)

        # 如果不是英语到其他语言的翻译，且没有找到对应翻译，返回原文并添加标记
        if source_lang != "en" and target_lang == "en":
            # 添加翻译标记表示这是模拟翻译
            if result == text:
                self.logger.debug(f"未找到匹配的翻译术语，返回原文")

        return result

    def _get_terminology(self, term: str, target_lang: str) -> str:
        """获取术语在目标语言中的翻译

        Args:
            term: 英文术语
            target_lang: 目标语言代码

        Returns:
            目标语言中的术语翻译，若未找到则返回原文
        """
        term_lower = term.lower()
        for eng_term, translations in self.TERMINOLOGY_DICT.items():
            if eng_term == term_lower and target_lang in translations:
                return translations[target_lang]
        return term
