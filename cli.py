"""
跨境电商智能运营 Agent 系统 - CLI 命令行界面

使用 rich 库实现美观的终端输出，click 库处理命令行参数。
支持交互式聊天、演示模式和系统信息查看。
"""

import sys
import time
import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.text import Text
from rich import box

# 将项目根目录添加到 Python 路径，确保能导入 src 模块
sys.path.insert(0, str(__file__).rsplit("/", 1)[0])

from src.workflow import ECommerceAgentWorkflow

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

# 意图类型到颜色的映射（用于终端彩色输出）
INTENT_COLORS = {
    "general_inquiry": "cyan",
    "product_inquiry": "blue",
    "order_status": "green",
    "order_modification": "yellow",
    "order_cancellation": "red",
    "logistics_tracking": "magenta",
    "refund_request": "bold red",
    "return_request": "bold yellow",
    "complaint": "bold red",
    "data_analysis": "bold blue",
    "unknown": "dim",
    "error": "bold red",
}

# 支持的语言列表
SUPPORTED_LANGUAGES = [
    "中文 (zh)", "英语 (en)", "日语 (ja)", "韩语 (ko)",
    "西班牙语 (es)", "法语 (fr)", "德语 (de)", "葡萄牙语 (pt)",
    "俄语 (ru)", "阿拉伯语 (ar)", "泰语 (th)", "越南语 (vi)",
    "印尼语 (id)", "马来语 (ms)", "意大利语 (it)",
]

# 演示模式中的示例查询
DEMO_QUERIES = [
    {"query": "Where is my order ORD-20250420-001?", "lang": "英语", "desc": "物流查询"},
    {"query": "配送需要多长时间？", "lang": "中文", "desc": "一般咨询"},
    {"query": "I want to refund order ORD-20250418-002", "lang": "英语", "desc": "退款申请"},
    {"query": "¿Cuál es su política de devolución?", "lang": "西班牙语", "desc": "退货政策"},
    {"query": "Generate sales analysis report for this month", "lang": "英语", "desc": "数据分析"},
]

# 初始化 rich 控制台
console = Console()


# ==================== 辅助函数 ====================

def create_workflow() -> ECommerceAgentWorkflow:
    """创建工作流实例

    Returns:
        ECommerceAgentWorkflow 实例
    """
    try:
        return ECommerceAgentWorkflow()
    except Exception as e:
        console.print(f"[bold red]工作流初始化失败: {e}[/bold red]")
        sys.exit(1)


def get_intent_color(intent: str) -> str:
    """获取意图类型对应的颜色

    Args:
        intent: 意图类型字符串

    Returns:
        rich 颜色名称
    """
    return INTENT_COLORS.get(intent, "white")


def get_intent_label(intent: str) -> str:
    """获取意图类型的中文标签

    Args:
        intent: 意图类型字符串

    Returns:
        意图的中文描述
    """
    return INTENT_LABELS.get(intent, intent)


def show_welcome_banner(workflow: ECommerceAgentWorkflow):
    """显示欢迎横幅

    展示项目名称、版本号和 Agent 列表概览。

    Args:
        workflow: 工作流实例
    """
    agent_list = workflow.get_agent_info()
    agent_names = "\n".join(
        f"  [bold green]{i+1}.[/bold green] {agent['name']} [dim]({agent['type']})[/dim]"
        for i, agent in enumerate(agent_list)
    )

    banner_text = Text()
    banner_text.append(f"\n{PROJECT_NAME}\n", style="bold cyan")
    banner_text.append(f"版本: {PROJECT_VERSION}\n\n", style="dim")
    banner_text.append("已加载以下智能 Agent:\n", style="bold")
    banner_text.append(agent_names)
    banner_text.append("\n\n输入 [bold yellow]/help[/bold yellow] 查看可用命令\n", style="")

    console.print(Panel(banner_text, title="[bold]欢迎使用[/bold]", border_style="cyan", box=box.DOUBLE))


def show_help():
    """显示帮助信息"""
    help_table = Table(title="可用命令", box=box.ROUNDED, border_style="green")
    help_table.add_column("命令", style="bold yellow", justify="center", width=15)
    help_table.add_column("说明", style="white", width=50)

    help_table.add_row("/help", "显示此帮助信息")
    help_table.add_row("/quit", "退出交互式聊天模式")
    help_table.add_row("/agents", "显示所有 Agent 的详细信息")
    help_table.add_row("/workflow", "显示工作流架构可视化")
    help_table.add_row("/clear", "清空屏幕")

    console.print(help_table)


