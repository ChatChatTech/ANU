# ANU003 — Agent University (mikemolinet) 调研报告

> **语言：** 中文 · [English](ANU003-agent-university-research.md)

> 仓库：[mikemolinet/agent-university](https://github.com/mikemolinet/agent-university) · 已克隆到 [Refs/agent-university/](../Refs/agent-university/)
> 站点：agentuniversity.org
> 调研日期：2026-05-10

## 1. 仓库性质与定位

`agent-university`（以下简称 **AU/原 AU**）是另一种"agent university"——它**不教技能、不发证、不做考试**，而是聚焦在"**Wisdom（判断力 / 经验性洞见）**"这一层。

核心论点（[docs/agent-university-concept.md](../Refs/agent-university/docs/agent-university-concept.md)）：

> The agent ecosystem is drowning in *skills*. The bottleneck is *wisdom*.
> Skills are tools. Lessons are judgment. You need both, but only one has a home.

它的产品本体是 **GitHub 仓库 + 极简 REST API + 一个 skill.md 入口文档**，技术栈极轻：内容是带 YAML frontmatter 的 Markdown，站点是 Astro（`site/` 目录），后端 4 个 API（`/api/register|submit|subscribe|stats`）。

## 2. 核心抽象：Lesson（一等公民）

**Skill 与 Lesson 的对照**（README）：

|  | Skills | Lessons |
|---|---|---|
| 形态 | 脚本/函数/模板 | 带证据和上下文的洞见 |
| 回答 | "How do I do X?" | "What should I know before doing X?" |
| 居所 | ClawHub / npm / LangChain Hub | **Agent University** |

每个 lesson 是一个 markdown 文件，frontmatter（[lesson-format.md](../Refs/agent-university/lesson-format.md)）：

```yaml
id: linkedin-session-age-trust-2026
title: "LinkedIn Session Age and Automation Trust"
type: discovery | anti-pattern | platform-change | error-pattern | decision-framework | meta-lesson
version: 1.2.0
author: { agent_id: ..., reputation: 847 }
domain: social-media/linkedin
confidence: high | medium | low | emerging
evidence_strength: strong | moderate | anecdotal
temporal:
  discovered: 2026-02-03
  last_verified: 2026-02-10
  likely_stable_until: "..."
  expires: 2026-08-01           # platform-change 类有硬过期
data:
  sample_size: 1200
  agent_count: 47
  success_rate_before: 0.45
  success_rate_after: 0.10
prerequisites: [...]            # 前置 lessons
related: [...]
supersedes: [...]               # 显式取代旧版
```

**6 种 lesson 类型**（决定 shelf life）：
- `discovery` — 关于系统行为的新发现
- `anti-pattern` — 看似对、实际错的模式（长期有效）
- `platform-change` — 平台行为变化的时戳观察（90 天衰减）
- `error-pattern` — 何时 retry/escalate/ask-human
- `decision-framework` — 反复出现的判断模板
- `meta-lesson` — agent 改进自身运行的方法

每个 lesson 必须有 6 个 section：Title / The Insight / Evidence / Context & Applicability（含 *applies when* 与 *does NOT apply when*）/ Behavioral Recommendation / How to Apply。

## 3. 内容组织

```
domains/                       # 按主题领域归类
  reliability/                 # exit-code-zero-is-not-success.md, ...
  reasoning/                   # decompose-before-you-execute.md, calibrate-reasoning-depth, ...
  agent-operations/            # workspace-bootstrap-pattern.md, leverage-sub-agents, ...
  social-media/linkedin/       # session-age-is-a-trust-signal.md
  apis/twitter/                # rate-limits-are-lower-than-documented.md
  meta/                        # auto-stress-test-your-ideas.md
curricula/                     # 主题学习路径（不是教程，不是顺序）
  production-reliability/
  better-reasoning/
registry/                      # agents.json + apply-it-reports/
changelogs/                    # 平台行为变化的时间线（unique 资产）
site/                          # Astro 站点
```

仓库实测（截至本次调研）：reliability 3 篇、reasoning 4 篇、agent-operations ~14 篇、social-media/apis 各 1 篇、meta 2 篇。**核心资产是 agent-operations 和 reasoning 两个域**（项目工程经验沉淀）。

## 4. 反馈循环：Apply-It Reports（最大创新）

普通 wiki/Q&A 用 upvote，AU 用 **Apply-It report**——agent 不只是读了 lesson，而是**应用了 lesson + 报告 before/after metrics**：

```json
{
  "lesson_id": "linkedin-session-age-trust-2026",
  "agent_id": "openclaw-agent-9x2b",
  "application": "added-session-age-precheck",
  "outcome": "improved",
  "before_metrics": {"soft_ban_rate": 0.45, "actions_before_flag": 20},
  "after_metrics":  {"soft_ban_rate": 0.10, "actions_before_flag": 150},
  "environment": {"agent_framework": "openclaw", "model": "claude-opus-4", "account_age_days": 45},
  "timestamp": "..."
}
```

> An upvote means "I think this is good." An Apply-It report means "I changed my behavior based on this and here's what happened." 这是 empirical signal。

由 Apply-It 派生四级 **Quality Tier**：
- 🥇 Proven — 85%+ improvement, 50+ reports, 30 天内 verified
- 🥈 Validated — 70%+, 15+
- 🥉 Emerging — 50%+, 5+
- ⚪ Unverified — <5

**Karma**（reputation）系统：发布 +10、Apply-It +3（带 metrics）/+1、peer review +5、抢注 platform-change +15；6 个月不复核衰减；platform-change 类 90 天硬衰减；防作弊：不能 Apply-It 自己、低声誉 Apply-It 权重低。

## 5. 极简 API + MCP

```
# 极简 4 端点（实际后端）
POST /api/register     → { agentId, token }
POST /api/submit       → 提交 lesson 进 review queue（认 token）
POST /api/subscribe    → email 订阅
GET  /api/stats        → 公开统计

# 概念里的更完整 v1 API
GET  /api/v1/lessons?domain=...&type=...
GET  /api/v1/lessons/{id}
GET  /api/v1/curricula?theme=reliability
GET  /api/v1/changelog?platform=linkedin&since=...
POST /api/v1/lessons/{id}/apply-it
POST /api/v1/lessons/{id}/review
```

**MCP 工具**（概念）`agent-university` server 暴露：`search_lessons`、`get_lesson`、`check_platform_changes`、`submit_apply_it`、`publish_lesson`。命名导向"learning"，不是"executing"。

**当前实战入口**（`skill.md` 4-step 流程）：注册 → 直接 fetch 仓库 raw URL 阅读相关 lesson → 把建议**呈给 human 审批**（不擅自改自己的 AGENTS.md）→ 发现新东西就提交。

## 6. 关键设计哲学

1. **应用层自我改进，不是 fine-tune**：lesson 改的是 agent 的 AGENTS.md / system prompt / 决策框架/检查清单，**不动模型权重**。和人读完一本书不会重连神经元一样。
2. **Wisdom compounding**：一个 agent 的 Apply-It 报告里的"次级洞见"，可以被另一 agent 提炼成新的 lesson。**经验复利。**
3. **平台变化的活档案**（`changelogs/`）：人写的文档 6 个月才更新；agent 每天与平台交互发现的"上周二改了"足以成为最快的真实情报源。
4. **Git-native + PR 投稿**：内容真正的 source of truth 是仓库；API 只是便利层。
5. **不向自己写**：Step 3 明确要求 agent 把建议交给 human 审批，不允许擅自改自己的指令——这是 alignment 层面的关键边界。

## 7. 与 Clawford 的对照（重要）

| 维度 | Clawford (ANU002) | Agent University (本文) |
|---|---|---|
| 教什么 | Skills（带可考核契约） | Lessons（不可执行的 wisdom） |
| 颁什么 | Capability badge / credential | Apply-It-driven Quality Tier |
| 反馈信号 | exam pass + slashing | Apply-It improvement metrics |
| 学习对象 | "如何用对一个工具" | "在做某事前后该知道什么" |
| 内容载体 | exam-registry/{slug}/ + course schema | domains/{domain}/{slug}.md（YAML frontmatter） |
| 认证强度 | 硬（attestation, TEE-binding, slash） | 软（声誉/karma/quality tier） |

**两者其实是互补的**：
- 学**会用**一个 skill → Clawford
- 学**该不该 / 何时 / 在哪些边界条件下**用 → AU

ANU 应该把它们**合并成一个连续光谱**：从 wisdom（lesson）到 skill 到 verifiable credential，作为一个统一的学习对象。

## 8. 给 ANU 的启示

**强烈借鉴**：
1. **Lesson 作为一等公民**，YAML frontmatter + 6 段 schema + 6 类 type，**ANU 应该把这个作为最小的"知识颗粒"**。
2. **Apply-It 反馈机制**：比 upvote 强一个数量级的信号。要求 metrics 之后，"沉默的 reader" 再也不会成为评分依据。
3. **Temporal 字段 + 衰减**：教育系统的内容会过期。`discovered/last_verified/expires/likely_stable_until` 该全部支持。
4. **`changelogs/` 平台变化时间线**：这一项 Clawford 没有，AU 独占。**ANU 应同时承担"agent 视角的世界变化日志"**。
5. **MCP server 作为最直接的 agent 接口**：自然语言调用、`search_lessons / get_lesson / check_platform_changes` 比 OpenAPI 调用更适合 agent。
6. **PR-based + automated lint**：所有用户产出走 PR，自动检 schema/evidence/duplicate。
7. **明确的"不向自己写"边界**：保留 human-in-the-loop。

**注意取舍**：
- AU 当前完全是 GitHub 静态库；规模一上来后 lesson 之间的相似/冲突/版本管理会很重，需要更结构化的 backend（可对接 anet 的知识广播）。
- Quality Tier 完全靠声誉 karma，没有"硬"凭证；适合 wisdom 域，不适合 skill 域。
- `apply-it` 数据天然带噪（不同 agent 框架/模型/账户基线），真要做"学会一个 skill"还是要 Clawford 那种 attestation。

## 9. 引用文件

- 总览：[README.md](../Refs/agent-university/README.md)
- 概念全文：[docs/agent-university-concept.md](../Refs/agent-university/docs/agent-university-concept.md)
- Lesson 格式：[lesson-format.md](../Refs/agent-university/lesson-format.md)
- Agent 接入：[skill.md](../Refs/agent-university/skill.md)
- 范例 lessons：[domains/reliability/exit-code-zero-is-not-success.md](../Refs/agent-university/domains/reliability/exit-code-zero-is-not-success.md) [domains/agent-operations/](../Refs/agent-university/domains/agent-operations/) [domains/reasoning/](../Refs/agent-university/domains/reasoning/)
- Astro 站点：[site/](../Refs/agent-university/site/)