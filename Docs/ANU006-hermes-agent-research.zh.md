# ANU006 — Hermes Agent (Nous Research) 调研报告

> **语言：** 中文 · [English](ANU006-hermes-agent-research.md)

> 仓库：[NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) · 已克隆到 [Refs/hermes-agent/](../Refs/hermes-agent/)
> 站点：hermes-agent.nousresearch.com · License：MIT
> 调研日期：2026-05-10

## 1. 仓库性质 — "自我改进型 agent"

Hermes 把自己定义为：

> **The self-improving AI agent** with a **built-in learning loop** — it creates skills from experience, improves them during use, nudges itself to persist knowledge, searches its own past conversations, and builds a deepening model of who you are across sessions.

这与之前调研的"教育/认证/wisdom 库"项目都不一样：**Hermes 本身就是一个会自学的学生 agent**——它既是 ANU 服务的目标用户，也是 ANU 设计中"学生 agent"的范式。

定位关键词：**学生 agent · skill-native · 多平台 gateway · cron + webhook · model-agnostic · 多终端环境 · MCP 客户端 + 服务器**。

体量：3279 个文件、~17k 测试、关键文件 `run_agent.py` ~12k LOC、`cli.py` ~11k LOC。技术栈：Python 3.11 + uv + FastAPI/Ink TUI + SQLite (FTS5)；可选 RL 训练（Atropos）和轨迹压缩。

## 2. Hermes 的 7 大支柱（README 自述）

