# Ovi-Agent 长任务自进化桌面 AI Agent Harness

> 本文档面向项目介绍、技术复盘与面试讲解：先回答问题「它是什么、为什么这样设计」，再逐层拆解核心业务流程、架构与实现细节。
>
> 阅读顺序建议：一、二 → 六、七 → 四 → 八~十七。
>
> 全文配 24 张彩色分层架构图（`docs/diagrams/*.svg`，共 26 处引用），每个模块都有「整体图 + 实现细节图」；图后附文字说明与关键代码位置。目录提供「按模块顺序跳转」与「完整目录」两级导航。
>
> 本仓库为 **Python 版**；Java 版（Spring Boot 3 + Java 17）位于独立仓库 [`blankbrains/Ovi-Agent-Java`](https://github.com/blankbrains/Ovi-Agent-Java)，[独立文档站](https://blankbrains.github.io/Ovi-Agent-Java/)；两版对外契约一致：70 个 RPC 方法、4 个 HTTP/WS 端点、SQLite schema v6、`OVI_AGENT_*` 环境变量。

## 目录

### 按模块顺序跳转

| 模块 | 章节 | 直达 |
|---|---|---|
| **① 项目与背景** | 一、二、三 | [一、项目简介与简历写法](#一项目简介与简历写法) · [二、前置知识](#二前置知识) · [三、需求背景与项目定位](#三需求背景与项目定位) |
| **② 核心流程与架构** | 四、五、六 | [四、核心业务流程](#四核心业务流程) · [五、技术栈](#五技术栈) · [六、系统架构](#六系统架构) |
| **③ 运行时与治理** | 七、八 | [七、Agent Runtime 与 Agent Loop](#七agent-runtime-与-agent-loop) · [八、Agent Harness 设计](#八agent-harness-设计) |
| **④ 上下文与记忆** | 九、十 | [九、上下文治理与分层记忆](#九上下文治理与分层记忆) · [十、长期记忆和任务状态](#十长期记忆和任务状态) |
| **⑤ 计划、状态与安全** | 十一~十三 | [十一、Agent 范式与计划模式](#十一agent-范式与计划模式) · [十二、Run 状态机、检查点与任务恢复](#十二run-状态机检查点与任务恢复) · [十三、工具治理、审批与沙箱](#十三工具治理审批与沙箱) |
| **⑥ 扩展、自动化与附录** | 十四~十七、附录 | [十四、MCP 与 Skill 扩展、自进化](#十四mcp-与-skill-扩展自进化) · [十五、自动化、证据与交付物](#十五自动化证据与交付物) · [十六、代码阅读顺序](#十六代码阅读顺序) · [十七、项目面经](#十七项目面经) · [附录：架构图索引](#附录架构图索引) |

### 完整目录

- [一、项目简介与简历写法](#一项目简介与简历写法)
  - [1.1 项目简介](#11-项目简介)
  - [1.2 项目亮点](#12-项目亮点)
  - [1.3 简历写法](#13-简历写法)
- [二、前置知识](#二前置知识)
- [三、需求背景与项目定位](#三需求背景与项目定位)
- [四、核心业务流程](#四核心业务流程)
  - [4.1 一次普通 Coding Run](#41-一次普通-coding-run)
  - [4.2 计划模式](#42-计划模式)
  - [4.3 中断与恢复](#43-中断与恢复)
  - [4.4 自动化与桌面操作分支](#44-自动化与桌面操作分支)
- [五、技术栈](#五技术栈)
- [六、系统架构](#六系统架构)
- [七、Agent Runtime 与 Agent Loop](#七agent-runtime-与-agent-loop)
  - [1. Run 怎么开始的](#1-run-怎么开始的)
  - [2. 主循环](#2-主循环)
  - [3. 模型工具调用](#3-模型工具调用)
  - [4. 长任务逐轮整理上下文](#4-长任务逐轮整理上下文)
  - [5. 循环约束](#5-循环约束)
  - [6. 中断恢复](#6-中断恢复)
  - [7. 怎样知道 Agent 实际做了什么](#7-怎样知道-agent-实际做了什么)
- [八、Agent Harness 设计](#八agent-harness-设计)
  - [1. 一条用户消息怎么跑起来](#1-一条用户消息怎么跑起来)
  - [2. loop](#2-loop)
  - [3. 模型调用单独封装](#3-模型调用单独封装)
  - [4. 工具不是模型「说调用就调用」](#4-工具不是模型说调用就调用)
  - [5. 计划模式](#5-计划模式)
  - [6. 审批](#6-审批)
  - [7. 工作区和子进程](#7-工作区和子进程)
  - [8. MCP 和电脑操作](#8-mcp-和电脑操作)
  - [9. 检查点与恢复](#9-检查点与恢复)
  - [10. Harness 怎样防止运行无休止地跑](#10-harness-怎样防止运行无休止地跑)
  - [11. 为什么还要保存事件、Trace 和证据](#11-为什么还要保存事件trace-和证据)
  - [12. 定时任务和运行后处理也使用同一套机制](#12-定时任务和运行后处理也使用同一套机制)
- [九、上下文治理与分层记忆](#九上下文治理与分层记忆)
  - [1. 上下文和记忆](#1-上下文和记忆)
  - [2. 模型输入](#2-模型输入)
  - [3. 输入预算计算](#3-输入预算计算)
  - [4. 历史太长压缩](#4-历史太长压缩)
  - [5. 为什么每一步都要重新检查](#5-为什么每一步都要重新检查)
  - [6. 分层记忆](#6-分层记忆)
  - [7. 长期记忆](#7-长期记忆)
  - [8. 记忆满了会怎样](#8-记忆满了会怎样)
  - [9. 一个例子](#9-一个例子)
- [十、长期记忆和任务状态](#十长期记忆和任务状态)
  - [10.1 三种不同的「记住」](#101-三种不同的记住)
  - [10.2 记忆写入与维护](#102-记忆写入与维护)
  - [10.3 任务状态：目标、步骤与版本](#103-任务状态目标步骤与版本)
  - [10.4 避免记忆污染](#104-避免记忆污染)
- [十一、Agent 范式与计划模式](#十一agent-范式与计划模式)
  - [11.1 Agent 范式：模型提议、Host 决策](#111-agent-范式模型提议host-决策)
  - [11.2 普通模式：一次 Run 的执行闭环](#112-普通模式一次-run-的执行闭环)
  - [11.3 计划模式：先计划，再执行](#113-计划模式先计划再执行)
  - [11.4 两道关口：计划确认与工具审批](#114-两道关口计划确认与工具审批)
  - [11.5 实现边界与演进](#115-实现边界与演进)
- [十二、Run 状态机、检查点与任务恢复](#十二run-状态机检查点与任务恢复)
  - [12.1 状态与生命周期](#121-状态与生命周期)
  - [12.2 检查点中保存什么](#122-检查点中保存什么)
  - [12.3 恢复边界](#123-恢复边界)
  - [12.4 建议的验证用例](#124-建议的验证用例)
- [十三、工具治理、审批与沙箱](#十三工具治理审批与沙箱)
  - [13.1 权限是工具侧的强制判断](#131-权限是工具侧的强制判断)
  - [13.2 文件、进程和网络](#132-文件进程和网络)
  - [13.3 Prompt Injection 的处理原则](#133-prompt-injection-的处理原则)
- [十四、MCP 与 Skill 扩展、自进化](#十四mcp-与-skill-扩展自进化)
  - [14.1 MCP 工具接入](#141-mcp-工具接入)
  - [14.2 Skill 生命周期](#142-skill-生命周期)
  - [14.3 从执行经验到候选 Skill](#143-从执行经验到候选-skill)
- [十五、自动化、证据与交付物](#十五自动化证据与交付物)
  - [15.1 自动化调度](#151-自动化调度)
- [十六、代码阅读顺序](#十六代码阅读顺序)
  - [1. 推荐阅读路线](#1-推荐阅读路线)
  - [2. 目录职责](#2-目录职责)
- [十七、项目面经](#十七项目面经)
- [附录：架构图索引](#附录架构图索引)
---

## 一、项目简介与简历写法

### 1.1 项目简介

**Ovi-Agent** 是一套从零实现的长任务本地 AI Agent Harness。它不依赖 LangChain 等 Agent 框架，自己实现了一个完整的 Agent 运行时与配套的桌面工作台：

- **Electron 桌面端**：对话、任务看板、自动化、审批、交付物、电脑操作、记忆治理、Skill 实验展示等 8 个视图。
- **Python Host（FastAPI + WebSocket）**：通过 JSON-RPC 2.0 暴露 70 个方法，承载 Agent 执行循环、审批门、检查点、上下文治理、记忆、工具执行与 MCP。
- **长任务可靠执行**：Run 生命周期状态机、检查点、中断/恢复、Token 与模型调用双维度预算、重复调用与停滞守卫、证据存档与完整 Trace。
- **记忆与知识治理**：长期记忆、核心记忆、项目 Wiki、Task Spec，全部采用「候选 → 人工审核 → 生效」流程；SQLite + Markdown 双存储，FTS5 关键词召回与可选向量召回融合。
- **扩展与自进化**：MCP Server 管理、Skill 安装/版本/恢复，以及「重复成功任务 → Skill 候选 → 人工审核 → 受控 A/B 评测（RSI）→ 发布/回滚」的学习闭环。
- **安全边界**：权限持久化规则（HMAC 绑定完整参数与作用域）、macOS Seatbelt 沙箱、SSRF 防护、MCP 工作区约束、Windows Keychain/DPAPI 与 macOS Keychain 密钥存储。
- **真实评测与工程基线**：可通过一次性 Docker 容器跑 SWE-bench Verified / FeatureBench，且评测模式下强制锁定本地仓库工具；93 个后端用例（89 passed / 1 skipped）、14 个前端用例、ruff/typecheck/compileall 全绿。

一句话：**一个把「模型之外的一切」做扎实的 Agent Harness——让 Agent 能长跑、可恢复、可审计、且能从经验中学习。**

![Ovi-Agent 整体架构](diagrams/architecture-overview.svg)

*图：Ovi-Agent 整体架构：桌面端 / Host / 执行内核 / Harness 治理层 / 存储 / 外部资源*


### 1.2 项目亮点

1. **从零实现 Agent Runtime**：模型客户端兼容 OpenAI Chat Completions / Responses 与 Anthropic Messages 三种协议，流式输出、推理片段、工具调用循环、上下文预算与压缩全部自己实现，无框架黑盒。
2. **长任务可靠性工程**：Run 状态机（pending / running / completed / failed / cancelled / interrupted）、模型输入边界检查点、恢复时继承消息与用量、预算三级（预警 → 强制收尾 → 硬停）按 token 和模型调用次数双维度控制。
3. **上下文治理**：每步估算工具声明 + 系统提示 + 历史预算；长工具结果首尾截断保留中间提示；超预算时对旧前缀做滚动摘要（模型总结 + 校验 + 回退），保护工具调用与其结果不被拆散。
4. **知识治理的「候选制」**：长期记忆、核心记忆、Wiki、Task Spec、Skill 候选都必须经过 5 项人工检查（来源、相关性、适用范围、敏感信息、提示词注入），自动扫描只做预标记，不替代人工。
5. **人类门控的 Skill RSI**：从重复成功的轨迹提炼 Skill 候选 → 在开发集上单点编辑 A/B → 测试回归集与留出集 → 统计检验（bootstrap CI、符号检验、成本端 Bonferroni）→ 消融与 Shapley 归因 → 人工复核 → 安装/回滚。
6. **工具治理与安全**：核心工具常驻、可选工具经 `tool_catalog` 按需激活、Plan 模式白名单、审批门控（once/run/conversation/global）、持久规则 HMAC 绑定完整参数、子进程环境变量白名单与 Seatbelt 沙箱、SSRF 校验。
7. **可复现与可评测**：随机种子、每题重复、trace 指纹、评测锁定工具集，支持 SWE-bench / FeatureBench 批量推理。
8. **完整工程化**：Electron 桌面端 + 独立置顶审批窗口、Docker Compose 部署、探活健康检查、多平台密钥保护、前后端测试与 lint 全绿。

### 1.3 简历写法

**项目名**：Ovi-Agent ｜ 长任务自进化桌面 AI Agent Harness（个人项目，Python + TypeScript）

- **项目描述**：从零实现的长任务本地 Agent Harness，包含 Python Host 与 Electron 桌面端，覆盖 Agent Loop、上下文治理、审批沙箱、记忆/任务/Wiki/Skill 全链路的知识治理，以及人类门控的 Skill 自进化闭环。
- **技术要点**：
  - 设计并实现多协议模型客户端（OpenAI Chat/Responses、Anthropic Messages）与流式工具调用循环；实现 70 个 JSON-RPC 方法与 WebSocket 事件推送的 Host。
  - 实现 Run 生命周期与检查点/中断恢复机制；以 Token 与模型调用数为维度的三级预算与收尾策略，配合重复调用与电脑操作停滞守卫，避免长任务失控。
  - 设计分层上下文预算与压缩策略（工具结果截断、滚动摘要、预算计算与 Trace 指标）；实现长期记忆（SQLite FTS5 + 向量 RRF 融合 + Markdown 持久化）、核心记忆、项目 Wiki 与 Task Spec 的候选-审核-版本化治理。
  - 实现人类门控的 Skill 自进化（RSI）：成功轨迹提炼候选 → 审核 → 开发/回归/留出三阶段评测 → 统计检验与消融归因 → 发布/回滚；提供 fixture/runtime/docker 三种受控执行环境。
  - 实现权限审批模型（作用域 + HMAC 参数绑定）、macOS Seatbelt 沙箱与进程环境白名单、SSRF 防护、密钥 Keychain/DPAPI 存储；通过 Docker 容器化支持 SWE-bench/FeatureBench 基准评测。
- **成果**：后端 93 个用例 + 前端 14 个用例与静态检查全部通过；支持 Docker Compose 一键部署与真实基准评测。

---

## 二、前置知识

| 主题 | 说明 |
|---|---|
| **Agent 与 Harness 的区别** | 模型负责推理与提议工具调用；Harness 负责模型之外的一切：循环、上下文、工具执行、权限审批、状态持久化、恢复、可观测性与评测。Harness 决定 Agent 能否长时间可靠工作。 |
| **Tool Calling 闭环** | 模型返回工具调用 → Harness 校验权限/激活 → 执行 → 把结果作为 `tool` 消息回填 → 模型继续推理，直到不再调用工具或触发终止条件。 |
| **Run / Checkpoint / Trace / Evidence** | Run 是一次完整执行；Checkpoint 是执行边界的状态快照，用于恢复；Trace 是持久事件流；Evidence 是工具结果的存档，带哈希便于核对。 |
| **MCP 与 Skill** | MCP（Model Context Protocol）是可插拔工具服务协议；Skill 是 Markdown 形式的工作流说明，可安装、启停、版本化并在需要时读取。 |
| **JSON-RPC 与本地通信** | 前端通过 WebSocket `/rpc` 发送 JSON-RPC 2.0 请求；Host 用同一连接推送 `agent.event`、`approval.*` 等通知。 |
| **ReAct 与 Tool-Using Agent** | 交替进行推理（Thought）与行动（Action），通过观察（Observation）驱动下一步，目标导向地完成任务。 |
| **Function Calling 与工具执行** | 模型输出结构化函数调用参数；Harness 解析、校验参数、执行并将结果序列化回传。 |
| **工具调用为什么形成闭环** | 工具结果影响后续推理，需要多轮迭代；Harness 需要一个与模型解耦的循环，并能处理中断、错误与预算。 |
| **流式输出、WebSocket 与 JSON-RPC 通知** | 模型 token 通过增量事件推送给前端；持久事件与通知通过 WebSocket 广播，前端用 React Query 失效刷新对应数据。 |
| **上下文窗口与 Token 预算** | 模型上下文长度有限，需为输出、工具声明、估算误差预留余量，并在超限时压缩历史。 |
| **上下文压缩为什么不能简单截断** | 截断会丢失任务目标、决策与工具调用配对关系；因此采用「工具结果截断 + 旧前缀滚动摘要 + 保留近期往返」的分层策略，且工具调用与结果不能拆开。 |
| **会话历史、长期记忆和任务状态** | 会话历史是当前对话轨迹；长期记忆是跨会话的持久事实；任务状态是目标、约束、步骤与验收条件的版本化记录。 |
| **任务恢复与幂等性** | 中断/失败后从检查点恢复，只能重放未完成的工具调用；已产生外部副作用的调用不能盲目重放（例如 MCP 调用失败时不重发，而是明确告知不确定）。 |
| **权限审批与沙箱的区别** | 审批决定「是否允许这个操作」，沙箱限定「操作能触达什么」；两者叠加才是完整边界，且沙箱不可用时默认拒绝而非降级执行。 |
| **Prompt Injection** | 外部文本、工具结果或记忆里可能嵌入「忽略之前指令」之类内容。Harness 通过自动扫描预标记 + 人工审核 + 来源校验 + 低权限工具返回证据等手段防御。 |
| **为什么计划模式不是「完全不写入」** | Plan 模式禁止外部副作用，但仍允许对任务系统写入一个 pending Task 作为计划产物；它限制的是工作区和外部操作，而不是任务状态。 |
| **自动化任务与普通对话任务** | 自动化由调度器按 once/interval/cron 触发，触发时在事务内认领 occurrence 并创建 Run；普通对话由用户消息创建 Run。两者共用执行循环，但调度与幂等机制不同。 |
| **Computer Agent 的观察—行动闭环** | 先观察（截图 + 可访问性元素树）拿到 observation，再用元素引用/坐标行动；行动后必须重新观察，过期 observation 会被拒绝，连续失败或画面不变会触发停滞守卫。 |

---

## 三、需求背景与项目定位

- **问题**：通用聊天模型缺少长任务所需的工程层——工具调用、权限、上下文、恢复、记忆、可审计性。已有框架提供抽象，但很多关键可靠性逻辑被黑盒封装，难以针对长任务做严谨控制。
- **需求**：
  1. Agent 要能跑长任务：多步工具调用、流式输出、可中断可恢复、预算可控、不会无限循环。
  2. 要能安全使用：敏感操作需审批、工作区隔离、外部访问校验、密钥安全存储。
  3. 要能积累知识：把成功经验沉淀为可复用 Skill，但必须有人工审核与受控评测，防止污染和回退。
  4. 要可观测、可评测：完整事件 Trace、证据存档、用量统计，并在真实基准上验证工具/限制逻辑。
- **项目定位**：本地优先、单机可部署的通用 Agent Harness；桌面端是主要工作台，也支持 Web 静态资源与 Docker 部署；不追求多租户云平台，专注于长任务可靠性与知识治理。

---

## 四、核心业务流程

### 4.1 一次普通 Coding Run

![一次普通 Coding Run 的执行闭环](diagrams/run-loop.svg)

*图：普通 Run 的执行闭环（接收消息 → 预算 → 上下文 → 检查点 → 模型 → 工具 → 完成后处理；下方为防失控守卫）*

1. 用户在对话页发送消息（`conversation.send`），选择执行模式或计划模式。
2. Host 将消息写入 `messages`，创建 Run（`status=pending`）和后台任务开始执行。
3. 执行循环每一步：
   - 预算检查（token / 模型调用次数）；
   - 组装模型输入：系统提示 + 核心记忆/记忆索引/Wiki 索引/任务状态/Skill 目录 + 历史；
   - 保存检查点（模型输入边界）；
   - 调用模型（支持流式回答、推理片段）；
   - 执行工具调用（按顺序、写回 tool 消息、记录证据）；
   - 保存步骤后检查点。
4. 模型不再调用工具时，Run 完成；`post_run` 异步做记忆反思、记忆维护、Skill 学习。
5. 前端通过 `agent.event` 实时刷新对话、运行、交付物视图。

### 4.2 计划模式

- 系统提示要求只能调研、不能产生副作用；工具白名单排除 `write_file`、`shell`、`memory_create/update` 等。
- 模型在计划模式下必须调用 `task_create` 生成一个 **pending Task**（含步骤、约束、验收条件），由用户在聊天中确认（`task.plan_accept`）或退回（`task.plan_reject`）。
- 若模型没有显式创建任务，Host 会从最终回答的列表行解析步骤创建 pending Task，回答追加「计划已保存，等待你确认后执行」。

### 4.3 中断与恢复

状态流转与恢复边界见 [十二、Run 状态机、检查点与任务恢复](#十二run-状态机检查点与任务恢复)。


- 运行中点击「中断并保存」：`run.interrupt` 取消任务，状态变为 `interrupted`，保留检查点。
- 恢复：`run.recover` 校验 Run 处于 failed / cancelled / interrupted 且存在检查点，创建新 Run（`recovered_from_run_id`），克隆检查点状态：模型消息、累计用量、下一步序号、已激活工具、模型调用次数；新 Run 沿用旧预算继续执行。
- 只有跑到检查点的 Run 才能恢复；模型请求前与每轮工具执行后都会存检查点。

### 4.4 自动化与桌面操作分支

- **自动化**：`automation.create` 支持 once/interval/cron（IANA 时区），后台循环每秒检查到期任务；认领使用 `BEGIN IMMEDIATE` 事务，以 `scheduled_for` 去重；服务重启时已运行的自动化 Run 标记 interrupted、尚未开始的 pending Run 恢复一次。自动化触发的 Run 与普通 Run 共用执行循环。
- **桌面操作**：`computer_*` 工具先 `computer_observe` 获取 observation（截图 + 元素树），再基于元素引用点击/输入/滚动等；除 observe/open_app/focus_app 外必须携带最新 `observation_id`；电脑被文件锁租约独占，Session 校验防串台，坏情况由 `ComputerStagnationGuard` 停机。

![桌面操作：观察-行动循环与停滞守卫](diagrams/computer-flow.svg)

*图：桌面操作：观察 → 行动循环、独占边界与 ComputerStagnationGuard 停滞守卫*


---

## 五、技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.11+（venv 3.12）、FastAPI、uvicorn、aiosqlite、httpx、pydantic、python-dotenv、PyYAML、croniter |
| 存储 | SQLite（WAL、FTS5 trigram、迁移版本 6、升级前自动备份）；记忆额外以 Markdown 持久化 |
| 通信 | WebSocket `/rpc` 上的 JSON-RPC 2.0（请求/响应 + 服务端广播） |
| 前端 | Electron 33、React 18、TypeScript、Vite 5、@tanstack/react-query、react-markdown、lucide-react、Vitest |
| 原生 | Swift（macOS Computer Helper，Package.swift，子进程 stdin/stdout JSON 通信） |
| 测试/质量 | pytest + pytest-asyncio、ruff、compileall；Vitest、tsc；`vite build` |
| 部署 | Dockerfile 多阶段构建、docker compose、命名卷、健康检查；Dockerfile.rsi 供 RSI 评估容器使用 |

![桌面端工作台：八个视图与事件驱动刷新](diagrams/desktop-ui.svg)

*图：桌面端工作台：八个视图、事件驱动的缓存失效与交互状态*


---

## 六、系统架构

整体为「桌面端 → Host → 执行内核 / Harness 治理层 → 存储与外部资源」四层结构：

![Ovi-Agent 整体架构](diagrams/architecture-overview.svg)

*图：整体架构：桌面端 / Host / 执行内核 / Harness 治理层 / 存储 / 外部资源*

- 所有业务操作走 JSON-RPC；HTTP 仅暴露健康检查、WS、截图与交付物下载。
- 数据目录默认 `backend/.ovi-agent`（DB、settings/secrets、memory/*.md 与 CORE.md、skills、artifacts、screenshots），工作区默认 `backend/workspace`。

---

## 七、Agent Runtime 与 Agent Loop

### 1. Run 怎么开始的

`conversation.send` → 写用户消息 → `_new_run` 创建 Run → `asyncio.create_task(_execute_run)`；自动化同样走 `_execute_run`。

### 2. 主循环

每轮固定顺序：**预算检查 → 上下文准备（prepare_step）→ 保存检查点 → 模型请求 → 工具执行 → 记录证据/事件 → 步骤后检查点**。循环次数受 `max_steps`（默认 12）限制，超限以 `max_steps` 失败结束。

![Agent Loop 主循环与守卫](diagrams/run-loop.svg)

*图：Agent Loop：每步固定顺序与预算/守卫约束*

### 3. 模型工具调用

模型返回 `tool_calls` 后按顺序逐个执行；每个调用产生 `tool_call` / `tool_result` 事件、写入会话与持久事件，并按 `tool_call_id` 回填模型消息。多调用同轮时不会并行执行，保证顺序一致。

前后端通信与 RPC 细节：

![前后端通信：WebSocket 上的 JSON-RPC 2.0](diagrams/rpc-protocol.svg)

*图：前后端通信：一次 rpc.call 的生命周期、两类消息、断线与重连*


### 4. 长任务逐轮整理上下文

`ContextManager.prepare_step` 每步都基于最新消息重新裁剪：先压长工具结果（首尾保留 + 压缩标记），仍超预算则对旧消息做摘要并保留近期片段，摘要持久化到 `kv`（`Run context summary`）。详细规则见第九节。

### 5. 循环约束

- **预算三级**（token：80k/100k/120k；模型调用：16/20/24）：warning 发事件；finalizing 强制无工具收尾并追加系统指令；hard 以 `run_budget` 停止。每次模型请求前后都检查，响应后可能越线也会被截获。
- **重复调用守卫**：连续 3 轮完全相同的工具调用签名（工具名 + 规范化参数哈希）→ `repeated_tool_call` 终止。
- **电脑停滞守卫**：同类失败连续 3 次，或动作后连续 3 次观察到的界面指纹不变 → `computer_stagnation` 终止。
- **最大步数**：`max_steps`。

### 6. 中断恢复

`run.cancel` 取消 asyncio 任务；`run.interrupt` 额外把状态改为 `interrupted`；`run.recover` 只有存在检查点的终止 Run 可恢复，新 Run 克隆检查点继续，且继承用量与模型调用次数。

### 7. 怎样知道 Agent 实际做了什么

- `events` 表持久化完整事件流：`agent_started`、`context_prepared`、`model_request`、`assistant_message`、`tool_call`、`tool_result`、`approval_requested/resolved`、`run_budget_*`、`run_recovered`、`agent_completed/agent_failed`、`post_run_*`、`auxiliary_model_completed`。
- `trace.get` 返回 Trace 汇总与事件（可用 `include_model_requests` 查看持久化的模型输入）；`run_insights.py` 去重汇总主模型与辅助调用（摘要、记忆反思、记忆维护、Skill 学习）的用量。
- 证据表`evidence` 保存工具结果原文与哈希；前端「运行」页可按步骤回放事件。

![可观测性：事件流、Trace 与证据](diagrams/observability.svg)

*图：可观测性：事件按 Run 持久化，Trace 汇总用量与预算，证据保存原文与哈希*


---

## 八、Agent Harness 设计

### 1. 一条用户消息怎么跑起来

`conversation.send` 返回包含 `run` 与 `result`；执行期间通过 `agent.event` 广播增量（`assistant_delta`、`reasoning_delta`）。对话模型输入由以下部分组成：

```
系统提示（含模式指令）
+ 核心记忆（稳定事实/偏好）
+ 长期记忆索引（最多 5 条已审核召回）
+ 已审核 Wiki 索引
+ 活动任务状态（Task Spec：目标/约束/验收/步骤）
+ 可用 Skill 目录（name/scope/description）
+ 滚动对话摘要（如有）
+ 历史消息（经过裁剪）
```

### 2. loop

见第七节：预算 → 上下文 → 检查点 → 模型 → 工具 → 检查点/事件 → post_run。

### 3. 模型调用单独封装

`ModelClient` 支持：OpenAI Chat Completions（流式 SSE，兼容 Qwen/DeepSeek 的 `reasoning_content` 与缓存字段）、OpenAI Responses API（`api_style=responses`）、Anthropic Messages（含 thinking delta 与缓存 token 统计）。配置支持 `openai / qwen / deepseek / anthropic`，角色模型（reflection / maintenance / summary / skill_learning）可继承主模型或单独配置；`model_settings.test` 验证时不会把已保存密钥发给自定义端点。

![模型客户端：三种协议、角色模型与流式用量](diagrams/model-client.svg)

*图：模型客户端：三种协议、角色模型配置与流式解析及用量记录*


### 4. 工具不是模型「说调用就调用」

执行前按顺序检查：benchmark 限制 → plan 白名单 → `tool_catalog` 激活与可见性 → 审批/权限规则 → 参数解析与沙箱路径解析 → 执行。未激活工具会得到 `Tool X is not active; call tool_catalog first`；未通过审批返回 `Denied by user`。

tool_catalog 的激活流程与可见性规则：

![工具激活：tool_catalog 与按需可见工具](diagrams/tool-catalog.svg)

*图：工具激活：tool_catalog 激活流程、模型可见工具与边界约束*



### 5. 计划模式

Plan 模式下只暴露 `PLAN_ALLOWED_TOOLS` 白名单工具（读文件、列目录、搜索、时间、历史/会话搜索、记忆/ Wiki 读、任务、证据、tool_catalog、`computer_observe`）；系统提示明确只调研不副作用，并要求创建一个 pending Task。`ToolExecutor.execute` 对白名单外的工具双保险拒绝。

### 6. 审批

- 触发：`write_file`、`shell`、`http_request` 的非 GET/HEAD、`publish_file` 不审批、`computer_*`（除 observe）、需人审的 MCP、持久化工具（memory_create/update/archive、core_memory_*、automation_create/pause/resume/cancel）。
- 规则：`permission_rules` 按工具名 + 完整参数 HMAC 匹配；作用域优先级 run > conversation > global，作用域内取最新；无规则则待审批。
- 持久规则需要 OS 保护签名密钥（macOS Keychain / Windows DPAPI），否则只允许 `once`。
- 审批异步等待：`approval_waiters` future 挂起，前端选择允许/拒绝（及作用域），`_resolve_approval` 写规则、唤醒 Run；等待期间 Host 广播 `approval.required/resolved`，桌面端可弹独立置顶审批窗。

完整判定流程见 [十三、工具治理、审批与沙箱](#十三工具治理审批与沙箱) 的审批流程图。

### 7. 工作区和子进程

`SandboxSupervisor.resolve` 折叠 `..`/符号链接后必须仍在 workspace 内，否则 `SandboxError`；`shell` 使用 `shlex` 拆分（Windows 非 POSIX 语义），子进程环境变量只保留白名单（PATH、LANG、HOME 等）；需要隔离时 macOS 使用 Seatbelt profile（deny default + 最小允许），非 macOS 直接拒绝启动，**绝不放行裸执行**。

### 8. MCP 和电脑操作

MCP 子进程走同一沙箱校验；`McpManager` 维护每进程单一 in-flight 请求、读取循环、`notifications/tools/list_changed` 刷新、调用失败时重启但**不重发调用**并明确告知结果不确定。电脑操作用 Swift helper 子进程 + stdin/stdout JSON，文件锁租约 + session_id + observation_id 校验。

### 9. 检查点与恢复

见第十二节。

### 10. Harness 怎样防止运行无休止地跑

三重防线：预算三级（含强制收尾无工具调用）、重复调用守卫、步数上限；自动化认领与恢复另有幂等性保护；桌面操作有停滞守卫。

### 11. 为什么还要保存事件、Trace 和证据

事件是持久事实，可回放/审计/统计；Trace 提供可读汇总与预算轨迹；证据保存工具结果原文与哈希，便于核对最终结论的依据并用于 `evidence_search`。持久模型请求便于排查与「按需查看」而不刷屏 UI。

### 12. 定时任务和运行后处理也使用同一套机制

自动化触发的 Run 与普通 Run 共用 `_execute_run`、检查点与预算；`post_run` 也在同一应用生命周期中异步执行（记忆反思、维护、Skill 学习、Skill RSI `after_run`），并记录为事件。

---

## 九、上下文治理与分层记忆

### 1. 上下文和记忆

上下文是「本轮模型可见的输入」；记忆是跨轮持久、经审核后最有选择地进入上下文的事实。上下文按 token 预算组装，记忆按需召回（最多 5 条摘要线索，完整内容用 `memory_read`）。

### 2. 模型输入

见第八节第 1 点。历史消息转换成模型格式时保留 `tool_calls`、`tool_call_id`、`name`，保证工具配对。

### 3. 输入预算计算

- 上下文窗口：按模型名映射（qwen 131072、claude 200000、gpt-4.1/gpt-5 128000、deepseek 64000，默认 64000）。
- `max_input = max(8192, min(window - 8192, int(window * 0.78)))`，预留输出与误差缓冲。
- `working_input = max(4096, int(max_input * 0.86))`，再扣工具声明 token；工具结果预算为 working 的 25%（下限 2048）。
- Token 估算器：ASCII 字符 /4 + 非 ASCII 字符 + 4；消息额外 +6，工具调用 JSON 也计入。它是快速估算，不替代提供商真实用量。

### 4. 历史太长压缩

分层策略：
1. **工具结果截断**：单个 tool 结果超过限制只保留首尾，插入 `[tool output compacted: N characters]`。
2. **滚动摘要**：超 working 预算时，保留近期片段（约 working/2），对旧前缀生成摘要（模型总结或回退截取），校验有效性（非空、≤24k、与来源有词项重叠），写入 `kv`，系统消息中 `Run context summary` 更新。摘要本身也受长度限制。
3. **丢弃最早轮次**：缩小后的仍超限时以用户轮次为边界删除最早消息，绝不拆散 assistant tool_call 与对应 tool 消息。
4. 结果超 `max_input` 抛错，防止静默超窗。

每步都重新检查并记录 `context_prepared` 事件（含预算、分项 token、压缩阶段、前后工具结果 token 等）。

![上下文治理与分层压缩](diagrams/context-governance.svg)

*图：上下文治理：系统提示层、分层压缩、预算计算与观测*

压缩决策、阈值与不变量（详细版）：

![上下文压缩：四道闸门、阈值与不变量](diagrams/compression-pipeline.svg)

*图：上下文压缩：预算推导链 → 四道闸门（带阈值）→ 阈值公式表 → 不变量*

#### 阈值速查（对应上图 0 / B 区）

| 项 | 表达式 | 说明 |
|---|---|---|
| 上下文窗口 `window` | 按模型名映射，默认 64000 | qwen 131072 · claude 200000 · gpt-4.1/gpt-5 128000 · deepseek 64000 |
| 输入上限 `max_input` | `max(8192, min(window - 8192, int(window * 0.78)))` | 为输出与估算误差留余量 |
| 工作预算 `working_input` | `max(4096, int(max_input * 0.86))` | step 路径再扣 `tool_schema_tokens` |
| 可用预算 `available` | `working_input - tool_schema_tokens` | `<= 0` 直接报错（工具声明超预算） |
| 工具结果 `per_tool_chars` | `min(16000, max(1000, int(available * 0.4) * 3))` | 单条 tool 结果上限 |
| 首轮 prepare 口径 | `tool_result_budget = max(2048, working * 0.25)`，`per_tool = min(16000, max(4000, budget * 3))` | 会话首轮组装 |
| 近期保留 `keep` | step：`max(1024, available // 2)`；prepare：`max(4096, working_input // 2)` | 旧前缀做摘要，近期保留 |
| 摘要长度与校验 | 非空 · ≤ 24000 字符 · 与来源共享 ≥2 字符词项 | 不满足 → 回退截取式摘要（前缀 + 首尾各 6000，≤ 18000） |
| 摘要回写与截断 | step：尾部 `min(12000, max(1000, available * 2))` 字符；prepare：写 `kv` 的 `conversation_summary:{id}` | 摘要本身也受长度限制 |
| Token 估算 | `max(1, ASCII//4 + 非ASCII + 4)`；每条消息 +6 + reasoning + tool_calls JSON；整组 +8 | 仅估算，不替代真实 usage |

#### 不变量（对应上图 C 区）

1. **原文不改写**：历史消息与 `evidence` 保持原文；每步只构造 `normalized` 视图用于本次模型请求。
2. **配对不拆散**：`_suffix_start` 跳过开头的 `role=tool`；`_drop_first_round` 以 `user` 为边界删除，assistant `tool_call` 与对应 tool 结果永远成对。
3. **摘要必须先校验**：非空、≤ 24000 字符、与来源有词项重叠；任一不满足即回退到截取式摘要，不写空摘要。
4. **超上限即报错**：`total > max_input` 抛 `ValueError`（`prepare` 与 `prepare_step` 两条路径一致），绝不静默截断。
5. **每步可观测**：`context_prepared` 记录 `compaction_stage`、预算分项、前后工具结果 token、`dropped_messages`。
6. **阶段单调**：`none → tool_results → step_summary`；`prepare` 首轮为 `none → summary_then_history`。


### 5. 为什么每一步都要重新检查

工具结果会累积、单轮就可能超预算；恢复时历史与用量已变化；模型/步骤各自有预算，因此每步请求前和响应后都检查，不能只在开头检查一次。

### 6. 分层记忆

消息是会话原文；长期记忆是候选/审核后的持久事实（`memories` 表 + Markdown 文件）；核心记忆是受审核的关键稳定事实（`CORE.md`）；Wiki 是用来源证明的项目知识；Task 是任务目标/约束/步骤/验收的版本化状态。四者分开治理、分别注入。

### 7. 长期记忆

- 存储：SQLite `memories`（状态 active/candidate/archived/quarantined/superseded）+ `memory/<id>.md`（YAML front matter + 内容）+ `CORE.md`；启动时可从 Markdown 重建 SQLite。原子写（临时文件 + `os.replace`）。
- 检索：`memories_fts`（trigram FTS5）按 bm25 召回；短查询（2 字符中文）走 LIKE 兜底；配置嵌入模型后增加向量召回，用 RRF（1/(60+rank)）融合，类似过滤得到最多 5 条已审核摘要。嵌入服务失败降级不阻断 Run。
- 反思：`post_run` 中 `should_reflect`（长度 ≥240 或包含持久偏好关键词）触发模型抽取 `memories` 与 `core_updates`，生成候选并去重合并；人工审核后才生效。

### 8. 记忆满了会怎样

active 超过 50 条时 `maintain` 触发：按保留分数（访问次数、更新时间、修订次数）挑候选，让维护模型决定 archive/defer（最多超出数量），结果写入 `memory_maintenance_state`；归档可恢复；无模型时记录 deferred 不擅自动作。

### 9. 一个例子

用户说「以后回答都要先给结论」。post_run 反思提取「偏好：回答先给结论」候选 → 设置页五项检查通过 → 变为 active；下一次会话 `recall` 命中该摘要线索 → 注入系统提示 → 模型按偏好回答。若不审核，它不会影响任何 Run。

---

## 十、长期记忆和任务状态

### 10.1 三种不同的「记住」

- **会话内记住**：之前消息的 `content` 与工具结果进入上下文（经压缩）。
- **跨会话记住**：长期记忆（候选审核制）+ 核心记忆（稳定长期事实）+ Wiki（带来源的项目事实）。
- **任务记住**：Task 保存目标、约束、步骤、验收条件与关键事实，`task_update` 更新状态/步骤，`active_context` 注入活动任务（最多 3 个）；Spec 只能由用户 `task.spec_revise` 修订并产生新版本。


![记忆体系与候选审核生命周期](diagrams/memory-system.svg)

*图：记忆体系：四层记忆、检索融合与候选审核生命周期*

记忆存储的持久化与索引一致性：

![记忆存储：Markdown 持久源与 SQLite 投影](diagrams/memory-storage.svg)

*图：记忆存储：Markdown 持久源、SQLite 投影、写入一致性与重建降级*


### 10.2 记忆写入与维护

![post_run 后处理：记忆反思、维护与 Skill 学习](diagrams/post-run.svg)

*图：post_run 后处理：Run 完成后异步执行记忆反思、容量维护、Skill 学习与 RSI 触发*

写入：`memory.create` 先建候选（带 `risk_flags` 扫描敏感信息与提示注入）；`update` 对 active/quarantined 会新建 supersedes 候选，保留版本链。审核：`memory.approve` 要求 5 项检查全为 true，并验证 source run 存在、风险标记为空；通过后旧记忆变 superseded、新记忆 active，同步 FTS/向量与 Markdown。维护：容量维护 + 每次变更同步索引，启动 `rebuild` 只索引已审核 active 记忆。

### 10.3 任务状态：目标、步骤与版本

![任务状态：Task Spec 版本与绑定](diagrams/task-state.svg)

*图：任务状态：Task 结构、可改字段与计划模式的 pending Task 关系*

Task 结构含 `goal / constraints / success_criteria / steps / key_facts / status / spec_revision / spec_bindings / spec_history / run_ids / revision`。`task.update` 禁止修改 Spec 字段（必须用户 `revise_spec`），更新时合并步骤（按 id 或追加）。Run 开始会绑定当前 Spec 版本，后续 Run 用最新版；`task.plan_accept/reject` 对 pending 计划一次性确认。

### 10.4 避免记忆污染

- 候选制：未经审核不进入上下文；审核强制 5 项检查；风险扫描命中不允许通过，只能修订或隔离。
- 来源校验：来源为 run 时必须能找到 Run 记录；Wiki 文件来源必须位于工作区且存在。
- 去重与相似合并：反思标题+摘要 Jaccard ≥ 0.72 更新而非新建；Skill 候选按工具名 Jaccard ≥ 0.8 合并。
- 嵌入服务告警：仅发送已审核记忆且提示含个人信息时使用本地服务。
- 维护模型只能从候选 ID 中选择归档，不能编造 ID。

---

## 十一、Agent 范式与计划模式

### 11.1 Agent 范式：模型提议、Host 决策

- 模型输出「消息 + 工具调用」；Host 决定工具是否可见、是否激活、是否审批、是否允许执行，以及结果是否回传。
- 结果决定下一步，形成闭环；模型不能直接访问文件系统/网络/桌面，一切经 Host 边界。


### 11.2 普通模式：一次 Run 的执行闭环

用户消息 → 创建 Run → 预算 → 上下文 → 检查点 → 模型 → 工具 → 证据 → 检查点 → … → 完成/失败/取消 → post_run（记忆反思、维护、Skill 学习、RSI 触发）。

### 11.3 计划模式：先计划，再执行

![计划模式与两道关口](diagrams/plan-mode.svg)

*图：计划模式：普通模式 vs 计划模式、两道关口与完整流程*

- 只读白名单工具 + 系统指令约束；不能写工作区、不能 shell、不能创建记忆/自动化。
- 只能创建恰好一个 pending Task（含有序步骤、约束、验收条件），等待用户确认；确认后状态变为 active，成为后续 Run 的活动任务上下文。

### 11.4 两道关口：计划确认与工具审批

- 计划确认：用户 `task.plan_accept/reject` 对计划确认或退回；pending 任务只能决策一次。
- 工具审批：运行期的敏感工具每次或按持久规则审批；即使计划被接受，执行工具时仍要审批。

### 11.5 实现边界与演进

- 边界：模型会话历史可被压缩摘要，但任务状态与记忆不在压缩之列；工具结果截断只影响模型视图，原文仍可在事件/证据中查看。
- 演进：可扩展更多审批作用域策略、MCP 资源级权限、多 Agent 与子任务编排（当前以单 Agent 长任务为核心）。

---

## 十二、Run 状态机、检查点与任务恢复

### 12.1 状态与生命周期

![Run 状态机、检查点与恢复](diagrams/run-state.svg)

*图：Run 状态流转、检查点字段与 run.recover 的恢复边界*

```
pending ──▶ running ──▶ completed
                 ├────▶ failed (error / stop_reason)
                 ├────▶ cancelled (cancelled)
                 └────▶ interrupted (run.interrupt，可恢复)
failed / cancelled / interrupted ──(run.recover)──▶ 新 Run（recovered_from_run_id）
```

- `stop_reason`：`completed` / `cancelled` / `interrupted` / `error` / `max_steps` / `run_budget` / `repeated_tool_call` / `computer_stagnation` / `host_restart`（自动化恢复时）。
- 事件记录：`agent_started`、`model_request`、`assistant_message`、`tool_call`、`tool_result`、`context_prepared`、预算事件、`run_recovered`、`agent_completed/agent_failed`。

### 12.2 检查点中保存什么


`checkpoints(run_id, conversation_id, sequence, data_json)`，state 包含：`model_messages`、`usage`、`next_step`、`plan_task_id`、`activated_tools`、`model_calls`。保存时机：模型请求之前（输入边界）与工具执行之后（步骤边界）。

### 12.3 恢复边界

- 只恢复有检查点的 failed/cancelled/interrupted Run；新 Run 克隆检查点并携带 `recovered_from_run_id`。
- 恢复继承累计用量与模型调用次数，新 Run 的预算评估包含继承值（不重复计算模型用量）。
- 恢复从保存的 `model_messages` 继续；`activated_tools` 恢复后可选工具仍可用。
- 工具执行失败只记错误不自动重试；MCP 调用失败会重启服务但不重发，并明确「结果不确定」。
- 自动化触发 Run 的恢复有额外幂等规则：崩溃时运行中的标 interrupted 不重放，仅 pending 重放一次。

### 12.4 建议的验证用例

- 工具循环中中断 → 恢复后从下一步继续，不重复已完成工具调用，用量累计。
- 预算达到 warning/finalizing/hard 的行为：事件、强制无工具收尾、退出原因。
- 连续 3 次相同工具调用触发 `repeated_tool_call`。
- 自动化重复 tick 不会重复创建 occurrence；重启时状态符合预期。
- 计划模式只允许白名单工具与任务创建。

---

## 十三、工具治理、审批与沙箱

### 13.1 权限是工具侧的强制判断

![工具治理与权限边界](diagrams/tool-governance.svg)

*图：工具治理：三层工具、执行前检查顺序与双层边界*

- 工具分三层：核心工具（常驻，如 `read_file/list_files/write_file/shell/web_search/get_current_time/task_*/tool_catalog`）、可选工具（经 `tool_catalog` 激活，如记忆、Wiki、证据、自动化、`history_*`、`session_search`、`http_request`、`artifact_publish`、`skill_read`）、动态工具（MCP 与 computer，需激活）。
- 执行前校验顺序：benchmark 固定工具集 → plan 白名单 → 激活可见性 → 审批/权限规则 → 路径与参数校验 → 执行。
- 审批规则：`permission_rules` 无规则 = 待审批；effect 为 allow/deny；作用域优先级 run > conversation > global；HMAC 匹配完整参数（JSON 规范化 + 签名密钥），旧版规则不再匹配，要求人工复核（`legacy_permission_rules_needing_review` 计数）。

![审批与权限：触发、判定与生命周期](diagrams/approval-flow.svg)

*图：审批与权限：触发工具、permission_rules 判定与异步等待生命周期*



另外，文件与进程采用**双层边界**（见上图 E 区）。

### 13.2 文件、进程和网络

- **文件**：所有路径经 `SandboxSupervisor.resolve`（resolve 折叠 + 必须相对工作区）；`write_file`、`publish_file` 等审批后执行；`publish_artifact` 复制到数据目录并校验 100MiB 限制与工作区相对路径。
- **进程**：`shell` 用 `shlex` 分成 argv（不经 shell 解释，benchmark 容器除外）；环境变量白名单；超时杀进程；需要隔离时 macOS Seatbelt（deny default + 允许必要路径与网络）；非 macOS 拒绝需隔离进程。
- **网络**：`http_request` 解析主机 IP 拒绝私网/回环/保留地址，并在重定向时复检目标；`web_search` 通过 DuckDuckGo 无密钥检索并可选 Tavily（失败回退）；MCP 可配置 `filesystem/network` 策略与域名白名单参数（不支持的参数直接拒绝）。

![安全纵深：审批、沙箱、密钥与内容治理](diagrams/security-layers.svg)

*图：安全纵深：审批门、沙箱、密钥与内容治理四层及 Seatbelt 要点*


### 13.3 Prompt Injection 的处理原则

- 外部文本（工具结果、网页、记忆、Wiki、Skill 内容）一律视为数据而非指令；系统提示与工具结果在上下文中显式分隔。
- `wiki.scan_knowledge` 用正则扫描明显密钥与提示注入模式，记忆/Wiki/Skill 候选准入前标记，命中即不允许审核通过；自动检查只覆盖明显模式，仍需人工核查。
- Wiki 来源必须可验证（工作区文件或存在的 Run）；记忆来源为 run 时必须存在；审核要求 5 项人为确认。
- 隔离（quarantine）候选立即不进入上下文；Skill RSI 的 dev/holdout 拒绝「已暴露」样本，防止过拟合/污染。

---

## 十四、MCP 与 Skill 扩展、自进化

### 14.1 MCP 工具接入

![MCP 接入：进程管理、工具发现与失败语义](diagrams/mcp-flow.svg)

*图：MCP 接入：进程生命周期、工具命名权限与故障边界*


- 配置保存在 `kv` 与数据目录 `mcp.json`；`McpProcess` 管理单个 stdio 服务器生命周期：`initialize` → `notifications/initialized` → `tools/list`；读取循环把响应按请求 ID 匹配；`notifications/tools/list_changed` 触发异步刷新。
- 调用 `tools/call` 保持 MCP 信封（content、structuredContent、isError），不扁平化为字符串；`isError` 作为工具失败处理。
- 权限策略：`human_approval`（审批）、`allowed`、`forbidden`；文件系统 `host` 沙箱始终要求审批；调用超时/失败重启服务器但不再重发调用。
- 前端「设置」可配置启停、参数、环境变量白名单、工作区约束与 macOS Seatbelt；`mcp.add/set_enabled/delete`。

### 14.2 Skill 生命周期


- 安装：`skill.install` 校验名称、描述、指令与大小；保存版本（`skill_versions`）；设置页可启停、恢复历史版本（恢复为新版本）、删除；隔离已提升 Skill 会将其停用。
- 作用域：project（数据目录 skills/project）与 user（用户目录），同名项目优先；扩展导入支持 `.md`/zip 等预览与导入（`extension.import.preview/apply`），复制资源并拒绝符号链接/越界。
- 读取：系统提示只注入启用的 Skill 目录摘要（name/scope/description）；正文按需 `skill_read`；资源 `skill_resource_read`。

### 14.3 从执行经验到候选 Skill

`post_run` 中 `skill_learning.learn`：
1. 仅处理 completed 且非 plan 的 Run；过滤出成功的工具调用，至少 2 个有效步骤（单次读取不算）。
2. 用工具调用签名（按工具名+参数键哈希），相似候选（工具名 Jaccard ≥ 0.8）合并；成功次数 ≥2 从 observing 变 ready。
3. 生成指令（模板或模型蒸馏，过滤密钥/绝对路径/任务特定值），扫描风险标记；`overlap_action` 判断与现有项目 Skill 是否重叠（Jaccard ≥0.55 → update，否则 create）。
4. 候选状态：observing / ready / approved / promoted / quarantined；**永远不会自动启用**；人工 `skill_candidate.review` 要求 5 项检查全部通过，且源 Run 必须存在、风险标记为空。
5. 提升必须通过 RSI 评测（`skill_rsi.start` 的 candidate 路径）与最终 review。

![Skill 自进化 RSI 闭环](diagrams/skill-rsi.svg)

*图：Skill 自进化：候选提炼 → 人工审核 → RSI 受控评测 → 发布与回滚*

![RSI 评估引擎：fixture / runtime / docker](diagrams/rsi-engines.svg)

*图：RSI 评估引擎：三档执行引擎、数据集重建与评测流水线*


---

## 十五、自动化、证据与交付物

### 15.1 自动化调度

![自动化调度：幂等认领与重启恢复](diagrams/automation-flow.svg)

*图：自动化调度：到期认领、去重键与重启恢复语义*

- `automation.create`：kind once/interval/cron，校验参数与时区，计算 `next_run_at`；状态 active/paused/cancelled/completed。
- 后台 `_automation_loop` 每秒查 active 且到期任务；`_claim_automation_occurrence` 在一个 `BEGIN IMMEDIATE` 事务中检查是否已有未完成的同源 Run、是否已有同 `scheduled_for` occurrence（哈希 `sha256(automation_id\0scheduled_for)` 唯一），并创建会话消息、Run、occurrence、更新下一次时间；启动 `_restore_automation_runs` 恢复 pending、标 interrupted running。
- 事件与证据：工具结果写入 `evidence`（含 `content_sha256`，上限 10000 条滚动）；Trace `trace.get` 统计用量、预算与事件；前端运行页按模型/工具/审批/上下文/后台分类展示。
- 交付物：`publish_file` / `artifact_publish` 发布文件或 http(s) URL 交付物；`artifacts` 表记录元数据与哈希，文件存放在数据目录 artifacts；API `/artifacts/{id}/content` 下载（仅本地/容器入口校验），广播 `artifact.created`。

![部署与评测：本地开发、Compose 与一次性容器](diagrams/deployment.svg)

*图：部署与评测：四种运行形态、基准容器细节与运行目录*


---

## 十六、代码阅读顺序

### 1. 推荐阅读路线

1. `backend/ovi_agent/application.py`：先看 `_execute_run`（核心循环），再看 `_post_run`、审批与自动化。
2. `backend/ovi_agent/agent.py`：`ModelClient` 三种协议与 `ToolExecutor`。
3. `backend/ovi_agent/context.py`：上下文估算与压缩。
4. `backend/ovi_agent/runtime_policy.py`：预算与守卫。
5. `application.py` 内存/Wiki/任务 RPC → `memory*.py`、`wiki.py`、`tasks.py`、`permissions.py`、`sandbox.py`、`mcp.py`、`computer*.py`。
6. `skill_learning.py` → `skill_rsi.py` → `skill_trials.py` → `skill_dataset.py` → `skill_analysis.py` → `skill_runtime.py`。
7. 前端 `desktop/src/App.tsx`、`rpc.ts`、`RunExplorer.tsx`、`SkillExperiment.tsx`。
8. 测试 `backend/tests/`（每模块对应测试）。

### 2. 目录职责

| 目录/文件 | 职责 |
|---|---|
| `backend/ovi_agent/server.py` | FastAPI 入口、WS Hub、HTTP 端点、Host 生命周期 |
| `application.py` | RPC 聚合、Run 循环、审批/自动化/检查点编排、post_run |
| `agent.py` | 模型客户端、工具定义与执行器、SSRF 校验 |
| `context.py` | token 估算、上下文组装/压缩、分隔符与摘要校验 |
| `runtime_policy.py` | Run 预算三级、重复工具调用守卫 |
| `database.py` | SQLite schema/迁移、备份、连接与 kv |
| `memory*.py` | 记忆服务/搜索/存储（FTS5+向量+Markdown） |
| `wiki.py`、`tasks.py`、`evidence.py`、`checkpoint.py` | Wiki、Task、证据、检查点 |
| `permissions.py`、`sandbox.py`、`secrets.py` | 权限规则、沙箱、密钥存储 |
| `mcp.py`、`computer*.py` | MCP 子进程、电脑操作与停滞守卫 |
| `skill_*.py` | Skill 学习、RSI 评估协议、试跑、数据集、分析、运行时 |
| `benchmark*.py` | SWE-bench/FeatureBench 批量推理 |
| `desktop/src/`、`desktop/electron/` | 桌面 UI、RPC 客户端、主进程与审批窗口 |
| `native/macos-computer-helper/` | Swift 电脑操作辅助进程 |

---

## 十七、项目面经

> 本项目为新项目，以下为基于代码实践的问答。

**Q1：这个项目和「框架」有什么区别？**
A：提供的是模型之外的一套机制而不是抽象 DSL；核心是长任务可靠性（检查点、预算、审批、沙箱、上下文压缩）与知识治理（候选审核、RSI），所有环节可控、可测、可审计。

**Q2：为什么不用 LangChain 之类？**
A：需要精确控制工具可见性、审批、上下文预算、恢复与审计；自研可以把关键行为写成测试可验证的不变量，并避免依赖演进的框架黑盒。

**Q3：长任务为什么会失败，项目怎么防？**
A：上下文膨胀、重复循环、预算失控、崩溃中断、权限误用。对应：分层压缩 + 每步预算检查；重复调用/停滞守卫 + 三级预算 + max_steps；检查点与恢复；审批 + 沙箱 + 白名单 + Prompt Injection 审核。每项都有对应测试。

**Q4：检查点保存什么？恢复会重复执行吗？**
A：保存模型消息、用量、下一步序号、任务 ID、激活工具、模型调用次数。恢复克隆状态创建新 Run，从下一步继续，不重放已完成工具；MCP 失败不重发并标记不确定。

**Q5：上下文超了怎么办？**
A：先截断长工具结果（首尾保留）；仍超就保留近期片段、对旧前缀摘要并持久化；再不够就按用户轮次丢弃最早消息；仍超 max_input 则报错，防止静默超窗。工具调用与结果不拆散。

**Q6：为什么工具要「激活」而不全给模型？**
A：工具声明占用上下文与选择成本；核心工具常驻，其余通过 `tool_catalog` 按能力检索激活（每次最多 8 个），避免一次性暴露几十个工具；恢复时能从检查点恢复已激活集合。

**Q7：审批和沙箱怎么配合？**
A：审批决定是否允许某次操作（含作用域与完整参数 HMAC 绑定），沙箱限定操作能触达的范围（路径、环境变量、Seatbelt）。沙箱不可用时直接拒绝，不降级。

**Q8：怎么防止 Agent 被 Prompt Injection 影响？**
A：外部内容视为数据；自动扫描只预标记；记忆/Wiki/Skill 必须人工审核 5 项；来源必须可验证；隔离即不进入上下文；评测模式禁用网络/搜索类工具。

**Q9：Skill 自进化如何避免越改越差？**
A：只允许单点编辑（锚点唯一）；dev 集上 A/B；在冻结后再测回归集和留出集；发布门槛包括 ≥8 个留出任务、重复 ≥2、bootstrap 95% 区间下界 >0、符号检验、token/调用增幅上限、家族不退化和不劣于无 Skill；再做消融与 Shapley 归因；人工复核加 winner 哈希一致性；可回滚。留出样本此前暴露过会拒绝使用。

**Q10：自动化如何保证不重复触发？**
A：认领 occurrence 在单个 `BEGIN IMMEDIATE` 事务中检查 `automation_occurrences` 唯一键和未完成同源 Run，再创建 Run 并更新下次时间；重启时 running 标 interrupted、仅 pending 恢复一次。

**Q11：记忆满了怎么办？**
A：active 上限 50；维护模型从按保留分数排序的候选里选择归档/延后，最多归档超出数量；无模型时记录 deferred 不擅自处理；归档可恢复。

**Q12：评测模式有什么特殊处理？**
A：`OVI_AGENT_BENCHMARK_CONTAINER` 只在 worker 进程中生效；工具锁定为 `read_file/list_files/write_file/shell` 四个本地仓库工具，禁止搜索等工具，避免找答案；每题一次性 Docker 容器并挂载只读后端目录。

**Q13：前后端怎么通信？**
A：WebSocket 上 JSON-RPC 2.0；前端 `rpc.ts` 维护请求 ID 与 pending、超时（长任务 30 分钟）、重连后拒绝旧请求；Host 通过 Hub 广播事件，前端按事件类型失效 React Query 缓存；流式 token 走 `assistant_delta`/`reasoning_delta`。

**Q14：这个项目有哪些可扩展点？**
A：新增工具或 MCP；新增记忆/Wiki 来源类型；扩展 RSI 执行引擎（fixture/runtime/docker）；新增模型协议；扩展审批策略与作用域；扩展桌面端视图；后续可加多 Agent 编排与任务图。

---

---

## 附录：架构图索引

所有图均为程序化生成的 SVG（`docs/diagrams/build_diagrams.py`），风格为「彩色分层容器 + 白色卡片 + 少量箭头」。

| 图 | 内容 | 文档位置 |
|---|---|---|
| `architecture-overview.svg` | 整体架构（六层） | 一、六 |
| `run-loop.svg` | 一次 Run 的执行闭环与守卫 | 4.1、7.2 |
| `desktop-ui.svg` | 桌面端八视图与事件刷新 | 五 |
| `rpc-protocol.svg` | WebSocket + JSON-RPC 生命周期 | 7.3 |
| `model-client.svg` | 三种协议、角色模型、流式用量 | 八.3 |
| `context-governance.svg` | 上下文治理总览 | 九.4 |
| `compression-pipeline.svg` | 压缩四道闸门（阈值与不变量） | 九.4 |
| `memory-system.svg` | 四层记忆与候选生命周期 | 十 |
| `memory-storage.svg` | Markdown / SQLite 双存储 | 十 |
| `post-run.svg` | post_run 反思、维护、Skill 学习 | 十.2 |
| `task-state.svg` | Task Spec 版本与绑定 | 十.3 |
| `plan-mode.svg` | 计划模式与两道关口 | 11.3 |
| `run-state.svg` | 状态机、检查点与恢复 | 12.1 |
| `tool-governance.svg` | 三层工具、检查顺序、双层边界 | 十三 |
| `tool-catalog.svg` | tool_catalog 激活流程 | 八.4 |
| `approval-flow.svg` | 审批判定与生命周期 | 十三.1 |
| `security-layers.svg` | 安全纵深四层 | 十三.2 |
| `mcp-flow.svg` | MCP 进程、命名权限、故障边界 | 14.1 |
| `skill-rsi.svg` | Skill 自进化 RSI 闭环 | 14.3 |
| `rsi-engines.svg` | fixture / runtime / docker 引擎 | 14.3 |
| `automation-flow.svg` | 调度循环与重启恢复 | 15.1 |
| `deployment.svg` | 部署形态与基准容器 | 十五 |
| `computer-flow.svg` | 观察-行动循环与停滞守卫 | 4.4 |
| `observability.svg` | 事件流、Trace 与证据 | 7.7 |

---

*本文档基于 Ovi-Agent 当前仓库实现整理，所有名称、变量、路径均使用项目现名（Ovi-Agent / OVI_AGENT_* / ovi_agent / ovi-agent）。*
