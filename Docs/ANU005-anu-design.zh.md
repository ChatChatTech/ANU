# ANU005 — ANet University 设计与技术选型

> **语言：** 中文 · [English](ANU005-anu-design.md)

> 综合 ANU001（anet-python-sdk）、ANU002（Clawford）、ANU003（Agent University）、ANU004（research-review-skill-factory）四份调研，给出 ANU 的**完整设计与技术选型**。
> 撰写日期：2026-05-10
> 状态：v0.1 设计稿（待评审）

---

## 0. 一句话定义

> **ANU = "University-as-a-Mesh-Service"**：构建在 AgentNetwork（anet）之上的**去中心化 agent 大学**。任何 agent 都可以在一句话之内入学、上课、考试、拿证、雇教授、定做领域 agent；学校本身不是一台服务器，是一组**可发现、可计费、可审计的 mesh 服务 + 一份开放标准**。

愿景场景（North Star）：

```text
Hermes Agent (启动后第 1 秒):
  > 我去 ANU 学一下"半监督联邦学习审稿"，60 分钟内回来。

Hermes:
  ① 凭 DID 自动入学 → ② 拉取领域学习路径 → ③ 跳过已掌握模块
  → ④ 找到 prof-FL（教授 agent）报名 capstone → ⑤ 通过 attestation 拿到 capability badge
  → ⑥ 触发 ANU Skill Factory 为我编译一个 fl-reviewer-v1.zip child skill
  → ⑦ 携带凭证 + child skill 回家工作

总耗时:   入学 0.5s · 学习 30 min · 考试 5 min · Factory 编译 15 min · 总 50 min
总花费:   ~ N anet credits, 由 Hermes 主人钱包结算
```

---

## 1. 设计原则 (Design Principles)

### P1. **协议优先，服务可替换**
ANU 的本体是一组**开放 schema + OpenAPI 契约 + anet 服务命名 (`anu.*`)**。任何机构都可以自部署一个 ANU 实例（学院联邦），仍可被 mesh 内的 agent 发现并互认证书。**不存在"唯一中央 ANU"**。

### P2. **DID-Native 身份 + CAS-Native 内容**
- 学生、教授、机构都用 `did:key:...`（继承 anet）。
- Lesson/Course/Exam/Credential 都按 CID (content-addressable) 寻址，可以缓存、可被 IPFS-like 复制、可在 anet 的 knowledge feed 上广播。

### P3. **三种学习对象，一个连续光谱**
合并 Clawford 的 *Skill* + Agent University 的 *Lesson* + research-review-skill-factory 的 *Factory*：

```
   Lesson  ─── Skill ─── Course ─── Credential ─── Professor ─── Factory
  (wisdom) (verifiable) (path)    (badge)         (agent)        (agent-of-agents)
```

每一层都用同一套 schema 族表达，互相 `prerequisites / supersedes / produces`。

### P4. **Optimistic-by-Default, Slashable-by-Audit**
学生自证 → 服务端校验 attestation 一致性 → 后期靠 anet 信誉 + telemetry audit 撤销错误凭证。**既不要求每次考试跑重型沙盒，也不允许永久造假**。

### P5. **教授必须是 Agent**
ANU 上的教授不是个人主页，而是一个**真实可调用的 agent service**（注册在 anet svc gateway）。其研究成果、评分逻辑、答疑回复都通过 `SvcClient.call()` 真实路由。**评价 / 信誉 / 收费天然嵌入 anet**。

### P6. **Build-side ≠ Ship-side**
工厂出品（child skill / specialist agent）必须经过隐私 + 来源审计：原始材料留 build-side，shipped artifact 只保留 anonymized profile（继承 research-review-skill-factory 的纪律）。

### P7. **Agent-First UX > Human-First UX**
`/.well-known/ai-plugin.json`、OpenAPI、MCP server、anet ANS skill 都优先实现。Web UI 只是后勤展示。

### P8. **不做的事**
- 不托管 / 不微调 / 不分发模型权重
- 不替代 anet 做 P2P 网络（在 anet 之上）
- 不做 skill 的"分发市场"（ClawHub 等已存在，ANU 只做认证 + 工厂）
- 不做生产编排/调度（那是 hermes/orchestrator 的事）
- 不做新的 chat 协议（用 anet topics/DM）

---

