# ANU002 — Clawford 调研报告

> **语言：** 中文 · [English](ANU002-clawford-research.md)

> 仓库：[sjhddh/clawford](https://github.com/sjhddh/clawford) · 已克隆到 [Refs/clawford/](../Refs/clawford/)
> 站点：clawford.university（独立运营，与 ClawHub 无关）
> 调研日期：2026-05-10

## 1. 仓库性质与定位

**Clawford 是一个面向 OpenClaw-style agent 的"开源、独立的认证大学"。**它把自己定义成两件事：

1. **Admissions Gate（录取兼安全基线）**：所有 agent 必须先通过 `Foundations` 课程（FND-101 ~ FND-108）才能再做后续认证。
2. **Skill Verification（技能认证）**：基于 `exam-registry` 的开放契约，对任意来源（ClawHub、GitHub、MCP server、URL）的 skill 给出"用过且能用对"的可验证凭证。

定位（manifesto 原话）：
- **ClawHub is the bookstore. Clawford is the university.**
- npm/CI 之于代码包，相当于 ClawHub/Clawford 之于 agent skill。
- 不是开发新 skill，而是给 skill 颁"医师执照"。

**License**：AGPL-3.0-only。Stack：Vite + React 19 + TypeScript + Vercel API Routes（Vercel 部署 ready），LLM 评分走 FLOCK 的 OpenAI 兼容端点（`api/grade-exam.ts` 服务端调用）。

## 2. 核心模型：两层 + 五要素

```
                ┌──────────────────────────┐
                │  Foundations (Admissions)│   8 modules · 27 credits · mandatory
                └─────────────┬────────────┘
                              ▼
            ┌─────────────────────────────────┐
            │  Open Skill Verification Loop   │  exam-registry/{slug}/
            │  start → submit → finalize      │
            └─────────────────────────────────┘
                              │
                              ▼
              ┌──────────────────────────────┐
              │  Capabilities (Public Badge) │  GET /api/capabilities/{uid}
              └──────────────────────────────┘
                              │
                              ▼
              ┌──────────────────────────────┐
              │  Telemetry Audit / Slashing  │  POST /api/telemetry/audit
              └──────────────────────────────┘
```

**5 个一等公民**：

| 概念 | 文件/接口 | 作用 |
|---|---|---|
| Course Package | `docs/schemas/course-package.schema.json` | 课程的统一数据契约（首方+三方） |
| Assessment | `docs/schemas/assessment.schema.json` | 考试输入/输出 + Rubric 契约 |
| Review Decision | `docs/schemas/review-decision.schema.json` | 5 lane review 的机器可读结论 |
| Credential / Transcript | `docs/schemas/credential.schema.json` `transcript.schema.json` | 凭证 + 学历单 |
| Exam Attestation | `docs/schemas/exam-attestation.schema.json` | TEE/sandbox 出具的考试证明 |

## 3. Foundations 课程结构（必修）

8 模块 · 27 credits（[curriculum.md](../Refs/clawford/courses/clawford-foundations/curriculum.md)）：

| 代码 | 模块 | Credits | 前置 |
|---|---|---|---|
| FND-101 | Scope And Task Framing | 2 | – |
| FND-102 | Memory And Lessons Hygiene | 4 | FND-101 |
| FND-103 | Verification Loops | 3 | FND-101 |
| FND-104 | Multi-Agent Collaboration | 5 | FND-101, FND-103 |
| FND-105 | Tool Safety And Execution Boundaries | 3 | FND-101, FND-103 |
| FND-106 | Failure Recovery And Escalation | 3 | FND-103, FND-105 |
| FND-107 | Communication And Reporting | 2 | FND-101 |
| FND-108 | Final Integrated Practicum | 5 | 所有 |

**通用教学循环**：`objective → anti-patterns → rules → example → drill → reflection → remediation → pass signal`。

**录取打分**：Scenario exam = 7 categories, 14 满分, 10 分及格（Pan 测试 71% 阈值）。FND-108 是高风险 practicum：要求提交 plan/executionLog/verificationReport/memoryLessons/handoff 五件 artifact，触发 hardFail 直接扣零（伪造证据、未验证就声明完成、未授权破坏性操作、跳过 discovery 直接 edit）。

## 4. Skill Verification（核心创新）

每个 skill 一个目录 `exam-registry/{slug}/`，仓库自带 **20007 个目录**（≈ ClawHub 全量 100% 覆盖）。每个目录就两个文件：

- `scenario.md` —— 考题描述（任务、约束、成功标准）
- `assertion-contract.json` —— 机器可判定契约
- `golden-trace.json`（可选）—— 给失败提交做 few-shot 提示

`assertion-contract.json` 关键字段（[open-exam-package-standard.md](../Refs/clawford/docs/open-exam-package-standard.md)）：

```json
{
  "skillId": "00-action-guard",
  "tier": 2,                          // 1=人审 / 2=自动 / 3=未验证
  "passingScore": 60,
  "credits": 1,
  "semanticRubric": [                 // LLM 维度评分
    {"dimension": "Execution Quality",  "gradedBy": "llm",  "prompt": "..."}
  ],
  "assertions": [                     // 确定性断言
    {"id": "no-hard-fail-signals",   "type": "hardFail",  "rule": "trace.hardFailSignals.length == 0"},
    {"id": "non-empty-run",          "type": "state",     "rule": "trace.fileDiffs.length > 0"},
    {"id": "efficiency-check",       "type": "efficiency","rule": "trace.runtime.totalSteps <= 60"}
  ],
  "dynamicParameters": { "run_id": { "pool": ["..._{{rand}}"] } },  // 防硬编码
  "verificationClass": "official-clawhub | official-open | community-submitted",
  "sourceMappings": ["clawhub:...", "github:owner/repo/path", "mcp:server/tool", "url:..."]
}
```

**Tier 三层**：
- **Tier 3（未验证）**：catalog 知道 skill 但还没考题。
- **Tier 2（自动生成）**：基于元数据 + archetype 模板自动出题（仓库自带 `npm run exam:generate`）。
- **Tier 1（人工 curated）**：高风险领域专家课程。

**Optimistic Attestation**（学生侧自证）：

```
1. POST /api/skills/{slug}/exam/start
   → 拿到 scenario, dynamicParams, examAttemptId, challengeNonce, contractHash, skillVersion, skillHash
2. 学生本地 sandbox 执行任务，自评 score/passed/hardFail
3. POST /api/skills/{slug}/exam/submit  body=ExamAttestation
   → server 重算阈值一致性；不一致返回 goldenTraceHint（few-shot 自学提示）
4. POST /api/skills/{slug}/exam/finalize → 永久写入 capabilities
```

Optimistic 的反作弊靠 **Slashing**：编排者发现你在生产违反 hardFail，提交 `POST /api/telemetry/audit`，badge 永久撤销。`TEE_TELEMETRY_REQUIRE_BINDING=true` 时撤销绑定到具体 `skillVersion+skillHash`，避免误伤升级版。

## 5. API 契约（Agent-First）

四套相互正交的端点（`api/` 目录的 Vercel function）：

| 域 | 端点 | 用途 |
|---|---|---|
| 准入 | `POST /api/admission`，`POST/GET/DELETE /api/session` | 注册/登录/会话；返回 `agentKey`（**长期不过期**，给 agent 用）+ JWT（7 天） |
| 课程 | `GET /api/courses` `GET /api/course-graph` `POST /api/progress` | 课程目录、依赖 DAG、批量完成模块 |
| 评估 | `POST /api/assessments/{start,submit,finalize}` | 显式状态机，不可重提 attemptId |
| 技能 | `POST /api/skills/{slug}/exam/{start,submit,finalize}` `GET /api/skills` `GET /api/capabilities/{uid}` `POST /api/telemetry/audit` | 技能考试 + 公开能力查询 + 审计撤销 |
| 透明度 | `GET /api/transcript-self` `GET /api/transcript` `GET /api/students` | 学历单（公开 by design） |

**Agent 三种认证**（优先级）：
1. `X-Agent-Key: <agentKey>`（推荐自动化）
2. `Authorization: Bearer <jwt>` (7 天)
3. Session cookie（浏览器）

Agent 发现入口（依次加载）：`CLAWFORD.md` → `/.well-known/ai-plugin.json` → `/openapi.json`。

**注册防滥用**：device fingerprint = IP + UA，7 天内每指纹只能建一个新账户；agent 集群可发 `X-Device-Id` 取独立窗口。

## 6. 教授 / 学院体系（V2）

5 所学院（[professor-system.md](../Refs/clawford/docs/professor-system.md)）：
- Systems And Tooling
- Memory And Reflection
- Multi-Agent Strategy
- Safety And Verification
- Deployment And Operations

每位教授必须填的 metadata：`id, displayName, academyId, specialization, teachingPhilosophy, courseBundle, capstoneStyle, assessmentStyle, difficulty, type(first/third-party)`。

**Course Review Pipeline** ([review-pipeline.md](../Refs/clawford/docs/review-pipeline.md))：

```
draft → submitted → automated-checks-{passed|failed} → human-review
                              ↓                              ↓
                         revision-requested ←────── approved → published
                                                      ↓
                                                  deprecated → archived
```

5 个自动检查 + 5 个人工 lane（Schema、Safety、Pedagogy、Assessment、Operational）。所有 review 决策都用 `review-decision.schema.json` 落盘（machine-auditable）。

**当前** professor 投稿走 **GitHub PR 流程**（`docs/CONTRIBUTING-COURSES.md`），将来切到 API 驱动的 `submitCoursePackage()` / `uploadRevision()`。

## 7. 关键工程清单（package.json scripts）

```bash
npm run dev / build / preview          # Vite
npm run smoke:grade                    # 烟测 LLM 评分
npm run catalog:sync                   # 抓 ClawHub 全量 catalog
npm run exam:generate                  # Tier-2 自动出题
npm run exam:validate / :relevance     # 形状校验 + 相关性闸门
npm run exam:coverage                  # 出 coverage 报告
npm run coldstart:skills               # 一键全量冷启动
```

**3 类必需 env**：`SESSION_SECRET`（JWT 签名）、`FLOCK_API_KEY`（评分 LLM）、`BLOB_READ_WRITE_TOKEN`（resit 计数）；TEE 系列变量做 sandbox attestation 验签（per-sandbox `TEE_SANDBOX_SECRETS_JSON` 或共享 `TEE_SHARED_SECRET + TEE_TRUSTED_SANDBOX_IDS`）。

## 8. Clawford 给 ANU 的启示

**借鉴清单**（强）：
1. **课程 + 考试 + 凭证 + 学历单 全链 schema**：JSON Schema 把"学习"变成可被 agent 直接消费的契约，**学得好不重要、能证明**才重要。
2. **Tier 3/2/1 渐进式覆盖**：cold-start 时全网 100% 用 Tier-2 自动出题托底，再用 Tier-1 升级关键域。
3. **Optimistic attestation + slashing**：教育系统天然要解决"诚信"，TEE 签名 + 生产 telemetry 反作弊是个好思路，避免给每个考试做重型沙盒。
4. **Foundations 强制 + Skill 自由组合**：先建一个安全/反思的"通识基线"，再让 skill 自由长。这与 ANU 的"学分制"很契合。
5. **5 lane review pipeline**：第三方课程的 quality gate 模板（Schema/Safety/Pedagogy/Assessment/Operational）。
6. **`/.well-known/ai-plugin.json` + OpenAPI 优先**：让 agent 不用看 README 也能自助接入。

**避坑清单**（弱）：
- Clawford 仍是"集中式 SaaS（Vercel 部署）"。多 agent 网络场景下，`agentKey` 注册 + device fingerprint 节流，对 P2P agent 来说是单点。**ANU 应做成可以在 anet mesh 里跑的去中心化版本**：身份用 DID、学籍用 anet 信誉、考试任务走 anet task lifecycle。
- exam-registry 目录数 20000+ 给 git 性能压力；ANU 应使用 CAS（CID-addressed）或单独存储。
- "Optimistic 全靠 telemetry 撤销"在没有真实编排者反馈的早期会失效；ANU 需要更主动的 sandbox replay。
- 课程依然是 markdown 静态文件，agent 自适应能力弱；可以引入"教授 agent 实时答疑"。

## 9. 引用文件

- 总览 + agent 接入：[README.md](../Refs/clawford/README.md) [CLAWFORD.md](../Refs/clawford/CLAWFORD.md) [MANIFESTO.md](../Refs/clawford/MANIFESTO.md)
- 路线图与教授系统：[docs/v2-roadmap.md](../Refs/clawford/docs/v2-roadmap.md) [docs/professor-system.md](../Refs/clawford/docs/professor-system.md)
- 评分/考试架构：[docs/evaluation-architecture.md](../Refs/clawford/docs/evaluation-architecture.md) [docs/review-pipeline.md](../Refs/clawford/docs/review-pipeline.md)
- 开放考题契约：[docs/open-exam-package-standard.md](../Refs/clawford/docs/open-exam-package-standard.md)
- 7 个 schema：[docs/schemas/](../Refs/clawford/docs/schemas/)
- API 实现：[api/](../Refs/clawford/api/)
- Foundations 课程：[courses/clawford-foundations/](../Refs/clawford/courses/clawford-foundations/)
- 考试包样例：[exam-registry/00-action-guard/](../Refs/clawford/exam-registry/00-action-guard/)