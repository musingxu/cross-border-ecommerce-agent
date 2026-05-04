"""
跨境电商智能运营 Agent 系统 - Streamlit Web 界面

提供基于浏览器的交互式界面，包含智能客服、数据分析、系统架构和关于页面。
使用 streamlit 构建响应式 Web 应用。
"""

import sys
import time
from pathlib import Path

import streamlit as st

# 将项目根目录添加到 Python 路径，确保能导入 src 模块
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.workflow.ECommerceAgentWorkflow import ECommerceAgentWorkflow

# ==================== 页面配置 ====================

st.set_page_config(
    page_title="跨境电商智能运营 Agent",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==================== 全局常量 ====================

# 项目基本信息
PROJECT_NAME = "跨境电商全链路智能运营 Agent"
PROJECT_VERSION = "1.0.0"

# 意图类型到中文描述的映射
INTENT_LABELS = {
    "general_inquiry": "一般咨询",
    "product_inquiry": "产品咨询",
    "order_status": "订单状态查询",
    "order_modification": "订单修改",
    "order_cancellation": "订单取消",
    "logistics_tracking": "物流追踪",
    "refund_request": "退款申请",
    "return_request": "退货申请",
    "complaint": "投诉",
    "data_analysis": "数据分析",
    "unknown": "未知意图",
    "error": "处理异常",
}

# 意图类型到 emoji 的映射
INTENT_EMOJIS = {
    "general_inquiry": "💬",
    "product_inquiry": "🔍",
    "order_status": "📦",
    "order_modification": "✏️",
    "order_cancellation": "❌",
    "logistics_tracking": "🚚",
    "refund_request": "💰",
    "return_request": "🔄",
    "complaint": "⚠️",
    "data_analysis": "📊",
    "unknown": "❓",
    "error": "🔴",
}

# 快捷操作按钮配置
QUICK_ACTIONS = {
    "查询订单": "我想查询订单状态",
    "物流跟踪": "请帮我查询物流信息",
    "退款申请": "我要申请退款",
    "销售分析": "请生成本月销售分析报告",
}

# 数据分析预设选项
ANALYSIS_OPTIONS = {
    "销售概览": {
        "query": "请生成本月销售概览报告，包括总销售额、订单量、客单价等核心指标",
        "icon": "📈",
        "description": "查看整体销售业绩和核心 KPI 指标",
    },
    "区域分析": {
        "query": "请分析各区域的销售表现和市场份额分布",
        "icon": "🌍",
        "description": "对比不同国家/地区的销售数据",
    },
    "产品分析": {
        "query": "请分析各产品类目的销售情况和趋势",
        "icon": "🏷️",
        "description": "了解产品类目的销售排名和趋势",
    },
    "趋势分析": {
        "query": "请分析近期的销售趋势和季节性变化规律",
        "icon": "📉",
        "description": "发现销售趋势和周期性规律",
    },
    "客户行为": {
        "query": "请分析客户购买行为和复购率情况",
        "icon": "👥",
        "description": "洞察客户行为模式和偏好",
    },
}

# 支持的语言列表
SUPPORTED_LANGUAGES = [
    "中文 (zh)", "英语 (en)", "日语 (ja)", "韩语 (ko)",
    "西班牙语 (es)", "法语 (fr)", "德语 (de)", "葡萄牙语 (pt)",
    "俄语 (ru)", "阿拉伯语 (ar)", "泰语 (th)", "越南语 (vi)",
    "印尼语 (id)", "马来语 (ms)", "意大利语 (it)",
]


# ==================== 工作流初始化 ====================

@st.cache_resource
def get_workflow():
    """获取工作流单例实例

    使用 st.cache_resource 确保整个会话中只创建一个工作流实例。

    Returns:
        ECommerceAgentWorkflow 实例
    """
    try:
        return ECommerceAgentWorkflow()
    except Exception as e:
        st.error(f"工作流初始化失败: {e}")
        return None


# ==================== 辅助函数 ====================

def get_intent_label(intent: str) -> str:
    """获取意图类型的中文标签

    Args:
        intent: 意图类型字符串

    Returns:
        意图的中文描述
    """
    return INTENT_LABELS.get(intent, intent)


def get_intent_emoji(intent: str) -> str:
    """获取意图类型对应的 emoji

    Args:
        intent: 意图类型字符串

    Returns:
        对应的 emoji 字符
    """
    return INTENT_EMOJIS.get(intent, "❓")


def init_chat_history():
    """初始化聊天历史记录

    在 session_state 中创建 chat_history 列表（如果不存在）。
    """
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


# ==================== 侧边栏 ====================

def render_sidebar():
    """渲染侧边栏

    包含应用标题、导航菜单、客户 ID 输入和快捷操作按钮。
    """
    with st.sidebar:
        # 应用标题和 Logo
        st.markdown("## 🛒 跨境电商智能运营")
        st.markdown("---")

        # 导航菜单
        st.markdown("### 导航")
        page = st.radio(
            label="页面选择",
            options=["💬 智能客服", "📊 数据分析", "🏗️ 系统架构", "ℹ️ 关于"],
            label_visibility="collapsed",
            key="page_navigation",
        )

        st.markdown("---")

        # 客户 ID 输入（可选）
        st.markdown("### 客户信息")
        customer_id = st.text_input(
            label="客户 ID（可选）",
            placeholder="请输入客户 ID...",
            key="customer_id_input",
        )

        st.markdown("---")

        # 快捷操作按钮
        st.markdown("### 快捷操作")
        for action_name, action_query in QUICK_ACTIONS.items():
            if st.button(action_name, key=f"quick_{action_name}", use_container_width=True):
                st.session_state["quick_action"] = action_query

        return page, customer_id


# ==================== 智能客服页面 ====================

def render_chat_page(workflow: ECommerceAgentWorkflow, customer_id: str):
    """渲染智能客服聊天页面

    提供交互式聊天界面，显示用户消息和 Agent 回复，
    并在可展开区域中展示处理元数据。

    Args:
        workflow: 工作流实例
        customer_id: 客户 ID
    """
    st.markdown("## 💬 智能客服")
    st.caption("与跨境电商智能 Agent 进行多语言对话，支持订单查询、物流跟踪、售后处理等")

    # 初始化聊天历史
    init_chat_history()

    # 处理快捷操作
    if "quick_action" in st.session_state and st.session_state["quick_action"]:
        quick_query = st.session_state.pop("quick_action")
        # 将快捷操作添加到聊天历史并处理
        _process_chat_message(workflow, quick_query, customer_id)
        st.rerun()

    # 显示聊天历史
    for message in st.session_state.chat_history:
        role = message["role"]
        content = message["content"]

        if role == "user":
            with st.chat_message("user"):
                st.markdown(content)
        elif role == "assistant":
            with st.chat_message("assistant"):
                st.markdown(content)

                # 在可展开区域中显示元数据
                if "metadata" in message and message["metadata"]:
                    with st.expander("🔍 处理详情", expanded=False):
                        meta = message["metadata"]
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown(f"**识别意图:** {get_intent_emoji(meta.get('intent', ''))} {get_intent_label(meta.get('intent', 'unknown'))}")
                            st.markdown(f"**检测语言:** {meta.get('language', 'unknown')}")
                        with col2:
                            st.markdown(f"**执行时间:** {meta.get('execution_time', 0)}s")
                            st.markdown(f"**置信度:** {meta.get('confidence', 0):.0%}")

                        agents_used = meta.get("agents_used", [])
                        if agents_used:
                            st.markdown(f"**使用 Agent:** {', '.join(agents_used)}")

    # 聊天输入框
    if prompt := st.chat_input("请输入您的问题..."):
        _process_chat_message(workflow, prompt, customer_id)
        st.rerun()


def _process_chat_message(workflow: ECommerceAgentWorkflow, user_input: str, customer_id: str):
    """处理单条聊天消息

    将用户消息添加到历史记录，调用工作流处理，并将回复添加到历史记录。

    Args:
        workflow: 工作流实例
        user_input: 用户输入文本
        customer_id: 客户 ID
    """
    # 添加用户消息
    st.session_state.chat_history.append({"role": "user", "content": user_input})

    # 调用工作流处理
    with st.spinner("正在处理..."):
        result = workflow.process(user_input, customer_id=customer_id or None)

    # 添加助手回复
    response_text = result.get("response", "抱歉，处理您的请求时出现了问题。")
    st.session_state.chat_history.append({
        "role": "assistant",
        "content": response_text,
        "metadata": {
            "intent": result.get("intent", "unknown"),
            "language": result.get("language", "unknown"),
            "confidence": result.get("confidence", 0.0),
            "execution_time": result.get("execution_time", 0.0),
            "agents_used": result.get("agents_used", []),
        },
    })


# ==================== 数据分析页面 ====================

def render_analytics_page(workflow: ECommerceAgentWorkflow, customer_id: str):
    """渲染数据分析页面

    提供预设分析选项，展示分析结果和 KPI 指标卡片，
    并在可展开区域中显示推理链。

    Args:
        workflow: 工作流实例
        customer_id: 客户 ID
    """
    st.markdown("## 📊 数据分析")
    st.caption("通过长链推理分析销售数据、用户行为和市场趋势，生成智能洞察")

    # 分析选项选择
    st.markdown("### 选择分析类型")
    cols = st.columns(len(ANALYSIS_OPTIONS))

    selected_analysis = None
    for i, (name, info) in enumerate(ANALYSIS_OPTIONS.items()):
        with cols[i]:
            if st.button(
                f"{info['icon']}\n**{name}**",
                key=f"analysis_{name}",
                use_container_width=True,
                help=info["description"],
            ):
                selected_analysis = name

    # 如果用户选择了某个分析类型，执行分析
    if selected_analysis:
        analysis_info = ANALYSIS_OPTIONS[selected_analysis]
        query = analysis_info["query"]

        st.markdown("---")
        st.markdown(f"### {analysis_info['icon']} {selected_analysis}")

        with st.spinner("正在进行深度分析..."):
            result = workflow.process(query, customer_id=customer_id or None)

        # 显示分析结果
        response = result.get("response", "分析完成，暂无详细结果。")

        # KPI 指标卡片
        st.markdown("#### 核心指标")
        kpi_cols = st.columns(4)
        with kpi_cols[0]:
            st.metric(label="总销售额", value="$128,450", delta="+12.5%", delta_color="normal")
        with kpi_cols[1]:
            st.metric(label="订单总量", value="1,234", delta="+8.3%", delta_color="normal")
        with kpi_cols[2]:
            st.metric(label="客单价", value="$104.1", delta="-2.1%", delta_color="inverse")
        with kpi_cols[3]:
            st.metric(label="转化率", value="3.8%", delta="+0.5%", delta_color="normal")

        st.markdown("---")

        # 显示分析回复
        st.markdown("#### 分析报告")
        st.info(response)

        # 显示推理链（可展开）
        reasoning_chain = result.get("reasoning_chain", [])
        if reasoning_chain:
            with st.expander("🔗 查看推理过程", expanded=False):
                for step in reasoning_chain:
                    step_name = step.get("step_name", "未知步骤")
                    step_summary = step.get("summary", "")
                    st.markdown(f"**{step_name}**: {step_summary}")

        # 显示洞察建议
        insights = result.get("insights", [])
        if insights:
            st.markdown("#### 关键洞察")
            for i, insight in enumerate(insights, 1):
                st.success(f"**洞察 {i}**: {insight}")

        # 显示处理元数据
        with st.expander("🔍 分析元数据", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**分析类型:** {selected_analysis}")
                st.markdown(f"**识别意图:** {get_intent_label(result.get('intent', 'unknown'))}")
            with col2:
                st.markdown(f"**执行时间:** {result.get('execution_time', 0)}s")
                st.markdown(f"**推理步骤:** {len(reasoning_chain)} 步")
    else:
        # 未选择分析时显示提示
        st.info("👆 请选择一个分析类型开始分析")


# ==================== 系统架构页面 ====================

def render_architecture_page(workflow: ECommerceAgentWorkflow):
    """渲染系统架构页面

    展示工作流可视化图、Agent 列表和架构描述。

    Args:
        workflow: 工作流实例
    """
    st.markdown("## 🏗️ 系统架构")
    st.caption("了解跨境电商智能运营 Agent 系统的技术架构和工作流设计")

    # 工作流可视化
    st.markdown("### 工作流架构")
    visualization = workflow.get_workflow_visualization()
    st.code(visualization, language=None)

    # Agent 列表
    st.markdown("### Agent 列表")
    agents = workflow.get_agent_info()

    agent_data = []
    for agent in agents:
        agent_data.append({
            "Agent 名称": agent["name"],
            "类型": agent["type"],
            "功能描述": agent["description"],
        })

    st.table(agent_data)

    # 架构描述
    st.markdown("---")
    st.markdown("### 架构特点")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **多 Agent 协同架构**
        - 7 个专业 Agent 各司其职
        - 基于 LangGraph 的状态图编排
        - 条件路由实现智能分发
        - 状态共享保证上下文一致性
        """)

    with col2:
        st.markdown("""
        **长链推理能力**
        - 多步骤深度数据分析
        - 推理过程可追溯
        - 自动根因分析
        - 智能洞察生成
        """)

    st.markdown("""
    **技术栈**
    - **编排框架**: LangGraph（状态图工作流引擎）
    - **大语言模型**: OpenAI GPT-4o-mini（可配置）
    - **多语言支持**: 15 种语言的实时翻译
    - **数据存储**: JSON 文件 + 向量检索
    """)


# ==================== 关于页面 ====================

def render_about_page():
    """渲染关于页面

    展示项目描述、解决的核心痛点和技术特性。
    """
    st.markdown("## ℹ️ 关于")
    st.markdown("---")

    # 项目描述
    st.markdown("### 项目简介")
    st.markdown(f"""
    **{PROJECT_NAME}** (v{PROJECT_VERSION})

    本系统是一个基于大语言模型和多 Agent 协同架构的跨境电商智能运营平台。
    通过 7 个专业 Agent 的协同工作，实现从客户咨询、订单处理、物流跟踪到
    数据分析的全链路智能化运营，有效解决跨境电商场景中的多语言沟通、
    业务流程自动化和数据驱动决策等核心挑战。
    """)

    # 核心痛点
    st.markdown("### 解决的核心痛点")
    st.markdown("---")

    pain_points = [
        ("🌐 多语言沟通障碍", "跨境电商涉及 15+ 种语言，传统客服成本高、效率低。系统内置多语言翻译 Agent，实现实时精准翻译。"),
        ("📦 订单处理效率低", "人工处理订单修改、取消等操作耗时长、易出错。订单处理 Agent 实现自动化处理，响应时间缩短 90%。"),
        ("🚚 物流信息不透明", "跨境物流链路长、节点多，客户难以实时掌握包裹状态。物流跟踪 Agent 提供全链路可视化追踪。"),
        ("🔄 售后流程复杂", "退换货、退款涉及多国政策，处理流程繁琐。售后处理 Agent 自动审核并执行标准化流程。"),
        ("📊 数据分析能力弱", "缺乏对多市场销售数据的深度分析能力。数据分析 Agent 通过长链推理生成智能洞察和决策建议。"),
    ]

    for title, desc in pain_points:
        st.markdown(f"**{title}**")
        st.markdown(desc)
        st.markdown("")

    # 技术特性
    st.markdown("### 技术特性")
    st.markdown("---")

    features = [
        ("LangGraph 工作流编排", "基于状态图的工作流引擎，支持条件路由、并行执行和状态管理"),
        ("长链推理 (Chain-of-Thought)", "数据分析 Agent 采用多步骤推理，从数据收集到洞察生成，过程可追溯"),
        ("意图识别与实体提取", "支持 10 种意图类型的精准识别，自动提取订单号、追踪号等关键实体"),
        ("多语言实时翻译", "支持 15 种语言的实时互译，保留电商领域专业术语的准确性"),
        ("知识库智能检索", "基于语义相似度的知识库检索，快速匹配产品信息、物流政策等"),
    ]

    for feature_name, feature_desc in features:
        st.markdown(f"- **{feature_name}**: {feature_desc}")

    # 版本信息
    st.markdown("---")
    st.caption(f"版本: {PROJECT_VERSION} | 技术栈: Python + LangGraph + Streamlit + Rich")


# ==================== 主入口 ====================

def main():
    """Streamlit 应用主入口函数"""
    # 渲染侧边栏，获取当前页面和客户 ID
    page, customer_id = render_sidebar()

    # 获取工作流实例
    workflow = get_workflow()
    if workflow is None:
        st.error("系统初始化失败，请检查配置后重试。")
        return

    # 根据选择的页面渲染对应内容
    if page == "💬 智能客服":
        render_chat_page(workflow, customer_id)
    elif page == "📊 数据分析":
        render_analytics_page(workflow, customer_id)
    elif page == "🏗️ 系统架构":
        render_architecture_page(workflow)
    elif page == "ℹ️ 关于":
        render_about_page()


# ==================== 程序入口 ====================

if __name__ == "__main__":
    main()