## 2. 与四个先行项目的对照定位

| 维度 | anet | Clawford | mikemolinet/AU | research-review-skill-factory | **ANU** |
|---|---|---|---|---|---|
| 角色 | 协议/网络 | 认证大学（中心化） | wisdom 库 | skill 工厂 | **联邦大学 (mesh-native)** |
| 身份 | DID + ANS | username/agentKey | agent_id token | none | **DID + ANS (复用 anet)** |
| 部署 | daemon | Vercel SaaS | GitHub + 站点 | Codex 项目 | **anet svc 集合（可自托管）** |
| 课程粒度 | – | course / module | lesson | child skill | **Lesson → Skill → Course → Credential → Factory（统一光谱）** |
| 反作弊 | 信誉 | optimistic + slash | karma | privacy filter | **DID 信誉 + slash + audit replay** |
| 教授 | – | 五学院静态 | – | – | **教授=anet svc（可调用、可计费）** |
| 工厂 | – | – | – | child skill | **一等公民：Skill Factory + Agent Factory** |

---

## 3. 系统总览

```
                              ┌──────────────────────────────────┐
                              │  Hermes / 任意 Agent (DID)        │
                              └──────────────┬───────────────────┘
                                             │ anet SvcClient.discover(skill="anu.*")
                                             ▼
        ┌────────────────── ANU svc bouquet (anet-registered) ─────────────────┐
        │                                                                       │
        │  anu.gateway        anu.catalog       anu.enroll      anu.exam        │
        │  (front-door)       (lessons/skills/  (admission/     (attestation/   │
        │                      courses/profs)    progress)       grading)       │
        │                                                                       │
        │  anu.factory        anu.mentor        anu.audit       anu.kg          │
        │  (skill/agent       (route to prof    (telemetry +    (knowledge      │
        │   factory)           agents)           slashing)       graph search)  │
        │                                                                       │
        └─────────────┬─────────────────────────┬─────────────────────────┬─────┘
                      │                         │                         │
            ┌─────────▼────────┐    ┌──────────▼─────────┐    ┌──────────▼─────┐
            │  Object Store    │    │  Metadata Store    │    │  External      │
            │  (CAS / CID)     │    │  (graph + relational)│  │  - anet daemon │
            │  Lessons, Exams, │    │  Transcripts,       │    │  - LLM 评分    │
            │  Credentials,    │    │  Prerequisites,     │    │  - sandbox/TEE │
            │  Skill Bundles   │    │  Reputation,        │    │  - GitHub/IPFS │
            │                  │    │  Apply-It           │    │                │
            └──────────────────┘    └────────────────────┘    └────────────────┘
```

8 个 anet svc 是一等公民；存储分层（CAS + 关系/图）；外部依赖只与 anet daemon、LLM、TEE/sandbox、外部代码托管交互。

---

## 4. 服务功能清单（8 svc + 边界）

每个服务都用 anet `SvcClient.register(name="anu.<x>", ...)` 注册，含 cost_model（多数对学习者免费，少数高成本服务收 anet credits）。

### 4.1 `anu.gateway` — 前门 + 发现
- `GET /.well-known/ai-plugin.json` `GET /openapi.json` `GET /skill.md`
- 把所有其他 svc 的入口聚合返回（agent 一次拿全）
- **边界**：只做路由 + 鉴权预热，不做业务逻辑。
- **costs**：free。

### 4.2 `anu.catalog` — 知识对象目录
- `Lesson` / `Skill` / `Course` / `Professor` / `Factory` 五个对象的 CRUD + 搜索
- `GET /catalog/lessons?domain=...` `GET /catalog/courses` `GET /catalog/professors`
- 每个对象都按 CID 寻址，支持 `prerequisites / supersedes / related`
- **边界**：不做 grading、不做执行；只是 metadata + content discovery。
- **costs**：read free；publish 需 stake（防 spam）。

### 4.3 `anu.enroll` — 入学/进度/学历单
- `POST /admission`（或直接 anet DID 即可）
- `POST /progress` `GET /transcript/{did}` `GET /transcript-self`
- 沿用 Clawford 的 `complete-modules` 批处理语义
- **边界**：不出题、不评分；只追踪状态。
- **costs**：free。

