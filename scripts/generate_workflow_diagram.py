"""
生成 Agent 工作流可视化截图
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'Noto Sans CJK SC', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(1, 1, figsize=(20, 28))
ax.set_xlim(0, 20)
ax.set_ylim(0, 28)
ax.axis('off')
fig.patch.set_facecolor('#0d1117')
ax.set_facecolor('#0d1117')

# 颜色方案
COLORS = {
    'title': '#58a6ff',
    'user_input': '#f0883e',
    'translator': '#3fb950',
    'intent': '#d2a8ff',
    'router': '#f85149',
    'knowledge': '#79c0ff',
    'order': '#56d364',
    'logistics': '#e3b341',
    'aftersale': '#ff7b72',
    'analytics': '#bc8cff',
    'response': '#58a6ff',
    'output': '#3fb950',
    'text': '#c9d1d9',
    'arrow': '#484f58',
    'bg_card': '#161b22',
    'border': '#30363d',
    'highlight': '#1f6feb',
}

def draw_box(ax, x, y, w, h, text, color, icon='', fontsize=11, subtext=None):
    """绘制圆角矩形框"""
    box = FancyBboxPatch((x - w/2, y - h/2), w, h,
                          boxstyle="round,pad=0.15",
                          facecolor=COLORS['bg_card'],
                          edgecolor=color,
                          linewidth=2.5,
                          zorder=3)
    ax.add_patch(box)
    # 左侧色条
    bar = FancyBboxPatch((x - w/2, y - h/2), 0.12, h,
                          boxstyle="round,pad=0.02",
                          facecolor=color,
                          edgecolor='none',
                          zorder=4)
    ax.add_patch(bar)
    display = f"{icon} {text}" if icon else text
    ax.text(x, y + (0.08 if subtext else 0), display,
            ha='center', va='center', fontsize=fontsize,
            color=COLORS['text'], fontweight='bold', zorder=5)
    if subtext:
        ax.text(x, y - 0.25, subtext,
                ha='center', va='center', fontsize=8,
                color='#8b949e', zorder=5)

def draw_arrow(ax, x1, y1, x2, y2, color=None, style='->', lw=2):
    """绘制箭头"""
    c = color or COLORS['arrow']
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=c, lw=lw,
                               connectionstyle='arc3,rad=0'))

def draw_dashed_arrow(ax, x1, y1, x2, y2, color=None):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='->', color=color or COLORS['arrow'],
                               lw=1.5, linestyle='dashed',
                               connectionstyle='arc3,rad=0'))

# ===== 标题 =====
ax.text(10, 27.3, '跨境电商全链路智能运营 Agent 工作流架构',
        ha='center', va='center', fontsize=22, color=COLORS['title'],
        fontweight='bold')
ax.text(10, 26.8, '7 Agents + LangGraph + Long-Chain Reasoning',
        ha='center', va='center', fontsize=12, color='#8b949e')

# 分隔线
ax.plot([1, 19], [26.4, 26.4], color=COLORS['border'], lw=1)

# ===== 用户输入 =====
draw_box(ax, 10, 25.5, 5, 0.8, '用户输入 (多语言)', COLORS['user_input'], '[用户]', 13)

# 箭头
draw_arrow(ax, 10, 25.1, 10, 24.3, COLORS['user_input'])

# ===== 翻译 Agent =====
draw_box(ax, 10, 23.8, 5.5, 0.9, '多语言翻译 Agent', COLORS['translator'], '[翻译]', 12,
         '15种语言实时互译 | 术语保护')
draw_arrow(ax, 10, 23.35, 10, 22.55, COLORS['translator'])

# ===== 意图识别 Agent =====
draw_box(ax, 10, 22.1, 5.5, 0.9, '意图识别 Agent', COLORS['intent'], '[意图]', 12,
         '10种意图 | 实体提取 | 置信度评分')
draw_arrow(ax, 10, 21.65, 10, 20.85, COLORS['intent'])

# ===== 条件路由器 =====
router_y = 20.3
draw_box(ax, 10, router_y, 5, 0.9, '条件路由 (Conditional Router)', COLORS['router'], '[路由]', 12,
         '基于意图动态分发')

# ===== 5个业务 Agent（并行排列）=====
agent_y = 18.5
agent_w = 3.2
agent_h = 1.2
agents_info = [
    (3.5, '知识库检索 Agent', COLORS['knowledge'], '[知识库]', '产品/物流/售后\n政策知识检索'),
    (7, '订单处理 Agent', COLORS['order'], '[订单]', '查询/修改/取消\n自动化处理'),
    (10.5, '物流跟踪 Agent', COLORS['logistics'], '[物流]', '实时追踪\n异常检测告警'),
    (14, '售后处理 Agent', COLORS['aftersale'], '[售后]', '退款自动审核\n退换货流程'),
    (17.5, '数据分析 Agent', COLORS['analytics'], '[分析]', '长链推理\n选品/营销建议'),
]

for ax_x, name, color, icon, sub in agents_info:
    draw_box(ax, ax_x, agent_y, agent_w, agent_h, name, color, icon, 10, sub)
    # 从路由器到各Agent的箭头
    draw_arrow(ax, 10, router_y - 0.45, ax_x, agent_y + 0.6, color, lw=1.8)

# ===== 汇聚到回复生成 =====
response_y = 16.5
draw_box(ax, 10, response_y, 5.5, 0.9, '回复生成 (Response Generator)', COLORS['response'], '[回复]', 12,
         '整合所有Agent结果 | 格式化输出')

for ax_x, _, color, _, _ in agents_info:
    draw_arrow(ax, ax_x, agent_y - 0.6, 10, response_y + 0.45, color, lw=1.5)

# ===== 翻译输出 =====
draw_arrow(ax, 10, response_y - 0.45, 10, 15.55, COLORS['response'])
draw_box(ax, 10, 15.1, 5.5, 0.8, '翻译输出 (翻译回用户语言)', COLORS['translator'], '[翻译]', 12)

# ===== 最终输出 =====
draw_arrow(ax, 10, 14.7, 10, 14.1, COLORS['translator'])
draw_box(ax, 10, 13.7, 4, 0.7, '最终回复输出', COLORS['output'], '[完成]', 13)

# ===== 分隔线：长链推理详解 =====
ax.plot([1, 19], [12.8, 12.8], color=COLORS['border'], lw=1)
ax.text(10, 12.3, '[数据] 数据分析 Agent — 长链推理架构 (Long-Chain Reasoning)',
        ha='center', va='center', fontsize=16, color=COLORS['analytics'], fontweight='bold')

# 长链推理4步骤
lcr_y = 11.0
lcr_w = 3.8
lcr_h = 1.0
lcr_steps = [
    (3, '步骤1: 数据收集', '#3fb950', '[数据]',
     '关键指标识别\n数据基准建立'),
    (7.5, '步骤2: 模式分析', '#58a6ff', '[模式]',
     '趋势发现\n异常值检测'),
    (12, '步骤3: 根因分析', '#d2a8ff', '[根因]',
     '多维归因\n原因推断'),
    (16.5, '步骤4: 洞察生成', '#f0883e', '[洞察]',
     '可操作建议\n选品/营销方案'),
]

for i, (sx, name, color, icon, sub) in enumerate(lcr_steps):
    draw_box(ax, sx, lcr_y, lcr_w, lcr_h, name, color, icon, 10, sub)
    if i < len(lcr_steps) - 1:
        next_sx = lcr_steps[i+1][0]
        draw_arrow(ax, sx + lcr_w/2 - 0.1, lcr_y, next_sx - lcr_w/2 + 0.1, lcr_y, color, lw=2.5)

# ===== 底部信息 =====
ax.plot([1, 19], [9.8, 9.8], color=COLORS['border'], lw=1)

# 技术栈信息
info_y = 9.2
tech_items = [
    ('技术栈', 'Python 3.10 | LangGraph | LangChain | Streamlit | OpenAI API'),
    ('Agent 数量', '7 个专业 Agent 协同工作'),
    ('支持语言', '中文 / 英语 / 日语 / 韩语 / 西班牙语 / 法语 / 德语 等 15 种'),
    ('核心特性', '多 Agent 协作 | 长链推理 | 条件路由 | 多语言互译 | 自动化处理'),
]

for i, (label, value) in enumerate(tech_items):
    y = info_y - i * 0.55
    ax.text(2, y, f'- {label}:', ha='left', va='center', fontsize=10,
            color=COLORS['title'], fontweight='bold')
    ax.text(5.5, y, value, ha='left', va='center', fontsize=10, color=COLORS['text'])

# 核心痛点
pain_y = 6.5
ax.text(10, pain_y + 0.5, '解决的核心痛点',
        ha='center', va='center', fontsize=14, color=COLORS['router'], fontweight='bold')

pains = [
    ('多语言客服时差', '翻译Agent + 24/7自动化', COLORS['translator']),
    ('订单处理繁琐', '订单Agent自动处理', COLORS['order']),
    ('售后响应慢', '售后Agent秒级审核', COLORS['aftersale']),
    ('数据分析不及时', '长链推理深度分析', COLORS['analytics']),
]

for i, (pain, solution, color) in enumerate(pains):
    x = 3 + i * 4.5
    draw_box(ax, x, pain_y - 0.5, 3.8, 0.9, pain, color, '', 9.5, f'→ {solution}')

plt.tight_layout(pad=0.5)
plt.savefig('/workspace/cross-border-ecommerce-agent/assets/agent_workflow.png',
            dpi=180, bbox_inches='tight', facecolor='#0d1117', edgecolor='none')
plt.savefig('/workspace/cross-border-ecommerce-agent/assets/agent_workflow.pdf',
            bbox_inches='tight', facecolor='#0d1117', edgecolor='none')
print("工作流截图已保存到 assets/agent_workflow.png 和 assets/agent_workflow.pdf")
