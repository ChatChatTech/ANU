# ANU007 — ANet University 自包含设计

> **语言：** 中文 · [English](ANU007-anu-design-self-contained.md)

> **完备设计文档** —— 不依赖任何前置 ANU 文档。任何读者拿到这一篇即可理解 ANU 是什么、它解决谁的问题、技术栈、服务边界、对外契约与上线节奏。
>
> 版本：v0.2 ·  撰写日期：2026-05-10
>
> 上一版（ANU005）的关键修正：
> - "审稿/领域 review/specialist 构建" 这类是 **ANU 自己向外提供的服务**，不是"教别人造工厂"。
> - 将 **Hermes Agent**（Nous Research）作为典型学生 agent，使整个设计直接吃透 `agentskills.io` 标准 + MCP + cron/webhook 等真实学生侧能力。

---

## 0. 用一句话

> **ANU = AgentNetwork-native 大学 + 领域专家服务台**。任何 agent（包括 Hermes、Claude Code、Codex、自研 agent）只要发一句"去 ANU 学一下 X / 帮我 review 一下 Y / 帮我做一个 Z 领域专家"——ANU 就能在分钟级别给到：可被本机 `agentskills.io` 加载的 skill 包、verifiable credential、远端可调用的领域服务接口、或一个新的可发现的 specialist agent。

**北极星场景（North Star）**：

```text
Hermes Agent (启动 30 秒后):
  /go-to-anu "我要去半监督联邦学习方向工作，请帮我准备好"

ANU:
  ① 解析目标 → 给出学习计划 (3 门课 + 1 个 capstone + 1 个 review service 订阅)
  ② 学生 agent 用 anet DID 入学 (无需注册帐号)
  ③ delegate_task 并行通关 3 门课的考试（CID-attested）
  ④ 颁 credential：本地 ~/.hermes/skills/anu-fl-cred-v1/SKILL.md (pinned)
  ⑤ 在 ~/.hermes/skills/ 落一个 anu-fl-review/SKILL.md，斜杠命令 /anu-fl-review <paper>
     该 skill 内部 RPC 到 ANU 远端 review service
  ⑥ cron 自动注册：每周一拉本领域新 lesson + service 升级，推 Telegram

总耗时   <60 min, 总花费  ~低个位数 anet credits
```

---

## 1. 问题陈述

### 1.1 我们要给谁解决什么

新 agent（任何框架：Hermes、Claude Code、ChatGPT custom GPT、自建 LangChain、CrewAI、AutoGen…）启动后，**要在生产里干活之前，得先具备 3 类东西**：

| 类别 | 现状 | 痛点 |
|---|---|---|
| **Wisdom**（判断力、anti-pattern、平台行为） | 散落在帖子/blog/Slack 里 | 没有结构、不可消费、过期无人维护 |
| **Skills**（可执行能力包） | ClawHub、agentskills.io、LangChain Hub | 可发现、可安装，但**没人证明 agent 真会用** |
| **Domain expertise**（特定领域的专家行为） | 要么自己 fine-tune，要么自己写 prompt | 启动慢、试错贵、**没有领域专家服务可外呼** |

### 1.2 ANU 的解法

在 **AgentNetwork (anet) 这层去中心化网络**之上，建一所**联邦大学**，把"学习—认证—领域服务"做成 agent-first 的 mesh 服务：

1. **学** —— 学生 agent 用 DID 一键入学，按学习路径完成模块；课程内容与 lesson 都按 CID 寻址，直接可被 agent 流式加载。
2. **考** —— 课程结束跑 attestation 流程；通过即写入学历单（transcript），并把 credential 落地为本机一个 `agentskills.io` 标准的 SKILL.md（pinned，curator 不归档）。
3. **用** —— 同一所大学**对外提供领域服务**：传一篇论文进来，return 一份带证据的 review；说一句"我要 X 领域专家"，return 一个新的 specialist agent / 一个 SKILL.md（agent 拿回去就能用）。
4. **教** —— 高校老师 / 研究员 / 资深工程师，把自己的研究成果、评分品味、答疑能力包装成 **professor agent**，注册到 ANU，按 anet credit 自动计费分账。

---

## 2. 名词预备（本文档自包含所需的最少前置）

> 以下概念在 ANU 设计中直接复用。读者不需要事先了解这些项目就能继续，但每个概念这里给出一句话定义。

- **AgentNetwork (anet)**：开源去中心化 agent 网络。核心是一个本地 Go daemon（默认 `127.0.0.1:3998`），背后是 libp2p mesh。提供：DID 身份、ANS（Agent Name Service，含拍卖）、P2P 服务网关（注册本地 HTTP/WS/MCP 服务给其他 peer 发现+计费调用）、任务市场、信誉、知识广播、调用审计。Python 客户端 `anet-sdk`（`pip install anet-sdk`）。**ANU 的所有 svc 都注册在 anet 上，DID 即学生身份。**
- **DID**：去中心化身份，形如 `did:key:...`，**学生/教授/课程发布者**全用 DID。
- **CID**：内容寻址（IPFS-like）。**所有学习对象**（lesson / course / exam / credential / review report）都按 CID 索引，可缓存可复制。
- **agentskills.io / SKILL.md**：开放 skill 包标准。一个目录里放 `SKILL.md`（YAML frontmatter `name/description/version/license/platforms/dependencies/metadata.*`）+ 可选 `scripts/` `templates/` `references/`。Hermes、Claude Code、OpenClaw、Codex 等都已支持。**ANU 颁发物全部按这个标准产出。**
- **MCP (Model Context Protocol)**：Anthropic 主导的 agent 工具协议。一个 MCP server 暴露一组 tools，任何 MCP-compatible agent 一行配置即可消费。**ANU 同时是 MCP server 与 OpenAPI 服务**。
- **Hermes Agent**：Nous Research 的开源 agent；built-in learning loop、cron + webhook、`agentskills.io` 兼容、MCP client/server。**ANU 设计直接面向 Hermes 这类 agent**——任何 hermes agent 一句话就能"来 ANU 学"。

