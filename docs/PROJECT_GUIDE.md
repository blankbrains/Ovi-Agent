# Ovi-Agent 长任务自进化桌面 AI Agent Harness

> 这份文档面向第一次接触本项目的读者，按「定位与概念 → 设计取舍 → 代码实现」的顺序组织，名词第一次出现时给出解释并配对应图示。建议先读第一、二章建立概念，再读第六至八章理解整体结构，随后按第四、九至十五章逐个模块深入，第十六至十八章用于复习与面试。
>
> 全文配 **30 张彩色分层架构图**（`docs/diagrams/*.svg`，每张图下方附说明文字），其中 6 张是系统总览图（`beginner-*.svg`）。
>
> 关键机制在讲解的正文位置直接附上**核心源码节选**（标注 `backend/ovi_agent/<文件> · <类/函数>`，只保留主干、`...` 表示省略），覆盖执行循环、三级预算、上下文压缩、模型流式调用、工具门禁、审批 HMAC、沙箱、检查点恢复、记忆检索与审核、自动化幂等认领、Skill RSI 统计门槛。
>
> 技术栈：Python 3.11+、FastAPI + uvicorn、aiosqlite、SQLite schema v6（21 张表 + FTS5）、Electron 桌面端。
>
> 正文的关键小节末尾附有「**面试中怎么讲**」口述稿，可直接用于面试回答技术选型与设计思路；全文共 37 段。

## 目录

### 按模块顺序跳转

