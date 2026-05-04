"""
测试配置和共享 fixtures
"""

import sys
import pytest
from pathlib import Path

# 将项目根目录添加到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture
def sample_order_id():
    return "ORD-20250420-001"


@pytest.fixture
def sample_tracking_number():
    return "JP-EXP-20250420-12345"


@pytest.fixture
def sample_customer_id():
    return "C001"


@pytest.fixture
def sample_product_id():
    return "P001"


@pytest.fixture
def data_service():
    from src.services.data_service import DataService
    return DataService()


@pytest.fixture
def llm_service():
    from src.services.llm_service import LLMService
    return LLMService()


@pytest.fixture
def workflow():
    from src.workflow import ECommerceAgentWorkflow
    return ECommerceAgentWorkflow()