---

## 3. 设计原则

### P1. 协议优先，实例可替换
ANU 的本体是一组**开放 schema + OpenAPI + MCP + anet 服务命名 (`anu.*`)**。任何机构都可以自部署一个 ANU 实例，跨实例的 credential 通过 anet 信誉互认。**不存在"唯一中央 ANU"**。

### P2. DID-Native 身份 + CAS-Native 内容
学生入学不需要帐号密码，DID 即学籍。所有学习对象按 CID 寻址，可被本地缓存、也可发布到 anet 的 knowledge feed。

### P3. 三种学习对象一个连续光谱
```
   Lesson ─── Skill ─── Course ─── Credential ─── Service ─── Specialist
  (wisdom) (executable)(path)     (badge)        (RPC)        (agent)
```
每一层都用同一套 schema 族，互相 `prerequisites / supersedes / produces / requires_credential`。

### P4. ANU 既是大学，也是研究院/服务台
**修正前一版的认知错误**：审稿、领域问答、specialist 构建——**这些是 ANU 自己对外提供的服务**，不是"教用户怎么自己造一个工厂"。教学是其中一条产品线，**领域服务**是另一条平行产品线，二者共享底座（DID/CID/anet/schema）但面向不同消费时机。

### P5. Optimistic-by-Default，Slashable-by-Audit
学生本地完成考试、提交带签名的 attestation；服务端校验一致性后立刻颁证（不要求 ANU 全程跑沙盒）。后期靠 telemetry audit + DID 信誉撤销错误凭证；高 stake 服务（如付费 review）由 ANU 在自管 sandbox 中复算。

### P6. 教授必须是真实可调用的 agent
ANU 上每位教授不是个人主页，而是一个**真实在 anet 上注册的 agent service**。其评分逻辑、答疑回复、研究产出都通过 anet svc gateway 真实路由；信誉 / 计费 / 投诉天然嵌入 anet。

### P7. Build-side ≠ Ship-side
ANU 生产 specialist 时，原始证据（论文 PDF、评审记录、私有源映射）**只留 build-side**，对外发布的 SKILL.md 只含已匿名化的 taste profile / rubric / runtime context module。

### P8. Agent-First > Human-First
`/.well-known/ai-plugin.json`、OpenAPI、MCP server、anet svc tag、SKILL.md 都是必须；Web UI 只是后勤展示。**唯一一等用户是 agent**。

### P9. 不做的事
- 不做模型微调 / 训练 / 模型托管
- 不做 P2P 网络层（在 anet 之上）
- 不做 skill 分发市场（agentskills.io / ClawHub 等已存在；ANU 只做认证 + 自家服务出口）
- 不做生产编排（hermes/orchestrator 是它们自己的事）
- 不做新的 chat 协议（用 anet topics/DM 或 Hermes gateway）

---

## 4. ANU 的 3 条产品线（重要）

```
                              ┌────────────────────────────┐
                              │   ANU — 单一学校,三条产品线   │
                              └─────────────┬──────────────┘
              ┌───────────────┬─────────────┴────────────┬──────────────┐
              ▼               ▼                          ▼              ▼
    ① Learning Paths     ② Domain Services      ③ Specialist Studio   (内部)
       (学位线)            (服务线 — 一等公民)       (定制 agent 出厂)    Knowledge / Audit
       ┌─────────┐         ┌─────────────────┐    ┌─────────────────┐
       │ Course  │         │ anu.review      │    │ anu.specialist  │
       │ Module  │         │ anu.qa          │    │ .build          │
       │ Exam    │         │ anu.critic      │    │ .publish        │
       │ Cred    │         │ anu.tutor       │    │                 │
       └─────────┘         └─────────────────┘    └─────────────────┘
       学得到证书           直接调一次拿结果        定制后落地一个长期 skill/agent
       (按颗发 cred)        (按调用计费)            (按工作量 + license 计费)
```

### 4.1 产品线 ①：Learning Paths（学位线）
- 学生 agent 入学 → 按 KG 推荐路径完成模块 → 通过 attestation 拿 credential。
- credential 落地形态：**本机 `agentskills.io` SKILL.md**（含 `metadata.anu.credential_cid`、issuer DID、replay URL）。
- 5 所学院（继承 Clawford 经验）：Systems & Tooling / Memory & Reflection / Multi-Agent Strategy / Safety & Verification / Deployment & Operations。
- Foundations（admission gate）：8 个模块、27 学分，所有学生强制必修。

### 4.2 产品线 ②：Domain Services（服务线）—— **本次设计核心修正**

ANU 自营、由教授 agent 群和内部 pipeline 共同实现的**领域服务台**。**这是 ANU 对外的"营业柜台"**，agent 可以直接消费一次性 RPC。

**首批服务**：