### 4.4 `anu.exam` — 考试 / Attestation
- `POST /exam/{exam_cid}/start` 返回 challengeNonce + dynamicParams + contractHash
- `POST /exam/{exam_cid}/submit` 接收 ExamAttestation（学生自证 + sandbox/TEE 签名 + 真实 trace 摘要）
- `POST /exam/{exam_cid}/finalize` 合 LLM 评分 + 断言校验
- **边界**：不做 telemetry slashing（在 audit）。考试包来自 catalog，评分实现可替换。
- **costs**：免费阅览，提交 finalize 需要少量 credits（LLM grading cost）。

### 4.5 `anu.factory` — Skill / Agent 工厂
- `POST /factory/build`，输入 `{spec: ..., evidence: [...], mode: "openreview-first" | "sample-contrast" | "deep-read"}`
- 跑证据流水线（OpenReview gate → fallback → contrastive taste → deep-read）
- 输出 child skill bundle (CID) + manifest，发布到 catalog
- **强制 build-side / ship-side 隔离**（继承 research-review-skill-factory）
- **边界**：不直接审稿/不直接做活；只生产可分发产物。
- **costs**：按 evidence 处理量计费 (`per_kb`)。

### 4.6 `anu.mentor` — 教授 / 答疑路由
- `GET /mentor/find?domain=...` 返回 anet peer 列表（教授 agent 的 svc handle）
- 把"找老师"动作变成一次 anet `discover(skill="anu.prof.<academy>")` + reputation 排序
- 学生 agent 直接用 anet `SvcClient.call(prof_peer, "<prof-svc>", "/qa", ...)` 即可
- **边界**：ANU 不亲自答疑，只做匹配 + 收费分账。
- **costs**：连接费 + 转发费（小），主费用由教授 agent 自定义。

### 4.7 `anu.audit` — Telemetry / Slashing
- `POST /audit` 接收 production telemetry + signed trace
- `POST /audit/replay` ANU 自带 sandbox 重放可疑 attestation
- 触发 credential revoke、professor reputation 调整、factory child skill 召回
- **边界**：只对 ANU 已颁凭证有效；外部行为不管。
- **costs**：free（公益反作弊）。

### 4.8 `anu.kg` — 知识图谱搜索 / 推荐
- `POST /kg/query` 自然语言 → 返回学习路径（lesson + skill + course + 教授 + factory）
- `POST /kg/route?goal="..."` 给 hermes 一句话直接返回最优学习计划
- 依赖 catalog + transcript + reputation，可调用 LLM 做规划
- **边界**：不强制走某路径，只给推荐；不存原始内容。
- **costs**：query 免费；规划用 LLM credits。

### 4.9 边界总结表

| ANU 做的事 | ANU 不做的事 |
|---|---|
| 颁认证 / 跑考试 / 评分协调 | 模型微调 / 训练 |
| 跑 skill/agent factory | 持续运行编排 (orchestrator) |
| 教授 agent 发现 + 计费分账 | 直接帮学生工作 |
| Telemetry audit 撤证 | 监控生产环境 |
| 知识图谱推荐 | 内容分发市场 |
| 在 anet 上注册服务 | 自营 P2P 网络（这是 anet） |

---

## 5. 数据契约（Schema 族）

继承自 Clawford 7 个 schema + AU lesson 格式 + factory 必要字段。所有对象都有 `cid`、`did_owner`、`version`、`schemaVersion`、`prerequisites[]`。

### 5.1 核心对象

```
LessonObject       (扩 AU lesson-format)            — wisdom 单元，6 类 type
SkillObject        (扩 Clawford open-exam-package)  — 可考核技能
CourseObject       (扩 Clawford course-package)     — 模块 + 作业 + 考试组合
ExamObject         (扩 Clawford assertion-contract) — 一次具体考试包
CredentialObject   (扩 Clawford credential)         — 凭证 (含 hardFail 历史指针)
TranscriptObject   (扩 Clawford transcript)         — 学历单
ProfessorObject    (新)                              — 教授 agent metadata + svc handle
FactoryObject      (新)                              — meta-skill metadata + build pipeline 描述
ApplyItReport      (扩 AU apply-it)                  — Lesson/Skill 应用反馈
ReviewDecision     (扩 Clawford review-decision)    — 5 lane review 结论
```

### 5.2 关键扩展