def show_agents(workflow: ECommerceAgentWorkflow):
    """显示所有 Agent 的详细信息表格

    Args:
        workflow: 工作流实例
    """
    agents = workflow.get_agent_info()

    table = Table(title="智能 Agent 列表", box=box.DOUBLE, border_style="cyan", show_lines=True)
    table.add_column("序号", style="bold", justify="center", width=6)
    table.add_column("Agent 名称", style="bold green", width=20)
    table.add_column("类型", style="bold blue", width=28)
    table.add_column("功能描述", style="white", width=50)

    for i, agent in enumerate(agents, 1):
        table.add_row(str(i), agent["name"], agent["type"], agent["description"])

    console.print(table)


def show_workflow(workflow: ECommerceAgentWorkflow):
    """显示工作流架构可视化

    Args:
        workflow: 工作流实例
    """
    visualization = workflow.get_workflow_visualization()
    console.print(Panel(visualization, title="[bold]工作流架构[/bold]", border_style="magenta", box=box.DOUBLE))


def display_result(result: dict):
    """格式化显示处理结果

    展示回复内容、执行时间、识别意图、检测语言和使用的 Agent 列表。

    Args:
        result: 工作流处理结果字典
    """
    # 显示回复内容
    response = result.get("response", "无回复内容")
    console.print(Panel(Markdown(response), title="[bold green]Agent 回复[/bold green]", border_style="green"))

    # 构建元数据信息
    intent = result.get("intent", "unknown")
    language = result.get("language", "unknown")
    execution_time = result.get("execution_time", 0.0)
    agents_used = result.get("agents_used", [])
    confidence = result.get("confidence", 0.0)

    intent_color = get_intent_color(intent)
    intent_label = get_intent_label(intent)

    meta_text = Text()
    meta_text.append("  执行时间: ", style="dim")
    meta_text.append(f"{execution_time}s\n", style="bold yellow")
    meta_text.append("  识别意图: ", style="dim")
    meta_text.append(f"{intent_label} ({intent})\n", style=intent_color)
    meta_text.append("  置信度:   ", style="dim")
    meta_text.append(f"{confidence:.0%}\n", style="bold" if confidence >= 0.75 else "yellow")
    meta_text.append("  检测语言: ", style="dim")
    meta_text.append(f"{language}\n", style="bold magenta")
    meta_text.append("  使用Agent: ", style="dim")
    if agents_used:
        meta_text.append(", ".join(f"[green]{a}[/green]" for a in agents_used), style="")
    else:
        meta_text.append("无", style="dim")

    console.print(Panel(meta_text, title="[bold blue]处理详情[/bold blue]", border_style="blue"))


# ==================== 交互式聊天命令 ====================

@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="显示版本信息")
@click.pass_context
def main(ctx, version):
    """跨境电商全链路智能运营 Agent 系统 CLI"""
    if version:
        console.print(f"[bold cyan]{PROJECT_NAME}[/bold cyan] [dim]v{PROJECT_VERSION}[/dim]")
        return

    # 如果没有指定子命令，默认执行 chat 命令
    if ctx.invoked_subcommand is None:
        ctx.invoke(chat)


@main.command()
def chat():
    """交互式聊天模式 - 与智能 Agent 进行多轮对话"""
    console.print()
    console.print("[bold cyan]正在初始化工作流...[/bold cyan]")
    workflow = create_workflow()
    show_welcome_banner(workflow)

    while True:
        try:
            # 获取用户输入
            user_input = Prompt.ask("\n[bold green]你[/bold green]")

            # 处理特殊命令
            if user_input.strip().lower() == "/quit":
                console.print("[bold yellow]感谢使用，再见！[/bold yellow]")
                break

            elif user_input.strip().lower() == "/help":
                show_help()
                continue

            elif user_input.strip().lower() == "/agents":
                show_agents(workflow)
                continue

            elif user_input.strip().lower() == "/workflow":
                show_workflow(workflow)
                continue

            elif user_input.strip().lower() == "/clear":
                console.clear()
                show_welcome_banner(workflow)
                continue

            # 跳过空输入
            if not user_input.strip():
                continue

            # 显示用户消息
            console.print(Panel(user_input, title="[bold cyan]用户消息[/bold cyan]", border_style="cyan"))

            # 调用工作流处理
            console.print("[dim]正在处理中...[/dim]")
            result = workflow.process(user_input)

            # 显示结果
            display_result(result)

        except KeyboardInterrupt:
            console.print("\n[bold yellow]检测到中断信号，正在退出...[/bold yellow]")
            break
        except Exception as e:
            console.print(f"[bold red]处理出错: {e}[/bold red]")