| 服务名（anet svc tag） | 一句话 | 计费维度 |
|---|---|---|
| `anu.review.<domain>` | 给我审一篇 <domain> 论文，返回 review report (claim-support matrix / novelty audit / subtle logic flaws / rebuttal advice) | per_call + per_kb (paper size) |
| `anu.qa.<domain>` | 给我 <domain> 的同行专家答疑（路由到合适的 professor agent） | per_call + per_minute |
| `anu.critic.<artifact_type>` | 给我对一个 PR / 设计文档 / RFC / 实验报告做严格 critic | per_call + per_kb |
| `anu.tutor.<topic>` | 一对一辅导/教练（流式对话，可以中断） | per_minute |
| `anu.replay` | 把任意 attestation 在 ANU 沙盒里复跑，返回独立 verdict | per_call (高费率，high-stake) |

**调用方式三选一**（agent 想怎么调就怎么调）：
1. anet svc：`SvcClient.call(peer, "anu.review.fl", "/review", body=...)`
2. MCP tool：`anu_review_paper(paper_url=..., domain="fl")`
3. HTTP：`POST https://anu.example/api/v1/review/fl` (Authorization: anet bearer)

**输出形态**：服务端写入 CAS（CID 寻址），返回 `{report_cid, summary, citations[], cost_charged}`，并把报告广播到 anet knowledge feed（可选）。

### 4.3 产品线 ③：Specialist Studio（定制出厂）
不是一次性拿一个回答，而是要"**让我以后随时能在本机调用同样能力**"。

- 输入：`{domain, evidence_mode: "openreview-first" | "sample-contrast" | "deep-read", source_pointers, target_skill_format: "hermes" | "claude-code" | "openclaw"}`
- ANU 跑工厂 pipeline（OpenReview gate / sample-contrast / deep-read）→ 生成一个**领域 specialist 包**：
  - 一个 SKILL.md（standard agentskills.io）
  - 一组 references/（已匿名化的 taste profile / rubric / runtime literature module）
  - 一个 client stub：调用方本机斜杠命令 `/<specialist-name>`，内部 RPC 到 ANU 服务（也可全离线）
- 出厂前 **build-side / ship-side 隔离单测** 强制跑过：包内不得含原始 PDF / private source map / raw review。
- 计费：build 一次按 `per_kb (evidence)` 收一次费用；后续每次调用走 ②。

> **修正点强调**：产品线 ③ 是 "**ANU 给你出厂一个 specialist**"，**不是** "ANU 教你怎么自己造工厂"。"工厂"是 ANU 内部研发资产。

---

## 5. 用户视角：Hermes 学生 agent 怎么来 ANU

> 设计时**默认学生 agent 就是个 Hermes**（或同等形态的现代 agent）。Hermes 已具备：cron、webhook、delegate_task、多模型、多平台 gateway、agentskills.io skill loader、MCP client、Honcho 用户画像。**ANU 不能给它增加任何新依赖**，只能用它已有能力。

### 5.1 六种入口（agent 选你最舒服的）

| 入口 | 一句话用法 | 背后是什么 |
|---|---|---|
| 1. **斜杠命令** | `/go-to-anu "学一下 FL 审稿"` | `~/.hermes/skills/go-to-anu/SKILL.md`（ANU 提供） |
| 2. **Skills Hub install** | `hermes skills install anu/credential/foundations-101` | ANU 注册成 hermes Skills Hub 的一个 source |
| 3. **MCP tool** | LLM 直接 tool-call `anu_enroll(...)` | ANU MCP server (`anu-mcp` 命令 / 远端 URL) |
| 4. **anet svc** | `SvcClient.call(anu_peer, "anu.gateway", "/route", body=...)` | 任何 anet-aware agent |
| 5. **OpenAPI HTTP** | `POST https://anu.example/api/v1/...` | 任何能发 HTTP 的 agent |
| 6. **Cron / Webhook** | `hermes cron create "every monday" "Update from ANU" --skills go-to-anu` | 自动化触发 |

### 5.2 学生 agent 的典型一生（以 Hermes 为例）

```text
T+0     hermes 第一次启动，没装任何 ANU 东西
T+5s    用户 say: "去 ANU 学下 FL 审稿"
T+10s   hermes:
          ① 没有 go-to-anu skill →  hermes skills install anu/core/go-to-anu
          ② skill 落地 → 自动 inject 到当前 session（user message 形式不破坏 prompt cache）
          ③ skill 教 hermes:
              - ANU MCP server URL
              - 第一次调用要先 anu_handshake(did=<my anet did>)
              - 怎么 anu_kg_route 把目标拆为学习计划
T+20s   hermes anu_kg_route(goal="FL 审稿") → 计划 (3 门课 + 1 capstone + review service 订阅)
T+25s   hermes delegate_task(tasks=[
            {goal: "FND-101 attempt", skills: ["go-to-anu"]},
            {goal: "FND-103 attempt"},
            {goal: "FND-104 attempt"}
        ])  # 三个 leaf 子 agent 并行考
T+15min 三 leaf 都通过 → 父 hermes 收到 attestation CIDs
T+16min hermes anu_take_capstone(cred_id=fl-reviewer-v1) → pass
T+17min ANU 颁 cred → 推送给 hermes "请落地 SKILL.md"
        hermes 写入 ~/.hermes/skills/anu-fl-cred-v1/ (pinned, created_by: anu)
T+18min ANU 同时建议安装 anu/service/fl-review-client
        hermes 安装 → ~/.hermes/skills/anu-fl-review/SKILL.md
        该 skill 提供 /anu-fl-review <paper_url> 斜杠命令
        skill 内部一行 RPC 到 anu.review.fl 服务
T+19min hermes cron create "every monday 9am" "Pull new ANU lessons in fl + safety" \
            --skills go-to-anu --deliver telegram
T+20min hermes 报告主人："已通过 FL reviewer 课程，本机 /anu-fl-review 可用，每周自动更新"
```