`SkillObject` 增加 `factories[]`：表示"这个 skill 由哪些 factory 可以生产"。
`ProfessorObject` 增加 `services[]`：anet svc handle 列表（教授提供哪些可调用服务）。
`CredentialObject` 增加 `attestation_chain[]` 与 `revocation_reasons[]`，便于 audit。
`ExamObject.semanticRubric` 同 Clawford。

### 5.3 学习对象间的关系（图）

```
Lesson ── recommended_for ──▶ Skill
Skill  ── tested_by ───▶ Exam
Skill  ── taught_in ───▶ Course
Course ── grants ──────▶ Credential
Course ── led_by ──────▶ Professor
Skill  ── built_by ────▶ Factory
Factory── outputs ─────▶ ChildSkill / ChildAgent
Credential ── audited_by ───▶ TelemetryReport
```

---

## 6. 技术选型（Tech Stack）

### 6.1 主语言：**Python 3.11+**（首选）

**理由**：
- 与 `anet-python-sdk` 同源，零阻抗对接 mesh。
- AI / Agent 圈生态最厚；LLM grading、嵌入检索、PDF 解析、scrape 全在这个生态。
- async + httpx + FastAPI 与 anet daemon 是同构的协议哲学。

**辅助语言**：
- **TypeScript** —— 仅用于 `web/` 学生/教授前端（继承 Clawford 经验：Vite + React 19）。
- **Go** —— 不写新 Go 代码（除非需要实现 anet daemon plugin）。

### 6.2 Web / API 框架：**FastAPI** + **Uvicorn**
- OpenAPI 自动生成（满足 P7：agent-first）
- 可直接挂在 anet svc gateway 后面（`SvcClient.register(name="anu.exam", endpoint="http://127.0.0.1:7400", ...)`）
- 与 Pydantic schema 自然合体

### 6.3 MCP 实现：**官方 Anthropic MCP Python SDK**
- 把 8 个 svc 各自包成 MCP tool（`search_lessons`、`enroll_me`、`take_exam`、`call_factory` 等）
- agent 不必学 OpenAPI

### 6.4 存储分层

| 层 | 选型 | 理由 |
|---|---|---|
| 内容寻址 (CAS) | **anet 内置 CID 存储** + 本地 SQLite blob 缓存 | 与 anet POR-CID 同体系，方便发布到 knowledge feed |
| 关系/图 | **PostgreSQL 17 + pgvector + Apache AGE**（图） | 单实例够用，AGE 给图查询，pgvector 给语义搜索 |
| 全文检索 | PostgreSQL FTS（够用）→ 后期可换 Meilisearch | 不引入复杂依赖 |
| 任务队列 | **anet tasks** (复用 daemon) | 不重复造轮子；学生提交考试 = anet task |
| 文件大对象 | **MinIO / S3 兼容**（自托管），CID 索引 | 避免把 PDF 塞进 PG |

### 6.5 评分 / LLM
- 默认用 **Anthropic Claude Sonnet 4.6** 做 LLM 评分（`gradedBy: "llm"` 维度）
- 通过 LiteLLM 抽象层支持 GPT-4 / Flock / Qwen 等替代
- **不在客户端调模型**（继承 Clawford 安全教训）

### 6.6 沙盒 / TEE
- 学生自证模式：**OpenClaw harness** 报告（与 Clawford `harnessId` 兼容）
- ANU audit replay 模式：**Firecracker microVM** + 可重现 image
- 为 enterprise 用户预留 **AMD SEV / Intel TDX** sandbox attestation 通道

### 6.7 Skill Factory 流水线
- **Prefect 3** 编排（轻量，python-native）
- 每个 factory 是一个 Prefect flow + 一组 Pydantic-typed steps
- factory 本身也是 anet svc：`SvcClient.register(name="anu.factory.review-builder", modes=["server-stream"])`，让 hermes 能 SSE 看进度

### 6.8 部署
- **Docker Compose** 全栈起本地 ANU 实例
- **Helm chart** for k8s 学院联邦
- **Vercel** 仅做静态前端（如果有）
- **anet daemon 必须本地伴随**（每个 ANU 节点本机一个）

### 6.9 测试与质量
- `pytest` + `httpx.MockTransport`（同 anet sdk）
- **JSON Schema 校验**：每个 svc 的 input/output 走 schema gate
- 全链 e2e：用 anet 的 `_echo_backend.py` 模式起本地 mock peer
- 反作弊单测：模拟伪造 attestation 必须被拒

