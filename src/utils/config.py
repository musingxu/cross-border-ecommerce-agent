"""
配置管理模块
从 config.ini 和环境变量加载配置
"""

import os
import configparser
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, field


@dataclass
class LLMConfig:
    """LLM 配置"""
    api_base: str = "https://api.openai.com/v1"
    api_key: str = ""
    model_name: str = "gpt-4o-mini"
    temperature: float = 0.3
    max_tokens: int = 4096
    timeout: int = 60


@dataclass
class AgentConfig:
    """Agent 配置"""
    translator_enabled: bool = True
    supported_languages: list = field(default_factory=lambda: [
        "zh", "en", "ja", "ko", "es", "fr", "de", "pt", "ru", "ar", "th", "vi", "id", "ms", "it"
    ])
    intent_enabled: bool = True
    confidence_threshold: float = 0.75
    knowledge_enabled: bool = True
    similarity_threshold: float = 0.7
    order_enabled: bool = True
    auto_process_limit: int = 100
    logistics_enabled: bool = True
    tracking_interval: int = 300
    anomaly_alert: bool = True
    aftersale_enabled: bool = True
    auto_refund_limit: float = 50.0
    auto_refund_currency: str = "USD"
    analytics_enabled: bool = True
    analysis_depth: str = "deep"


@dataclass
class WorkflowConfig:
    """工作流配置"""
    max_agent_iterations: int = 10
    enable_long_chain_reasoning: bool = True
    enable_parallel_agents: bool = True
    log_level: str = "INFO"


@dataclass
class WebConfig:
    """Web 配置"""
    host: str = "0.0.0.0"
    port: int = 8501
    theme: str = "light"


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file: str = "logs/app.log"
    max_size: int = 10485760
    backup_count: int = 5


class Config:
    """全局配置管理器"""

    _instance: Optional['Config'] = None
    _initialized: bool = False

    def __new__(cls) -> 'Config':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self._config_path = Path(__file__).parent.parent.parent / "config.ini"
        self._parser = configparser.ConfigParser(interpolation=None)
        self._load_config()

        self.llm = self._load_llm_config()
        self.agents = self._load_agent_config()
        self.workflow = self._load_workflow_config()
        self.web = self._load_web_config()
        self.logging = self._load_logging_config()

        # 项目基本信息
        self.app_name = self._parser.get("app", "name", fallback="跨境电商全链路智能运营 Agent")
        self.app_version = self._parser.get("app", "version", fallback="1.0.0")

        # 数据目录
        self.data_dir = Path(__file__).parent.parent.parent / "data"

    def _load_config(self):
        """加载配置文件"""
        if self._config_path.exists():
            self._parser.read(str(self._config_path), encoding='utf-8')

    def _load_llm_config(self) -> LLMConfig:
        """加载 LLM 配置"""
        return LLMConfig(
            api_base=os.getenv("OPENAI_API_BASE", self._parser.get("llm", "api_base", fallback="https://api.openai.com/v1")),
            api_key=os.getenv("OPENAI_API_KEY", ""),
            model_name=os.getenv("OPENAI_MODEL", self._parser.get("llm", "model_name", fallback="gpt-4o-mini")),
            temperature=self._parser.getfloat("llm", "temperature", fallback=0.3),
            max_tokens=self._parser.getint("llm", "max_tokens", fallback=4096),
            timeout=self._parser.getint("llm", "timeout", fallback=60),
        )

    def _load_agent_config(self) -> AgentConfig:
        """加载 Agent 配置"""
        return AgentConfig(
            translator_enabled=self._parser.getboolean("agents", "translator_enabled", fallback=True),
            intent_enabled=self._parser.getboolean("agents", "intent_enabled", fallback=True),
            confidence_threshold=self._parser.getfloat("agents", "confidence_threshold", fallback=0.75),
            knowledge_enabled=self._parser.getboolean("agents", "knowledge_enabled", fallback=True),
            similarity_threshold=self._parser.getfloat("agents", "similarity_threshold", fallback=0.7),
            order_enabled=self._parser.getboolean("agents", "order_enabled", fallback=True),
            logistics_enabled=self._parser.getboolean("agents", "logistics_enabled", fallback=True),
            aftersale_enabled=self._parser.getboolean("agents", "aftersale_enabled", fallback=True),
            analytics_enabled=self._parser.getboolean("agents", "analytics_enabled", fallback=True),
        )

    def _load_workflow_config(self) -> WorkflowConfig:
        """加载工作流配置"""
        return WorkflowConfig(
            max_agent_iterations=self._parser.getint("workflow", "max_agent_iterations", fallback=10),
            enable_long_chain_reasoning=self._parser.getboolean("workflow", "enable_long_chain_reasoning", fallback=True),
            enable_parallel_agents=self._parser.getboolean("workflow", "enable_parallel_agents", fallback=True),
        )

    def _load_web_config(self) -> WebConfig:
        """加载 Web 配置"""
        return WebConfig(
            host=self._parser.get("web", "host", fallback="0.0.0.0"),
            port=self._parser.getint("web", "port", fallback=8501),
            theme=self._parser.get("web", "theme", fallback="light"),
        )

    def _load_logging_config(self) -> LoggingConfig:
        """加载日志配置"""
        return LoggingConfig(
            level=os.getenv("LOG_LEVEL", self._parser.get("logging", "level", fallback="INFO")),
            format=self._parser.get("logging", "format", fallback="%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
            file=self._parser.get("logging", "file", fallback="logs/app.log"),
            max_size=self._parser.getint("logging", "max_size", fallback=10485760),
            backup_count=self._parser.getint("logging", "backup_count", fallback=5),
        )

    def get(self, section: str, key: str, fallback: Any = None) -> Any:
        """获取配置值"""
        return self._parser.get(section, key, fallback=fallback)


def get_config() -> Config:
    """获取全局配置实例"""
    return Config()