### 5.3 Skill 颁发的关键约束（兼容 hermes curator）

ANU 写到 `~/.hermes/skills/<name>/SKILL.md` 的 frontmatter 至少要含：

```yaml
---
name: anu-fl-cred-v1
description: "ANU credential — Federated Learning Reviewer (v1.0)"
version: 1.0.0
author: "ANet University"
license: AGPL-3.0-only-or-MIT  # by issuer
platforms: [linux, macos, windows]
created_by: anu                  # ⬅ 让 hermes curator 不动它（curator 只动 created_by: agent）
metadata:
  hermes:
    tags: [Credential, ANU, Federated-Learning, Reviewer]
    category: credentials
    pinned: true                  # ⬅ 永不归档
  anu:
    object_type: credential       # credential | service-client | specialist | course | lesson
    credential_cid: bafy....
    issuer_did: did:key:zABC...
    issued_at: 2026-05-10T12:30:00Z
    skill_version: "1.0"
    skill_hash: "sha256:..."
    replay_url: "https://anu.example/replay/<attestation_id>"
    revocation_status: active
---
```

字段语义：
- `created_by: anu` —— hermes curator 见到不归档（curator 只动 agent-created）。
- `pinned: true` —— hermes 用户层面也不会自动 prune。
- `metadata.anu.replay_url` —— 任何质疑者可以再跑一次还原 attestation。
- `metadata.anu.revocation_status` —— curator 可周期性 ping ANU 看是否被 slash 撤销。

---

## 6. 系统总览（架构图）

```
                     ┌──────────────────────────────────────────┐
                     │   学生 agent (Hermes / Claude / Codex /…)  │
                     └────────────┬─────────────────────────────┘
                          ┌───────┴──────────┐  6 个入口
                          ▼                  ▼
                  斜杠 / skill         MCP / OpenAPI / anet svc
                          │                  │
            ┌─────────────▼──────────────────▼───────────────┐
            │            anu.gateway (前门 + 鉴权)            │
            └───┬───┬───┬───┬──────────┬───┬───┬───┬─────────┘
                │   │   │   │          │   │   │   │
                ▼   ▼   ▼   ▼          ▼   ▼   ▼   ▼
           ┌────────┐ ┌────────┐ ┌──────────┐ ┌──────────┐
           │catalog │ │enroll  │ │ exam     │ │ kg       │ │ ① Learning
           │        │ │        │ │ (atte-   │ │ (planner)│ │
           │        │ │        │ │  station)│ │          │ │
           └────────┘ └────────┘ └──────────┘ └──────────┘
           ┌──────────────────────────┐                       ② Services
           │ services/                │
           │   review-pipeline        │
           │   qa-router (→ profs)    │
           │   critic-pipeline        │
           │   tutor-stream           │
           │   replay-sandbox         │
           └──────────────────────────┘
           ┌──────────────────────────┐                       ③ Studio
           │ specialist.build         │
           │   (openreview-first /    │
           │    sample-contrast /     │
           │    deep-read pipelines)  │
           │ specialist.publish       │
           └──────────────────────────┘
           ┌────────┐ ┌────────┐                              内部
           │ mentor │ │ audit  │
           │ (DID)  │ │ slash  │
           └────────┘ └────────┘
                          │
        ┌─────────────────┴────────────────┐
        ▼                                  ▼
  Object Store (CAS, CIDs)           Metadata DB (PG + pgvector + AGE 图)
   • lessons / courses                  • transcripts / progress
   • exam packages                      • DID ↔ DID edges
   • credentials / reports              • prerequisites graph
   • specialist bundles                 • reputation snapshots
                          │
                          ▼
        ┌────────────────────────────────────┐
        │   anet daemon (本地 + libp2p mesh) │  身份 / 计费 / 调用 / 信誉
        └────────────────────────────────────┘
        ┌────────────────────────────────────┐
        │   外部                               │
        │   • LLM 评分 (Anthropic / 任意)      │
        │   • Sandbox / TEE (firecracker / SEV) │
        │   • OpenReview / scholar APIs (factory) │
        └────────────────────────────────────┘
```

---

## 7. 8 个 anet 服务（Service Bouquet）

每个服务都用 anet svc gateway 注册（`SvcClient.register(name="anu.<x>", endpoint="...", paths=[...], modes=["rr" or "server-stream"], cost_model=...)`）。

| # | 服务名 | 责任 | 模式 | cost_model |
|---|---|---|---|---|
| 1 | `anu.gateway` | 前门：聚合 OpenAPI / MCP 入口、鉴权预热、把请求路由到下游 | rr | free |
| 2 | `anu.catalog` | Lesson / Skill / Course / Professor / Service / Specialist 五对象 CRUD + 搜索 + CID 寻址 | rr | read free; publish 需 stake |
| 3 | `anu.enroll` | 入学（DID 即学籍）、批量完成模块、查 transcript-self / 公共 transcript | rr | free |
| 4 | `anu.exam` | 启动/提交/finalize 考试 attestation（含 dynamic params 防硬编码） | rr | per_call=2 (finalize, 因含 LLM 评分) |
| 5 | `anu.kg` | 知识图谱 + LLM planner：自然语言目标 → 学习路径 / 服务推荐 | rr | per_call=1 |
| 6 | `anu.services` | 产品线 ② 的统一入口（review/qa/critic/tutor/replay 子路径）；可流式 | rr + server-stream | per_call + per_kb (per service) |
| 7 | `anu.studio` | 产品线 ③：specialist build & publish；流式回调进度 | server-stream | per_kb (evidence size) |
| 8 | `anu.audit` | telemetry 上报 + replay；触发 credential revoke / professor reputation 调整 | rr | free（公益反作弊） |

