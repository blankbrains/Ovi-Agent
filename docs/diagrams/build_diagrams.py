"""Generate card-style architecture diagrams (SVG) for the Ovi-Agent project guide.

Design language:
  - tinted rounded containers with a coloured border and a numbered badge title
  - white inner cards with a coloured left accent bar, bold title and grey subtitle
  - minimal arrows: only between layers, no dense flowchart wiring
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT = "'Segoe UI', 'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', sans-serif"

PALETTE = {
    "blue":   ("#F4F8FF", "#B9D3F7", "#1F6FEB", "#EAF2FE"),
    "teal":   ("#F0FBF6", "#A9E0C8", "#0F9D6E", "#E4F7EF"),
    "purple": ("#F8F5FF", "#CFC1F5", "#6D4AE0", "#EFE9FE"),
    "amber":  ("#FFFAF0", "#F3D5A5", "#D97A0B", "#FDF0DC"),
    "cyan":   ("#F0FAFD", "#A9DBEA", "#0B8DB3", "#E3F5FA"),
    "rose":   ("#FFF5F5", "#F3BFC1", "#D64550", "#FCE9EA"),
    "slate":  ("#F7F9FC", "#CBD5E1", "#475569", "#EEF2F7"),
}


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def text_width(text: str, size: float) -> float:
    width = 0.0
    for ch in text:
        if ord(ch) > 0x2E80:
            width += size
        elif ch in "il.,:;'| ":
            width += size * 0.32
        else:
            width += size * 0.58
    return width


def wrap(text: str, size: float, max_width: float) -> list[str]:
    lines: list[str] = []
    for raw in text.split("\n"):
        if not raw:
            lines.append("")
            continue
        line = ""
        for ch in raw:
            if text_width(line + ch, size) > max_width and line:
                lines.append(line)
                line = ch
            else:
                line += ch
        lines.append(line)
    return lines


def card(x: float, y: float, w: float, h: float, title: str, sub: str, colour: str,
         title_size: float = 14.5, sub_size: float = 11.5) -> str:
    _, _, accent, tint = PALETTE[colour]
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1"/>',
        f'<rect x="{x}" y="{y + 7}" width="4" height="{h - 14}" rx="2" fill="{accent}"/>',
    ]
    tx = x + 14
    avail = w - 24
    tl = wrap(title, title_size, avail)[:2]
    ty = y + 20
    for i, line in enumerate(tl):
        parts.append(
            f'<text x="{tx}" y="{ty + i * (title_size + 3)}" font-size="{title_size}" font-weight="700" fill="#1F2937">{esc(line)}</text>'
        )
    if sub:
        sy = ty + len(tl) * (title_size + 3) + 1
        sl = wrap(sub, sub_size, avail)[:4]
        for i, line in enumerate(sl):
            parts.append(
                f'<text x="{tx}" y="{sy + i * (sub_size + 4)}" font-size="{sub_size}" fill="#64748B">{esc(line)}</text>'
            )
    return "\n".join(parts)


def container(x: float, y: float, w: float, h: float, num: str, title: str, colour: str) -> str:
    fill, border, accent, _ = PALETTE[colour]
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{border}" stroke-width="1.6"/>\n'
        f'<circle cx="{x + 26}" cy="{y + 24}" r="12" fill="{accent}"/>\n'
        f'<text x="{x + 26}" y="{y + 28.5}" font-size="11.5" font-weight="700" fill="#FFFFFF" text-anchor="middle">{esc(num)}</text>\n'
        f'<text x="{x + 46}" y="{y + 29}" font-size="14" font-weight="700" fill="{accent}">{esc(title)}</text>'
    )


def arrow_down(x: float, y1: float, y2: float, colour: str = "#94A3B8") -> str:
    return (
        f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 7}" stroke="{colour}" stroke-width="1.6"/>\n'
        f'<polygon points="{x - 5},{y2 - 8} {x + 5},{y2 - 8} {x},{y2}" fill="{colour}"/>'
    )


def arrow_right(x1: float, x2: float, y: float, colour: str = "#94A3B8") -> str:
    return (
        f'<line x1="{x1}" y1="{y}" x2="{x2 - 7}" y2="{y}" stroke="{colour}" stroke-width="1.6"/>\n'
        f'<polygon points="{x2 - 8},{y - 5} {x2 - 8},{y + 5} {x2},{y}" fill="{colour}"/>'
    )


def legend(x: float, y: float) -> str:
    items = [
        ("#2F80ED", "桌面端 / 接入"), ("#12B76A", "Host 编排"), ("#7A5AF8", "执行内核"),
        ("#F79009", "Harness 治理"), ("#0BA5EC", "存储与状态"), ("#F04438", "外部与评测"),
    ]
    out, cx = [], x
    for colour, label in items:
        out.append(f'<circle cx="{cx}" cy="{y}" r="5" fill="{colour}"/>')
        out.append(f'<text x="{cx + 10}" y="{y + 4}" font-size="12" fill="#475569">{esc(label)}</text>')
        cx += 22 + text_width(label, 12)
    return "\n".join(out)


def svg_doc(width: int, height: int, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'font-family="{FONT}">\n'
        f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


# ---------------------------------------------------------------- overall ----
def build_overview() -> str:
    W, H = 1500, 1010
    b: list[str] = []
    b.append(legend(28, 30))
    b.append('<text x="1500" y="30" font-size="12" fill="#94A3B8" text-anchor="end">Ovi-Agent · 整体架构</text>')

    # 1 clients
    b.append(container(28, 56, 1444, 128, "01", "桌面端 · Electron + React", "blue"))
    cards = [
        ("💬 对话工作台", "流式回答 · 计划确认 · 多会话"),
        ("📊 运行 Trace", "事件回放 · 用量 · 预算"),
        ("🧠 记忆与知识治理", "候选审核 · Wiki · Skill 实验"),
        ("🔐 审批 / 自动化 / 交付物 / 电脑", "独立置顶审批窗 · 8 个视图"),
    ]
    cw = (1444 - 36 - 3 * 16) / 4
    for i, (t, s) in enumerate(cards):
        b.append(card(46 + i * (cw + 16), 98, cw, 70, t, s, "blue"))
    b.append(arrow_down(750, 184, 214))

    # 2 host
    b.append(container(28, 214, 1444, 122, "02", "Python Host · FastAPI · 127.0.0.1:8765", "teal"))
    cards = [
        ("server.py", "HTTP 端点 · WebSocket /rpc Hub · 生命周期"),
        ("application.py", "70+ RPC · _execute_run · 审批编排 · 自动化"),
        ("JSON-RPC 2.0", "请求/响应 + 服务端事件广播"),
        ("本地鉴权与边界", "仅 loopback · 可信 Host 校验 · artifact 下载"),
    ]
    for i, (t, s) in enumerate(cards):
        b.append(card(46 + i * (cw + 16), 252, cw, 66, t, s, "teal"))
    b.append(arrow_down(750, 336, 366))

    # 3 runtime + harness (side by side)
    b.append(container(28, 366, 706, 300, "03", "执行内核 · Agent Runtime / Loop", "purple"))
    b.append(container(750, 366, 722, 300, "04", "Harness 治理层 · 可插拔策略", "amber"))
    left = [
        ("agent.py · ModelClient", "OpenAI Chat / Responses · Anthropic Messages"),
        ("ToolExecutor", "工具可见性 · plan 白名单 · 审批 · 沙箱路径"),
        ("context.py · ContextManager", "token 估算 · 裁剪 · 滚动摘要"),
        ("runtime_policy.py", "三级预算（80k/100k/120k）· 重复调用守卫"),
        ("computer_guard.py", "电脑操作停滞守卫 · 3 次失败/画面不变"),
    ]
    for i, (t, s) in enumerate(left):
        b.append(card(46, 402 + i * 50, 670, 42, t, s, "purple", 13.5, 10.8))
    right = [
        ("permissions.py", "作用域 run>conversation>global · HMAC 参数绑定"),
        ("sandbox.py · SandboxSupervisor", "Seatbelt · 环境变量白名单 · 拒绝降级"),
        ("checkpoint.py", "模型输入边界 · 步骤边界 · 恢复克隆"),
        ("evidence.py", "工具结果原文 · content_sha256"),
        ("mcp.py · McpManager", "stdio 子进程 · 单 in-flight · 失败不重发"),
    ]
    for i, (t, s) in enumerate(right):
        b.append(card(768, 402 + i * 50, 686, 42, t, s, "amber", 13.5, 10.8))
    b.append(arrow_down(380, 666, 696))
    b.append(arrow_down(1110, 666, 696))

    # 4 store + external
    b.append(container(28, 696, 706, 180, "05", "状态与存储", "cyan"))
    store = [
        ("SQLite WAL", "会话 · Run · 事件 · 检查点 · 证据 · 权限规则"),
        ("Markdown 持久化", "memory/*.md · CORE.md · 可重建 SQLite 投影"),
        ("数据目录", "artifacts · screenshots · skills · settings"),
    ]
    for i, (t, s) in enumerate(store):
        b.append(card(46, 732 + i * 46, 670, 40, t, s, "cyan", 13.5, 10.8))
    b.append(container(750, 696, 722, 180, "06", "模型与外部资源", "rose"))
    ext = [
        ("模型 API", "OpenAI · DeepSeek · Qwen · Anthropic"),
        ("MCP Servers", "沙箱子进程 · 权限 human_approval / allowed / forbidden"),
        ("RSI 容器 / macOS Computer Helper", "Docker 一次性容器 · Swift stdio 辅助进程"),
    ]
    for i, (t, s) in enumerate(ext):
        b.append(card(768, 732 + i * 46, 686, 40, t, s, "rose", 13.5, 10.8))

    b.append('<text x="750" y="930" font-size="12" fill="#64748B" text-anchor="middle">'
             '数据目录默认 backend/.ovi-agent ｜ 工作区默认 backend/workspace ｜ 前端通过 WebSocket /rpc 与 Host 通信</text>')
    return svg_doc(W, H, b)


# ---------------------------------------------------------------- run loop ---
def build_run_loop() -> str:
    W, H = 1500, 700
    b: list[str] = []
    b.append(legend(28, 30))
    b.append('<text x="1500" y="30" font-size="12" fill="#94A3B8" text-anchor="end">一次普通 Coding Run 的执行闭环</text>')

    steps = [
        ("① 接收消息", "conversation.send\n写入用户消息\n创建 Run(pending)", "blue"),
        ("② 预算检查", "token / 模型调用\nwarning → finalizing\n→ exceeded 终止", "amber"),
        ("③ 准备上下文", "ContextManager\nprepare_step\n组装 + 压缩", "purple"),
        ("④ 保存检查点", "模型输入边界\nmodel_messages\nusage / next_step", "cyan"),
        ("⑤ 模型调用", "ModelClient\n流式文本 / 推理\n/tool_calls", "purple"),
    ]
    cw, gap = 256, 28
    for i, (t, s, col) in enumerate(steps):
        x = 28 + i * (cw + gap)
        b.append(card(x, 70, cw, 132, t, s, col, 14.5, 11.5))
        if i < len(steps) - 1:
            b.append(arrow_right(x + cw, x + cw + gap, 136))

    steps2 = [
        ("⑥ 工具执行", "ToolExecutor\n审批 · 沙箱 · 顺序执行\n→ 证据", "blue"),
        ("⑦ 记录与检查点", "tool 消息 · 事件\n步骤后检查点\n→ 下一步", "cyan"),
        ("⑧ 完成", "无 tool_calls\nRun=completed\n广播 agent_completed", "teal"),
        ("⑨ 后处理 post_run", "记忆反思 · 容量维护\nSkill 学习 · RSI 触发", "amber"),
    ]
    for i, (t, s, col) in enumerate(steps2):
        x = 28 + i * (cw + gap)
        b.append(card(x, 300, cw, 132, t, s, col, 14.5, 11.5))
        if i < len(steps2) - 1:
            b.append(arrow_right(x + cw, x + cw + gap, 366))

    # loop-back arrow from ⑦ to ②
    y_from, y_to = 432, 202
    b.append(f'<path d="M {28 + 1 * (cw + gap) + cw / 2} {y_from} L {28 + 1 * (cw + gap) + cw / 2} {y_from + 26} '
             f'L {28 + 0 * (cw + gap) + cw / 2} {y_from + 26} L {28 + 0 * (cw + gap) + cw / 2} {y_from + 52}" '
             f'fill="none" stroke="#94A3B8" stroke-width="1.6" stroke-dasharray="5 4"/>')
    b.append('<text x="750" y="466" font-size="12" fill="#64748B" text-anchor="middle">'
             '循环：每轮 预算检查 → 上下文 → 检查点 → 模型 → 工具 → 检查点（最多 max_steps=12）</text>')

    b.append(container(28, 492, 1444, 170, "G", "循环与预算约束（防失控）", "amber"))
    guards = [
        ("三级预算", "warning 80k/16 次 · finalizing 100k/20 次\nhard 120k/24 次 → run_budget 终止"),
        ("强制收尾", "finalizing 时清空工具声明\n追加 final_instruction，禁止再调工具"),
        ("重复调用守卫", "连续 3 轮相同工具名+参数签名\n→ repeated_tool_call"),
        ("步数上限", "max_steps 默认 12\n超限 → stop_reason=max_steps"),
        ("中断与恢复", "run.interrupt → interrupted\nrun.recover 克隆检查点继续"),
    ]
    gw = (1444 - 36 - 4 * 14) / 5
    for i, (t, s) in enumerate(guards):
        b.append(card(46 + i * (gw + 14), 530, gw, 78, t, s, "amber", 13.5, 10.8))
    return svg_doc(W, H, b)


# ---------------------------------------------------------------- context ----
def build_context() -> str:
    W, H = 1500, 660
    b: list[str] = []
    b.append(legend(28, 30))
    b.append('<text x="1500" y="30" font-size="12" fill="#94A3B8" text-anchor="end">上下文治理 · 每步预算与分层压缩</text>')

    b.append(container(28, 56, 560, 300, "A", "系统提示层 · 固定顺序拼接", "purple"))
    parts = [
        ("基础系统指令", "含模式指令（normal / plan）"),
        ("核心记忆 CORE.md", "稳定事实与偏好"),
        ("长期记忆索引", "最多 5 条已审核摘要线索"),
        ("Wiki 索引 · 任务状态", "已审核项目知识 · 活动 Task Spec"),
        ("Skill 目录 · 滚动摘要", "启用 Skill 摘要 · Run context summary"),
    ]
    for i, (t, s) in enumerate(parts):
        b.append(card(46, 94 + i * 50, 524, 42, t, s, "purple", 13.5, 10.8))

    b.append(container(612, 56, 860, 300, "B", "历史消息 · 每步重新裁剪（分层压缩）", "blue"))
    hist = [
        ("① 工具结果截断", "超限只保留首尾，插入 compacted 标记"),
        ("② 滚动摘要旧前缀", "保留近期 ~working/2，摘要写入 kv 并校验"),
        ("③ 按用户轮次丢弃最早消息", "不拆散 assistant tool_call 与 tool 消息"),
        ("④ 校验 ≤ max_input", "仍超限则抛错，防止静默超窗"),
    ]
    for i, (t, s) in enumerate(hist):
        b.append(card(630, 94 + i * 62, 824, 52, t, s, "blue", 13.5, 10.8))

    b.append(container(28, 386, 1444, 120, "C", "输入预算计算", "teal"))
    budget = [
        ("上下文窗口", "qwen 131072 · claude 200000\ngpt 128000 · deepseek 64000"),
        ("max_input", "max(8192, min(window-8192, window*0.78))"),
        ("working_input", "max(4096, max_input*0.86) 再扣工具声明"),
        ("工具结果预算", "working 的 25%（下限 2048）"),
        ("Token 估算", "ASCII/4 + 非 ASCII + 4 · 消息 +6"),
    ]
    bw = (1444 - 36 - 4 * 14) / 5
    for i, (t, s) in enumerate(budget):
        b.append(card(46 + i * (bw + 14), 424, bw, 68, t, s, "teal", 13.5, 10.5))

    b.append(arrow_down(750, 356, 386, "#94A3B8"))
    b.append(container(28, 532, 1444, 110, "D", "输出与观测", "cyan"))
    out = [
        ("最终模型输入", "system + 裁剪后的历史 → 模型请求"),
        ("context_prepared 事件", "预算分项 · 压缩阶段 · 前后工具结果 token"),
        ("Trace 可视化", "前端运行页展示分项 token 与压缩阶段"),
    ]
    ow = (1444 - 36 - 2 * 16) / 3
    for i, (t, s) in enumerate(out):
        b.append(card(46 + i * (ow + 16), 570, ow, 58, t, s, "cyan", 13.5, 10.8))
    b.append(arrow_down(750, 506, 532, "#94A3B8"))
    return svg_doc(W, H, b)


# ---------------------------------------------------------------- memory -----
def build_memory() -> str:
    W, H = 1500, 700
    b: list[str] = []
    b.append(legend(28, 30))
    b.append('<text x="1500" y="30" font-size="12" fill="#94A3B8" text-anchor="end">记忆体系 · 分层与候选审核生命周期</text>')

    b.append(container(28, 56, 720, 330, "A", "四层记忆 · 分开治理、分别注入", "purple"))
    layers = [
        ("消息 Messages", "会话原文 · 经压缩后进入上下文"),
        ("长期记忆 Memories", "SQLite + memory/*.md · 候选审核后生效"),
        ("核心记忆 CORE.md", "稳定事实与偏好 · 修订保留版本"),
        ("Wiki / Task", "带来源项目知识 · Task Spec 版本绑定"),
    ]
    for i, (t, s) in enumerate(layers):
        b.append(card(46, 94 + i * 68, 684, 58, t, s, "purple", 14, 11.2))

    b.append(container(772, 56, 700, 330, "B", "长期记忆检索 · 最多 5 条已审核摘要", "teal"))
    search = [
        ("FTS5 trigram", "bm25 召回 · 短中文查询 LIKE 兜底"),
        ("向量召回（可选）", "嵌入服务 · 失败降级 FTS5 不阻断 Run"),
        ("RRF 融合", "1/(60+rank) 合并 FTS 与向量排名"),
        ("过滤与注入", "仅 active 且有 review · 摘要线索注入"),
    ]
    for i, (t, s) in enumerate(search):
        b.append(card(790, 94 + i * 68, 664, 58, t, s, "teal", 14, 11.2))

    b.append(container(28, 416, 1444, 250, "C", "候选审核生命周期（长期记忆 / Wiki / Skill）", "amber"))
    flow = [
        ("来源", "post_run 反思\nmemory_create / wiki_propose\n用户手动 propose", "blue"),
        ("candidate 候选", "risk_flags 自动扫描\n敏感信息 / 提示注入\n不进入模型上下文", "amber"),
        ("5 项人工检查", "relevance · source\napplicability\n敏感信息 · 提示注入", "amber"),
        ("active 生效", "写入 FTS / 向量 / Markdown\n进入后续 Run 上下文", "teal"),
        ("版本与隔离", "superseded / archived\nquarantined\n保留版本链可回滚", "cyan"),
    ]
    fw = (1444 - 36 - 4 * 26) / 5
    for i, (t, s, col) in enumerate(flow):
        x = 46 + i * (fw + 26)
        b.append(card(x, 458, fw, 118, t, s, col, 14.5, 11))
        if i < len(flow) - 1:
            b.append(arrow_right(x + fw, x + fw + 26, 516))
    b.append('<text x="750" y="606" font-size="12.5" fill="#64748B" text-anchor="middle">'
             '不通过任一项 → quarantined（不进入上下文）；容量满（active &gt; 50）→ 维护模型按保留分数归档，无模型时只记录 deferred</text>')
    b.append('<text x="750" y="632" font-size="12.5" fill="#64748B" text-anchor="middle">'
             '反思触发条件：内容长度 ≥ 240 或包含持久偏好关键词（prefer / remember / 记住 / 偏好 …）；标题+摘要 Jaccard ≥ 0.72 去重合并</text>')
    return svg_doc(W, H, b)


# ---------------------------------------------------------------- tools ------
def build_tools() -> str:
    W, H = 1500, 640
    b: list[str] = []
    b.append(legend(28, 30))
    b.append('<text x="1500" y="30" font-size="12" fill="#94A3B8" text-anchor="end">工具治理 · 三层工具与审批门</text>')

    b.append(container(28, 56, 470, 320, "A", "常驻核心工具", "teal"))
    core = [
        ("文件", "read_file · list_files · write_file"),
        ("命令与网络", "shell · web_search · get_current_time"),
        ("任务", "task_create · task_update · task_get · task_list"),
        ("发现", "tool_catalog"),
    ]
    for i, (t, s) in enumerate(core):
        b.append(card(46, 96 + i * 66, 434, 56, t, s, "teal", 14, 11))

    b.append(container(518, 56, 470, 320, "B", "可选工具 · tool_catalog 激活", "blue"))
    opt = [
        ("记忆", "memory_* · core_memory_*"),
        ("Wiki / 证据", "wiki_* · evidence_*"),
        ("自动化 / 历史", "automation_* · history_* · session_search"),
        ("网络 / 发布 / Skill", "http_request · artifact_publish · skill_read"),
    ]
    for i, (t, s) in enumerate(opt):
        b.append(card(536, 96 + i * 66, 434, 56, t, s, "blue", 14, 11))

    b.append(container(1008, 56, 464, 320, "C", "动态工具 · 激活后可见", "purple"))
    dyn = [
        ("MCP 工具", "mcp__server__tool · 权限 allowed / human_approval / forbidden"),
        ("电脑操作", "computer_*（observe 之外需审批）"),
        ("按需激活", "每次 tool_catalog 最多激活 8 个 · 恢复时沿用 activated_tools"),
    ]
    for i, (t, s) in enumerate(dyn):
        b.append(card(1026, 96 + i * 80, 428, 70, t, s, "purple", 14, 11))

    b.append(container(28, 406, 1444, 126, "D", "执行前检查顺序（工具侧的强制判断）", "amber"))
    gates = [
        ("① benchmark", "固定 4 个本地仓库工具"),
        ("② plan 白名单", "PLAN_ALLOWED_TOOLS"),
        ("③ 可见性", "核心 ∪ 已激活"),
        ("④ 审批", "permission_rules + HMAC"),
        ("⑤ 沙箱", "路径 / 环境 / 参数"),
        ("⑥ 执行", "记录证据"),
    ]
    gw = (1444 - 36 - 5 * 14) / 6
    for i, (t, s) in enumerate(gates):
        b.append(card(46 + i * (gw + 14), 444, gw, 74, t, s, "amber", 13.5, 10.5))

    b.append(container(28, 552, 1444, 110, "E", "双层边界 · 文件与进程", "rose"))
    bounds = [
        ("文件边界", "SandboxSupervisor.resolve 折叠 .. 与符号链接 · 必须仍在 workspace 内"),
        ("进程边界", "shlex 拆 argv · 环境变量白名单 · macOS Seatbelt · 非 macOS 拒绝降级"),
        ("网络边界", "SSRF 校验解析 IP 拒绝私网/回环 · 重定向复检 · MCP 域名白名单"),
        ("审批作用域", "once / run / conversation / global · 无规则待审批 · 持久规则需系统密钥"),
    ]
    bw = (1444 - 36 - 3 * 14) / 4
    for i, (t, s) in enumerate(bounds):
        b.append(card(46 + i * (bw + 14), 588, bw, 60, t, s, "rose", 13.5, 10.5))
    return svg_doc(W, H, b)


# ---------------------------------------------------------------- skills -----
def build_skills() -> str:
    W, H = 1500, 640
    b: list[str] = []
    b.append(legend(28, 30))
    b.append('<text x="1500" y="30" font-size="12" fill="#94A3B8" text-anchor="end">Skill 自进化 · 人类门控的 RSI 闭环</text>')

    b.append(container(28, 56, 1444, 200, "A", "候选提炼 · 人工审核", "blue"))
    a1 = [
        ("① 成功 Run 轨迹", "≥ 2 个有效工具步骤\n工具名+参数键签名聚合\nJaccard≥0.8 合并"),
        ("② 生成 instructions", "模板或模型蒸馏\n过滤密钥/绝对路径\n扫描风险标记"),
        ("③ skill_candidates", "observing → ready\n永不自动启用\n保留 example_run_ids"),
        ("④ 人工 5 项审核", "relevance / source / applicability\n敏感信息 / 提示注入\n源 Run 必须存在"),
        ("⑤ 通过 / 隔离", "approved 才可进入 RSI\n风险或来源不通过\n→ quarantined"),
    ]
    aw = (1444 - 36 - 4 * 18) / 5
    for i, (t, s) in enumerate(a1):
        x = 46 + i * (aw + 18)
        b.append(card(x, 96, aw, 110, t, s, "blue", 13.5, 10.8))
        if i < len(a1) - 1:
            b.append(arrow_right(x + aw, x + aw + 18, 150))

    b.append(container(28, 276, 1444, 220, "B", "RSI 受控评测（skill_rsi）", "purple"))
    a2 = [
        ("① dev 集 A/B", "单点编辑（anchor 唯一）\n每轮最多 1 处改动\n通过才接受，≤3 轮"),
        ("② 冻结 winner", "回归集对照 incumbent\n禁止再提议\n冻结后不可改"),
        ("③ holdout 集", "≥8 题 · 每题重复 ≥2\n拒绝已暴露样本\n防过拟合/污染"),
        ("④ 统计门槛", "bootstrap 95% CI 下界>0\n符号检验 p≤0.05\n成本端 Bonferroni"),
        ("⑤ 消融与归因", "逐条撤销消融\nShapley 归因\n交互项分析"),
    ]
    for i, (t, s) in enumerate(a2):
        x = 46 + i * (aw + 18)
        b.append(card(x, 316, aw, 110, t, s, "purple", 13.5, 10.8))
        if i < len(a2) - 1:
            b.append(arrow_right(x + aw, x + aw + 18, 370))
    b.append('<text x="750" y="448" font-size="12.5" fill="#64748B" text-anchor="middle">'
             '发布门槛：样本量 · 质量提升 CI 下界 &gt; 0 · token / 调用增幅 ≤ 125% · 无家族退化 · 不劣于无 Skill · 不劣于 incumbent</text>')
    b.append('<text x="750" y="472" font-size="12.5" fill="#64748B" text-anchor="middle">'
             '未通过 → rejected；通过 → awaiting_review；人工复核通过才安装并写入版本历史</text>')

    b.append(container(28, 516, 1444, 100, "C", "发布与回滚", "teal"))
    a3 = [
        ("人工复核 review", "5 项检查全 true · winner_hash 校验"),
        ("版本化安装", "_install_skill · skill_versions 记录"),
        ("rollback", "恢复旧版为新版本 / 停用"),
        ("失败闭环", "rejected / cancelled / failed 保留实验记录"),
    ]
    w3 = (1444 - 36 - 3 * 14) / 4
    for i, (t, s) in enumerate(a3):
        b.append(card(46 + i * (w3 + 14), 552, w3, 50, t, s, "teal", 13.5, 10.8))
    return svg_doc(W, H, b)


def main() -> None:
    builders = {
        "architecture-overview.svg": build_overview,
        "run-loop.svg": build_run_loop,
        "context-governance.svg": build_context,
        "memory-system.svg": build_memory,
        "tool-governance.svg": build_tools,
        "skill-rsi.svg": build_skills,
    }
    for name, fn in builders.items():
        path = OUT / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    sys.exit(main())