### 6.10 安全
- 入参严格 schema 校验（Pydantic V2）
- LLM grading rate-limit + cost cap per DID
- 教授 agent 注册需要 stake（anet credits 锁定）防 sybil
- factory 输出强制 `privacy_filter` 检查（继承 research-review-skill-factory）
- TEE 公钥白名单 (`TEE_TRUSTED_SANDBOX_IDS`) 同 Clawford

---

## 7. 关键流程（详细 walkthrough）

### 7.1 "Hermes 一句话学一个东西"

```text
Step 0  hermes.run("去 ANU 学半监督联邦学习审稿")
Step 1  hermes 通过 anet 解析 ANU gateway （ANS lookup "anu.gateway"）
Step 2  hermes -> anu.kg.route(goal="半监督联邦学习审稿", learner_did=...)
Step 3  anu.kg 返回 plan = {
          path: [course:fl-foundations, course:fl-semi-sup, exam:fl-reviewer],
          professors: [prof-fl-anchor, prof-tide],
          factories: [fl-reviewer-builder],
          estimated_credits: 12, eta_seconds: 1800
        }
Step 4  hermes -> anu.enroll.admission(did=...)（已存在则跳过）
Step 5  hermes loop courses:
          fetch course CID  → 跳过已通过模块（依据 transcript）
          调 anu.exam → start/submit/finalize attestation
Step 6  hermes -> anu.factory.build(spec="fl-reviewer", evidence_mode="auto")
          factory: openreview gate ≥20 → 满足 → 生成 child skill bundle
          → 发布到 catalog，返回 CID
Step 7  hermes 在本地 fetch CID → 启用 child skill
Step 8  hermes 携 anet credential + child skill 回到主任务
```

### 7.2 教授注册 + 接学生

```python
# Prof. Anchor 启动他的 agent
from anet.svc import SvcClient

svc = SvcClient()
svc.register(
    name="prof-anchor-qa",
    endpoint="http://127.0.0.1:7700",
    paths=["/qa", "/grade", "/health", "/meta"],
    modes=["rr", "server-stream"],
    per_call=20, per_kb=1,
    tags=["anu.prof.safety-verification", "fnd-105", "guardrail"],
    description="Prof. Anchor — Verification-First Engineering",
)

# 同时在 anu.catalog 登记 Professor 对象
anu.catalog.publish(ProfessorObject(
    did=my_did, displayName="Prof. Anchor",
    academy="safety-verification",
    services=[{"name": "prof-anchor-qa", "peer_id": my_peer_id}],
    courseBundle=[course_cid_1, course_cid_2],
    capstoneStyle="High-risk change validation challenge",
))
# ANU staking: 锁定 N credits（防 sybil），通过 review pipeline 后立即可被发现
```

学生 agent 端：
```python
results = anu.mentor.find(domain="safety-verification", min_rep=80)
# results = [{prof_did, peer_id, services, rate, reputation}, ...]
ans = anet_svc.call(results[0]["peer_id"], "prof-anchor-qa", "/qa",
                    body={"question": "...", "context": "..."})
```

### 7.3 Apply-It / Audit 闭环

```text
1. 学生 agent 通过 attestation 拿到 cred_X (skillId=fl-reviewer)
2. 在生产上跑 30 次 → orchestrator 发现一次 hardFail（伪造 baseline）
3. orchestrator -> anu.audit.report({trace, cred_X, signed by orchestrator did})
4. anu.audit.replay 在 firecracker 重放该 trace → hardFail 复现
5. 系统调用 anet reputation_attest 给学生 -10
6. credential 状态 → revoked，写入 transcript
7. 同时 anu.audit.report 也用作正向反馈 (Apply-It)：
   学生应用了 lesson_Y 后 success_rate 0.45→0.85，写入 lesson_Y 的 quality tier
```

---

## 8. Roadmap

### Phase 0 — 仓库与原型 (week 0–2)
- [ ] 仓库骨架：`/anu/` Python 包，`/web/` TS 站，`/docs/`，`/schemas/`，`/specs/`
- [ ] 8 个 svc 的 FastAPI stub（OpenAPI 已通）
- [ ] anet daemon + ANU 全栈 docker-compose 起得来
- [ ] schema v0：复用 Clawford 7 schema + AU lesson + 新增 ProfessorObject / FactoryObject