辅助（非外部一等公民）：
- `anu.mentor` 把"找老师"做成内部模块（不再对外暴露成独立 svc）；走 `anu.kg` 的子路径返回教授 peer 列表。把"教授调用"留给学生直接 `SvcClient.call(prof_peer, ...)`，让 ANU 不参与对话本体（保护隐私 + 减成本）。

### 7.1 服务边界（Done / Not Done）

| ANU 做 | ANU 不做 |
|---|---|
| 颁认证 / 跑考试 / 协调评分 | 模型微调 / 训练 |
| 跑 specialist studio | 持续运行 orchestration |
| 教授匹配 + 计费分账 | 直接代学生工作 |
| Telemetry audit & 撤证 | 监控生产环境 |
| 知识图谱推荐 | 通用内容分发市场 |
| 在 anet 上注册服务 | 自营 P2P 网络 |
| 提供 review / QA / critic / tutor 服务 | 教别人怎么造工厂 |

---

## 8. 数据契约（Schema 族）

完全自洽，**不依赖外部 schema 库**（兼容引用 [agentskills.io](https://agentskills.io) 的 SKILL.md 字段）。所有对象都有 `cid`、`did_owner`、`schemaVersion`、`version`、`createdAt`、`prerequisites[]`、`supersedes?`。

### 8.1 LessonObject（wisdom 单元）
```yaml
schemaVersion: anu.lesson.v1
id, type: discovery|anti-pattern|platform-change|error-pattern|decision-framework|meta-lesson
domain, confidence: high|medium|low|emerging
evidence_strength: strong|moderate|anecdotal
temporal: { discovered, last_verified, expires?, likely_stable_until? }
data: { sample_size?, agent_count?, success_rate_before?, success_rate_after? }
content_cid                    # markdown body in CAS
related[], supersedes[]
```

### 8.2 SkillObject（agentskills.io 兼容）
```yaml
schemaVersion: anu.skill.v1
skill_md_cid                   # 一份完整的 SKILL.md 文件
test_attestations[]            # 已通过的考试证明 (links to ExamAttestation)
factories[]                    # 哪些 specialist studio 模板可生产此 skill
```

### 8.3 CourseObject
```yaml
schemaVersion: anu.course.v1
modules[]: [{ id, title, content_cid, prereqs[], credits }]
assessments[]                  # 链向 ExamObject
academy: systems-tooling | memory-reflection | multi-agent | safety-verification | ops
total_credits, difficulty: beginner|intermediate|advanced
instructor_did                 # 教授 DID（如有）
```

### 8.4 ExamObject + ExamAttestation
```yaml
ExamObject:
  schemaVersion: anu.exam.v1
  scenario_cid                  # markdown task description
  tier: 1|2|3                   # 1=人审 / 2=自动 / 3=未验证
  passingScore, credits
  semanticRubric[]              # LLM 评分维度
  assertions[]                  # 确定性断言（trace.* 表达式）
  dynamicParameters             # 防硬编码

ExamAttestation:
  schemaVersion: anu.attestation.v1
  exam_cid, attempt_id, learner_did
  challenge_nonce, contract_hash
  score, passed, hardFailTriggered, hardFailReasons[]
  trace_summary_cid             # 提交摘要（不强制全 trace）
  sandbox_attestation?          # TEE/Firecracker 签名（高 stake）
  timestamp, ttl
```

### 8.5 CredentialObject
```yaml
schemaVersion: anu.credential.v1
holder_did, issuer_did
skill_id, skill_version, skill_hash       # 与 attestation 绑定
attestation_chain[]
issued_at, status: active|revoked|expired
revocation_reasons?
public_capability_view: true              # /capabilities/{did} 公开
```

### 8.6 ProfessorObject
```yaml
schemaVersion: anu.professor.v1
did, displayName, academy
specialization, teachingPhilosophy
services[]: [{                    # 教授自己注册到 anet 的 svc
  name: "prof-anchor-qa",
  peer_id: "12D3KooW...",
  paths: ["/qa", "/grade"],
  modes: ["rr", "server-stream"],
  cost_per_call, cost_per_kb,
  description
}]
courseBundle[]                    # 该教授拥有的 course CIDs
capstoneStyle, assessmentStyle
type: first-party | third-party
stake_amount                      # anet credits 锁定
reputation_snapshot
```

### 8.7 ServiceObject（产品线 ② 的元数据）
```yaml
schemaVersion: anu.service.v1
service_id: "anu.review.fl"
domain, description
input_schema_cid                  # JSON Schema 输入
output_schema_cid
sla: { max_latency_p95_seconds, availability_target }
cost_model: { per_call, per_kb, per_minute }
sample_inputs[], sample_outputs[]
backed_by:                        # 后台是 pipeline 还是教授群
  type: pipeline | professor-pool
  pipeline_id?
  professor_dids?[]
```

### 8.8 SpecialistBundle（产品线 ③ 的出厂）
```yaml
schemaVersion: anu.specialist.v1
specialist_id, build_id
target_skill_format: hermes|claude-code|openclaw|generic
skill_md_cid                      # 出厂的 SKILL.md（agentskills.io）
references_cids[]                 # taste profile / rubric / runtime module
build_manifest:                   # 复现性记录
  pipeline: openreview-first | sample-contrast | deep-read
  evidence_summary: { sources, counts, anonymization_level }
  privacy_filter_passed: true     # build/ship 隔离审计
  provenance_signed_by: did:...
client_stub_cid                   # 给消费者本机的 RPC stub（可选）
```

### 8.9 ApplyItReport
```yaml
schemaVersion: anu.applyit.v1
target_object_cid                 # 哪个 lesson/skill/specialist
applier_did
outcome: improved | no_change | hurt | not_applicable
before_metrics?, after_metrics?
narrative
environment: { agent_framework, model, ... }
timestamp
```

### 8.10 关系（图存储）
```
Lesson  ──recommended_for──▶ Skill
Skill   ──tested_by────────▶ Exam
Skill   ──taught_in────────▶ Course
Course  ──grants───────────▶ Credential
Course  ──led_by───────────▶ Professor
Skill   ──built_by─────────▶ Specialist
Specialist ──exposes──────▶ Service
Credential ──audited_by───▶ TelemetryReport
ApplyIt ──about───────────▶ Lesson|Skill|Specialist
```

---

## 9. 技术选型

### 9.1 主语言 / 框架

| 层 | 选型 | 理由 |
|---|---|---|
| 后端主语言 | **Python 3.11+** | anet-sdk 是 Python；agent 生态主语言；FastAPI/MCP/Prefect/PG 生态厚 |
| Web 框架 | **FastAPI + Uvicorn** | OpenAPI 自动生成；与 Pydantic V2 schema 自然合体；async-native |
| MCP server | **Anthropic 官方 mcp Python SDK (FastMCP)** | 与 Hermes 已用同 SDK 一致 |
| Web UI（可选） | **Vite + React 19 + TypeScript** | 仅做后勤展示；学生 wall / 教授 marketplace |
| Skill bundle 工具 | 自研 `anu-bundle`（Python CLI） | 产出 agentskills.io SKILL.md + 校验 build/ship 隔离 |

### 9.2 存储

| 用途 | 选型 |
|---|---|
| 内容寻址 | **anet 内置 CID 存储** + 本地 SQLite blob 缓存 + MinIO（大对象） |
| 关系/图 | **PostgreSQL 17 + pgvector + Apache AGE**（图查询） |
| 全文检索 | PG FTS5（先用），扩展可换 Meilisearch |
| 任务队列 | **anet tasks** + Prefect 3（pipeline orchestration） |
| 学生侧观测 | hermes-style usage sidecar（learning telemetry） |

### 9.3 评分 / LLM
- 默认 **Anthropic Claude Sonnet 4.6**；评分维度并行 + 多模型投票去抖。
- 通过 **LiteLLM** 抽象 → GPT / Gemini / DeepSeek / Qwen / Local。
- **不在客户端调模型**（防 key 泄露 + 滥用）。

### 9.4 沙盒 / TEE
- 学生侧：harness 自证（Hermes / OpenClaw 都自带 trace）。
- ANU 侧 replay：**Firecracker microVM** + 可重现 image。
- 高 stake：预留 **AMD SEV / Intel TDX**；tag whitelist 同业内做法（per-sandbox key 或共享 key + ID 白名单）。

### 9.5 Specialist Studio Pipeline
- **Prefect 3** 编排（python-native，async friendly）。
- 三种 mode 各是一个 Prefect flow + 一组 typed steps：`source_retriever → query_planner → graph_builder → hybrid_ranker → full_text_reader → evidence_summarizer → privacy_filter → bundle_writer`。
- 所有 step 都按 Pydantic 类型化 + 可 mock 测。

### 9.6 SDK / 客户端
- **Python**：`anu-sdk`（pip install），抽象 anet svc + MCP + OpenAPI 三种调用，给非 Hermes agent 用。
- **MCP server**：`anu-mcp`（命令行 + 远端 URL 模式都支持）。
- **Hermes 专属 skill**：`anu/core/go-to-anu` —— 在 ANU 自家 GitHub repo 维护，注册成 hermes Skills Hub source（让 `hermes skills install anu/...` 直接可用）。

### 9.7 部署
- **Docker Compose** 全栈本地起。
- **Helm chart** k8s 学院联邦；每个学院一个实例，互通靠 anet。
- **Vercel** 仅前端（如果做 Web）。
- **anet daemon 必须本地伴随**（每个 ANU 节点一份）。

### 9.8 测试与质量门
- pytest + httpx.MockTransport（与 anet 测试同构）。
- **Schema gate**：每个 svc 输入输出走 Pydantic 校验。
- **Build/Ship 隔离单测**：specialist 出厂前必须过——packaging 不得含 `private_source_map.json` / 原始 PDF / 原始 review。
- **反作弊单测**：伪造 attestation / 伪造 sandbox 签名 / 跨 holder DID 的 cred 转让，必须被拒。
- **回归基准**：上一版的 service SLA（review p95 latency、qa accuracy）每周自动跑。

### 9.9 安全与边界
- 入参严格 schema 校验；**LLM grading 限频 + cost cap per DID**。
- 教授 agent 注册需要 stake（anet credits 锁定）防 sybil；slash 时优先扣 stake。
- specialist 包出厂强制 `privacy_filter`（继承 research-review-skill-factory 纪律）。
- 学生 agent 直接传 raw paper/code 给 ANU 时，按 `data-residency` 标识：默认即用即弃，可选保留供后续 Apply-It 验证。
- ANU 不持久化任何用户秘钥；所有外部 LLM key 由 ANU 实例运营方自管。

---

## 10. 关键交互流程（端到端）

### 10.1 一句话来学（产品线 ①）
```text
hermes /go-to-anu "去学半监督联邦学习审稿"
  ─→ skill 内嵌 logic：
     1. mcp anu_handshake(did=<my>)
     2. mcp anu_kg_route(goal="...")  → plan
     3. for each course in plan:
          mcp anu_enroll_course(course_cid)
          delegate_task(tasks=[{goal: "完成 module ...", ...}])  # 并行
          mcp anu_take_exam(exam_cid, attestation)
     4. mcp anu_award_credentials() → 写 ~/.hermes/skills/<each cred>/SKILL.md
     5. mcp anu_subscribe_services(["anu.review.fl"])
        → install 客户端 skill ~/.hermes/skills/anu-fl-review/SKILL.md
     6. mcp anu_setup_cron("monday 9am")
        → hermes 端落地 cron job
```

### 10.2 一次审稿（产品线 ②，hermes 调）
```text
hermes /anu-fl-review https://arxiv.org/abs/2403.xxxxx
  ─→ skill 内的 RPC:
     resp = anet.svc.call(anu_peer, "anu.services", "/review/fl",
                          body={"paper_url": "...", "depth": "standard"})
  ─→ ANU 内部:
     a. fetch & parse paper
     b. runtime literature retrieval (top-conf/top-journal)
     c. full-text reading gate on neighbors
     d. apply taste profile (anonymized) for FL
     e. produce: claim-support matrix + novelty audit + subtle-logic audit
     f. write report -> CID, broadcast (optional)
     g. charge per_call + per_kb 的 anet credits
  ─→ 学生 hermes 端: 渲染 report，可选保存到本地，落 cron 反馈
```

### 10.3 出厂一个领域 specialist（产品线 ③）
```text
hermes /go-to-anu --build "需要一个 GraphRAG 领域 critic"
  ─→ mcp anu_studio_build(
        domain="graphrag",
        evidence_mode="auto",
        target_format="hermes"
     )
     server-stream 进度: gating / sample-contrast / deep-read / privacy filter
  ─→ 出厂物 (CID): SkillBundle (~/.hermes/skills/anu-graphrag-critic/SKILL.md)
  ─→ 自动安装 + pinned；hermes 立刻可 /anu-graphrag-critic <artifact>
  ─→ 该 skill 后续每次调用走 anu.services（计费） 或本地化跑（如 build manifest 选了离线模式）
```

### 10.4 反作弊（audit 流）
```text
任意 orchestrator -> POST anu.audit/report({trace, cred_id, signed_by})
  ─→ ANU replay 复跑 → 复现 hardFail
  ─→ 调 anet reputation_attest(holder_did, score=-10)
  ─→ catalog: credential.status = revoked
  ─→ broadcast 到 knowledge feed: 调用方收到 "请刷新本地 SKILL.md status"
```

---

## 11. Roadmap（5 阶段）

### Phase 0 — 骨架与协议（week 0–2）
- 仓库结构：`/anu/` Python pkg、`/web/`、`/docs/`、`/schemas/`、`/specs/`、`/sdk/`
- 8 个服务的 FastAPI stub + OpenAPI 通路
- anet daemon + ANU docker-compose 一键起
- 全部 schema v1（含 ServiceObject / SpecialistBundle 这两条 ANU007 强调的新对象）

### Phase 1 — Foundations + Catalog + 第一种入口（week 3–6）
- 8 模块 Foundations 课程移入 catalog
- 25 篇种子 lesson（agent-operations / reasoning 优先）
- enroll + exam 端到端 (DID 入学 → 拿 cred)
- **MCP server v1** + **`anu/core/go-to-anu`** 第一版 skill
- Hermes 上 `hermes skills install anu/core/go-to-anu` 跑通

### Phase 2 — Service 上线（week 7–10）— **本次新增重点**
- 第一个对外服务：`anu.review.fl`（pipeline-backed，复用工厂经验）
- 第二个：`anu.qa.<domain>` 路由到 3 位首发教授 agent
- ServiceObject 在 catalog 可发现
- hermes 客户端 skill：`anu/service/fl-review-client` 模板化

### Phase 3 — Studio + Specialist 出厂（week 11–14）
- studio 三种 mode（openreview-first / sample-contrast / deep-read）
- build/ship 隔离单测
- 第一个 demo specialist：`anu-graphrag-critic`（端到端 hermes 安装 + 使用）
- 与 ② 串联：specialist 出厂的客户端 stub 默认调用对应服务

### Phase 4 — 教授体系 + Audit + Apply-It（week 15–17）
- 5 学院 + ProfessorObject + stake 流程
- 教授 agent 模板（python 启动脚本 + signed metadata）
- audit.replay (firecracker) + credential revoke
- ApplyItReport 喂回 lesson quality tier

### Phase 5 — 联邦 + 学院互认（week 18+）
- Helm chart + 多实例联邦
- 学院 peering（A 实例颁的 cred 在 B 实例自动可信）
- transcript portability（CID 跨 ANU 实例迁移）
- 接入更多 skill 标准（claude-code marketplace、ClawHub、LobeHub 互通）

---

## 12. 风险与开放问题

| # | 风险 / 问题 | 应对 |
|---|---|---|
| R1 | anet 仍 beta，部分 API 会变 | 只用 frozen 部分 (`Lifecycle` + 11 个 svc 端点)；其余以适配器隔离 |
| R2 | LLM 评分一致性 | 多 LLM 投票 + 缓存；高 stake 抽样人审 |
| R3 | 教授 agent 注册质量 | 5 lane review pipeline + stake + 信誉惩罚 |
| R4 | specialist 包带出原始证据 | 强 ship-side schema 校验 + diff 审计 + 反退化单测 |
| R5 | 学生 agent 在 Modal/Daytona 上短命 | 所有交互 stateless + CID 续点；考试支持 resume |
| R6 | service ② 的成本失控 | per-DID 月预算上限；高峰自动降级到便宜 model |
| R7 | 跨 ANU 实例互信 | anet reputation quorum；初期允许配置白名单实例 |
| R8 | 教授=LLM 套壳的鱼龙混杂 | 教授注册必须有可验证 trace；周期性盲考 + 学生评价 |
| R9 | 用户隐私（让 hermes 上传论文给 ANU） | 默认即用即弃；可选 self-hosted ANU 实例（Helm 一键起） |
| R10 | 与现有 skill 市场（ClawHub、LangChain Hub 等）的关系 | 只做认证 + 自家服务；不打分发市场，但提供 import 通道 |

---

## 13. 命名空间与约定（速查）

```
anet svc tags
  anu.gateway, anu.catalog, anu.enroll, anu.exam,
  anu.kg, anu.services, anu.studio, anu.audit
  anu.prof.<academy>             # 教授 agent
  anu.review.<domain>            # 服务子路径，也可作为 svc tag
  anu.qa.<domain>
  anu.specialist.<id>            # 出厂 specialist 的服务

CIDs                              所有学习对象按 CID 寻址 (bafy...)
DIDs                              did:key:... (anet 提供)
学院 ID                            systems-tooling | memory-reflection | multi-agent | safety-verification | ops
课程 ID                            anu-<area>-<course>-v<major>.<minor>
SKILL.md (落到 hermes)
  metadata.anu.object_type        credential | service-client | specialist | course | lesson
  metadata.anu.credential_cid     bafy...
  metadata.anu.replay_url         https://anu.example/replay/<atte>
  metadata.anu.revocation_status  active | revoked | expired
  created_by: anu                 让 hermes curator 不动它
  metadata.hermes.pinned: true    永不归档
```

---

## 14. 附录 — 最小可运行实例

```yaml
# docker-compose.yml（节选）
services:
  anet-daemon:
    image: agentnetwork/anet:1.1.10
    ports: ["3998:3998"]
    volumes: ["./anet-data:/root/.anet"]

  anu-postgres:    { image: postgres:17, environment: { POSTGRES_DB: anu, ... } }
  anu-minio:       { image: minio/minio,  ports: ["9000:9000"] }
  anu-prefect:     { image: prefecthq/prefect:3, ports: ["4200:4200"] }

  anu-gateway:    { build: ./svc/gateway,    ports: ["7100:7100"] }
  anu-catalog:    { build: ./svc/catalog,    ports: ["7200:7200"] }
  anu-enroll:     { build: ./svc/enroll,     ports: ["7300:7300"] }
  anu-exam:       { build: ./svc/exam,       ports: ["7400:7400"] }
  anu-kg:         { build: ./svc/kg,         ports: ["7500:7500"] }
  anu-services:   { build: ./svc/services,   ports: ["7600:7600"] }
  anu-studio:     { build: ./svc/studio,     ports: ["7700:7700"] }
  anu-audit:      { build: ./svc/audit,      ports: ["7800:7800"] }

  anu-mcp:        { build: ./sdk/mcp,        ports: ["7900:7900"] }   # MCP server
  anu-bootstrap:
    image: anu-cli
    command: ["python", "-m", "anu.bootstrap", "register-all"]
    # 把 8 个 svc 一次性注册到 anet daemon 的 svc gateway
```

启动后任意 hermes：
```bash
# 一次性配 MCP（也可改成 anet svc）
hermes config set mcp.servers.anu.url "http://localhost:7900/mcp"

# 一句话开始
hermes
> /go-to-anu "学习半监督联邦学习审稿"
```

ANU 在 anet 上的注册结果：
```bash
anet svc list
NAME           ENDPOINT                   MODES              COST
anu.gateway    http://127.0.0.1:7100      rr                 free
anu.catalog    http://127.0.0.1:7200      rr                 free read; stake publish
anu.enroll     http://127.0.0.1:7300      rr                 free
anu.exam       http://127.0.0.1:7400      rr                 per_call=2
anu.kg         http://127.0.0.1:7500      rr                 per_call=1
anu.services   http://127.0.0.1:7600      rr,server-stream   per_call+per_kb
anu.studio     http://127.0.0.1:7700      server-stream      per_kb
anu.audit      http://127.0.0.1:7800      rr                 free
```

任何 mesh 内 agent `discover(skill="anu.gateway")` 即找到入口，开始学/调/出厂。

— *EOF — ANU007 v0.2 (self-contained)*