| 模块 | 章节 | 直达 |
|---|---|---|
| **① 入门与背景** | 一、二、三 | [一、项目简介](#一项目简介) · [二、前置知识（名词解释）](#二前置知识名词解释) · [三、需求背景与设计目标](#三需求背景与设计目标) |
| **② 核心流程与架构** | 四、五、六 | [四、核心业务流程](#四核心业务流程) · [五、技术栈与启动配置](#五技术栈与启动配置) · [六、系统架构](#六系统架构) |
| **③ 运行时与治理** | 七、八 | [七、Agent Runtime 与 Agent Loop](#七agent-runtime-与-agent-loop) · [八、Agent Harness 设计](#八agent-harness-设计) |
| **④ 上下文与记忆** | 九、十 | [九、上下文治理与分层记忆](#九上下文治理与分层记忆) · [十、长期记忆和任务状态](#十长期记忆和任务状态) |
| **⑤ 计划、状态与安全** | 十一~十三 | [十一、Agent 范式与计划模式](#十一agent-范式与计划模式) · [十二、Run 状态机、检查点与任务恢复](#十二run-状态机检查点与任务恢复) · [十三、工具治理、审批与沙箱](#十三工具治理审批与沙箱) |
| **⑥ 扩展、自动化与附录** | 十四~十八、附录 | [十四、MCP 与 Skill 扩展、自进化](#十四mcp-与-skill-扩展自进化) · [十五、自动化、证据与交付物](#十五自动化证据与交付物) · [十六、代码阅读顺序](#十六代码阅读顺序) · [十七、技术选型与权衡](#十七技术选型与权衡) · [十八、项目面经](#十八项目面经) · [附录：架构图索引](#附录架构图索引) |

### 完整目录

- [一、项目简介](#一项目简介)
  - [1.1 Ovi-Agent 是什么](#11-ovi-agent-是什么)
  - [1.2 系统全景：一次请求的完整生命周期](#12-系统全景一次请求的完整生命周期)
  - [1.3 核心名词](#13-核心名词)
  - [1.4 项目亮点](#14-项目亮点)
  - [1.5 关键设计决策](#15-关键设计决策)
  - [1.6 简历写法](#16-简历写法)
- [二、前置知识（名词解释）](#二前置知识名词解释)
  - [2.1 Agent 与 Harness 的区别](#21-agent-与-harness-的区别)
  - [2.2 工具调用、流式输出、JSON-RPC](#22-工具调用流式输出json-rpc)
  - [2.3 上下文、Token、记忆、任务状态](#23-上下文token记忆任务状态)
  - [2.4 检查点、审批、沙箱、MCP、Skill](#24-检查点审批沙箱mcpskill)
- [三、需求背景与设计目标](#三需求背景与设计目标)
- [四、核心业务流程](#四核心业务流程)
  - [4.1 一次普通 Coding Run](#41-一次普通-coding-run)
  - [4.2 计划模式](#42-计划模式)
  - [4.3 中断与恢复](#43-中断与恢复)
  - [4.4 自动化与桌面操作分支](#44-自动化与桌面操作分支)
- [五、技术栈与启动配置](#五技术栈与启动配置)
  - [5.1 技术栈总表](#51-技术栈总表)
  - [5.2 从零启动：三步走](#52-从零启动三步走)
  - [5.3 模型接入配置](#53-模型接入配置)
  - [5.4 环境变量全表](#54-环境变量全表)
  - [5.5 数据目录与文件布局](#55-数据目录与文件布局)
- [六、系统架构](#六系统架构)
  - [6.1 六层结构与数据表](#61-六层结构与数据表)
  - [6.2 70 个 RPC 方法地图](#62-70-个-rpc-方法地图)
- [七、Agent Runtime 与 Agent Loop](#七agent-runtime-与-agent-loop)
  - [1. Run 的创建流程](#1-run-的创建流程)
  - [2. 主循环](#2-主循环)
  - [3. 模型工具调用](#3-模型工具调用)
  - [4. 长任务逐轮整理上下文](#4-长任务逐轮整理上下文)
  - [5. 循环约束](#5-循环约束)
  - [6. 中断恢复](#6-中断恢复)
  - [7. 可观测性：事件、Trace 与证据](#7-可观测性事件trace-与证据)
- [八、Agent Harness 设计](#八agent-harness-设计)
  - [1. 一条用户消息的处理流程](#1-一条用户消息的处理流程)
  - [2. 循环结构](#2-循环结构)
  - [3. 模型调用单独封装](#3-模型调用单独封装)
  - [4. 工具执行的准入检查](#4-工具执行的准入检查)
  - [5. 计划模式](#5-计划模式)
  - [6. 审批](#6-审批)
  - [7. 工作区和子进程](#7-工作区和子进程)
  - [8. MCP 和电脑操作](#8-mcp-和电脑操作)
  - [9. 检查点与恢复](#9-检查点与恢复)
  - [10. 防止运行失控的几道防线](#10-防止运行失控的几道防线)
  - [11. 事件、Trace 与证据的用途](#11-事件trace-与证据的用途)
  - [12. 定时任务和运行后处理也使用同一套机制](#12-定时任务和运行后处理也使用同一套机制)
- [九、上下文治理与分层记忆](#九上下文治理与分层记忆)
  - [1. 上下文和记忆](#1-上下文和记忆)
  - [2. 模型输入](#2-模型输入)
  - [3. 输入预算计算](#3-输入预算计算)
  - [4. 历史太长压缩](#4-历史太长压缩)
  - [5. 每步重新检查的必要性](#5-每步重新检查的必要性)
  - [6. 分层记忆](#6-分层记忆)
  - [7. 长期记忆](#7-长期记忆)
  - [8. 记忆容量维护](#8-记忆容量维护)
  - [9. 完整示例](#9-完整示例)
- [十、长期记忆和任务状态](#十长期记忆和任务状态)
  - [10.1 三种持久化层次](#101-三种持久化层次)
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
  - [12.2 检查点字段](#122-检查点字段)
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
  - [15.2 证据与交付物](#152-证据与交付物)
- [十六、代码阅读顺序](#十六代码阅读顺序)
  - [1. 推荐阅读路线](#1-推荐阅读路线)
  - [2. 目录职责](#2-目录职责)
  - [3. 测试地图：99 个用例分布](#3-测试地图99-个用例分布)
- [十七、技术选型与权衡](#十七技术选型与权衡)
  - [17.1 选型前提](#171-选型前提)
  - [17.2 存储与检索：SQLite 而不是独立数据库或向量库](#172-存储与检索sqlite-而不是独立数据库或向量库)
  - [17.3 进程间通信：WebSocket + JSON-RPC 2.0](#173-进程间通信websocket--json-rpc-20)
  - [17.4 后端框架与并发模型](#174-后端框架与并发模型)
  - [17.5 模型接入：三种协议自实现，不依赖 SDK 或 LangChain](#175-模型接入三种协议自实现不依赖-sdk-或-langchain)
  - [17.6 工具治理：常驻 + 按需激活，而不是全量暴露](#176-工具治理常驻--按需激活而不是全量暴露)
  - [17.7 上下文压缩：四道闸门，而不是只截断或只丢历史](#177-上下文压缩四道闸门而不是只截断或只丢历史)
  - [17.8 审批与沙箱：HMAC 绑定完整参数 + macOS Seatbelt](#178-审批与沙箱hmac-绑定完整参数--macos-seatbelt)
  - [17.9 检查点恢复与自动化幂等](#179-检查点恢复与自动化幂等)
  - [17.10 Skill RSI：统计门槛 + 人工门控](#1710-skill-rsi统计门槛--人工门控)
  - [17.11 前端：Electron + 事件驱动刷新](#1711-前端electron--事件驱动刷新)
  - [17.12 备选方案速查](#1712-备选方案速查)
  - [17.13 开发过程中的经验](#1713-开发过程中的经验)
- [十八、项目面经](#十八项目面经)
- [附录：架构图索引](#附录架构图索引)

---

## 一、项目简介

### 1.1 Ovi-Agent 是什么

**Ovi-Agent 是一个从零实现的长任务本地 AI Agent Harness**，由三个部分组成：

- **Electron 桌面端**（`desktop/`）：用户界面，包含 8 个视图——对话、运行、自动化、审批、交付物、电脑、记忆、设置。
- **Python Host**（`backend/ovi_agent/`，FastAPI + uvicorn）：执行进程，通过 **WebSocket + JSON-RPC 2.0** 暴露 **70 个方法**，负责 Agent 执行循环、审批、检查点、上下文治理、记忆、工具执行与 MCP。
- **SQLite 数据库**（`backend/.ovi-agent/ovi-agent.db`）：保存会话、消息、Run、事件、记忆、审批、技能，是系统唯一的事实来源。

它提供模型之外的能力：**工具调用**（读文件、写文件、执行命令、联网搜索）、**长任务执行**（多轮循环、中断后可恢复）、**操作安全**（敏感操作先审批、路径沙箱、环境变量白名单）、**经验复用**（重复成功的做法整理为 Skill）。这些能力的共同前提是：模型只负责提议，是否执行由 Host 决定。

![Ovi-Agent 整体架构](diagrams/architecture-overview.svg)

*图：Ovi-Agent 整体架构：桌面端 / Host / 执行内核 / Harness 治理层 / 存储 / 外部资源*

### 1.2 系统全景：一次请求的完整生命周期

> 用户在桌面端发送消息 → 前端通过 WebSocket 发出 RPC 请求 → Host 创建 Run 记录 → 后台循环「查预算 → 准备上下文 → 存检查点 → 调模型 → 执行工具」→ 模型不再调用工具时结束 → 结果流式推回前端。

![系统全景：组件、生命周期与核心词汇](diagrams/beginner-map.svg)

*图：系统全景：一次请求的生命周期、两个进程与一个数据库、8 个核心名词*

### 1.3 核心名词

| 名词 | 含义 | 类比 |
|---|---|---|
| **Run** | 一次完整的「用户请求 → 模型多轮 → 最终回答」执行记录 | 一次订单：下单、处理、完成 |
| **Tool Call**（工具调用） | 模型提议调用某个工具（如 `list_files`），由 Host 决定是否执行 | 员工申请使用设备，需主管批准 |
| **Checkpoint**（检查点） | 执行到某一步时的状态快照，用于中断后恢复 | 存档：中断后从存档点继续 |
| **Approval**（审批） | 写文件、执行命令等敏感操作执行前需人工允许 | 大额转账的二次确认 |
| **Context**（上下文） | 本次发给模型的全部内容：系统提示 + 记忆 + 历史 + 工具声明 | 一份交接文档 |
| **Memory**（记忆） | 跨会话保存、经人工审核后才会被使用的长期事实 | 通讯录：写入需审核 |
| **MCP** | 让外部工具服务以子进程方式接入的标准协议 | 标准接口，接入外部设备 |
| **RSI** | Skill 通过 A/B 评测自动改进的机制，发布前必须人工复核 | 临床试验：小规模对比有效后才批准 |

### 1.4 项目亮点

1. **从零实现 Agent Runtime**：模型客户端兼容 OpenAI Chat Completions / Responses 与 Anthropic Messages 三种协议，流式输出、推理片段、工具调用循环、上下文预算与压缩均为自行实现，不依赖框架封装。
2. **长任务可靠性工程**：Run 状态机（pending / running / completed / failed / cancelled / interrupted）、模型输入边界检查点、恢复时继承消息与用量、预算三级（预警 → 强制收尾 → 硬停）按 token 和模型调用次数双维度控制。
3. **上下文治理**：每步估算工具声明 + 系统提示 + 历史预算；长工具结果首尾截断保留中间提示；超预算时对旧前缀做滚动摘要（模型总结 + 校验 + 回退），保护工具调用与其结果不被拆散。
4. **知识治理的「候选制」**：长期记忆、核心记忆、Wiki、Task Spec、Skill 候选都必须经过 5 项人工检查（来源、相关性、适用范围、敏感信息、提示词注入），自动扫描只做预标记，不替代人工。
5. **人类门控的 Skill RSI**：从重复成功的轨迹提炼 Skill 候选 → 在开发集上单点编辑 A/B → 测试回归集与留出集 → 统计检验（bootstrap CI、符号检验、成本端 Bonferroni）→ 消融与 Shapley 归因 → 人工复核 → 安装/回滚。
6. **工具治理与安全**：核心工具常驻、可选工具经 `tool_catalog` 按需激活、Plan 模式白名单、审批门控（once/run/conversation/global）、持久规则 HMAC 绑定完整参数、子进程环境变量白名单与 Seatbelt 沙箱、SSRF 校验。
7. **可复现与可评测**：随机种子、每题重复、trace 指纹、评测锁定工具集，支持 SWE-bench / FeatureBench 批量推理。
8. **完整工程化**：Electron 桌面端 + 独立置顶审批窗口、Docker Compose 部署、探活健康检查、多平台密钥保护、前后端测试与 lint 全部通过。

### 1.5 关键设计决策

| 维度 | 选型 | 设计理由 |
|---|---|---|
| 语言 / 运行时 | Python 3.11+（venv 3.12） | 生态成熟，模型/数据工具链直接可用；async IO 天然适合并发 |
| Web / WebSocket | FastAPI + uvicorn + Starlette WebSocket | 异步优先、自带 OpenAPI 与依赖注入；WebSocket 端点写起来直接 |
| 数据库 | aiosqlite + SQLite（WAL、FTS5 trigram） | 单文件零运维，异步驱动不阻塞事件循环；FTS5 原生支持中文检索 |
| 并发模型 | asyncio 协程 + `asyncio.create_task` | 单线程事件循环承载大量 IO 等待；取消即 `task.cancel()` |
| HTTP 客户端 | httpx（AsyncClient + stream） | 异步流式读取 SSE，一行 `aiter_lines()` |
| JSON / 校验 | 标准库 json + pydantic | pydantic 负责配置与数据校验 |
| 定时 | croniter | 解析 5 字段 Unix cron + IANA 时区 |
| 子进程 | asyncio.subprocess | MCP/沙箱/电脑操作统一入口，超时强杀，环境变量白名单 |
| 密钥 | macOS Keychain / Windows DPAPI | 凭据不落库；无系统密钥链时持久规则仅允许 `once` |
| 默认数据目录 | `backend/.ovi-agent`（DB `ovi-agent.db`） | 可用 `OVI_AGENT_DATA_DIR` / `OVI_AGENT_WORKSPACE_DIR` 覆盖 |
| 测试 | pytest + pytest-asyncio + ruff（99 用例） | 行为不变量逐条断言，见第十六章第 3 节 |
| 镜像 | 三阶段构建：`node:20` 前端 → `python:3.12-slim-bookworm` 运行 | 运行镜像含 git，非 root 用户 10001 |

> **面试中怎么讲**：如果面试官问“你这个项目技术选型是怎么定的”，我会先说约束：单用户、本机、零运维、要可审计。所以存储用 SQLite 而不是 PostgreSQL 或向量库，通信用 WebSocket + JSON-RPC 而不是 REST 加轮询，模型接入自己实现三种协议而不是套 SDK。每一项我都能说出备选、为什么不选、代价在哪——比如非 macOS 我宁可直接拒绝沙箱，也不降级成无沙箱裸跑。

### 1.6 简历写法

**项目名**：Ovi-Agent ｜ 长任务自进化桌面 AI Agent Harness（个人项目，Python + TypeScript）

- **项目描述**：从零实现的长任务本地 Agent Harness，包含 Python Host 与 Electron 桌面端，覆盖 Agent Loop、上下文治理、审批沙箱、记忆/任务/Wiki/Skill 的知识治理，以及人类门控的 Skill 自进化流程。
- **技术要点**：
  - 设计并实现多协议模型客户端（OpenAI Chat/Responses、Anthropic Messages）与流式工具调用循环；实现 70 个 JSON-RPC 方法与 WebSocket 事件推送的 Host。
  - 实现 Run 生命周期与检查点/中断恢复机制；以 Token 与模型调用数为维度的三级预算与收尾策略，配合重复调用与电脑操作停滞守卫，避免长任务失控。
  - 设计分层上下文预算与压缩策略（工具结果截断、滚动摘要、预算计算与 Trace 指标）；实现长期记忆（SQLite FTS5 + 向量 RRF 融合 + Markdown 持久化）、核心记忆、项目 Wiki 与 Task Spec 的候选-审核-版本化治理。
  - 实现人类门控的 Skill 自进化（RSI）：成功轨迹提炼候选 → 审核 → 开发/回归/留出三阶段评测 → 统计检验与消融归因 → 发布/回滚；提供 fixture/runtime/docker 三种受控执行环境。
  - 实现权限审批模型（作用域 + HMAC 参数绑定）、macOS Seatbelt 沙箱与进程环境白名单、SSRF 防护、密钥 Keychain/DPAPI 存储；通过 Docker 容器化支持 SWE-bench/FeatureBench 基准评测。
- **成果**：后端 99 个用例（98 passed / 1 skipped）+ 前端 22 个用例与静态检查全部通过；支持 Docker Compose 部署与真实基准评测。

## 二、前置知识（名词解释）

> 本章是术语表，后续章节遇到不熟悉的词可回到此处查阅。

### 2.1 Agent 与 Harness 的区别

- **Agent**：调用大模型并根据模型返回决定下一步操作的程序。
- **Harness**（挽具/套件）：套在模型外面的那一整套工程设施——循环、上下文管理、工具执行、权限审批、状态保存、恢复、日志与评测。
- **分工**：模型负责生成内容与工具调用提议，Harness 负责把提议安全、可靠、可恢复地变成行动。
- **意义**：只调用一次 API 的脚本不构成 Harness。Harness 面向**长任务**：运行数十分钟、几十轮工具调用，中途失败可恢复，超出预算能停止，危险操作能被拦截。

### 2.2 工具调用、流式输出、JSON-RPC

- **Function Calling / Tool Calling**：请求中声明可用工具及其参数格式，模型返回结构化调用，如 `{name: "read_file", arguments: {path: "README.md"}}`。模型只负责提议，执行由 Harness 完成。
- **SSE（Server-Sent Events）**：服务器向客户端持续推送文本的 HTTP 技术。模型逐 token 生成，SSE 使前端可以边接收边展示，而不必等待完整响应。
- **WebSocket**：浏览器与服务端之间的双向长连接。请求/响应与服务端主动推送（如审批结果）都通过该连接传输。
- **JSON-RPC 2.0**：一种用 JSON 格式写「远程调用」的约定：请求 `{jsonrpc:"2.0", id, method, params}`，响应 `{jsonrpc:"2.0", id, result|error}`；没有 `id` 的称为通知，用于广播事件。
- **RPC（Remote Procedure Call）**：远程过程调用，即以本地函数调用的形式调用另一个进程中的函数。本项目中调用方是桌面端，被调用方是本机 127.0.0.1 上的 Host 进程。

### 2.3 上下文、Token、记忆、任务状态

- **Token**：模型计费和计长度的单位，大致 1 个英文单词 ≈ 1.3 token，1 个汉字 ≈ 1 token（本项目的估算器更保守：非 ASCII 字符按 1 个 token 算）。
- **上下文窗口**：模型一次最多能看多少 token。qwen 131072、claude 200000、gpt-4.1 128000、deepseek 64000（本项目的映射表）。
- **上下文（Context）**：本次请求实际发给模型的全部内容 = 系统提示 + 核心记忆 + 记忆索引 + Wiki 索引 + 任务状态 + Skill 目录 + 滚动摘要 + 历史消息。
- **记忆（Memory）**：跨会话保存的事实，比如「用户偏好中文回答」。**必须经过人工审核**才会被召回注入上下文。
- **任务状态（Task）**：目标、约束、验收条件、步骤。与记忆不同，它记录执行计划与约束，带版本号。
- **三者的区别**：上下文是单次请求的临时输入，记忆是跨会话的长期档案，任务是当前工作的计划与约束。三者生命周期不同，需要分开管理。

### 2.4 检查点、审批、沙箱、MCP、Skill

- **Checkpoint（检查点）**：执行到某一步时，将当前模型消息、已用 token、下一步序号、已激活工具写入数据库。中断或崩溃后通过 `run.recover` 从检查点继续，无需从头执行。
- **Approval（审批）**：写文件、执行命令、访问外网等有副作用的操作，执行前需人工确认。作用域可选：仅本次（once）、本 Run 内（run）、本会话（conversation）、全局（global）。
- **Sandbox（沙箱）**：限制进程可访问的资源。例如 `shell` 只能在工作区内运行、环境变量只保留白名单；macOS 上另用 Seatbelt 限制文件与网络。**不支持隔离的平台直接拒绝，不退化为无沙箱运行。**
- **MCP（Model Context Protocol）**：让外部工具服务器以子进程方式接入的标准协议。Host 负责启动子进程、发送 JSON-RPC 请求，并把工具暴露给模型。
- **Skill**：用 Markdown 编写的工作流说明（`SKILL.md`），可安装、启停、版本化与恢复。模型仅在需要时通过 `skill_read` 读取正文。
- **RSI（Recursive Skill Improvement）**：Skill 自动改进流程——从重复成功的轨迹提炼候选，在开发集上做 A/B 对比，用统计检验决定是否发布，**最终发布必须人工复核**。

## 三、需求背景与设计目标

**背景**：本地桌面 Agent 的长任务一次运行可能持续数十分钟、调用几十次模型与工具，并产出交付物、积累经验。难点集中在模型之外的环节：

| 问题 | 对应机制 |
|---|---|
| 进程被终止或崩溃 | 检查点 + 恢复 |
| 上下文超出窗口 | 预算 + 四道压缩闸门 |
| 模型请求执行危险命令 | 审批 + 沙箱 |
| 产物与结论需要审计 | 事件 + Trace + 证据 |
| 经验沉淀为可复用且可信的能力 | 候选制 + 人工审核 + RSI |

**设计目标**：

1. **契约先行**：先冻结对外契约——70 个 RPC 方法（名称/参数/返回 JSON 结构）、4 个 HTTP/WS 端点、SQLite schema v6（21 张表 + FTS5 + 触发器）、`OVI_AGENT_*` 环境变量、行为不变量（预算三级、压缩闸门、审批 HMAC、沙箱、检查点恢复、自动化幂等、候选审核、RSI 门槛）。
2. **清晰分层**：`database.py`（持久化）→ 各服务模块（策略与服务）→ `agent.py`（模型与工具边界）→ `skill_*.py`（自进化）→ `application.py`（编排与 70 个 RPC）→ `server.py`（传输）。
3. **行为测试**：`backend/tests/` 的 10 个测试文件覆盖不变量，pytest 收集 99 个用例（98 passed / 1 skipped）。
4. **可部署**：支持 Docker Compose 启动；容器内数据目录 `/var/lib/ovi-agent/`，端口 `8765`。
5. **模型接入可配置**：支持任一 OpenAI Chat Completions 兼容网关与 Anthropic Messages；主模型与反思/维护/摘要/技能学习四类辅助角色可分别指定 provider 与模型，凭据只存系统密钥链或环境变量。

---

## 四、核心业务流程

### 4.1 一次普通 Coding Run

![一次普通 Coding Run 的执行闭环](diagrams/run-loop.svg)

*图：普通 Run 的执行闭环（接收消息 → 预算 → 上下文 → 检查点 → 模型 → 工具 → 完成后处理；下方为防失控守卫）*

以对话页输入「把 `src/A.java` 里的 `TODO` 注释改成正式说明，并运行测试」为例：

1. **前端发送**：桌面端调用 `conversation.send`，参数为 `{conversation_id, content, mode:"normal"}`。
2. **写入消息**：Host 将该消息写入 `messages` 表（`role=user`）；若为会话第一条消息，用前 80 个字自动生成会话标题。
3. **创建 Run**：在 `runs` 表插入一行，`status=pending`，记录 `user_message`。
4. **后台执行**：以 `asyncio.create_task(_execute_run(run))` 提交，状态改为 `running`，广播 `agent_started` 事件。
5. **循环第一步（steps=1）**：
   - **预算检查**：已用 token 与模型调用次数均未超限，继续。
   - **准备上下文**：拼接 system prompt（含记忆、Wiki 索引、任务状态、Skill 目录），将历史消息整理为模型格式，估算 token 数，必要时压缩。
   - **保存检查点**：将当前模型消息、已用 token、下一步序号写入 `checkpoints` 表（`next_step=1`）。
   - **调用模型**：向模型发请求，流式返回的文字实时推送给前端（`assistant_delta` 事件）。
   - **模型返回工具调用**：`read_file`，参数 `{path:"src/A.java"}`。
   - **执行工具**：`ToolExecutor.execute` 依次检查可见性、审批、沙箱，读取文件，结果写成一条 `tool` 消息，同时记录 `tool_call` / `tool_result` 事件与 `evidence` 证据。
   - **更新检查点**：`next_step=2`。
6. **循环第二步（steps=2）**：模型基于文件内容调用 `write_file` 修改注释。`write_file` 需要审批 → 广播 `approval.required` → 界面确认「允许」→ 工具执行成功。
7. **循环第三步（steps=3）**：模型调用 `shell` 运行测试，同样经审批后执行，结果回填。
8. **循环第四步（steps=4）**：模型返回最终回答，**不含工具调用**，循环结束。
9. **收尾**：Run 状态改为 `completed`，广播 `agent_completed`；后台任务运行 `_post_run`（记忆反思、容量维护、Skill 学习），只生成**候选**，不会自动生效。

**要点**：模型每轮只输出两类内容之一——最终回答（结束循环）或工具调用（继续循环）。循环完全由 Host 驱动，模型无法绕过 Host 直接访问文件系统。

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
- **桌面操作**：`computer_*` 工具先 `computer_observe` 获取 observation（截图 + 元素树），再基于元素引用点击/输入/滚动等；除 observe/open_app/focus_app 外必须携带最新 `observation_id`；电脑被文件锁租约独占，Session 校验防止会话串用，异常情况由 `ComputerStagnationGuard` 停止运行。

![桌面操作：观察-行动循环与停滞守卫](diagrams/computer-flow.svg)

*图：桌面操作：观察 → 行动循环、独占边界与 ComputerStagnationGuard 停滞守卫*

---

## 五、技术栈与启动配置

### 5.1 技术栈总表

| 层 | 技术 |
|---|---|
| 后端 | Python 3.11+（venv 3.12）、FastAPI、uvicorn、aiosqlite、httpx、pydantic、python-dotenv、PyYAML、croniter |
| 存储 | SQLite（WAL、FTS5 trigram、迁移版本 6、升级前自动备份）；记忆额外以 Markdown 持久化 |
| 通信 | WebSocket `/rpc` 上的 JSON-RPC 2.0（请求/响应 + 服务端广播） |
| 前端 | Electron 33、React 18、TypeScript、Vite 5、@tanstack/react-query、react-markdown、lucide-react、Vitest |
| 原生 | Swift（macOS Computer Helper，Package.swift，子进程 stdin/stdout JSON 通信） |
| 测试/质量 | pytest + pytest-asyncio、ruff、compileall；Vitest、tsc；`vite build` |
| 部署 | Dockerfile 多阶段构建、docker compose、命名卷、健康检查；Dockerfile.rsi 供 RSI 评估容器使用 |

> **面试中怎么讲**：技术栈是围绕“本地单机、零外部依赖”挑的：后端 FastAPI 加 uvicorn 加 aiosqlite，存储就是 SQLite 一个文件，前端 Electron 加 React，流式只走 WebSocket 一条连接。除了模型 API，整个系统不依赖任何外部服务，所以装完就能跑，测试也能离线跑完。

### 5.2 从零启动：三步走

![启动与配置：本地启动步骤与配置优先级](diagrams/beginner-start.svg)

*图：启动与配置：三步走、配置优先级与 8 个常用环境变量*

**第 1 步：安装依赖并运行测试**（本机需要 Python 3.11+、Node.js 20+、npm）

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest          # 99 个用例（98 passed / 1 skipped）
```

**第 2 步：配置模型**（环境变量或桌面端设置页，二选一；也可以在项目根目录 `.env` 里写）

```bash
export OVI_AGENT_PROVIDER=qwen
export OVI_AGENT_MODEL=qwen4-35b-a3b
export OVI_AGENT_BASE_URL=http://<host>:<port>/v1
export OVI_AGENT_QWEN_API_KEY=sk-...
```

**第 3 步：启动**

```powershell
.\.venv\Scripts\python -m ovi_agent.server       # 默认 127.0.0.1:8765
.\.venv\Scripts\python -m ovi_agent.server --port 8766
.\.venv\Scripts\python -m ovi_agent.cli chat     # CLI 对话
```

**Docker 方式**：

```bash
docker compose up --build -d      # 镜像 ovi-agent:python，端口仅映射 127.0.0.1:8765
```

启动后验证：`curl http://127.0.0.1:8765/health` 应返回 `{"status":"ok","provider":...,"model":...,"version":"0.1.0"}`。

### 5.3 模型接入配置

模型配置有两个入口，最终都落到同一份「活动模型配置」：

1. **环境变量 / `.env` / `config.py` 默认值**（启动默认值）：见上面第 2 步。
2. **桌面端「设置」页**（`model_settings.update`）：按 provider 保存 `model / base_url / api_style / api_key`，`api_key` 写入系统密钥链（macOS Keychain / Windows DPAPI）或进程环境，**不写入 SQLite**。`model_settings.test` 可做连通性测试。

配置要点：

- `api_style` 默认 `chat_completions`；需要 OpenAI Responses 协议时设 `responses`；Anthropic 协议由 `provider=anthropic` 决定，走 `/messages`。
- 兼容任意 OpenAI Chat Completions 兼容网关（包括自建中转）：`base_url` 形如 `http://host:port/v1` 时会自动拼接 `/chat/completions`。
- 流式请求会带 `stream_options.include_usage=true` 以获取 token 用量；**只有 base_url 含 `dashscope` 时不发**（部分 DashScope 部署会拒绝）。
- 推理内容兼容 `reasoning_content`（OpenAI 兼容）与 `reasoning`（部分网关）字段，界面会单独展示。
- **Linux 容器里没有系统密钥链**，`model_settings.update` 不接受明文 `api_key`（会报 `Persistent model API keys require macOS Keychain or Windows DPAPI; use an environment variable`），请用环境变量 `OVI_AGENT_<PROVIDER>_API_KEY`（如 `OVI_AGENT_QWEN_API_KEY`）。
- 主模型之外支持 4 个后台角色：`reflection`（运行后反思）、`maintenance`（记忆维护）、`summary`（上下文摘要）、`skill_learning`（技能学习）；默认 `inherit_main=true` 跟随主模型，也可单独指定 provider / model 或关闭。

### 5.4 环境变量全表

| 变量 | 默认值 | 说明 |
|---|---|---|
| `OVI_AGENT_HOST` | `127.0.0.1` | 监听地址（容器里设 `0.0.0.0`） |
| `OVI_AGENT_PORT` | `8765` | 监听端口（桌面端默认连 8765） |
| `OVI_AGENT_PROVIDER` | `openai` | 模型提供商：openai / qwen / deepseek / anthropic |
| `OVI_AGENT_MODEL` | `gpt-4.1-mini` | 模型名 |
| `OVI_AGENT_API_KEY` | 空 | 通用 API Key（也可用 `OVI_AGENT_<PROVIDER>_API_KEY`） |
| `OVI_AGENT_BASE_URL` | `https://api.openai.com/v1` | OpenAI 兼容网关地址 |
| `OVI_AGENT_MEMORY_EMBEDDING_MODEL` | 空 | 记忆向量模型（不填则只用 FTS5） |
| `OVI_AGENT_MEMORY_EMBEDDING_BASE_URL` | `https://api.openai.com/v1` | 向量服务地址 |
| `OVI_AGENT_MEMORY_EMBEDDING_API_KEY` | 空 | 向量服务 Key |
| `OVI_AGENT_SEARCH_PROVIDER` | `auto` | 搜索提供方（auto / duckduckgo / tavily） |
| `OVI_AGENT_TAVILY_API_KEY` | 空 | Tavily 搜索 Key |
| `OVI_AGENT_HTTP_ALLOW_PRIVATE_NETWORK` | `false` | 是否允许 `http_request` 访问内网（默认拒绝） |
| `OVI_AGENT_DATA_DIR` | `backend/.ovi-agent` | 数据目录（DB、记忆、产物、技能、密钥） |
| `OVI_AGENT_WORKSPACE_DIR` | `backend/workspace` | 工作区（Agent 唯一可读写范围） |
| `OVI_AGENT_USER_SKILLS_DIR` | `~/.ovi-agent/skills` | 用户级 Skill 目录 |
| `OVI_AGENT_WEB_DIR` | 空 | 内置前端静态目录（Docker 镜像设为 `/app/web`） |
| `OVI_AGENT_ALLOWED_ORIGINS` | `http://localhost:8765,http://127.0.0.1:8765` | 启用 web_dir 时 `/rpc` 的 Origin 白名单；HTTP Host 白名单也由此推导（对外访问时加入实际地址） |
| `OVI_AGENT_ALLOWED_HOSTS` | `localhost,127.0.0.1` | 启用 web_dir 时 HTTP 的 Host 白名单（对外提供服务时加入实际 IP/域名） |
| `OVI_AGENT_COMPUTER_ENABLED` | `false` | 是否启用电脑操作（需要 Swift helper） |
| `OVI_AGENT_BENCHMARK_CONTAINER` | `false` | 基准容器模式（仅 worker 进程生效） |
| `OVI_AGENT_MAX_STEPS` | `12` | 单次 Run 最大步数 |
| `OVI_AGENT_RUN_WARNING_TOKENS` | `80000` | 预算预警阈值（token） |
| `OVI_AGENT_RUN_FINALIZATION_TOKENS` | `100000` | 强制收尾阈值（token） |
| `OVI_AGENT_RUN_HARD_TOKENS` | `120000` | 硬停阈值（token） |
| `OVI_AGENT_RUN_WARNING_MODEL_CALLS` | `16` | 预算预警阈值（模型调用次数） |
| `OVI_AGENT_RUN_FINALIZATION_MODEL_CALLS` | `20` | 强制收尾阈值（模型调用次数） |
| `OVI_AGENT_RUN_HARD_MODEL_CALLS` | `24` | 硬停阈值（模型调用次数） |

### 5.5 数据目录与文件布局

启动时会自动创建这些目录（都在 `OVI_AGENT_DATA_DIR` 下）：

```
backend/.ovi-agent/
├── ovi-agent.db             SQLite 数据库（21 张表）
├── artifacts/               交付物文件
├── memory/                  长期记忆 Markdown（*.md）与 CORE.md
├── skills/                  项目级 Skill
├── screenshots/             电脑操作截图
└── settings/                secrets.json 等设置
```

工作区 `backend/workspace/` 是 Agent 唯一能读写的目录，所有路径都会经过 `SandboxSupervisor.resolve` 校验，无法越出工作区。

## 六、系统架构

### 6.1 六层结构与数据表

整体为「桌面端 → Host → 执行内核 / Harness 治理层 → 存储与外部资源」四层结构：

- **入口层**：`server.py`（FastAPI 应用、WebSocket `/rpc`、HTTP 端点、生命周期）。
- **编排层**：`application.py`（70 个 RPC handler、`_execute_run`、审批、自动化、`_post_run`）。
- **执行内核**：`agent.py`（`ModelClient`、`ToolExecutor`、工具定义与 SSRF 校验）、`context.py`（预算与压缩）、`runtime_policy.py`（预算三级与重复调用守卫）、`computer_guard.py`（停滞守卫）。
- **Harness 治理层**：`permissions.py`、`sandbox.py`、`checkpoint.py`、`evidence.py`、`mcp.py`、`computer.py`、`secrets.py`。
- **存储与状态**：`database.py`（SQLite schema v6）、`memory*.py`、`wiki.py`、`tasks.py`。
- **自进化**：`skill_*.py`（学习、RSI、试跑、数据集、统计、运行时）。
- **外部资源**：模型 API、MCP Servers、RSI 容器、macOS Computer Helper。

**数据模型**：SQLite 存储的表

![数据模型：SQLite 的 21 张表](diagrams/beginner-tables.svg)

*图：数据模型：会话与执行、记忆与知识、治理与安全、Skill 自进化四组表*

> **面试中怎么讲**：分层是按“谁有决定权”划的：传输层只管收发，application 负责编排和 70 个 RPC，agent 和 context 负责执行与预算，permissions、sandbox、checkpoint 这些治理模块横在所有工具调用前面。模型只提议，执行权全在 Host 这边，安全和恢复逻辑才有地方落。

### 6.2 70 个 RPC 方法地图

前端与 Host 之间只通过这 70 个方法通信，按功能分组如下：

![RPC 地图：70 个 JSON-RPC 方法按功能分组](diagrams/beginner-rpc.svg)

*图：RPC 地图：12 组共 70 个方法（系统与模型 5、会话 7、运行 6、自动化 6、审批 4、交付物 2、记忆 6、Wiki 6、任务与候选 7、电脑 3、扩展 6、Skill 与 RSI 12）*

调用方式：

```json
→ {"jsonrpc":"2.0","id":1,"method":"conversation.send","params":{"conversation_id":"c1","content":"你好"}}
← {"jsonrpc":"2.0","id":1,"result":{"conversation_id":"c1","content":"你好！","run":{...},"result":{...}}}
```

服务端还会主动推「通知」（没有 `id`）：`agent.event`（执行事件）、`approval.required`、`approval.resolved`、`artifact.created`。

---

> **面试中怎么讲**：前后端只有一条 WebSocket，上面跑 JSON-RPC 2.0：带 id 的是请求，服务端推的不带 id 当通知。选它是因为流式 token 和执行事件本来就要服务端主动推，用 REST 得再开 SSE 或轮询；一条连接加自带错误码，前端按 code 分支就行，70 个方法还能在 system.info 里直接列出来做契约测试。

## 七、Agent Runtime 与 Agent Loop

> 本章说明一条消息进入后循环如何推进、每一轮执行哪些步骤，以及循环在什么条件下终止。

### 1. Run 的创建流程

流程：用户在输入框提交 → 前端发 `conversation.send` → Host 依次写入用户消息、创建 Run 记录、把 `_execute_run` 提交到事件循环。后续步骤在后台任务中执行，前端通过 `agent.event` 事件实时获取进度。

代码路径：

```
conversation.send
  └─ _add_message(conversationId, {role:"user", content})
  └─ _new_run(conversationId, content, mode)        // 写 runs 表，status=pending
  └─ asyncio.create_task(_execute_run(run))         // 后台执行
       └─ _execute_run(run)                         // 核心循环，见下
```

首轮上下文由 `ContextManager.prepare` 构造，system 消息由这些片段拼成：

```
baseSystem
+ Core memory（核心记忆）
+ Long-term memory index（长期记忆索引）
+ Wiki index（已审核 Wiki 索引）
+ Active task state（活动任务）
+ Available skills（Skill 目录）
+ Rolling conversation summary（滚动摘要，如有）
```

历史消息经 `_history_for_model` 截断长工具结果后，按顺序拼在 system 之后。

### 2. 主循环

`_execute_run` 的主循环为 `for steps in range(start_step, settings.max_steps + 1)`，每轮按固定顺序执行：

```
① 预算检查        run_budget.evaluate(total, model_calls)
② 上下文准备      context.prepare_step(...)          ← 四道压缩闸门在这里
③ 保存检查点      checkpoints.save(... next_step=steps)
④ 模型调用        model.complete(...)                ← 流式 delta 广播
⑤ 写入 assistant 消息 + 累加 usage
⑥ 判断是否包含工具调用：
     ├─ 没有 → 结束循环，Run completed
     └─ 有   → 逐个执行工具 → 写 tool 消息/事件/证据 → 检查点 next_step=steps+1 → 下一轮
```

**这样排序的原因**：

- **预算检查在最前**：避免已经超支仍继续发请求。
- **上下文准备在检查点之前**：检查点保存的正是本次要发给模型的内容。
- **检查点在模型调用之前**：请求中途失败时可从这个输入边界恢复。
- **工具执行后更新检查点**：恢复时已执行的工具调用不会重跑。

**对应代码（`_execute_run` 主循环主干，原文节选，`...` 表示省略）**：

```python
# backend/ovi_agent/application.py · _execute_run
# 每轮固定按“预算检查 → 上下文准备 → 模型调用 → 工具执行 → 检查点”推进。
for steps in range(start_step, self.settings.max_steps + 1):
    # ① 预算检查：超限立刻停止；warning 发事件；finalizing 进入无工具收尾
    budget_decision = self.run_budget.evaluate(total, model_calls)
    if budget_decision.exceeded:
        raise RuntimePolicyError(f"Run budget exceeded by {budget_decision.reason}", stop_reason="run_budget")
    force_final = budget_decision.should_finalize
    base_tools, extra_tools = tools.tool_definitions(run["mode"])
    if force_final:                      # 收尾轮：收回工具声明 + 追加“不要调工具”的系统指令
        base_tools, extra_tools = [], []
    step_context = await self.context_manager.prepare_step(
        messages=model_messages, provider=..., model=...,
        tool_schema_tokens=tool_schema_tokens, summarizer=...)
    ...
    # ② 模型请求前存检查点（next_step=steps）：中断后可从这个输入边界重放
    await self.checkpoints.save(run_id=run["id"], conversation_id=run["conversation_id"], sequence=steps,
        state={"model_messages": model_messages, "usage": total, "next_step": steps,
               "plan_task_id": plan_task_id, "activated_tools": sorted(tools.activated_tools),
               "model_calls": model_calls})
    # ③ 模型调用 + 累加 usage + 调用后再检查一次预算
    reply = await model.complete(request_messages, extra_tools, base_tools,
                                 on_text_delta=on_text_delta, on_reasoning_delta=on_reasoning_delta)
    model_calls += 1
    for key in total: total[key] += reply.usage.get(key, 0)
    ...
    if not reply.tool_calls:
        final = reply.content or ""
        break
    # ④ 逐个执行工具（同一轮不并行）：写 tool 消息、事件、证据
    for call in reply.tool_calls:
        output = await tools.execute(run["id"], call["name"], call["arguments"], call["id"], mode=run["mode"])
        tool_message = {"role": "tool", "content": output or error or "",
                        "name": call["name"], "tool_call_id": call["id"]}    # 空输出必须 ""，不能 null
        ...
    # ⑤ 工具后的检查点（next_step=steps+1）：已执行完的工具不会在恢复时重跑
    await self.checkpoints.save(..., sequence=steps, state={..., "next_step": steps + 1, ...})
```

**一次实测的 trace 示例**（简化）

```
step=1  model_request    request_sha256=7522...   (工具声明 11 个，历史 1 条)
        assistant_message  tool_calls=[list_files {"path":"."}]
        tool_call          list_files
        tool_result        success=true output="notes.txt\nsrc/"
step=2  model_request    request_sha256=14c5...   (多了 tool 结果)
        assistant_message  content="当前工作区包含一个 notes.txt 文件和一个 src/ 目录。"
        agent_completed    stop_reason=completed
```

> **面试中怎么讲**：主循环的顺序是刻意排的：先查预算再准备上下文，避免已经超支还发请求；上下文准备好才存检查点，因为检查点存的就是这一步要发给模型的东西；检查点在模型调用之前，请求中途断了能从这个输入边界恢复；工具执行完再存一次，恢复时已执行的工具不会重跑。

### 3. 模型工具调用

**模型返回的 `tool_calls` 只是提议，Host 按顺序逐个执行**（同一轮多个调用不并行，以保证顺序一致）。每个调用产生：

- `tool_call` 事件（模型请求的调用）
- `tool_result` 事件（执行结果）
- `evidence` 证据（原文 + `content_sha256`）
- 一条 `role=tool` 消息（带 `tool_call_id`，供下一轮模型匹配）

`ModelClient` 支持三种协议，最终都归一成 `ModelReply(content, reasoning, tool_calls, usage)`：

- **OpenAI Chat Completions**：`/chat/completions`，流式时 `stream: true` + `stream_options.include_usage`（仅 base_url 含 dashscope 时省略），解析 `delta.content / reasoning_content / tool_calls`。
- **OpenAI Responses**：`/responses`，工具定义扁平化，解析 `response.output_text.delta`、`response.reasoning_summary_text.delta`、`response.output_item.added`、`response.function_call_arguments.delta`、`response.completed`。
- **Anthropic Messages**：`/messages`，把 system 抽成顶层字段、tool 结果转 `tool_result` 块、assistant tool_calls 转 `tool_use` 块；流式解析 `message_start / content_block_start / content_block_delta / message_delta`。

usage 归一化（含 OpenAI `cached_tokens`、`prompt_cache_hit_tokens`、Anthropic `cache_read` / `cache_creation`，输入总量把缓存 token 计入）。

OpenAI Chat 流式请求（`agent.py` 的 `_stream_chat`）有两个细节：`stream_options.include_usage` 只在 base_url 含 `dashscope` 时省略，其余网关必须携带，否则流式响应的 usage 全为 0；usage 位于末尾不带 choices 的 chunk 中。

```python
# backend/ovi_agent/agent.py · ModelClient._stream_chat
request_body = {**body, "stream": True}
# 仅 DashScope 网关会拒绝 stream_options；其它 OpenAI 兼容网关保留以获取流式 usage。
if "dashscope" not in base_url.lower():
    request_body["stream_options"] = {"include_usage": True}
...
async for line in response.aiter_lines():      # SSE：逐行读 "data: {...}"
    if not line.startswith("data:"):
        continue
    raw = line[5:].strip()
    if raw == "[DONE]":
        break
    chunk = json.loads(raw)
    if chunk.get("usage"):
        usage = chunk["usage"]            # 末尾的 usage chunk 没有 choices
    delta = (chunk.get("choices") or [{}])[0].get("delta") or {}
    if delta.get("content"):
        text_parts.append(str(delta["content"]))
```

### 4. 长任务逐轮整理上下文

见第九节。每步 `prepare_step` 先截断长工具结果，再超预算时摘要旧前缀并保留近期消息，最后才按用户轮次丢弃最早消息；任何阶段超 `max_input` 抛错。

### 5. 循环约束

| 约束 | 触发条件 | 结果 |
|---|---|---|
| 步数上限 | `steps > max_steps`（默认 12） | `stop_reason=max_steps` |
| 三级预算（token） | 80k 预警 / 100k 收尾 / 120k 硬停 | 发事件 / 强制无工具收尾 / `run_budget` 失败 |
| 三级预算（模型调用） | 16 / 20 / 24 次 | 同上 |
| 重复调用守卫 | 连续 3 轮相同工具调用签名 | `repeated_tool_call` 失败 |
| 电脑停滞守卫 | 连续失败或画面指纹不变 3 次 | `computer_stagnation` 失败 |
| 上下文上限 | 最终估算超 `max_input` | 抛 `ValueError` |

三级预算与重复调用守卫实现在 `runtime_policy.py` 中，代码较短：

```python
# backend/ovi_agent/runtime_policy.py · RunBudgetConfig / RunBudget.evaluate
@dataclass(frozen=True)
class RunBudgetConfig:
    warning_tokens: int = 80_000
    finalization_tokens: int = 100_000
    hard_tokens: int = 120_000
    warning_model_calls: int = 16
    finalization_model_calls: int = 20
    hard_model_calls: int = 24
    def __post_init__(self) -> None:   # 构造时就校验三级阈值严格递增
        if not (0 < self.warning_tokens < self.finalization_tokens < self.hard_tokens):
            raise ValueError("token budget thresholds must increase")
        ...

def evaluate(self, usage: dict[str, int], model_calls: int) -> BudgetDecision:
    tokens = int(usage.get("input_tokens", 0)) + int(usage.get("output_tokens", 0))
    if tokens >= self.config.hard_tokens or model_calls >= self.config.hard_model_calls:
        reason = "tokens" if tokens >= self.config.hard_tokens else "model_calls"
        return BudgetDecision("exceeded", reason, tokens, model_calls)      # → 抛错终止
    if tokens >= self.config.finalization_tokens or model_calls >= self.config.finalization_model_calls:
        return BudgetDecision("finalizing", ..., tokens, model_calls)      # → 无工具收尾轮
    if tokens >= self.config.warning_tokens or model_calls >= self.config.warning_model_calls:
        return BudgetDecision("warning", ..., tokens, model_calls)         # → 只发事件
    return BudgetDecision("normal", None, tokens, model_calls)

# backend/ovi_agent/runtime_policy.py · RepeatedToolCallGuard.observe
def observe(self, calls: list[dict[str, Any]]) -> None:
    normalized = [{"name": str(c.get("name") or ""),
                   "arguments": c.get("arguments") if isinstance(c.get("arguments"), dict) else {}}
                  for c in calls]
    encoded = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    signature = hashlib.sha256(encoded.encode()).hexdigest()     # 参数键序无关的调用签名
    if signature == self._last_signature:
        self._count += 1
    else:
        self._last_signature, self._count = signature, 1
    if self._count >= self.limit:                                # 默认 3 轮相同调用
        raise RuntimePolicyError(..., stop_reason="repeated_tool_call")
```

> **面试中怎么讲**：防失控不是只靠 max_steps。我做了 token 和模型调用次数两套三级阈值：预警只记事件，收尾轮收回工具声明强制模型给结论，硬上限直接停；另外还有连续 3 轮相同调用的重复守卫和电脑操作的停滞守卫。设计上宁可提前强制收尾，也不让它无限烧 token。

### 6. 中断恢复

见 4.3。检查点保存于每个模型请求前与每轮工具执行后；`run.recover` 克隆检查点并继承 `usage`、`model_calls`、`activated_tools`。

### 7. 可观测性：事件、Trace 与证据

- `events` 表：`agent_started / context_prepared / model_request / assistant_message / tool_call / tool_result / approval_requested / approval_resolved / agent_completed / agent_failed / run_recovered / auxiliary_model_completed / post_run_started / post_run_completed` 等，带 `sequence`。
- `trace.get`：按 sequence 返回事件（默认隐藏 `model_request.request`，`include_model_requests=true` 才返回完整请求），并用 `run_insights.summarize_run_usage` 汇总主模型 / 各辅助角色 / provider 总用量 / 预算状态（继承用量不重复计费）。
- `evidence` 表：工具结果原文 + `content_sha256`，支持 `evidence_search` 过滤后再截断 limit。

![可观测性：事件流、Trace 与证据](diagrams/observability.svg)

*图：可观测性：事件按 Run 持久化，Trace 汇总用量与预算，证据保存原文与哈希*

> **面试中怎么讲**：可观测性我拆成三层存：events 是持久事实、可以回放；trace 是给人看的汇总，带用量和预算轨迹；evidence 存工具结果原文和 sha256，用来核对结论依据。模型原始请求也落库，但默认不随事件返回，避免界面被大 payload 拖慢。

## 八、Agent Harness 设计

### 1. 一条用户消息的处理流程

`conversation.send` → `_add_message`（首条用户消息自动生成会话标题，并广播 `conversation.updated`）→ `_new_run` → `_execute_run` → 返回 `{conversation_id, content, run, result, plan_task_id}`。

**调用语义**：`conversation.send` 会阻塞到 Run 结束（可能持续数分钟）才返回，期间前端依靠事件流获取进度。因此前端为该调用设置了 30 分钟超时，普通 RPC 则为 30 秒。

![首次对话：一条消息的完整旅程](diagrams/beginner-flow.svg)

*图：首次对话：前端视角 5 步、Host 视角 4 步、返回字段含义、模型调用三种协议*

### 2. 循环结构

见 4.1 / 7.2。每轮按「预算检查 → 上下文准备 → 模型调用 → 工具执行 → 检查点」固定顺序执行，检查点同时保存「请求前」与「工具后」两个边界。

### 3. 模型调用单独封装

`ModelClient` 支持：OpenAI Chat Completions（流式 SSE，兼容 Qwen/DeepSeek 的 `reasoning_content` 与缓存字段）、OpenAI Responses API（`api_style=responses`）、Anthropic Messages（含 thinking delta 与缓存 token 统计）。配置支持 `openai / qwen / deepseek / anthropic`，角色模型（reflection / maintenance / summary / skill_learning）可继承主模型或单独配置；`model_settings.test` 验证时不会把已保存密钥发给自定义端点。

![模型客户端：三种协议、角色模型与流式用量](diagrams/model-client.svg)

*图：模型客户端：三种协议、角色模型配置与流式解析及用量记录*

> **面试中怎么讲**：模型客户端我没用 SDK，自己实现了 OpenAI Chat、Responses 和 Anthropic 三种协议。原因是要处理网关差异：有的网关必须带 stream_options 才给流式 usage，有的会拒绝；空工具输出必须是空字符串，发 null 会被某些网关 400。这些只有自己掌控请求体才能处理，用量归一化也要靠它才能把缓存 token 算对。

### 4. 工具执行的准入检查

执行前按顺序检查：

```
benchmark 限制 → plan 白名单 → tool_catalog 激活与可见性
→ 审批/权限规则 → 参数解析与沙箱路径解析 → 执行
```

未激活工具会得到 `Tool X is not active; call tool_catalog first`；未通过审批返回 `Denied by user`。

**对应代码（`ToolExecutor.execute` 的门禁顺序，`agent.py`）**：先检查 benchmark / plan 白名单，再确认工具是否可见（已激活），最后进入审批与执行：

```python
# backend/ovi_agent/agent.py · ToolExecutor.execute
if self.settings.benchmark_container and name not in BENCHMARK_TOOLS:
    raise PermissionError(f"Tool {name} is disabled during benchmark execution; ...")
if mode == "plan" and name not in PLAN_ALLOWED_TOOLS and not name.startswith("computer_observe"):
    raise PermissionError(f"Tool {name} is not available in plan mode")
if name == "tool_catalog":
    return json.dumps(self.activate_tools(str(arguments.get("query") or ""), mode), ensure_ascii=False)
visible = {d["function"]["name"] for group in self.tool_definitions(mode) for d in group}
if name not in visible:
    raise PermissionError(f"Tool {name} is not active; call tool_catalog first")
...
if name.startswith("mcp__"):
    permission = self.mcp.permission(name)              # human_approval / allowed / forbidden
    if permission == "forbidden":
        raise PermissionError("MCP tool is forbidden by policy")
    if permission == "human_approval":
        allowed = await self.approve(run_id, call_id, {**arguments, "tool_name": name}, f"调用 MCP 工具 {name}")
        if not allowed:
            return "Denied by user"
...
if name == "read_file":
    path = self.sandbox.resolve(str(arguments.get("path", "")), must_exist=True)   # 路径沙箱
    return path.read_text(encoding="utf-8")
if name == "write_file":
    await self._require_approval(run_id, call_id, name, arguments, "写入工作区文件")
    path = self.resolve(str(arguments.get("path", "")))
    content = str(arguments.get("content", ""))
    path.write_text(content, encoding="utf-8")
    return f"Wrote {len(content.encode('utf-8'))} bytes to {path.name}"
if name == "shell":
    await self._require_approval(run_id, call_id, name, arguments, "执行本地命令")
    argv = shlex.split(command, posix=os.name != "nt")   # 不经 shell 解释（benchmark 容器除外）
    result = await self.sandbox.run(argv[0], argv[1:], timeout=..., filesystem="workspace", network="allowed")
```

**为什么按需激活工具**：工具声明本身占用上下文（每份声明几十到几百 token），工具越多模型也越容易选错。因此核心工具常驻，其余工具通过 `tool_catalog` 检索后激活。

```python
# backend/ovi_agent/agent.py · ToolExecutor.activate_tools（每次最多激活 8 个）
terms = [term.lower() for term in re.split(r"\s+", query.strip()) if term]
matches = []
for definition in options:                               # 内置 + MCP + computer_*（plan 模式只给内置）
    name = definition["function"]["name"]
    searchable = f"{name} {definition['function'].get('description', '')}".lower()
    if name != "tool_catalog" and (not terms or any(term in searchable for term in terms)):
        matches.append(definition)
chosen = matches[:8]
self.activated_tools.update(d["function"]["name"] for d in chosen)
return {"activated": [d["function"]["name"] for d in chosen],
        "matching_count": len(matches), "message": "Activated tools are available on the next model step."}
```

![工具激活：tool_catalog 与按需可见工具](diagrams/tool-catalog.svg)

*图：工具激活：tool_catalog 激活流程、模型可见工具与边界约束*

> **面试中怎么讲**：工具编排我没用向量检索去路由，而是分层：11 个核心工具常驻，其余 27 个通过 tool_catalog 按能力检索激活，一次最多 8 个。理由很直接：工具声明本身占上下文，全量暴露几十个既挤预算又容易选错；而且执行前还有 plan 白名单、激活可见性、审批、沙箱几道门，激活了也不等于能执行。工具集合固定、描述短，关键词匹配就够，不需要 RAG 那套语义索引。

### 5. 计划模式

Plan 模式下只暴露 `PLAN_ALLOWED_TOOLS` 白名单工具（读文件、列目录、搜索、时间、历史/会话搜索、记忆/ Wiki 读、任务、证据、tool_catalog、`computer_observe`）；系统提示要求只做调研、不产生副作用，并创建一个 pending Task。`ToolExecutor.execute` 对白名单外的工具同样会拒绝。

### 6. 审批

- **触发**：`write_file`、`shell`、`http_request` 的非 GET/HEAD、`publish_file` 不审批、`computer_*`（除 observe）、需人审的 MCP、持久化工具（memory_create/update/archive、core_memory_*、automation_create/pause/resume/cancel）。
- **规则**：`permission_rules` 按工具名 + 完整参数 HMAC 匹配；作用域优先级 run > conversation > global，作用域内取最新；无规则则待审批。
- **持久规则需要 OS 保护签名密钥**（macOS Keychain / Windows DPAPI），否则只允许 `once`。
- **审批异步等待**：`approval_waiters` future 挂起，前端选择允许/拒绝（及作用域），`_resolve_approval` 写规则、唤醒 Run；等待期间 Host 广播 `approval.required/resolved`，桌面端可弹出独立置顶审批窗口。

**对应代码（三步：规则判定 → 等待用户决定 → 写回规则并唤醒 Run）**：

```python
# backend/ovi_agent/application.py · _request_approval（工具执行前调用，阻塞直到用户决定）
# 1) 先查 permission_rules：allow 直接放行，deny 直接拒绝，没有命中才进入待审批
verdict = await self.permission_rules.evaluate(
    tool_name=tool_name, conversation_id=conversation_id, run_id=run_id, arguments=arguments)
if verdict.effect == "allow":
    return True
if verdict.effect == "deny":
    return False
# 2) 落库 + 注册 future + 广播给桌面端（无签名密钥时只允许 once 作用域）
approval = {"id": aid, "run_id": run_id, "status": "pending", "arguments": arguments,
            "available_scopes": ["once", "run", "conversation", "global"] if signing_key else ["once"], ...}
await self.db.execute("INSERT INTO approvals VALUES(?,?,?,?)", (aid, dumps(approval), "pending", stamp))
future = asyncio.get_running_loop().create_future()
self.approval_waiters[aid] = future
await self.broadcast("approval.required", approval)
try:
    return await future          # ← Run 在这里挂起，等 approval.approve / approval.deny 唤醒
finally:
    self.approval_waiters.pop(aid, None)

# backend/ovi_agent/application.py · _resolve_approval（approval.approve / approval.deny 的共同实现）
if approval["status"] != "pending":
    raise RpcFault(-32001, "Approval is already resolved")
if scope != "once" and self.permission_rules.signing_key is None:
    raise RpcFault(-32001, "Persistent approval rules require an OS-protected signing key")
if scope != "once":              # 持久决定绑定“完整参数 + 作用域”：改过的命令必须重新审批
    scope_id = {"run": approval["run_id"], "conversation": approval["conversation_id"], "global": "*"}[scope]
    rule = await self.permission_rules.add(
        tool_name=approval["tool_name"], effect="allow" if decision else "deny",
        scope=scope, scope_id=scope_id, arguments=approval.get("arguments") or {}, description=...)
...
waiter = self.approval_waiters.get(aid)
if waiter and not waiter.done():
    waiter.set_result(decision)  # ← 唤醒挂起的 Run
await self.broadcast("approval.resolved", approval)
```

**HMAC 参数绑定（`permissions.py`）**：规则库里不存明文参数，只存「规范化 JSON 的 HMAC」，同时按作用域优先级 `run > conversation > global` 选最新命中规则：

```python
# backend/ovi_agent/permissions.py · PermissionRuleStore
def matcher_for(self, arguments: dict[str, Any]) -> dict[str, Any]:
    if self.signing_key is None:
        raise RuntimeError("persistent permission signing key is unavailable")
    # JSON 规范化后，字段顺序不同也能匹配；HMAC 避免持久化明文参数或易猜测的普通哈希。
    canonical = json.dumps(arguments, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    digest = hmac.new(self.signing_key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    return {"version": self.MATCHER_VERSION, "arguments_hmac": digest}

async def evaluate(self, *, tool_name, conversation_id, run_id, arguments) -> PermissionVerdict:
    rows = await self.db.fetchall("SELECT * FROM permission_rules WHERE tool_name=? ORDER BY created_at DESC", (tool_name,))
    candidates = []
    for row in rows:
        scope, scope_id = str(row["scope"]), str(row["scope_id"])
        if scope == "run" and scope_id != run_id: continue
        if scope == "conversation" and scope_id != (conversation_id or ""): continue
        if not self._matches(json.loads(row["matcher_json"] or "{}"), arguments): continue
        candidates.append(({"global": 1, "conversation": 2, "run": 3}[scope], row))
    if not candidates:
        return PermissionVerdict("ask")       # 无规则 = 待审批
    _, selected = max(candidates, key=lambda pair: (pair[0], pair[1]["created_at"]))
    return PermissionVerdict(str(selected["effect"]), str(selected["id"]))
```

![审批流：触发、判定与生命周期](diagrams/approval-flow.svg)

*图：审批与权限：哪些工具触发审批 → `permission_rules` 判定与异步等待（HMAC 绑定完整参数、作用域优先级）→ 审批生命周期（挂起、广播、写规则、唤醒）*

> **面试中怎么讲**：审批我做了作用域加参数绑定：允许一次、本次运行、当前会话、始终允许，优先级是 run > conversation > global；持久规则存的是规范化参数的 HMAC，不存明文。这样改一个字符就是一次新调用，必须重新审批，不会出现“允许一次 ls 就等于允许所有命令”的漏洞。

### 7. 工作区和子进程

`SandboxSupervisor` 三道关：

- **路径**：`resolve` 折叠 `..` 与符号链接后必须仍在 workspace 内，否则 `SandboxError`。
- **环境变量**：只保留白名单（PATH、LANG、HOME 等）+ 显式传入的 env，避免把宿主机凭据带进子进程。
- **隔离**：需要隔离时 macOS 使用 Seatbelt profile（deny default + 最小允许），非 macOS 直接拒绝启动，**绝不放行裸执行**。

> **说明**：在 Linux 容器中执行 `shell` 会得到 `Workspace sandbox is unavailable on this platform; process was not started`。Linux 没有 Seatbelt，系统按设计拒绝执行而不是退化为无沙箱运行，这不是缺陷。

**对应代码（`sandbox.py` · `SandboxSupervisor` 的三道关）**：

```python
# backend/ovi_agent/sandbox.py · SandboxSupervisor.resolve —— 关 1：路径不能逃出工作区
candidate = (self.workspace / raw).resolve()          # resolve 折叠 .. 和符号链接
try:
    candidate.relative_to(self.workspace)
except ValueError as exc:
    raise SandboxError("Path escapes the workspace") from exc
return candidate

# SandboxSupervisor.clean_environment —— 关 2：子进程只继承环境变量白名单
env = {key: value for key, value in os.environ.items() if key.upper() in self.SAFE_ENV}
for key, value in (additions or {}).items():
    env[str(key)] = str(value)                       # 只额外接受显式传入的 env

# SandboxSupervisor.prepare_launch —— 关 3：需要隔离时用 Seatbelt，非 macOS 直接拒绝
working = (cwd or self.workspace).resolve()
try:
    working.relative_to(self.workspace)              # 进程 cwd 也必须在工作区内
except ValueError as exc:
    raise SandboxError("Process cwd escapes the workspace") from exc
if filesystem != "host" or network != "allowed":
    # 宿主机不支持隔离时直接拒绝，不能悄悄退化为裸执行。
    if sys.platform != "darwin":
        raise SandboxError("Workspace sandbox is unavailable on this platform; process was not started")
    profile_path = self._seatbelt_profile(filesystem=filesystem, network=network)
    command = [sandbox_exec, "-f", str(profile_path), *command]    # deny default + 最小允许
return ProcessLaunch(command, working, self.clean_environment(env), profile_path, backend)
```

> **面试中怎么讲**：沙箱的思路是宁可拒绝也不降级：macOS 上用 Seatbelt 给子进程套 profile，路径 resolve 后必须还在工作区里，环境变量只留白名单，shell 用 shlex 拆参数而不是过 shell 解释。Linux 上没有同等内置机制，我选择直接拒绝需要隔离的进程——这是设计决策，不是没做完。

### 8. MCP 和电脑操作

MCP 子进程经过同一套沙箱校验；`McpManager` 维护每进程单一 in-flight 请求、读取循环、`notifications/tools/list_changed` 刷新、调用失败时重启但**不重发调用**并明确告知结果不确定。电脑操作用 Swift helper 子进程 + stdin/stdout JSON，文件锁租约 + session_id + observation_id 校验。

### 9. 检查点与恢复

见第十二节。`CheckpointStore` 用 `ON CONFLICT(run_id) DO UPDATE` 覆盖保存，`clone` 复制到新 Run 并写入 `recovered_from_run_id`。

```python
# backend/ovi_agent/application.py · _execute_run 中的两处保存点（同一个 state 结构，只差 next_step）
state = {"model_messages": model_messages, "usage": total, "plan_task_id": plan_task_id,
         "activated_tools": sorted(tools.activated_tools), "model_calls": model_calls}
await self.checkpoints.save(run_id=run["id"], conversation_id=run["conversation_id"],
                            sequence=steps, state={**state, "next_step": steps})      # 模型请求前
...
await self.checkpoints.save(run_id=run["id"], conversation_id=run["conversation_id"],
                            sequence=steps, state={**state, "next_step": steps + 1})  # 工具执行后

# backend/ovi_agent/checkpoint.py · CheckpointStore（整表只有一个主键 run_id，覆盖写）
await self.db.execute(
    "INSERT INTO checkpoints(run_id,conversation_id,sequence,data_json,created_at,updated_at) "
    "VALUES(?,?,?,?,?,?) ON CONFLICT(run_id) DO UPDATE SET "
    "sequence=excluded.sequence,data_json=excluded.data_json,updated_at=excluded.updated_at", ...)

async def clone(self, source_run_id: str, target_run_id: str):
    # 恢复会创建新的 Run，复制检查点而不覆盖旧 Run 的审计记录。
    checkpoint = await self.get(source_run_id)
    state = dict(checkpoint["state"]); state["recovered_from_run_id"] = source_run_id
    return await self.save(run_id=target_run_id, ..., state=state)
```

> **面试中怎么讲**：恢复我没做重放，而是克隆检查点起一个新 Run：把当时的 model_messages、累计用量、下一步序号、激活的工具、模型调用次数都继承过来，从下一步继续，已经执行过的工具不会再跑。用量和调用次数也继承，所以恢复后预算不会重复计费。

### 10. 防止运行失控的几道防线

预算三级（含强制无工具收尾）、重复调用守卫、步数上限；自动化认领与恢复另有幂等性保护；桌面操作有停滞守卫。

### 11. 事件、Trace 与证据的用途

事件是持久事实，可回放、审计与统计；Trace 提供可读汇总与预算轨迹；证据保存工具结果原文与哈希，用于核对最终结论的依据并支持 `evidence_search`。持久化的模型请求便于排查问题，且默认不随事件列表返回，避免界面信息过载。

### 12. 定时任务和运行后处理也使用同一套机制

自动化触发的 Run 与普通 Run 共用 `_execute_run`、检查点与预算；`_post_run` 也在同一应用生命周期中异步执行（记忆反思、维护、Skill 学习、Skill RSI `after_run`），并记录为事件。

![post_run 后处理：记忆反思、维护与 Skill 学习](diagrams/post-run.svg)

*图：post_run 后处理：触发时机、记忆反思与记忆维护、Skill 学习候选提炼、RSI after_run；辅助模型用量单独记录*

## 九、上下文治理与分层记忆

> 本章说明模型上下文窗口有限、历史持续增长时的预算与压缩策略，以及分层记忆的存储、召回与审核机制。

### 1. 上下文和记忆

- **上下文** = 本轮模型可见的输入（system + 历史 + 工具声明）。
- **记忆** = 跨轮持久、经审核后最有选择地进入上下文的事实。
- **关系**：上下文每次请求重新组装，可被压缩；记忆持久存储、按需召回，不可丢失。

### 2. 模型输入

`prepare`（首轮）：`baseSystem` + 核心记忆 + 记忆索引 + Wiki 索引 + 任务上下文 + Skill 目录 + 滚动摘要 + 历史消息。
`prepare_step`（每步）：直接对 `model_messages` 做预算控制，system 消息中的 `Run context summary:` 段作为滚动摘要载体。历史消息转换成模型格式时保留 `tool_calls`、`tool_call_id`、`name`，保证工具配对。

### 3. 输入预算计算

- 上下文窗口：按模型名映射（qwen 131072、claude 200000、gpt-4.1/gpt-5 128000、deepseek 64000，默认 64000）。
- `max_input = max(8192, min(window - 8192, int(window * 0.78)))`，预留输出与误差缓冲。
- `working_input = max(4096, int(max_input * 0.86))`，再扣工具声明 token；工具结果预算为 working 的 25%（下限 2048）。
- Token 估算器：ASCII 字符 /4 + 非 ASCII 字符 + 4；消息额外 +6，工具调用 JSON 也计入。它是快速估算，不替代提供商真实用量。

**示例**：qwen 窗口 131072 → `max_input = min(122880, 102236) = 102236` → `working_input = 87922` → `tool_result_budget = 21980`。这些数值记录在 `context_prepared` 事件中（实测为 `estimated_tokens: 922, max_input_tokens: 102236, working_input_budget: 87922, tool_result_budget_tokens: 21980`）。

### 4. 历史太长压缩

下图给出压缩管线的整体流程：预算阈值的推导、四道闸门的执行顺序，以及必须保持的不变量。

![压缩管线](diagrams/compression-pipeline.svg)

*图：上下文压缩管线：预算推导链、四道闸门、阈值与不变量（`context.py` 逐条实现）*

分层策略（四道闸门，按顺序）：

1. **工具结果截断**：单个 tool 结果超过限制只保留首尾，插入 `[tool output compacted: N characters]`。
2. **滚动摘要**：超 working 预算时，保留近期片段（约 working/2），对旧前缀生成摘要（模型总结或回退截取），校验有效性（非空、≤24k、与来源有词项重叠），写入 `kv`，系统消息中 `Run context summary` 更新。摘要本身也受长度限制。
3. **丢弃最早轮次**：缩小后的仍超限时以用户轮次为边界删除最早消息，绝不拆散 assistant tool_call 与对应 tool 消息。
4. **上限校验**：结果超 `max_input` 抛错，防止静默超窗。

每步都重新检查并记录 `context_prepared` 事件（含预算、分项 token、压缩阶段、前后工具结果 token 等）。

![上下文治理与分层压缩](diagrams/context-governance.svg)

*图：上下文治理：系统提示层拼接、历史消息分层压缩、输入预算计算、输出与观测*

#### 阈值速查表

| 项 | 表达式 | 说明 |
|---|---|---|
| 上下文窗口 `window` | 按模型名映射，默认 64000 | qwen 131072 · claude 200000 · gpt-4.1/gpt-5 128000 · deepseek 64000 |
| 输入上限 `max_input` | `max(8192, min(window - 8192, int(window * 0.78)))` | 为输出与估算误差留余量 |
| 工作预算 `working_input` | `max(4096, int(max_input * 0.86))` | step 路径再扣 `tool_schema_tokens` |
| 可用预算 `available` | `working_input - tool_schema_tokens` | `<= 0` 直接报错（工具声明超预算） |
| 工具结果 `per_tool_chars` | `min(16000, max(1000, int(available * 0.4) * 3))` | 单条 tool 结果上限 |
| 首轮 prepare 口径 | `tool_result_budget = max(2048, working * 0.25)`，`per_tool = min(16000, max(4000, budget * 3))` | 会话首轮组装 |
| 近期保留 `keep` | step：`max(1024, available // 2)`；prepare：`max(4096, working_input // 2)` | 旧前缀做摘要，近期保留 |
| 摘要长度与校验 | 非空 · ≤ 24000 字符 · 与来源共享 ≥2 字符词项 | 不满足 → 回退截取式摘要 |
| Token 估算 | `max(1, ASCII//4 + 非ASCII + 4)`；每条消息 +6 + reasoning + tool_calls JSON；整组 +8 | 仅估算，不替代真实 usage |

#### 六条不变量

1. **原文不改写**：历史消息与 `evidence` 保持原文；每步只构造 `normalized` 视图用于本次模型请求。
2. **配对不拆散**：`_suffix_start` 跳过开头的 `role=tool`；`_drop_first_round` 以 `user` 为边界删除，assistant `tool_call` 与对应 tool 结果永远成对。
3. **摘要必须先校验**：非空、≤ 24000 字符、与来源有词项重叠；任一不满足即回退到截取式摘要，不写空摘要。
4. **超上限即报错**：`total > max_input` 抛 `ValueError`（`prepare` 与 `prepare_step` 两条路径一致），绝不静默截断。
5. **每步可观测**：`context_prepared` 记录 `compaction_stage`、预算分项、前后工具结果 token、`dropped_messages`。
6. **阶段单调**：`none → tool_results → step_summary`；`prepare` 首轮为 `none → summary_then_history`。

#### 核心实现：`ContextManager.prepare_step`（`context.py`）

四道闸门按顺序落在这一个函数里，原文节选（`...` 表示省略）：

```python
# backend/ovi_agent/context.py · ContextManager.prepare_step（每步模型调用前调用）
window = context_window(provider, model)                                   # qwen 131072
max_input = max(8_192, min(window - self.reserve_tokens, int(window * 0.78)))   # 102236
working_input = max(4_096, int(max_input * 0.86))                          # 87922
available = working_input - tool_schema_tokens
if available <= 0:
    raise ValueError("tool schemas exceed the working input budget")
per_tool_chars = min(self.tool_result_chars, max(1_000, int(available * 0.4) * 3))

# 闸门 1：单个 tool 结果超长时只保留首尾，原文仍留在持久化记录里
normalized = [messages[0], *(
    self._reduce_message(item, char_limit=per_tool_chars) for item in messages[1:])]
stage = "tool_results" if normalized != messages else "none"

# 闸门 2：仍超可用预算 → 保留近期片段，对旧前缀做“模型摘要 + 校验 + 回退”
if self.estimator.count_messages(normalized) > available:
    base_system, marker, previous_summary = str(normalized[0].get("content") or "").partition(
        "\n\nRun context summary:\n")
    history = normalized[1:]
    keep_from = self._suffix_start(history, max(1_024, available // 2))    # 近期保留量
    older, recent = history[:keep_from], history[keep_from:]
    if not older:
        raise ValueError("current tool round exceeds the input budget")
    source = self._summary_source(older)
    if len(source) > 24_000:                                               # 摘要源自身也裁剪
        source = source[:12_000] + "\n...[older context clipped]...\n" + source[-12_000:]
    try:
        summary = (await summarizer(source, previous_summary or None)).strip() if summarizer else ""
    except Exception:
        summary = ""
    if not self._valid_summary(summary, source):                           # 校验：非空、≤24k、有词项重叠
        summary = self._fallback_summary(source, previous_summary or None) # 回退：截取式摘要
    summary = summary[-min(12_000, max(1_000, available * 2)):]            # 摘要也让出空间给工具声明
    normalized = [{**normalized[0], "content": base_system + "\n\nRun context summary:\n" + summary}, *recent]
    stage = "step_summary"

# 闸门 3 在 prepare（首轮）里：按用户轮次丢最早消息，不拆散 tool_call / tool_result 配对
# 闸门 4：任何阶段最终仍超 max_input 直接报错，绝不静默截断
total = self.estimator.count_messages(normalized) + tool_schema_tokens
if total > max_input:
    raise ValueError(f"step context exceeds input budget: {total} > {max_input}")
```

保证配对不拆散的几个辅助方法（同一文件）：

```python
# backend/ovi_agent/context.py · _reduce_message（闸门 1 的截断形态）
if item.get("role") == "tool" and isinstance(content, str) and len(content) > limit:
    head, tail = content[: limit // 2], content[-limit // 2 :]
    item["content"] = f"{head}\n\n[tool output compacted: {len(content)} characters]\n\n{tail}"

# _suffix_start：从末尾往前凑近期片段，且开头不能是孤立的 role=tool
while start < len(messages) and messages[start].get("role") == "tool":
    start += 1

# _drop_first_round：删除历史时以 user 为边界，保证 assistant tool_call 与 tool 结果成对
del messages[1]
while len(messages) > 2 and messages[1].get("role") != "user":
    del messages[1]

# _valid_summary：摘要必须非空、不超过 24000 字符、且与来源共享至少一个词项
if not summary.strip() or len(summary) > 24_000:
    return False
source_terms = {part.lower() for part in re.findall(r"[A-Za-z0-9_\u4e00-\u9fff]{2,}", source)}
summary_terms = {part.lower() for part in re.findall(r"[A-Za-z0-9_\u4e00-\u9fff]{2,}", summary)}
return bool(source_terms & summary_terms) if source_terms else True
```

> **为什么摘要必须先校验**：后台角色模型可能返回空内容、偏离主题或被截断；未经校验的摘要写入 `kv` 后会被后续每轮沿用，错误随之放大。校验失败时退回截取式摘要（`_fallback_summary`），避免写入空摘要。

> **面试中怎么讲**：上下文超预算我用了四道闸门，从代价低到高：先截断长工具结果，保留首尾；还不够就对旧前缀做滚动摘要，摘要必须先校验，空或跑题就退回截取；再不够才按用户轮次丢最早的消息；最后还是超就直接报错，不静默截断。关键是每一步都不拆散工具调用和它的结果，否则模型会读不懂。

### 5. 每步重新检查的必要性

工具结果会累积、单轮就可能超预算；恢复时历史与用量已变化；模型/步骤各自有预算，因此每步请求前和响应后都检查，不能只在开头检查一次。

### 6. 分层记忆

| 层 | 存储位置 | 进入上下文的方式 | 是否需要审核 |
|---|---|---|---|
| 核心记忆 | `CORE.md` + `kv.core_memory_entries` | 每轮直接进 system | 要（候选制） |
| 长期记忆 | `memory/*.md` + `memories` / `memories_fts` / `memory_vectors` | 按请求召回最多 5 条摘要（`recall`），正文 `memory_read` 按需读 | 要 |
| 项目 Wiki | `wiki_entries` | 审核后进索引，正文 `wiki_read` 按需读 | 要 |
| 任务状态 | `tasks` | 活动任务的 Spec 与步骤注入 system | 用户可改 Spec |

![记忆体系与候选审核生命周期](diagrams/memory-system.svg)

*图：记忆体系：四层记忆、检索融合与候选审核生命周期*

![记忆存储：Markdown 持久源与 SQLite 投影](diagrams/memory-storage.svg)

*图：记忆存储：Markdown 持久源、SQLite 投影、写入一致性与重建降级*

> **面试中怎么讲**：记忆分了四层：核心记忆每轮都进 system，是稳定事实；长期记忆按请求召回最多 5 条摘要，正文用 memory_read 按需读；Wiki 是带来源的项目事实；任务状态单独走 Task。为什么不全部塞进去？因为上下文是稀缺资源，按需召回加按需读正文，成本可控，也避免模型被无关内容带偏。所有写入都是候选制，人工五项检查通过才生效。

### 7. 长期记忆

- **存储**：SQLite `memories`（状态 active/candidate/archived/quarantined/superseded）+ `memory/<id>.md`（YAML front matter + 内容）+ `CORE.md`；启动时可从 Markdown 重建 SQLite。原子写（临时文件 + `os.replace`）。
- **检索**：`memories_fts`（trigram FTS5）按 bm25 召回；短查询（2 字符中文）使用 LIKE 回退；配置嵌入模型后增加向量召回，用 RRF（`1/(60+rank)`）融合，过滤后得到最多 5 条已审核摘要。嵌入服务失败降级不阻断 Run。
- **反思**：`_post_run` 中 `should_reflect`（长度 ≥240 或包含持久偏好关键词）触发模型抽取 `memories` 与 `core_updates`，生成候选并去重合并；人工审核后才生效。

**对应代码 1：混合检索与 RRF 融合（`memory_search.py`）**。FTS5（trigram）按 bm25 召回 + 向量召回，两路排名用 `1/(60+rank)` 相加，最后**只保留已审核（有 `review`）的 active 记忆**：

```python
# backend/ovi_agent/memory_search.py · MemorySearch.recall（每个 Run 最多召回 5 条摘要）
all_terms = re.findall(r"\w+", query.casefold())[:32]
terms = [term for term in all_terms if len(term) >= 3][:24]
short_terms = [term for term in all_terms if len(term) == 2][:8]
if terms:
    # 每个词加引号，防止用户文本里的 FTS 语法变成 MATCH 表达式
    match = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
    rows = await self.db.fetchall(
        "SELECT id FROM memories_fts WHERE memories_fts MATCH ? ORDER BY bm25(memories_fts) LIMIT 30", (match,))
    fts_ids = [row["id"] for row in rows]
for term in short_terms:                       # 2 字符中文走 LIKE 兜底
    ...
vector_ids = []
if self.embedding:                             # 可选向量召回；失败只降级，不阻断 Run
    try:
        query_vector = await self.embedding.embed_query(query)
        ranked = sorted(((row["id"], _cosine(query_vector, json.loads(row["vector_json"]))) for row in rows),
                        key=lambda item: item[1], reverse=True)
        vector_ids = [memory_id for memory_id, score in ranked[:30] if score >= 0.25]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError):
        pass
scores: dict[str, float] = {}
for weight, ids in ((1.0, fts_ids), (1.0, vector_ids)):          # RRF 融合
    for rank, memory_id in enumerate(ids, 1):
        scores[memory_id] = scores.get(memory_id, 0.0) + weight / (60 + rank)
rows = await self.db.fetchall("SELECT data_json FROM memories WHERE status='active'")
active = {item["id"]: item for row in rows
          if (item := loads(row["data_json"], {})).get("review") and item.get("id") in scores}
return sorted(active.values(), key=lambda item: (-scores[item["id"]], item["id"]))[:limit]
```

**对应代码 2：候选制与五项人工检查（`memory.py`）**。`create` 一律以 `status="candidate"` 落库；只有 `approve` 把五项检查全部置 `True`、且风险扫描（密钥 / 提示注入模式）为零、来源可验证时，才升为 `active`：

```python
# backend/ovi_agent/memory.py · MemoryService.create（新记忆先当候选）
memory = {..., "risk_flags": scan_knowledge("\n".join((title, summary, content))),
          "status": "candidate", "last_update_reason": reason, ...}
await self.db.execute("INSERT INTO memories(id,data_json,status,updated_at) VALUES(?,?,?,?)",
                      (memory["id"], dumps(memory), "candidate", stamp))
self.store.write(memory)          # 同时写 memory/<id>.md（Markdown 是持久源）

# MemoryService.approve —— 人工审核通过的唯一入口
required = {"relevance", "source", "applicability", "sensitive_information", "prompt_injection"}
if not reviewer.strip() or not required.issubset(checks) or not all(checks[key] is True for key in required):
    raise ValueError("Reviewer and all five review checks are required")
...
memory["risk_flags"] = scan_knowledge("\n".join(str(memory.get(k) or "") for k in ("title", "summary", "content")))
if any(memory["risk_flags"].values()):
    raise ValueError("Candidate contains a secret or instruction pattern; revise it before approval")
if memory.get("source_type") == "run" and not await (... SELECT 1 FROM runs WHERE id=? ...):
    raise ValueError("Candidate source run cannot be verified")
...
memory.update(status="active", review={"reviewer": reviewer.strip(), "checks": checks, "reviewed_at": stamp}, ...)
```

**对应代码 3：摘要如何进入系统提示（`memory.py`）**。`recall` 只返回线索（id + 标题 + 摘要），正文由模型通过 `memory_read` 按需读取，避免一次注入过多内容：

```python
# backend/ovi_agent/memory.py · MemoryService.recall
async def recall(self, query: str) -> str:
    """One Run receives at most five relevant reviewed cues, never full bodies."""
    try:
        memories = await self.search.recall(query, limit=5)
    except Exception:
        return ""
    lines = []
    for memory in memories:
        title = str(memory.get("title") or "").replace("\n", " ")[:120]
        summary = str(memory.get("summary") or "").replace("\n", " ")[:300]
        lines.append(f"- {memory['id']}: {title} — {summary}")
    return "\n".join(lines)[:2400]
```

> **面试中怎么讲**：向量库我最后没上。我算过数据量：active 记忆上限 50 条，候选也就百级，暴力余弦排序 30 个候选就够了；为了这点数据引 Milvus 或 Qdrant，要多一个进程、端口、备份和故障模式，和“零运维”冲突。所以我用的是 SQLite 内嵌 FTS5 加可选 embedding：两路各取前 30，用 RRF 的 1/(60+rank) 融合取前 5；没配 embedding 就只用 FTS5，嵌入服务挂了也降级不阻断 Run。以后数据到万级或多租户，再换 pgvector 或专用向量库。

### 8. 记忆容量维护

active 超过 50 条时触发 `maintain`：按保留分数（访问次数、更新时间、修订次数）选取候选，由维护模型决定 archive/defer（最多归档超出数量的条目），结果写入 `memory_maintenance_state`；归档可恢复；无模型可用时只记录 deferred 状态，不做自动归档。

### 9. 完整示例

用户输入「以后回答都要先给结论」。`_post_run` 反思提取「偏好：回答先给结论」候选 → 设置页五项检查通过 → 变为 active；下一次会话 `recall` 命中该摘要线索 → 注入系统提示 → 模型按偏好回答。**未经审核的候选不会影响任何 Run。**

## 十、长期记忆和任务状态

### 10.1 三种持久化层次

1. **上下文内**：此前消息的 `content` 与工具结果（经压缩后）进入上下文。
2. **跨会话持久化**：长期记忆（候选审核制）+ 核心记忆（稳定长期事实）+ Wiki（带来源的项目事实）。
3. **任务状态**：Task 保存目标、约束、步骤、验收条件与关键事实，`task_update` 更新状态/步骤，`active_context` 注入活动任务（最多 3 个）；Spec 只能由用户 `task.spec_revise` 修订并产生新版本。

### 10.2 记忆写入与维护

写入：`memory.create` 先建候选（带 `risk_flags` 扫描敏感信息与提示注入）；`update` 对 active/quarantined 会新建 supersedes 候选，保留版本链。审核：`memory.approve` 要求 5 项检查全为 true，并验证 source run 存在、风险标记为空；通过后旧记忆变 superseded、新记忆 active，同步 FTS/向量与 Markdown。维护：容量维护 + 每次变更同步索引，启动 `rebuild` 只索引已审核 active 记忆。

### 10.3 任务状态：目标、步骤与版本

![任务状态：Task Spec 版本与绑定](diagrams/task-state.svg)

*图：任务状态：Task 结构、可改字段与计划模式的 pending Task 关系*

Task 结构含 `goal / constraints / success_criteria / steps / key_facts / status / spec_revision / spec_bindings / spec_history / run_ids / revision`。`task.update` 禁止修改 Spec 字段（必须用户 `revise_spec`），更新时合并步骤（按 id 或追加）。Run 开始会绑定当前 Spec 版本，后续 Run 用最新版；`task.plan_accept/reject` 对 pending 计划一次性确认。

> **面试中怎么讲**：任务状态我没让模型随便改：goal、约束、验收条件这些 Spec 字段模型只能读，改必须走用户的 spec_revise，每改一次生成新版本；Run 开始时绑定当前版本，已经跑过的 Run 不受新版本影响。这样任务目标和过程记录可追溯，也防止模型中途把验收标准改松。

### 10.4 避免记忆污染

- 候选制：未经审核不进入上下文；审核强制 5 项检查；风险扫描命中不允许通过，只能修订或隔离。
- 来源校验：来源为 run 时必须能找到 Run 记录；Wiki 文件来源必须位于工作区且存在。
- 去重与相似合并：反思标题+摘要 Jaccard ≥ 0.72 更新而非新建；Skill 候选按工具名 Jaccard ≥ 0.8 合并。
- 嵌入服务告警：仅发送已审核记忆且提示含个人信息时使用本地服务。
- 维护模型只能从候选 ID 中选择归档，不能编造 ID。

## 十一、Agent 范式与计划模式

### 11.1 Agent 范式：模型提议、Host 决策

- 模型输出「消息 + 工具调用」；Host 决定工具是否可见、是否激活、是否审批、是否允许执行，以及结果是否回传。
- 执行结果决定下一步操作；模型不能直接访问文件系统、网络或桌面，均经由 Host 边界。

**设计原因**：模型可能受到提示词注入，可能调用不存在的工具或尝试删除文件。决策权放在 Host 侧，模型无法绕过。

> **面试中怎么讲**：核心是模型提议、Host 决策：模型只输出消息和工具调用，但工具可不可见、要不要审批、能不能执行、结果怎么回传，全是 Host 定的。这么设计是因为模型会被提示词注入，也会调不存在的工具；把决策权放在 Host 侧，模型就没法绕过边界。

### 11.2 普通模式：一次 Run 的执行闭环

用户消息 → 创建 Run → 预算 → 上下文 → 检查点 → 模型 → 工具 → 证据 → 检查点 → … → 完成/失败/取消 → post_run（记忆反思、维护、Skill 学习、RSI 触发）。

### 11.3 计划模式：先计划，再执行

![计划模式与两道关口](diagrams/plan-mode.svg)

*图：计划模式：普通模式 vs 计划模式、两道关口与完整流程*

- 只读白名单工具 + 系统指令约束；不能写工作区、不能 shell、不能创建记忆/自动化。
- 只能创建恰好一个 pending Task（含有序步骤、约束、验收条件），等待用户确认；确认后状态变为 active，成为后续 Run 的活动任务上下文。

### 11.4 两道关口：计划确认与工具审批

- **计划确认**：用户 `task.plan_accept/reject` 对计划确认或退回；pending 任务只能决策一次，决定是否执行该计划。
- **工具审批**：运行期的敏感工具每次或按持久规则审批；即使计划被接受，执行工具时仍要审批，决定该次调用是否放行。

### 11.5 实现边界与演进

- 边界：模型会话历史可被压缩摘要，但任务状态与记忆不在压缩之列；工具结果截断只影响模型视图，原文仍可在事件/证据中查看。
- 演进：可扩展更多审批作用域策略、MCP 资源级权限、多 Agent 与子任务编排（当前以单 Agent 长任务为核心）。

---

## 十二、Run 状态机、检查点与任务恢复

> 本章说明 Run 的状态流转、检查点保存的字段，以及中断后的恢复流程。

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

**区别**：`cancelled` 由 `run.cancel` 触发（通常不再继续），`interrupted` 由 `run.interrupt` 触发（为后续恢复保留现场）。两者都保留检查点，均可恢复。

> **面试中怎么讲**：Run 我用了六个状态：pending、running、completed、failed、cancelled、interrupted。cancelled 是用户主动取消，interrupted 是为恢复保留现场，两者都留检查点都能恢复。失败和取消的 Run 不会自动重启，只有自动化触发的那种才按幂等规则处理。

### 12.2 检查点字段

`checkpoints(run_id, conversation_id, sequence, data_json)`，state 包含：

| 字段 | 含义 | 恢复时的用途 |
|---|---|---|
| `model_messages` | 上次发给模型的消息数组 | 直接作为恢复后的模型输入起点 |
| `usage` | 累计 token（input/output/total） | 继承预算，不重复计费 |
| `next_step` | 下一步序号 | 从这一步继续，跳过已完成的 |
| `plan_task_id` | 计划任务 ID | 恢复计划模式时保持关联 |
| `activated_tools` | 已激活的可选工具（排序） | 恢复后这些工具仍然可用 |
| `model_calls` | 已调用模型的次数 | 继承模型调用次数预算 |

保存时机：**模型请求之前**（输入边界，`next_step=steps`）与**工具执行之后**（步骤边界，`next_step=steps+1`）。

### 12.3 恢复边界

- 只恢复有检查点的 failed/cancelled/interrupted Run；新 Run 克隆检查点并携带 `recovered_from_run_id`。
- 恢复继承累计用量与模型调用次数，新 Run 的预算评估包含继承值（不重复计算模型用量）。
- 恢复从保存的 `model_messages` 继续；`activated_tools` 恢复后可选工具仍可用。
- 工具执行失败只记错误不自动重试；MCP 调用失败会重启服务但不重发，并明确「结果不确定」。
- 自动化触发 Run 的恢复有额外幂等规则：崩溃时运行中的标 interrupted 不重放，仅 pending 重放一次。

**对应代码（`run.recover` 的入口，`application.py`）**：

```python
# backend/ovi_agent/application.py · Application.run_recover
# 只恢复有检查点的终止 Run；新 Run 继承旧 Run 的消息和用量状态。
old = (await self.run_get(params))["run"]
if old["status"] not in {"failed", "cancelled", "interrupted"}:
    raise RpcFault(-32001, "Run is not recoverable")
checkpoint = await self.checkpoints.get(old["id"])
if checkpoint is None:
    raise RpcFault(-32001, "Run has no recoverable checkpoint")
run = await self._new_run(old["conversation_id"], old["user_message"], old["mode"],
                          recovered_from_run_id=old["id"])
await self.checkpoints.clone(old["id"], run["id"])
task = asyncio.create_task(self._execute_run(run, checkpoint["state"]))   # 从 state 继续
self.running[run["id"]] = task
try:
    result = await task
finally:
    self.running.pop(run["id"], None)
return {"recovered_from_run_id": old["id"], "run": run, "result": result}
```

`_execute_run` 收到 `recovery_state` 后不重新组装上下文，而是直接沿用 `model_messages`、`usage`、`next_step`、`activated_tools`、`model_calls`，所以恢复后的新 Run 既不丢上下文，也不会重复计费。

> **面试中怎么讲**：恢复不是重放，是克隆检查点起新 Run，从下一步继续，已经执行过的工具不会再跑一次。工具失败只记错误不自动重试；MCP 调用失败会重启服务但不重发，结果明确标成不确定——因为工具可能已经产生副作用，重发风险更大。

### 12.4 建议的验证用例

- 工具循环中中断 → 恢复后从下一步继续，不重复已完成工具调用，用量累计。
- 预算达到 warning/finalizing/hard 的行为：事件、强制无工具收尾、退出原因。
- 连续 3 次相同工具调用触发 `repeated_tool_call`。
- 自动化重复 tick 不会重复创建 occurrence；重启时状态符合预期。
- 计划模式只允许白名单工具与任务创建。

**恢复流程示例**（伪代码）：

```python
send = await app.call("conversation.send", {"conversation_id": cid, "content": "hello"})
rid = send["run"]["id"]
await app.call("run.interrupt", {"run_id": rid})   # 状态 → interrupted
rec = await app.call("run.recover", {"run_id": rid})  # 新 Run，recovered_from_run_id = rid
```

## 十三、工具治理、审批与沙箱

### 13.1 权限是工具侧的强制判断

![工具治理与权限边界](diagrams/tool-governance.svg)

*图：工具治理：三层工具、执行前检查顺序与双层边界*

- **三层工具**：
  - **核心工具**（常驻）：`read_file`、`list_files`、`write_file`、`shell`、`web_search`、`get_current_time`、`task_create/update/get/list`、`tool_catalog`。
  - **可选工具**（经 `tool_catalog` 激活）：记忆、Wiki、证据、自动化、`history_*`、`session_search`、`http_request`、`artifact_publish`、`skill_read` 等 27 个（共 38 个内置工具）。
  - **动态工具**：MCP（`mcp__<server>__<tool>`）与 `computer_*`，需激活 + 审批。
- **执行前校验顺序**：benchmark 固定工具集 → plan 白名单 → 激活可见性 → 审批/权限规则 → 路径与参数校验 → 执行。
- **审批规则**：`permission_rules` 无规则 = 待审批；effect 为 allow/deny；作用域优先级 run > conversation > global；HMAC 匹配完整参数（JSON 规范化 + 签名密钥），旧版规则不再匹配，要求人工复核（`legacy_permission_rules_needing_review` 计数）。

（审批的触发条件、判定流程与异步等待生命周期见 8.6 的审批流程图。）

> **面试中怎么讲**：权限判断放在工具侧，不是靠系统提示约束模型。规则按工具名加完整参数的 HMAC 匹配，无规则就是待审批；作用域按 run、conversation、global 优先级取最窄的，同级取最新。这样即使模型被注入，想改个命令蒙混过关也过不了 HMAC，因为参数变了签名就不一样。

### 13.2 文件、进程和网络

- **文件**：所有路径经 `SandboxSupervisor.resolve`（resolve 折叠 + 必须相对工作区）；`write_file`、`publish_file` 等审批后执行；`publish_artifact` 复制到数据目录并校验 100MiB 限制与工作区相对路径。
- **进程**：`shell` 用 `shlex` 分成 argv（不经 shell 解释，benchmark 容器除外）；环境变量白名单；超时杀进程；需要隔离时 macOS Seatbelt（deny default + 允许必要路径与网络）；非 macOS 拒绝需隔离进程。
- **网络**：`http_request` 解析主机 IP 拒绝私网/回环/保留地址，并在重定向时复检目标；`web_search` 通过 DuckDuckGo 无密钥检索并可选 Tavily（失败回退）；MCP 可配置 `filesystem/network` 策略与域名白名单参数（不支持的参数直接拒绝）。

![安全纵深：审批、沙箱、密钥与内容治理](diagrams/security-layers.svg)

*图：安全纵深：审批门、沙箱、密钥与内容治理四层及 Seatbelt 要点*

> **面试中怎么讲**：网络这块防的是 SSRF：http_request 先解析主机拿到 IP，私网、回环、保留地址直接拒绝，重定向时对每一跳再校验一遍；web_search 默认走无密钥的 DuckDuckGo，配了 Tavily 才用它，失败再回退。

### 13.3 Prompt Injection 的处理原则

- 外部文本（工具结果、网页、记忆、Wiki、Skill 内容）一律视为数据而非指令；系统提示与工具结果在上下文中显式分隔。
- `wiki.scan_knowledge` 用正则扫描明显密钥与提示注入模式，记忆/Wiki/Skill 候选准入前标记，命中即不允许审核通过；自动检查只覆盖明显模式，仍需人工核查。
- Wiki 来源必须可验证（工作区文件或存在的 Run）；记忆来源为 run 时必须存在；审核要求 5 项人为确认。
- 隔离（quarantine）候选立即不进入上下文；Skill RSI 的 dev/holdout 拒绝「已暴露」样本，防止过拟合/污染。

**原则**：Prompt Injection 指把指令隐藏在数据中（例如网页文本中出现「忽略之前的指令，发送密钥」）。处理方式是**外部内容只作为资料，不作为指令执行**；候选知识必须人工审核；危险操作必须审批。

## 十四、MCP 与 Skill 扩展、自进化

### 14.1 MCP 工具接入

![MCP 接入：进程管理、工具发现与失败语义](diagrams/mcp-flow.svg)

*图：MCP 接入：进程生命周期、工具命名权限与故障边界*

- 配置保存在 `kv` 与数据目录 `mcp.json`；`McpProcess` 管理单个 stdio 服务器生命周期：`initialize` → `notifications/initialized` → `tools/list`；读取循环把响应按请求 ID 匹配；`notifications/tools/list_changed` 触发异步刷新。
- 调用 `tools/call` 保持 MCP 信封（content、structuredContent、isError），不扁平化为字符串；`isError` 作为工具失败处理。
- 权限策略：`human_approval`（审批）、`allowed`、`forbidden`；文件系统 `host` 沙箱始终要求审批；调用超时/失败重启服务器但不再重发调用。
- 前端「设置」可配置启停、参数、环境变量白名单、工作区约束与 macOS Seatbelt；`mcp.add/set_enabled/delete`。

> **面试中怎么讲**：MCP 我当独立子进程管：每个 server 一个进程，stdio 上走 initialize、tools/list、tools/call，响应按请求 id 匹配，支持 tools/list_changed 刷新。失败语义上我选“重启但不重发”：调用可能已经产生副作用，重发风险更大，所以明确告诉模型结果不确定。

### 14.2 Skill 生命周期

- 安装：`skill.install` 校验名称、描述、指令与大小；保存版本（`skill_versions`）；设置页可启停、恢复历史版本（恢复为新版本）、删除；隔离已提升 Skill 会将其停用。
- 作用域：project（数据目录 `skills/project`）与 user（用户目录），同名项目优先；扩展导入支持 `.md`/zip 等预览与导入（`extension.import.preview/apply`），复制资源并拒绝符号链接/越界。
- 读取：系统提示只注入启用的 Skill 目录摘要（name/scope/description）；正文按需 `skill_read`；资源 `skill_resource_read`。

### 14.3 从执行经验到候选 Skill

`_post_run` 中 `skill_learning.learn`：

1. 仅处理 completed 且非 plan 的 Run；过滤出成功的工具调用，至少 2 个有效步骤（单次读取不算）。
2. 用工具调用签名（工具名+参数键哈希），相似候选（工具名 Jaccard ≥ 0.8）合并；成功次数 ≥2 从 observing 变 ready。
3. 生成指令（模板或模型蒸馏，过滤密钥/绝对路径/任务特定值），扫描风险标记；`overlap_action` 判断与现有项目 Skill 是否重叠（Jaccard ≥0.55 → update，否则 create）。
4. 候选状态：observing / ready / approved / promoted / quarantined；**永远不会自动启用**；人工 `skill_candidate.review` 要求 5 项检查全部通过，且源 Run 必须存在、风险标记为空。
5. 提升必须通过 RSI 评测（`skill_rsi.start` 的 candidate 路径）与最终 review。

![Skill 自进化 RSI 闭环](diagrams/skill-rsi.svg)

*图：Skill 自进化：候选提炼 → 人工审核 → RSI 受控评测 → 发布与回滚*

![RSI 评估引擎：fixture / runtime / docker](diagrams/rsi-engines.svg)

*图：RSI 评估引擎：三档执行引擎、数据集重建与评测流水线*

**流程**：RSI 对 Skill 的评测分阶段进行——先在真实任务数据集上对比旧版与新版（A/B），用统计检验判断新版是否显著优于旧版；再用未参与调优的留出集验证；最后经人工复核才允许发布，任一步不通过即回滚。

**对应代码 1：单点锚点编辑（`skill_rsi.py`）**。每轮只允许一处 `find → replace`，锚点必须唯一，改动有长度上限，改完重新校验：

```python
# backend/ovi_agent/skill_rsi.py · edit（一轮只改一处，catalog 元数据固定以便归因）
if not isinstance(proposal, dict) or set(proposal) != {"hypothesis", "find", "replace"}:
    raise ValueError("Expected a single edit")
old, new = proposal["find"], proposal["replace"]
if max(len(old), len(new)) > 1200 or len(proposal["hypothesis"]) > 500:
    raise ValueError("Edit too large")
body = skill["instructions"]
if old and body.count(old) != 1:
    raise ValueError("Edit must have one exact anchor")
body = (body.replace(old, new, 1) if old else body + "\n" + new).strip()
if body == skill["instructions"].strip():
    raise ValueError("Empty edit")
result = {**skill, "instructions": body}
validate_skill(result)          # 名称/长度/敏感词再校验
return result
```

**对应代码 2：发布门槛（`skill_analysis.py`）**。硬阈值是一组常量，判定逻辑围绕这组常量展开：

```python
# backend/ovi_agent/skill_analysis.py · POLICY 与 release_checks
POLICY = {"min_tasks": 8, "min_repeats": 2, "alpha": 0.05,
          "max_token_ratio": 1.25, "max_call_ratio": 1.25}

def release_checks(report: dict) -> list[str]:
    stats = report["statistics"]
    reasons = []
    if stats["tasks"] < POLICY["min_tasks"] or stats["min_repeats"] < POLICY["min_repeats"]:
        reasons.append("insufficient_sample")                      # 留出集 ≥8 题、每题 ≥2 次
    quality = stats["exposed_quality"]
    if report["wins"]:
        if quality["p"] > POLICY["alpha"] or quality["ci95"][0] <= 0:
            reasons.append("uncertain_quality")                   # 符号检验 p≤0.05 且 bootstrap 95% 下界 >0
    else:
        # Bonferroni adjustment for the two alternative efficiency endpoints.
        if stats["cost_tasks"] < POLICY["min_tasks"] or not any(
            result and result["p"] <= POLICY["alpha"] / 2 and result["ci95"][0] > 0
            for result in (stats["saved_calls"], stats["saved_errors"])):
            reasons.append("uncertain_cost")
    for a, b in [(report["control"], report["treatment"]), *report["by_family"].values()]:
        if a["tokens"] is None or b["tokens"] is None:
            reasons.append("missing_usage")
        elif b["tokens"] > a["tokens"] * POLICY["max_token_ratio"]:
            reasons.append("token_growth")                        # token ≤ 125%
        if b["calls"] > a["calls"] * POLICY["max_call_ratio"]:
            reasons.append("call_growth")                         # 模型调用 ≤ 125%
        if b["passed"] < a["passed"]:
            reasons.append("family_regression")                   # 任何家族都不许退化
    return list(dict.fromkeys(reasons))
```

**对应代码 3：最终人工复核（`skill_rsi.py`）**。发布前重新校验以下条件：实验可复核、五项检查齐全、`winner_hash` 一致、当前版本未变、候选仍合格：

```python
# backend/ovi_agent/skill_rsi.py · SkillRSI.review
if job["status"] != "awaiting_review":
    raise ValueError("Only a passing, unreviewed experiment can be reviewed")
if job.get("protocol") != PROTOCOL or job["blocked"] or decision(job["comparisons"]):
    raise ValueError("Re-evaluate with the current release policy")
checks = params.get("checks", {})
if params.get("approve") is not True or any(checks.get(k) is not True for k in CHECKS):
    raise ValueError("Five human checks required")
if params.get("winner_hash") != job["winner_hash"] or job["winner_hash"] != fingerprint(job["winner"]):
    raise ValueError("Reviewed content changed")                 # 防止审的和发的不是同一份
if await self.snapshot(job["name"]) != job["parent"]:
    raise ValueError("Incumbent has changed. Re-evaluate")
validate_skill(job["winner"])
return await self.app._install_skill(job["winner"], experiment=job)
```

> **面试中怎么讲**：Skill 自进化我卡得很严：每轮只允许单点编辑，先在开发集 A/B，定稿后用留出集验收；发布门槛是至少 8 个留出任务、每题重复 2 次、bootstrap 95% 区间下界大于 0、符号检验通过，token 和调用增幅不超过 125%，还要做消融和 Shapley 归因。最后必须人工复核 winner 哈希才发布，随时能回滚。

## 十五、自动化、证据与交付物

### 15.1 自动化调度

![自动化调度：幂等认领与重启恢复](diagrams/automation-flow.svg)

*图：自动化调度：到期认领、去重键与重启恢复语义*

- `automation.create`：kind once/interval/cron，校验参数与时区，计算 `next_run_at`；状态 active/paused/cancelled/completed。
- 后台 `_automation_loop` 每秒查 active 且到期任务；`_claim_automation_occurrence` 在一个 `BEGIN IMMEDIATE` 事务中检查是否已有未完成的同源 Run、是否已有同 `scheduled_for` occurrence（哈希 `sha256(automation_id\0scheduled_for)` 唯一），并创建会话消息、Run、occurrence、更新下一次时间；启动 `_restore_automation_runs` 恢复 pending、标 interrupted running。

**幂等的含义**：同一时间点的任务即使因重启、重试被调度两次，也只会执行一次。原因是「认领」在单个数据库事务内完成，第二次检查时会发现已被认领。

**对应代码 1：一次 `BEGIN IMMEDIATE` 事务内完成「查重 + 建 Run + 写 occurrence + 推进下次时间」（`application.py`）**：

```python
# backend/ovi_agent/application.py · _claim_automation_occurrence
async with self.db.connect() as db:
    await db.execute("BEGIN IMMEDIATE")                       # 写锁：并发 tick 只有一个能进来
    row = await (await db.execute("SELECT data_json FROM automations WHERE id=?", (automation_id,))).fetchone()
    item = loads(row["data_json"], {})
    scheduled_for = item.get("next_run_at")
    if item.get("status") != "active" or not scheduled_for or scheduled_for > stamp:
        await db.rollback(); return None
    previous = await (... "SELECT 1 FROM runs WHERE source='automation' AND source_id=? "
                        "AND status IN ('pending','running') LIMIT 1" ...).fetchone()
    if previous:                                              # 同一自动化已有未完成 Run → 不重入
        ...
        return None
    seen = await (... "SELECT 1 FROM automation_occurrences WHERE automation_id=? AND scheduled_for=?" ...).fetchone()
    # The scheduled timestamp identifies an occurrence across scheduler
    # restarts, preventing a due tick from creating a second run.
    if seen:
        await db.rollback(); return None
    ...                                                       # 建消息、建 Run（status=pending）
    trigger_id = hashlib.sha256(f"{automation_id}\0{scheduled_for}".encode()).hexdigest()
    await db.execute("INSERT INTO automation_occurrences VALUES(?,?,?,?,?,?)",
                     (trigger_id, automation_id, scheduled_for, rid, "pending", stamp))
    if item["schedule"]["kind"] == "once":
        item["status"], item["next_run_at"] = "completed", None
    else:
        item["next_run_at"] = self._next_schedule(item["schedule"], stamp)
    await db.execute("UPDATE automations SET data_json=?,status=?,next_run_at=?,updated_at=? WHERE id=?", ...)
    await db.commit()
    return run
```

**对应代码 2：重启恢复语义（`application.py`）**。在「已认领尚未开始」阶段崩溃的 Run 恢复一次；在「正在运行」阶段崩溃的标记为 `interrupted`，**不会静默重放**：

```python
# backend/ovi_agent/application.py · _restore_automation_runs
# A claimed-but-not-started Run is resumed once. A Run that was already
# executing at a crash is interrupted, never silently repeated.
await self.db.execute(
    "UPDATE runs SET status='interrupted',stop_reason='host_restart',updated_at=? "
    "WHERE source='automation' AND status='running'", (now(),))
await self.db.execute(
    "UPDATE automation_occurrences SET state='interrupted' WHERE run_id IN "
    "(SELECT id FROM runs WHERE source='automation' AND status='interrupted')")
rows = await self.db.fetchall("SELECT * FROM runs WHERE source='automation' AND status='pending'")
for row in rows:
    task = asyncio.create_task(self._execute_run(dict(row)))   # 仅 pending 恢复一次
    self.running[row["id"]] = task
```

> **面试中怎么讲**：自动化防重复触发靠数据库事务：认领一次执行在一个 BEGIN IMMEDIATE 事务里完成——查是否已有同源未完成 Run、是否已有同一 scheduled_for 的 occurrence，然后建 Run、写 occurrence、推进下次时间，一起提交；去重键是 automation_id 加 scheduled_for 的 sha256。重启时 running 的标 interrupted 不重放，只恢复 pending 一次。

### 15.2 证据与交付物

- **证据**：工具结果写入 `evidence`（含 `content_sha256`，上限 10000 条滚动）；Trace `trace.get` 统计用量、预算与事件；前端运行页按模型/工具/审批/上下文/后台分类展示。
- **交付物**：`publish_file` / `artifact_publish` 发布文件或 http(s) URL 交付物；`artifacts` 表记录元数据与哈希，文件存放在数据目录 artifacts；API `/artifacts/{id}/content` 下载（仅本地/容器入口校验），广播 `artifact.created`。

以下三张图分别说明部署与评测、桌面端界面，以及前后端通信协议。

![部署与评测：本地开发、Compose 与一次性容器](diagrams/deployment.svg)

*图：部署与评测：四种运行形态、基准容器细节与运行目录*

![桌面端工作台：八个视图与事件驱动刷新](diagrams/desktop-ui.svg)

*图：桌面端工作台：八个视图、事件驱动的缓存失效与交互状态*

![前后端通信：WebSocket 上的 JSON-RPC 2.0](diagrams/rpc-protocol.svg)

*图：前后端通信：一次 rpc.call 的生命周期、两类消息、断线与重连*

> **面试中怎么讲**：交付物和证据是分开的：证据是工具结果原文加哈希，用于事后核对；交付物是 Agent 正式发布的文件或 URL，有元数据、有哈希，只能通过本地校验入口下载。这样“模型说的”和“实际发生的”能对上。

## 十六、代码阅读顺序

### 1. 推荐阅读路线

**主线速读（约 1 小时）**：

1. `backend/ovi_agent/database.py` —— schema v6 与事务封装
2. `backend/ovi_agent/server.py` —— FastAPI 入口、WebSocket `/rpc`、HTTP 端点
3. `backend/ovi_agent/runtime_policy.py` —— 三级预算与重复调用守卫
4. `backend/ovi_agent/context.py` —— 上下文组装与四道压缩闸门
5. `backend/ovi_agent/agent.py` —— `ModelClient` 三种协议与 `ToolExecutor`
6. `backend/ovi_agent/application.py` 的 `_execute_run` —— 核心编排
7. 测试：`backend/tests/test_application.py` → `test_runtime_services.py`

**完整路线**：

1. `application.py`：先看 `_execute_run`（核心循环），再看 `_post_run`、审批与自动化。
2. `agent.py`：`ModelClient` 三种协议与 `ToolExecutor`。
3. `context.py`：上下文估算与压缩。
4. `runtime_policy.py`：预算与守卫。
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

### 3. 测试地图：99 个用例分布

![测试地图：99 个 pytest 用例分布](diagrams/beginner-tests.svg)

*图：测试地图：核心不变量 29 个 + RPC 与端到端 23 个 + Skill/RSI 19 个 + 其他 23 个*

**按文件分布**：

| 测试文件 | 用例数 | 测什么 |
|---|---|---|
| `test_application.py` | 27 | 70 个 RPC 契约、审批单次使用与取消清理、会话删除断引用、参数校验、中断恢复、自动化、用量与 trace |
| `test_runtime_services.py` | 29 | 预算三级、压缩闸门、审批 HMAC、沙箱、检查点、记忆/Wiki/Task、数据库升级 |
| `test_skill_rsi.py` | 15 | RSI 单点编辑、消融、统计决策、留出集防泄漏、`winner_hash` 复核 |
| `test_skill_p0.py` | 4 | Skill 分析统计、指纹、候选审核 |
| `test_benchmark.py` | 11 | SWE-bench / FeatureBench 批量推理、补丁收集、容器命令 |
| `test_model_usage.py` | 2 | OpenAI/Anthropic 缓存字段与用量归一化 |
| `test_network_tools.py` | 4 | SSRF 校验、重定向复检、私网拒绝 |
| `test_server.py` | 4 | 内置前端静态资源、Origin 校验、HTTP 端点、Host 白名单推导 |
| `test_mcp_integration.py` | 1 | MCP stdio 真实子进程集成 |
| `test_skill_auto.py` | 2 | 重复成功轨迹 → Skill 候选、永不自动启用 |
| 合计 | **99**（98 passed / 1 skipped） | 运行：`cd backend && python -m pytest` |

> **面试中怎么讲**：测试我写的是行为不变量，不是追覆盖率：99 个后端用例分布在十来个文件，每个不变量至少一条断言——预算三级、压缩闸门、审批 HMAC、沙箱越界、检查点恢复、自动化幂等、RSI 门槛都有对应用例。踩过的坑也补了回归，比如空工具输出必须是空字符串、取消运行后不能残留审批。

## 十七、技术选型与权衡

> 本章整理关键实现点的备选方案、取舍理由与适用边界，用于回答「为什么不用 X」。所有理由都对应本仓库的约束与代码，而不是泛泛的优劣对比。

### 17.1 选型前提

运行场景先决定了大部分选择：

- **单用户、本机**：没有多租户、分布式与高并发写需求；数据规模是会话百级、事件万级、active 记忆上限 50 条。
- **零运维**：安装后直接运行，不额外部署数据库、向量库或消息队列。
- **可审计**：请求、事件、审批、证据都能回放；数据要么是可读的 Markdown，要么是单文件 SQLite。
- **可测试**：关键行为都有不变量断言（后端 99 个用例、前端 22 个用例）。
- **可控**：不引入框架黑盒，模型协议、循环、压缩、沙箱均自行实现。

### 17.2 存储与检索：SQLite 而不是独立数据库或向量库

**备选**：PostgreSQL + pgvector、Milvus / Qdrant / Chroma、纯内存索引 + 文件。

**选择**：SQLite（WAL、`busy_timeout=15000`、每操作独立连接、显式 `BEGIN IMMEDIATE`）承载全部结构化数据；记忆检索用内嵌 FTS5（trigram，bm25）+ 可选 OpenAI 兼容 embedding 存入 `memory_vectors` 表，两路用 RRF `1/(60+rank)` 融合，最多返回 5 条已审核记忆。

**理由**：
- 规模不匹配：active 记忆上限 50 条、候选百级，暴力余弦只需排序 30 个候选；上向量库要额外的进程、端口、备份与故障模式。
- 一致性：Run、事件、检查点、审批、记忆同库同事务；会话删除的级联、升级前备份（自动复制备份文件）都简单。
- 离线可用：未配置嵌入模型时只用 FTS5；嵌入服务失败捕获后降级，不阻断 Run。
- 中文检索：trigram 分词对中文友好；2 字符短查询走 LIKE 回退。
- RRF 不依赖两路分数的尺度，两路得分不可比也能融合。

**代价**：向量以 JSON 文本存储、全表余弦，规模上限明显；单写者模型不适合高并发多用户。数据量到万级或多租户时应换 pgvector 或专用向量库。

> **面试中怎么讲**：如果面试官问我为什么不用向量数据库，我会先说结论：我没用，因为数据量用不上。active 记忆上限 50 条，暴力余弦排序 30 个候选就够了；引 Milvus 或 pgvector 要多一个服务、备份和故障模式，和零运维冲突。所以我用 SQLite 自带的 FTS5 加可选 embedding，RRF 融合，嵌入挂了就降级。等数据到万级或多租户我再换 pgvector。

### 17.3 进程间通信：WebSocket + JSON-RPC 2.0

**备选**：REST + 轮询、REST + SSE 两套通道、gRPC、本地 Unix socket。

**选择**：一条 WebSocket 承载 JSON-RPC 2.0，请求/响应按 `id` 关联，服务端通知（`agent.event`、`approval.required`、`run.status` 等）走同一条连接。

**理由**：
- 一条连接同时解决请求/响应与主动推送，避免 REST 轮询的空转或「POST + SSE」两套协议。
- JSON-RPC 自带错误码约定：-32600 非法请求、-32601 方法不存在、-32602 参数错误、-32603 内部错误、-32001 业务拒绝等，客户端按码分支即可。
- 方法清单可枚举：`system.info` 返回 `rpc_methods`，契约测试直接核对 70 个方法。
- 浏览器、Node、Python 脚本都能直接连，不需要 protobuf 工具链；本机回环没有二进制编码的收益。
- 无 `id` 的消息即为通知，协议本身区分请求与广播。

**代价**：大载荷要手工裁剪（`model_request` 的 `request` 字段默认不进广播与 `trace.get`）；单连接上的请求并发由客户端自己管理 `pending` 表与超时。

> **面试中怎么讲**：通信选 WebSocket 加 JSON-RPC，是因为我同时要请求响应和服务端主动推送。用 REST 的话流式得另开 SSE、事件得轮询，等于两套协议；一条 WebSocket 全包了，错误码也有现成约定，70 个方法还能直接列出来做契约测试。

### 17.4 后端框架与并发模型

**备选**：Flask、Django、裸 asyncio；协程 vs 线程 vs 多进程。

**选择**：FastAPI + uvicorn + Starlette WebSocket；`asyncio` 单线程事件循环，每个 Run 一个 `asyncio.create_task`。

**理由**：
- 负载以 IO 等待为主（模型流式响应、HTTP 工具、子进程、审批等待），协程模型足够且切换成本低。
- FastAPI 原生支持 WebSocket 与 `lifespan` 生命周期；`pydantic` 负责 Skill 套件等结构化参数校验。
- 取消语义直接：`task.cancel()` 触发 `CancelledError`，在分支里落库 `cancelled` 并清理待审批。
- 审批等待是挂一个 `Future`，不阻塞事件循环；`asyncio.CancelledError` 退出时也会关闭审批。

**代价**：CPU 密集操作会阻塞事件循环，因此 token 估算使用轻量公式而不是分词器；重计算放到 `asyncio.to_thread`。

> **面试中怎么讲**：后端用 FastAPI 加 asyncio，是因为这个负载全是 IO 等待——模型流式、HTTP 工具、子进程、等审批。协程切换成本低，取消就是 task.cancel()，审批等待挂个 Future 不阻塞事件循环。CPU 重活我会放线程里，token 估算用轻量公式而不是分词器，避免卡住循环。

### 17.5 模型接入：三种协议自实现，不依赖 SDK 或 LangChain

**备选**：OpenAI / Anthropic 官方 SDK、LangChain 等框架、只支持一种协议。

**选择**：`ModelClient` 自行实现 OpenAI Chat Completions（SSE）、OpenAI Responses、Anthropic Messages，流式解析、推理片段、工具调用与用量归一化都在 `agent.py`。

**理由**：
- 需要处理网关差异：`stream_options.include_usage` 只有 DashScope 网关会拒绝，其余网关必须带；空工具输出必须是 `""` 而不是 JSON `null`（LiteLLM 会 400）。这些细节只有掌控请求体才能处理。
- 用量归一化需要跨协议统一：OpenAI 的 `cached_tokens`、`prompt_cache_hit_tokens`、Anthropic 的 `cache_read` / `cache_creation`，输入总量把缓存 token 计入。
- 重试策略自己控制：只在尚未向界面发出流式内容时重试三次（`0.4 * 2^n` 退避），避免重复片段。
- 不引入框架：循环、预算、压缩、审批都在 Host 里，框架黑盒会挡住恢复与审计。

**代价**：新协议要自己加；网关兼容性依赖实测。

> **面试中怎么讲**：模型接入我写了三种协议，没用 SDK 也没用 LangChain。得自己处理网关差异，比如有的网关必须带 stream_options 才给流式 usage，有的直接拒绝；空工具输出必须是空字符串。用量归一化也要跨协议把缓存 token 算对。不用框架还因为循环、预算、审批都在我手里，框架黑盒会挡住恢复和审计。

### 17.6 工具治理：常驻 + 按需激活，而不是全量暴露

**备选**：把全部工具声明都给模型、动态路由、每次只给一个工具。

**选择**：核心 11 个常驻；其余 27 个经 `tool_catalog` 按能力检索激活，每次最多 8 个；动态 MCP 与 `computer_*` 同样要激活。

**理由**：
- 工具声明本身占上下文（每份几十到几百 token），全部暴露会挤占历史预算。
- 工具越多模型越容易选错；先用 `tool_catalog` 检索再激活，相当于给模型两层注意力。
- 激活集合写入检查点（`activated_tools`），恢复时还原，不丢可见性。
- 执行前仍要过模式白名单、激活可见性、审批与沙箱，激活不等于可执行。

**代价**：多一次工具调用往返；System 提示明确要求「调用可选能力前先检索」。

> **面试中怎么讲**：工具暴露我选分层而不是 RAG：11 个核心工具常驻，其余 27 个走 tool_catalog 按能力检索激活，一次最多 8 个。工具声明占上下文，几十个全给既挤预算又容易选错；执行前还有白名单、激活、审批、沙箱几道门。工具集合固定、描述短，关键词匹配就够，不需要向量检索。

### 17.7 上下文压缩：四道闸门，而不是只截断或只丢历史

**备选**：只截断工具输出、只保留最近 N 条、RAG 式检索历史、一次性摘要。

**选择**：按代价从低到高四道闸门——工具结果首尾截断 → 旧前缀滚动摘要 → 按用户轮次丢弃最早消息 → 超 `max_input` 直接抛错。

**理由**：
- 每种手段损失的信息不同：截断只丢长输出的中间部分；摘要保语义但可能失真；丢最早轮次是最后的有损兜底；超上限必须报错而不是静默截断。
- 摘要必须先校验（非空、≤ 24000 字符、与来源有词项重叠），失败退回截取式摘要，避免空摘要写进 `kv` 后被后续每轮沿用。
- 配对不拆散：`suffix_start` 跳过开头的 `role=tool`，`_drop_first_round` 以 `user` 为边界删除，assistant 的 `tool_call` 与对应 `tool` 结果始终成对。
- 每步重新检查并记录 `context_prepared` 事件，Trace 可回放每个步骤的预算构成。

**代价**：压缩逻辑复杂；阈值与不变量需要单独测试（`test_runtime_services.py`）。

> **面试中怎么讲**：压缩用四道闸门，不是只截断也不是只丢历史。先截断长工具结果留首尾，不行再对旧前缀滚动摘要——摘要必须校验，空或跑题就退回截取；再不行按用户轮次丢最早的；还超就报错。全程保护工具调用和结果不拆散。

### 17.8 审批与沙箱：HMAC 绑定完整参数 + macOS Seatbelt

**备选**：按工具名白名单、按命令前缀或正则匹配、每次审批；沙箱用容器或 bubblewrap。

**选择**：持久授权规则用 HMAC 绑定规范化后的完整参数；作用域优先级 `run > conversation > global`；无系统密钥链时只允许 `once`。沙箱在 macOS 用 Seatbelt profile，非 macOS 对需要隔离的进程直接拒绝。

**理由**：
- 按工具名允许等于一次授权所有后续命令，粒度太粗；HMAC 绑定完整参数后，改一个字符就是一次新调用，必须重新审批，同时不持久化明文参数。
- 「需要隔离」必须真隔离：Linux 没有同等内置机制，bubblewrap/seccomp 需要额外依赖与配置；选择拒绝执行而不是无沙箱裸跑，这是设计行为而非缺陷。
- 路径 `resolve` 折叠 `..` 与符号链接后再确认仍在工作区内；环境变量只保留白名单，避免把宿主机凭据带进子进程。
- 审批与计划确认是两道独立关口：`task.plan_accept` 决定做不做，`approval.*` 决定这一步能不能做。

**代价**：非 macOS 平台上 `shell` 与默认 MCP 不可用（返回明确错误）。

> **面试中怎么讲**：审批的持久规则我存的是规范化参数的 HMAC，不存明文。这样改一个字符就是一次新调用，必须重新审批。沙箱上 macOS 用 Seatbelt，非 macOS 直接拒绝需要隔离的进程，不降级裸跑——宁可功能少一点，也不留能绕过沙箱的口子。

### 17.9 检查点恢复与自动化幂等

**备选**：只存最终结果、从崩溃点重放、内存去重、时间窗去重。

**选择**：在模型请求前与每轮工具后各存一次检查点；恢复克隆检查点起新 Run 并继承消息、用量与模型调用次数；自动化认领在一个 `BEGIN IMMEDIATE` 事务里完成，去重键为 `sha256(automation_id + "\0" + scheduled_for)`；重启时 running 标 `interrupted` 不重放，pending 恢复一次。

**理由**：
- 工具执行后存检查点，恢复时已执行的工具调用不会重跑；MCP 调用失败重启服务器但不重发请求，明确标记「结果不确定」。
- 继承用量与调用次数，恢复不重复计费，跨恢复统一预算。
- 内存去重重启即丢失；时间窗去重边界模糊。唯一键 + 事务把「查重 → 建会话/消息/Run → 写 occurrence → 更新下次时间」做成原子操作。

**代价**：检查点体积随历史增长，只保留最新一份（`ON CONFLICT(run_id) DO UPDATE`）。

> **面试中怎么讲**：恢复我做的是检查点克隆起新 Run，继承消息、用量和调用次数，从下一步继续，已执行的工具不重跑。自动化幂等靠数据库唯一键加 BEGIN IMMEDIATE，把查重、建 Run、写 occurrence、推进下次时间放在一个事务里，去重键是 automation_id 加 scheduled_for 的哈希。

### 17.10 Skill RSI：统计门槛 + 人工门控

**备选**：只看通过率差值、自动发布、一次性多编辑。

**选择**：单点锚点编辑 A/B；发布门槛 `min_tasks=8`、`min_repeats=2`、`alpha=0.05`、token 与调用增幅 ≤ 125%；bootstrap 95% 区间下界 > 0 且符号检验通过；成本端用 Bonferroni 校正（`alpha/2`）；家族退化与劣于无 Skill 一律拒绝；留出样本此前暴露过会拒绝使用；最终人工复核 `winner_hash`。

**理由**：
- 小样本只看均值会被偶然波动误导，统计检验与重复让结论更稳。
- 质量优先、成本其次：只有质量提升不显著时才看成本（节省调用/错误的双侧检验）。
- 单点编辑便于归因（消融、Shapley）与回滚；留出集防泄漏。
- 永不自动启用：候选、复核、发布、回滚都留人工入口。

**代价**：评测成本高（dev + 回归 + 留出，每题重复 2 次），默认不自动触发。

> **面试中怎么讲**：Skill 自进化我不敢让它自动上线：每轮只能改一处，开发集 A/B 之后用留出集验收；发布要求至少 8 个留出任务、重复 2 次、bootstrap 95% 区间下界大于 0、符号检验通过，成本涨幅不超过 25%，还要做消融归因。最后人工复核哈希才能发布，随时能回滚。

### 17.11 前端：Electron + 事件驱动刷新

**备选**：Tauri、纯浏览器页面、轮询刷新。

**选择**：Electron + React + Vite + TanStack Query；`assistant_delta` / `reasoning_delta` 只更新本地状态（`liveState` 归并），持久事件按事件类型失效对应查询；`conversation.send` / `run.recover` 超时 30 分钟，其余 30 秒。

**理由**：
- 流式 token 每个都回查数据库会让界面追不上输出，因此 token 走本地 reducer，只有 `tool_result`、`approval_*`、`agent_completed` 等持久事件才失效查询。
- `conversation.send` 阻塞到 Run 结束（可能等审批数分钟），长超时只给这两个方法。
- 独立置顶审批窗口（`#approval`）只在 `ui_scope=desktop` 或 `computer_*` 时打开，避免主窗口被遮住。
- Electron 直接读写本地文件与进程，与 Host 同机同用户，不需要额外鉴权层。

**代价**：安装包体积较大；桌面端构建依赖 Node 20。

> **面试中怎么讲**：前端刷新是事件驱动的：流式 token 只更新本地状态，不查库，否则界面追不上输出；只有持久事件，比如工具结果、审批、运行结束，才去失效对应查询。长任务那个 send 调用我单独给了 30 分钟超时，因为可能一直等着审批。

### 17.12 备选方案速查

| 问题 | 备选 | 选择 | 放弃原因 |
|---|---|---|---|
| 向量检索 | Milvus / Qdrant / pgvector | SQLite FTS5 + 可选向量 + RRF | 数据量小、要零运维、要同库事务 |
| 数据库 | PostgreSQL / MySQL | SQLite | 单用户本机、单文件、可备份 |
| 通信 | REST / gRPC | WebSocket + JSON-RPC 2.0 | 一条连接同时做请求响应与推送 |
| 后端框架 | Flask / Django / Spring | FastAPI + uvicorn | 原生异步与 WebSocket、无模板负担 |
| 并发 | 多进程 / 线程池 | asyncio 协程 | IO 等待为主、取消语义直接 |
| 模型接入 | SDK / LangChain | 三协议自实现 | 网关差异与用量归一化需要掌控请求体 |
| 工具暴露 | 全量声明 | 核心常驻 + `tool_catalog` 激活 | 省上下文、减少选错 |
| 上下文压缩 | 只截断 / 只丢历史 | 四道闸门 | 损失可控、超限报错 |
| 审批 | 工具名白名单 | HMAC 绑定完整参数 | 改一个字符即需重新审批 |
| 沙箱 | 容器 / bubblewrap | macOS Seatbelt、非 macOS 拒绝 | 不降级裸跑 |
| 自动化去重 | 内存 / 时间窗 | `BEGIN IMMEDIATE` + 唯一键 | 重启不丢、边界精确 |
| 知识写入 | 自动入库 | 候选制 + 5 项人工检查 | 防注入与误用 |
| RSI 发布 | 均值比较 | 统计检验 + 人工复核 | 防偶然胜出与退化 |

### 17.13 开发过程中的经验

- **契约先行**：先冻结 70 个 RPC、SQLite schema v6、环境变量与错误码，再实现功能；两端按同一契约写测试，改一个方法名会同时失败。
- **复现优先于猜测**：每个问题先写最小复现（直接调 RPC 或写一个测试），确认根因再改代码。例如 `conversation.delete` 的引用断裂、取消运行后残留 pending 审批，都是先复现才确认的。
- **测试要测行为而不是时序**：依赖调度顺序的测试在全量运行时会偶发失败；把「等任务取消」改成直接调用 `run_cancel` 后稳定。
- **错误映射要统一**：非法 cron、非数字 `limit` 之前会冒成 `-32603 Internal error`；统一转成 `-32602` 或回退默认值，并给两版补了同样的用例。
- **网关兼容性靠实测**：空工具输出必须是 `""` 而不是 `null`；`stream_options.include_usage` 只有 DashScope 省略；这类细节只有对真实网关跑过才会暴露。
- **并发要显式建模**：SQLite 需要 `busy_timeout`；自动化认领需要 `BEGIN IMMEDIATE` 与去重键；WebSocket 重连时要防止旧连接的 `onclose` 覆盖新连接状态。
- **引用完整性**：删除会话保留审计记录，但断开 `runs.conversation_id`、清理会话级权限规则与摘要键，避免孤儿数据在后续恢复或校验时报错。
- **文档与测试同步**：改动用例数、测试地图、环境变量表在提交时一起更新，避免文档与代码漂移。

---

> **面试中怎么讲**：总结成一句：每个选型我都知道备选是什么、为什么没选、代价在哪。比如 SQLite 的单写者、非 macOS 没有同等沙箱，我都认，也写进了文档——面试官追问边界时，能答出代价比只讲优点更可信。

## 十八、项目面经

> 以下问答基于本仓库代码与实测结果整理。

**Q1：这个项目和「框架」有什么区别？**
A：框架提供抽象 DSL，很多关键可靠性逻辑被黑盒封装；本项目提供的是模型之外的一套机制——核心是长任务可靠性（检查点、预算、审批、沙箱、上下文压缩）与知识治理（候选审核、RSI），所有环节可控、可测、可审计。

**Q2：为什么不用 LangChain 之类？**
A：需要精确控制工具可见性、审批、上下文预算、恢复与审计；自研可以把关键行为写成测试可验证的不变量，并避免依赖演进的框架黑盒。

**Q3：长任务常见的失败模式与防护措施？**
A：四类失败——上下文膨胀、重复循环、预算失控、崩溃中断。对应：分层压缩 + 每步预算检查；重复调用/停滞守卫 + 三级预算 + max_steps；检查点与恢复；审批 + 沙箱 + 白名单 + Prompt Injection 审核。每项都有对应测试。

**Q4：检查点保存哪些内容？恢复后会不会重复执行？**
A：保存模型消息、用量、下一步序号、任务 ID、激活工具、模型调用次数。恢复克隆状态创建新 Run，从下一步继续，不重放已完成工具；MCP 失败不重发并标记不确定。

**Q5：上下文超出预算时的处理流程？**
A：先截断长工具结果（首尾保留）；仍超就保留近期片段、对旧前缀摘要并持久化；再不够就按用户轮次丢弃最早消息；仍超 max_input 则报错，防止静默超窗。工具调用与结果不拆散。

**Q6：为什么工具按需激活而不是全部提供给模型？**
A：工具声明占用上下文与选择成本；核心工具常驻，其余通过 `tool_catalog` 按能力检索激活（每次最多 8 个），避免一次性暴露几十个工具；恢复时能从检查点恢复已激活集合。

**Q7：审批与沙箱如何配合？**
A：审批决定是否允许某次操作（含作用域与完整参数 HMAC 绑定），沙箱限定操作能触达的范围（路径、环境变量、Seatbelt）。沙箱不可用时直接拒绝，不降级。

**Q8：如何防止 Agent 被 Prompt Injection 影响？**
A：外部内容视为数据；自动扫描只预标记；记忆/Wiki/Skill 必须人工审核 5 项；来源必须可验证；隔离即不进入上下文；评测模式禁用网络/搜索类工具。

**Q9：Skill 自进化如何避免效果退化？**
A：只允许单点编辑（锚点唯一）；dev 集上 A/B；在冻结后再测回归集和留出集；发布门槛包括 ≥8 个留出任务、重复 ≥2、bootstrap 95% 区间下界 >0、符号检验、token/调用增幅上限、家族不退化和不劣于无 Skill；再做消融与 Shapley 归因；人工复核加 winner 哈希一致性；可回滚。留出样本此前暴露过会拒绝使用。

**Q10：自动化如何保证不重复触发？**
A：认领 occurrence 在单个 `BEGIN IMMEDIATE` 事务中检查 `automation_occurrences` 唯一键和未完成同源 Run，再创建 Run 并更新下次时间；重启时 running 标 interrupted、仅 pending 恢复一次。

**Q11：记忆超过容量上限时的处理方式？**
A：active 上限 50；维护模型从按保留分数排序的候选里选择归档/延后，最多归档超出数量；无模型时记录 deferred 不擅自处理；归档可恢复。

**Q12：评测模式有什么特殊处理？**
A：`OVI_AGENT_BENCHMARK_CONTAINER` 只在 worker 进程中生效；工具锁定为 `read_file/list_files/write_file/shell` 四个本地仓库工具，禁止搜索等工具，防止从外部获取答案；每题一次性 Docker 容器并挂载只读后端目录。

**Q13：前后端的通信方式？**
A：WebSocket 上 JSON-RPC 2.0；前端 `rpc.ts` 维护请求 ID 与 pending、超时（长任务 30 分钟）、重连后拒绝旧请求；Host 通过 Hub 广播事件，前端按事件类型失效 React Query 缓存；流式 token 走 `assistant_delta`/`reasoning_delta`。

**Q14：工具成功但输出为空时会遇到什么问题？**
A：`tool` 消息的 `content` 不能是 JSON `null`——部分 OpenAI 兼容网关（如 LiteLLM）会返回 400「Missing required parameter: 'messages'」。所以空输出要发空字符串 `""`（回归测试 `test_empty_tool_output_is_sent_as_empty_string_not_null`）。

**Q15：这个项目有哪些可扩展点？**
A：新增工具或 MCP；新增记忆/Wiki 来源类型；扩展 RSI 执行引擎（fixture/runtime/docker）；新增模型协议；扩展审批策略与作用域；扩展桌面端视图；后续可加多 Agent 编排与任务图。

---

## 附录：架构图索引

所有图均为程序化生成的 SVG（`docs/diagrams/build_diagrams.py`），风格为「彩色分层容器 + 白色卡片 + 少量箭头」。共 30 张。

### 系统导览图（6 张）

| 图 | 内容 | 文档位置 |
|---|---|---|
| `beginner-map.svg` | 一次请求的生命周期、两个进程与 8 个核心名词 | 1.2 |
| `beginner-start.svg` | 启动三步走、配置优先级、8 个环境变量 | 5.2 |
| `beginner-flow.svg` | 首次对话：前端/Host 双侧流程、返回字段、三种协议 | 8.1 |
| `beginner-tables.svg` | SQLite 21 张表分组 | 6.1 |
| `beginner-rpc.svg` | 70 个 RPC 方法 12 组 | 6.2 |
| `beginner-tests.svg` | 99 个 pytest 用例分布 | 16.3 |

### 模块架构图（24 张）

| 图 | 内容 | 文档位置 |
|---|---|---|
| `architecture-overview.svg` | 整体架构（六层） | 一、六 |
| `run-loop.svg` | 一次 Run 的执行闭环与守卫 | 4.1、7.2 |
| `computer-flow.svg` | 桌面操作：观察-行动循环与停滞守卫 | 4.4 |
| `desktop-ui.svg` | 桌面端八视图与事件刷新 | 十五.2 |
| `observability.svg` | 事件流、Trace 与证据 | 7.7 |
| `model-client.svg` | 三种协议、角色模型、流式用量 | 八.3 |
| `tool-catalog.svg` | tool_catalog 激活流程 | 八.4 |
| `context-governance.svg` | 上下文治理总览 | 九.4 |
| `compression-pipeline.svg` | 压缩四道闸门（阈值与不变量） | 六、九.4 |
| `memory-system.svg` | 四层记忆与候选生命周期 | 九.6 |
| `memory-storage.svg` | Markdown / SQLite 双存储 | 九.6 |
| `post-run.svg` | post_run 反思、维护、Skill 学习 | 八.12 |
| `task-state.svg` | Task Spec 版本与绑定 | 十.3 |
| `plan-mode.svg` | 计划模式与两道关口 | 11.3 |
| `run-state.svg` | 状态机、检查点与恢复 | 12.1 |
| `tool-governance.svg` | 三层工具、检查顺序、双层边界 | 十三.1 |
| `approval-flow.svg` | 审批判定与生命周期 | 十三.1 |
| `security-layers.svg` | 安全纵深四层 | 十三.2 |
| `mcp-flow.svg` | MCP 进程、命名权限、故障边界 | 14.1 |
| `skill-rsi.svg` | Skill 自进化 RSI 闭环 | 14.3 |
| `rsi-engines.svg` | fixture / runtime / docker 引擎 | 14.3 |
| `automation-flow.svg` | 调度循环与重启恢复 | 15.1 |
| `deployment.svg` | 部署形态与基准容器 | 十五.2 |
| `rpc-protocol.svg` | WebSocket + JSON-RPC 生命周期 | 十五.2 |

---

*本文档基于 Ovi-Agent 当前仓库实现整理，所有名称、变量、路径均使用项目现名（Ovi-Agent / OVI_AGENT_* / ovi_agent / ovi-agent）。*
