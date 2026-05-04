"""
日志管理模块
提供统一的日志配置和管理
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional


def setup_logger(
    name: str,
    level: Optional[str] = None,
    log_file: Optional[str] = None,
    log_format: Optional[str] = None,
) -> logging.Logger:
    """
    设置并返回 logger 实例

    Args:
        name: logger 名称
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径
        log_format: 日志格式

    Returns:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 默认配置
    _level = level or "INFO"
    _format = log_format or "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    _file = log_file or "logs/app.log"

    logger.setLevel(getattr(logging, _level.upper(), logging.INFO))

    # 控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, _level.upper(), logging.INFO))
    console_formatter = logging.Formatter(_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # 文件 handler
    if _file:
        log_path = Path(_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            _file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8',
        )
        file_handler.setLevel(getattr(logging, _level.upper(), logging.INFO))
        file_formatter = logging.Formatter(_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


# 预定义 logger
app_logger = setup_logger("cross_border_agent")
agent_logger = setup_logger("agent")
workflow_logger = setup_logger("workflow")
api_logger = setup_logger("api")