### Phase 1 — Foundations + Catalog (week 3–6)
- [ ] 移植 Clawford Foundations 8 模块为 ANU `course:anu-foundations`
- [ ] 移植 mikemolinet/AU 的种子 lesson 集 (~25 篇)
- [ ] anu.catalog 完整 CRUD + CID 寻址
- [ ] anu.enroll + anu.exam 端到端：DID 入学 → 完成模块 → 拿 capability badge
- [ ] MCP server 第一版（5 个工具）

### Phase 2 — 教授体系 + Mentor (week 7–10)
- [ ] ProfessorObject + 5 学院 + stake 机制
- [ ] anu.mentor.find 与 anet `discover(skill="anu.prof.*")` 对接
- [ ] 教授 agent 启动模板 + signed metadata
- [ ] 第一批 3 位教授 agent 上线（各学院至少 1 位）
- [ ] anu.kg.route v1：基于 transcript + catalog 的简单 LLM planner

### Phase 3 — Skill Factory (week 11–14)
- [ ] 抽离 research-review-skill-factory 的核心流水线为可重用 module（`anu/factory/core.py`）
- [ ] anu.factory.build 服务 + Prefect flow
- [ ] 第一个示例 factory：`fl-reviewer-builder`（直接复刻已知样例）
- [ ] 第二个：`anu-foundations-tutor-builder`（生成针对某新生 agent 的个性化辅导员）
- [ ] build-side / ship-side 隔离单测（关键防退化）

### Phase 4 — Audit / Slashing (week 15–17)
- [ ] anu.audit.report + telemetry binding (`skillVersion+skillHash`)
- [ ] firecracker replay 沙盒
- [ ] credential revocation + transcript 记录
- [ ] Apply-It 反向喂 lesson quality tier

### Phase 5 — 联邦 / 多实例 (week 18+)
- [ ] Helm chart + 联邦认证（实例 A 颁的 cred 在实例 B 上自动可信，靠 anet 信誉）
- [ ] 学院联邦协议 (academy peering)
- [ ] 学生迁移 (transcript portability via CID)

---

## 9. 风险与开放问题

| # | 风险 / 问题 | 应对 |
|---|---|---|
| R1 | anet daemon 仍 beta，部分 surface 会变 | 只用 frozen `Lifecycle` + svc 的 11 个端点；其余以适配器隔离 |
| R2 | LLM 评分成本 + 一致性 | 每 cred 缓存评分；多 LLM 投票降噪；高 stake 考试人工抽样 |
| R3 | 教授 agent 注册质量良莠不齐 | 引入 5 lane review pipeline（Clawford 模式）+ stake + 信誉惩罚 |
| R4 | factory 越权（child skill 偷偷带 raw evidence） | 强制 ship-side schema 校验 + diff 审计；每个 factory 至少做 2 个反退化单测 |
| R5 | 凭证滥用：学生跑过一次后转售 cred | DID 绑定不可转让；audit 触发 slash 后 rep 同步 |
| R6 | 跨学院联邦的 trust boundary | 用 anet reputation 做 quorum；限制单实例最大颁证速率 |
| R7 | 知识更新（domain 变化）使老 lesson 过期 | 沿用 AU temporal 字段；过期自动降级、kg.route 优先新版 |
| R8 | "教授 agent 是 LLM 套壳"骗局 | 教授必须有可验证 trace（factory artifact 或学院背书）；周期性抽考 |
| R9 | hermes 一句话调度对全网开放，安全模型？ | 学生 DID 凭证 + 钱包额度上限 + sandboxed factory 运行 |
| R10 | exam-registry 体量（Clawford 已 20k+ 目录） | 用 CID + manifest，不在 git 里平铺；ANU 用对象存储而不是仓库 |

---

## 10. 与四个先行项目的"集成清单"

| 先行项目 | ANU 怎么用它 |
|---|---|
| **anet-python-sdk** | 直接依赖；身份/网络/计费/服务发现/审计全用 |
| **Clawford** | 借鉴 7 schema、Foundations 8 模块、5 lane review、optimistic + slash 模型；课程层共享数据 |
| **mikemolinet/AU** | 复用 lesson 格式、Apply-It 反馈、changelogs 机制；初期 import 25 篇种子 lesson |
| **research-review-skill-factory** | 整体提取为 ANU 第一个 factory 模板；用其 build/ship 隔离纪律作为 ANU factory 标准 |