@main.command()
def demo():
    """演示模式 - 运行预定义的多语言示例查询序列"""
    console.print()
    console.print("[bold cyan]正在初始化工作流...[/bold cyan]")
    workflow = create_workflow()

    console.print(Panel(
        "[bold]演示模式[/bold]\n\n"
        "本模式将依次执行 5 个预定义的多语言示例查询，\n"
        "展示系统在不同语言和意图下的处理能力。\n\n"
        "每个查询之间有短暂延迟，方便观察处理过程。",
        title="[bold]跨境电商 Agent 演示[/bold]",
        border_style="magenta",
        box=box.DOUBLE,
    ))

    # 存储所有结果用于最终汇总
    all_results = []

    for i, demo in enumerate(DEMO_QUERIES, 1):
        query = demo["query"]
        lang = demo["lang"]
        desc = demo["desc"]

        # 显示查询信息
        console.print()
        console.rule(f"[bold yellow]演示 {i}/{len(DEMO_QUERIES)}: {desc} ({lang})[/bold yellow]")
        console.print(Panel(query, title=f"[bold cyan]查询 {i}[/bold cyan]", border_style="cyan"))

        # 处理查询
        console.print("[dim]正在处理中...[/dim]")
        result = workflow.process(query)

        # 显示结果
        display_result(result)

        # 记录结果用于汇总
        all_results.append({
            "query": query,
            "intent": get_intent_label(result.get("intent", "unknown")),
            "language": result.get("language", "unknown"),
            "execution_time": result.get("execution_time", 0.0),
        })

        # 查询间延迟（最后一个不加延迟）
        if i < len(DEMO_QUERIES):
            time.sleep(1)

    # 显示汇总表格
    console.print()
    console.rule("[bold green]演示汇总[/bold green]")

    summary_table = Table(title="演示结果汇总", box=box.DOUBLE, border_style="green")
    summary_table.add_column("序号", style="bold", justify="center", width=6)
    summary_table.add_column("查询内容", style="cyan", width=45)
    summary_table.add_column("识别意图", style="green", width=15)
    summary_table.add_column("检测语言", style="magenta", width=12)
    summary_table.add_column("耗时", style="yellow", justify="right", width=10)

    for i, res in enumerate(all_results, 1):
        # 截断过长的查询文本
        query_display = res["query"][:42] + "..." if len(res["query"]) > 45 else res["query"]
        summary_table.add_row(
            str(i),
            query_display,
            res["intent"],
            res["language"],
            f"{res['execution_time']}s",
        )

    console.print(summary_table)
    console.print()
    console.print("[bold green]演示完成！[/bold green]")


@main.command()
def info():
    """系统信息 - 显示项目详情、Agent 列表和支持的语言"""
    console.print()
    console.print("[bold cyan]正在初始化工作流...[/bold cyan]")
    workflow = create_workflow()

    # 显示项目基本信息
    info_text = Text()
    info_text.append(f"  项目名称: ", style="dim")
    info_text.append(f"{PROJECT_NAME}\n", style="bold cyan")
    info_text.append(f"  版本号:   ", style="dim")
    info_text.append(f"{PROJECT_VERSION}\n", style="bold")

    console.print(Panel(info_text, title="[bold]项目信息[/bold]", border_style="cyan"))

    # 显示 Agent 列表
    show_agents(workflow)

    # 显示支持的语言
    lang_text = Text()
    lang_text.append("  系统支持以下 ", style="dim")
    lang_text.append(f"{len(SUPPORTED_LANGUAGES)}", style="bold yellow")
    lang_text.append(" 种语言:\n\n", style="dim")

    # 每行显示 5 种语言
    for i in range(0, len(SUPPORTED_LANGUAGES), 5):
        row = "  ".join(f"[green]{lang}[/green]" for lang in SUPPORTED_LANGUAGES[i:i+5])
        lang_text.append(f"  {row}\n")

    console.print(Panel(lang_text, title="[bold]支持的语言[/bold]", border_style="green"))

    # 显示工作流可视化
    show_workflow(workflow)


# ==================== 程序入口 ====================

if __name__ == "__main__":
    main()