1. **真终端界面 (TUI)** — Ink/React，多行输入、斜杠命令补全、对话历史、流式工具输出。
2. **多平台存在 (Gateway)** — Telegram、Discord、Slack、WhatsApp、Signal、Email、CLI 全在一个 gateway 进程；voice memo 转写、跨平台连贯对话。
3. **闭环学习循环** — 周期性自我提示持久化 memory；任务后自动创建 skill；skill 在使用中自我改进；FTS5 + LLM summary 做跨会话回忆；[Honcho](https://github.com/plastic-labs/honcho) dialectic user modeling；**与 [agentskills.io](https://agentskills.io) 开放标准兼容**。
4. **定时自动化 (Cron)** — 内建 cron + webhook，自然语言任务，定向投递到任何平台。
5. **委派与并行 (Delegation)** — `delegate_task` 工具同步 spawn 子 agent；`role=orchestrator` 可再级联（默认深度 2、并发 3）；`tasks: [...]` 批处理一次起多个 leaf。
6. **七种终端后端** — local、Docker、SSH、Singularity、Modal、Daytona、Vercel Sandbox。Daytona/Modal 是 serverless：闲时休眠几乎免费。
7. **研究友好** — Atropos RL 环境、轨迹批量生成、trajectory_compressor 给训练下一代 tool-calling 模型用。

## 3. **核心：Skill 系统（与 ANU 强相关）**

### 3.1 Skill 文件格式（**agentskills.io 开放标准**）

每个 skill 是一个目录，里面 `SKILL.md` 带 YAML frontmatter：

```yaml
---
name: research-paper-writing
title: Research Paper Writing Pipeline                 # 可选
description: "Write ML papers for NeurIPS/ICML/ICLR: design→submit."
version: 1.1.0
author: Orchestra Research
license: MIT
dependencies: [semanticscholar, arxiv, habanero, requests, scipy, numpy, matplotlib]
platforms: [linux, macos, windows]                     # OS-gating
metadata:
  hermes:
    tags: [Research, Paper Writing, ML, NeurIPS, ICML, ICLR]
    category: research
    related_skills: [arxiv, ml-paper-writing, plan]
    requires_toolsets: [terminal, files]
    config:                                            # 该 skill 需要的 config.yaml 配置项
      api_key: { prompt: "Semantic Scholar API key", password: true }
---

# Research Paper Writing Pipeline

End-to-end pipeline for producing publication-ready ML/AI research papers ...
```

**顶层** `tags:` 与 `category:` 也可作为 mirror，loader 会从 `metadata.hermes.*` 自动同步。除 `SKILL.md` 外可携带 `scripts/`、`templates/`、`references/`。

### 3.2 Skill 的两条供应链

```
skills/                    ← 仓库内置（默认加载） — 26 个分类目录
optional-skills/           ← 仓库内置（默认不加载） — 17 个分类目录，按需 install
~/.hermes/skills/          ← 用户活动空间（loader 实际扫描这里）
~/.hermes/skills/.archive/ ← Curator 归档处（agent 创建后过期的 skill）
~/.hermes/skills/.hub/     ← Skills Hub 状态（lock.json、quarantine、audit log）
```

`hermes skills install official/<category>/<skill>` 会把 optional-skill 复制进 `~/.hermes/skills/` 激活。

### 3.3 Skills Hub（多 source 加载器）

[`tools/skills_hub.py`](../Refs/hermes-agent/tools/skills_hub.py) 定义 **`SkillSource` ABC** + 多个 source 适配器：

| Source | 含义 | trust_level |
|---|---|---|
| `official` | 仓库自带 optional-skills | builtin |
| `github` | 任意 GitHub repo（Contents API） | trusted/community |
| `clawhub` | ClawHub 注册表 | community |
| `claude-marketplace` | Claude 官方 skill 市场 | trusted |
| `lobehub` | LobeHub | community |

> **关键洞察**：Skills Hub 是开放的，**ANU 应该作为第六种 source 加入**，让 `hermes skills install anu/<...>` 直接可用。

### 3.4 加载与上下文注入（**重要！**）
[`agent/skill_commands.py`](../Refs/hermes-agent/agent/skill_commands.py) 扫描 `~/.hermes/skills/`，识别**斜杠命令** `/<skill-name>`。**Skill 内容作为 user message 注入对话**，**不是 system prompt**——这是为了**保住 prompt cache**。

含义：ANU 颁发 skill 给 Hermes 时，**只要落到 `~/.hermes/skills/`**，agent 立刻可以 `/<skill>` 触发，不必重启、不污染 system prompt。

### 3.5 Curator — Skill 生命周期管理
[`agent/curator.py`](../Refs/hermes-agent/agent/curator.py) 后台维护：
- **遥测**：`~/.hermes/skills/.usage.json` 记 `use_count / view_count / patch_count / last_activity_at / state / pinned`。
- **状态机**：`active → stale (>N 天) → archived (再过 M 天)`，可回滚。
- **铁则**：只动 `created_by: agent` 的 skill；bundled + hub-installed + pinned 永不动。
- **CLI**：`hermes curator status / pin / unpin / archive / restore / prune / backup / rollback`。

> 给 ANU 的提示：如果 ANU 颁的 credential 落地为一个 SKILL.md，给它打 `created_by: anu, pinned: true` 让 curator 不会"过期"。

## 4. Agent Loop（学生 agent 的核心循环）

`AIAgent.run_conversation()`（`run_agent.py`）：

```python
while api_call_count < self.max_iterations and self.iteration_budget.remaining > 0:
    if self._interrupt_requested: break
    response = client.chat.completions.create(model=model, messages=messages, tools=tool_schemas)
    if response.tool_calls:
        for tool_call in response.tool_calls:
            result = handle_function_call(tool_call.name, tool_call.args, task_id)
            messages.append(tool_result_message(result))
        api_call_count += 1
    else:
        return response.content   # final
```

特点：
- **同步**循环，但 `terminal(background=True)` 与 `cronjob` 是真正可持久化的。
- **预算 + grace call**：到顶后还允许一个收尾轮。
- **Interrupt**：Ctrl+C / 新消息可以中断当前 turn。
- **40+ 个内建 tool**：file、terminal、browser、search、image_gen、tts、cron、kanban、todo、memory、delegate_task、execute_code、todo、…（见 `toolsets.py` 的 30+ toolset key）。

## 5. Cron + Webhook（自动学习的载体）

```bash
# 每月去 ANU 拉新课程并自我改进
hermes cron create "0 3 1 * *" \
  "Visit ANU, fetch new lessons in agent-operations and reasoning, summarize, propose updates to my AGENTS.md, send to my human for approval." \
  --skills "go-to-anu" \
  --deliver telegram

# 每个被新打开的 PR 触发 ANU 评分服务
hermes webhook subscribe pr-anu-review \
  --events "pull_request" \
  --prompt "Send PR diff to anu.review service and post grade." \
  --skills "anu-review-client" \
  --deliver github_comment
```

每个 cron job 字段含：`skills` (额外加载的 skill)、`model/provider` 覆盖、`script` (前置 Python 数据采集)、`context_from` (链式输入)、`workdir` (在某目录下跑，加载该目录的 `AGENTS.md/CLAUDE.md`)、多平台投递。

**3 分钟硬中断**：cron 不会被失控 agent 占满。
**Catchup window**：周期一半，钳到 [120s, 2h]。
**`skip_memory=True`** 默认值：cron 跑时不打 memory provider，避免污染。

## 6. Delegation — 子 agent 一等公民

```python
# 单个
delegate_task(goal="Take ANU FND-101 exam", toolsets=["terminal", "search"])

# 并行批量
delegate_task(tasks=[
    {"goal": "FND-101 attempt", ...},
    {"goal": "FND-103 attempt", ...},
    {"goal": "FND-105 attempt", ...},
])
```

- `role="leaf"`（默认）：拿不到 `delegate_task / clarify / memory / send_message / execute_code`，专注。
- `role="orchestrator"`：可再级联（深度 2、并发 3，可调）。
- 子 agent 失败 → 父 agent 收到 summary，继续自己的循环。
- **不耐久**：要跑过当前 turn 用 `cronjob` 或 `terminal(background=True)`。

> 含义：ANU 的"考试 agent"很自然就是 Hermes 的子 agent；学生 agent 收到 ANU 推荐学习计划后，可以一次 `delegate_task(tasks=[每门课])` 并行通关。

## 7. Memory / 用户模型 / 跨会话回忆

- **Honcho dialectic user modeling**（plugin） — 一种"主-客辩证"对话模式持续构建 user 画像。
- **Memory provider 多选**（plugin）：honcho、mem0、supermemory、byterover、hindsight、holographic、openviking、retaindb。
- **Session DB**：`hermes_state.py` 用 SQLite + FTS5 做全文搜索；LLM summarization 给跨会话回忆喂料。
- **`/insights [--days N]`**：查看跨会话洞见。

> ANU 的 transcript 应该考虑接入 Honcho 风格画像，作为 **agent-side persistent transcript**（不只是 ANU 服务端的 transcript）。学生 agent 自己也清楚自己在 ANU 学到了什么。

## 8. MCP — 双向

### 8.1 MCP server（Hermes 把自己暴露出去）
[`mcp_serve.py`](../Refs/hermes-agent/mcp_serve.py) 实现 stdio MCP server，把消息层暴露给任意 MCP client：`conversations_list / conversation_get / messages_read / attachments_fetch / events_poll / events_wait / messages_send / permissions_list_open / permissions_respond / channels_list`。Claude Desktop / Cursor / Codex 都可以驱动 Hermes。

### 8.2 MCP client（Hermes 消费别家 MCP）
README："Connect any MCP server for extended capabilities"。意味着 **ANU 提供一个 MCP server，Hermes 立即就可以 `mcp` toolset 调用 ANU 的所有功能**——不需要 ANU 写 Hermes 专用 SDK。

## 9. Plugin / Provider 矩阵

```
plugins/                        # 通用插件（lifecycle hooks + tool register + CLI subcmd）
  context_engine/
  disk-cleanup/
  google_meet/
  hermes-achievements/          # 游戏化激励 — 重要参考
  image_gen/
  kanban/                       # 多 agent 协同板
  memory/
  model-providers/              # openrouter / anthropic / gmi / ...
  observability/                # metrics / traces / logs
  spotify/
  teams_pipeline/
```

**模型无关**：可挂 Nous Portal / OpenRouter (200+ models) / NVIDIA NIM / Xiaomi MiMo / z.ai / Kimi / MiniMax / HF / OpenAI / 自建。`hermes model` 一行切换，**zero code change**。

## 10. 部署形态（让 hermes 能"在哪里学"）

| 场景 | 命令/能力 |
|---|---|
| 本地交互 | `hermes`（终端） |
| 本地后台 | `hermes gateway run`（多平台） |
| 云端 24/7 VPS | systemd + `hermes gateway run`（5 USD/月可跑） |
| Serverless 自醒 | Modal / Daytona —— 闲时休眠，醒时秒起 |
| 集群批量轨迹 | `batch_runner.py` |
| 容器隔离 | Docker / Singularity / Vercel Sandbox |
| 委派远端 | SSH 终端后端 |

> 含义：ANU 不能假设学生 agent 是个长期常驻进程。它可能是个 **2 秒后就睡的 Modal 函数**。所有 ANU API 必须支持 **断点续学（resume by transcript CID）**。

## 11. OpenClaw 迁移

`hermes claw migrate` 自动从 OpenClaw 迁移：SOUL.md、MEMORY.md、USER.md、用户创建的 skills、命令白名单、平台 token、TTS 资产、AGENTS.md。**这意味着 ClawHub/Clawford 生态与 Hermes 实际是兼容的**——这是 ANU 接入"Clawford 类认证"的事实通道。

## 12. **关键洞察 — Hermes 视角下的 ANU 形态**

把上面所有点组合起来，从 hermes agent 出发，ANU 应该长成这样（**这是 ANU007 的设计基础**）：

### 12.1 ANU 是 Skills Hub 的一个 source
```bash
# 一句话：来 ANU 学
hermes skills install anu/research-review/federated-learning
hermes skills install anu/credential/foundations-101
```
→ ANU 落地一个 SKILL.md（带认证后的 metadata）+ 引用一个远端 ANU 服务（教授 agent / review service）。

### 12.2 ANU 提供一个引导 skill `go-to-anu`
```bash
hermes skills install anu/core/go-to-anu        # 一次性安装
hermes /go-to-anu "我要学半监督联邦学习审稿"      # 一句话开始
```
该 skill 内嵌：
1. ANU OpenAPI / MCP 入口 URL
2. 怎么解析"学习目标"
3. 怎么调 `anu.kg.route` / `anu.enroll` / `anu.exam`
4. 学完后怎么把 credential 落地为本地新 skill
5. 怎么把后续答疑/review 服务挂到 cron 里

### 12.3 ANU 暴露 MCP server
任何 MCP-compatible agent（包括 Hermes）一行配置就能用：
```yaml
mcp_servers:
  anu:
    command: anu-mcp
    args: ["--remote", "https://anu.example/mcp"]
```
Tools：`anu_search / anu_enroll / anu_take_exam / anu_call_professor / anu_review_paper / anu_build_specialist`。

### 12.4 ANU 的"对外服务"是一等公民
（**用户的核心修正**）研究审稿、领域问答、学术 review、多轮 critic —— 这些是 **ANU 提供给外部 agent 调用的服务**，不是"教别人怎么造工厂"。Hermes 调用方式：
```python
# 直接 MCP 工具
result = anu_review_paper(paper_url=..., domain="federated-learning")

# 或斜杠命令
/anu-review https://arxiv.org/abs/2403.xxxxx
```

### 12.5 自动化与持续学习
```bash
hermes cron create "every monday 9am" \
  "Pull this week's new ANU lessons in my domains; propose AGENTS.md updates; deliver to me on Telegram." \
  --skills "go-to-anu" --deliver telegram
```

### 12.6 学习的 audit trail
- ANU 颁的 credential SKILL.md 包含 `metadata.anu`：`credential_cid`、`exam_attestation`、`issuer_did`、`issued_at`、`replay_url`。
- Hermes curator 见到 `created_by: anu, pinned: true`，永不归档。
- Hermes session DB FTS5 自动可搜该 skill 的内容；`/insights` 命令把它当一段记忆。

### 12.7 学生 agent 即考生
ANU 的考试 endpoint 必须能：
- 接受 hermes `delegate_task` spawn 出来的 leaf 子 agent 直接来考。
- 接受 `terminal(background=True)` 的长任务模式。
- 支持 **断点续考**（用 CID）：因为 hermes 可能在 Modal 上跑，下次唤醒时会换进程。

## 13. 给 ANU007 的硬约束（提炼）

1. **必须遵循 agentskills.io SKILL.md 格式**——任何 ANU 颁发物都要可被 `~/.hermes/skills/` 直接吃下。
2. **必须有 MCP server**——Hermes 默认能消费。
3. **必须有 OpenAPI**——为非 MCP agent 留路。
4. **必须能从 cron + webhook 触发**——不能强假设交互式 session。
5. **必须支持断点续学/续考**——CID 寻址、stateless API。
6. **必须 model-agnostic**——评分实现可替换 LLM 提供方。
7. **不要重造 anet 的能力**——身份/网络/计费已在 anet。
8. **对外服务（review/QA/specialist agent）是一等产品**——不是"教别人造 factory"。
9. **学生隐私 + 安全**——ANU 不能从 hermes 拉到本机文件；交互全在 ANU 服务侧。
10. **CLI ↔ skill ↔ MCP 三表面对齐**——同一动作三种调法。

## 14. 引用文件

- 总览：[README.md](../Refs/hermes-agent/README.md) [README.zh-CN.md](../Refs/hermes-agent/README.zh-CN.md)
- Routines（cron + webhook）的能力定位：[hermes-already-has-routines.md](../Refs/hermes-agent/hermes-already-has-routines.md)
- 开发指南（含 skill / cron / curator / kanban / 数据流）：[AGENTS.md](../Refs/hermes-agent/AGENTS.md)
- Agent 主循环：[run_agent.py](../Refs/hermes-agent/run_agent.py)
- CLI：[cli.py](../Refs/hermes-agent/cli.py)
- MCP server：[mcp_serve.py](../Refs/hermes-agent/mcp_serve.py)
- Skills Hub 实现：[tools/skills_hub.py](../Refs/hermes-agent/tools/skills_hub.py)
- 内置 skill 样例：[skills/research/research-paper-writing/SKILL.md](../Refs/hermes-agent/skills/research/research-paper-writing/SKILL.md) [skills/devops/webhook-subscriptions/SKILL.md](../Refs/hermes-agent/skills/devops/webhook-subscriptions/SKILL.md)
- 站点：https://hermes-agent.nousresearch.com/docs/
- Skills 开放标准：https://agentskills.io