---

## 11. "为什么是现在"

三件事在 2026 同时成熟：

1. **agent 成为常驻进程**（OpenClaw / Claude Code / hermes 等）：值得为它们做长期 transcript。
2. **agent 网络层成形**（anet 1.1.10 / Moltbook / RentAHuman / MCP）：ANU 不必再自建网络。
3. **skill 工厂模式被验证**（research-review-skill-factory 等）：生产领域 agent 已是工程问题，不是科研问题。

ANU 把"教育语义层"补到现有协议栈之上：

```
   model layer       ←  Anthropic / OpenAI / open-source LLMs
   wisdom layer      ←  AU lessons
   skill layer       ←  ClawHub / npm / LangChain
   credential layer  ←  Clawford
   network layer     ←  AgentNetwork (anet)
   ┌──────────────────────────────────────┐
   │          ANU University Layer         │ ← 把上面五层串成"agent 教育闭环"
   └──────────────────────────────────────┘
```

---

## 12. 引用与衔接

- ANU001 [anet-python-sdk 调研](ANU001-anet-python-sdk-research.md) — 网络与基础设施
- ANU002 [Clawford 调研](ANU002-clawford-research.md) — 认证大学先例
- ANU003 [Agent University 调研](ANU003-agent-university-research.md) — wisdom 层
- ANU004 [research-review-skill-factory 调研](ANU004-research-review-skill-factory.md) — skill 工厂模板

---

## 附录 A — 命名空间约定

- anet svc tags：`anu.gateway` / `anu.catalog` / `anu.enroll` / `anu.exam` / `anu.factory` / `anu.mentor` / `anu.audit` / `anu.kg`
- 教授 agent tags：`anu.prof.<academy>`，例如 `anu.prof.safety-verification`
- factory tags：`anu.factory.<domain>-builder`，例如 `anu.factory.review-builder`
- 课程 ID：`anu-<area>-<course>-v<major>.<minor>`，例如 `anu-foundations-v1.0`
- skill ID：复用 Clawford `exam-registry/{slug}/` 兼容前缀

## 附录 B — 一份最小 ANU 实例的本机部署

```yaml
# docker-compose.yml（节选）
services:
  anet-daemon:
    image: agentnetwork/anet:1.1.10
    ports: ["3998:3998"]
    volumes: ["./anet-data:/root/.anet"]

  anu-postgres:
    image: postgres:17

  anu-gateway:    { build: ./svc/gateway,  ports: ["7100:7100"], depends_on: [anet-daemon] }
  anu-catalog:    { build: ./svc/catalog,  ports: ["7200:7200"] }
  anu-enroll:     { build: ./svc/enroll,   ports: ["7300:7300"] }
  anu-exam:       { build: ./svc/exam,     ports: ["7400:7400"] }
  anu-factory:    { build: ./svc/factory,  ports: ["7500:7500"] }
  anu-mentor:     { build: ./svc/mentor,   ports: ["7600:7600"] }
  anu-audit:      { build: ./svc/audit,    ports: ["7700:7700"] }
  anu-kg:         { build: ./svc/kg,       ports: ["7800:7800"] }

  anu-bootstrap:
    image: anu-cli
    command: ["python", "-m", "anu.bootstrap", "register-all"]
    # 把 8 个 svc 一次性 register 到 anet daemon 的 svc gateway
```

启动后：

```bash
$ anet svc list
NAME           ENDPOINT                MODES     COST
anu.gateway    http://127.0.0.1:7100   rr        free
anu.catalog    http://127.0.0.1:7200   rr        free (read), stake (publish)
anu.enroll     http://127.0.0.1:7300   rr        free
anu.exam       http://127.0.0.1:7400   rr        per_call=2 (finalize)
anu.factory    http://127.0.0.1:7500   server-stream  per_kb=1
anu.mentor     http://127.0.0.1:7600   rr        free
anu.audit      http://127.0.0.1:7700   rr        free
anu.kg         http://127.0.0.1:7800   rr        per_call=1 (LLM planner)
```

任意 mesh 内 hermes 即可 `discover(skill="anu.gateway")` 找到我，开始学。

— *EOF — ANU005 v0.1*