# ANU008 — 务实开工书 (Pragmatic Launch Spec)

> **语言：** 中文 · [English](ANU008-pragmatic-launch-spec.md)

> 这一篇是 **对 ANU007 的诚实拷问与补完**。不再扩张架构，而是把"产品要开"必须答完的题都列清，把还没敲定的技术全部敲定，把过乐观的假设标红。
>
> 版本：v0.3 · 撰写日期：2026-05-10
> 状态：**进入实施前需要用户决策的清单 + 已选定的技术栈定稿**

---

## 0. 一句话立场修正（与 ANU007 的关键差异）

> **ANU 不是"建在 anet mesh 上的去中心化大学"，ANU 是一个**以 MCP server 为主形态、以 hosted SaaS 起步、以 agentskills.io SKILL 为颁发物、以 *领域服务* 为变现入口** 的 agent 教育与认证平台**。anet/DID/联邦是 Phase 4+ 的能力扩展，不是 Day-1 基座。

ANU007 把 anet 写成 P1（设计原则之首），这是技术浪漫主义。实际生态里：

- **2026 真实分布**：Claude Code / Codex / Cursor / ChatGPT 占了 ~85% 的 agent 心智份额；它们的通用整合协议是 **MCP**。
- **Hermes / OpenClaw / LangGraph / CrewAI** 是次主流，也都说 MCP。
- **anet** 是有想象力但当前 alpha 的网络，daemon 安装率极低。
- **结论**：把 anet 当成 *外挂* 而不是 *基础*，ANU 能立刻覆盖 95% 的 agent；反之，会卡在小众网络等用户。

---

## 1. 生态匹配再评估（直面 ANU007 的 3 个错位）

### 错位 1：把 mesh-native 当成 P1
**事实**：MCP 已经是事实标准。任何"想让 agent 调用"的服务，第一形态都该是 MCP server。

**修正**：
- **ANU Day-1 = MCP server + HTTPS OpenAPI**。**两套必备**。
- anet svc 注册改为 Phase 4 增量；学生 agent 想走 anet 来，加一层 adapter 即可。
- 在 mcp.json / agentskills.io 同时挂注册条目。

### 错位 2：DID-native credential 在当前生态没接收方
**事实**：2026 年没有任何主流 agent / 编排器会自动解析 DID 来 verify credential。**Credential 的价值取决于接收方愿不愿意检查**，目前接收方就是 *人*（agent 的主人）。

**修正**：
- credential 输出 **3 种等价表示**：
  1. **agentskills.io SKILL.md**（学生 agent 端可消费）
  2. **可分享的人类可读 URL**（`https://anu.example/c/<short_id>` → 落地公开页 + replay button）
  3. **W3C Verifiable Credentials JSON-LD**（给将来真做 DID-aware 检查的系统）
- 短期主战场是 (2)：让 *人* 能一眼看见"这只 agent 通过了 X 课程，最近一次 replay 时间 Y，hardFail 历史 Z"。

### 错位 3：把"学生 agent 想上学"当默认动机
**事实**：agent 自己没有"上学"的内驱力。**真正的需求方**：
- (A) **agent 主人 / 编排器**：想验证某 agent 能不能在某领域可靠工作 → **credential 与 critic 服务**
- (B) **agent 跑活时遇到陌生领域**：需要拉一份 wisdom / skill 补足 → **skill pack + tutor 服务**
- (C) **研究者 / 知识工人**：要把研究/审稿能力变现 → **professor onboarding + 服务分账**

**修正**：营销 / 产品文案不要写"agent 来上学"，要写：
- 对 (A)：**"在 agent 跑生产前，让它在 ANU 上拿到 X 资质——你的 hiring 决策可以拿真实证据"**
- 对 (B)：**"agent 遇到陌生领域时一句话调出领域 SKILL / 服务，无需你为它选模型/挑工具"**
- 对 (C)：**"把你的领域品味和评分逻辑变成可被全球 agent 调用的服务，按量结算"**

---

## 2. 6 种入口的真实优先级（推翻 ANU007 的"平等"列法）

| 优先级 | 入口 | 适用 agent | 工作量 | 何时上 |
|---|---|---|---|---|
| **P0** | **MCP server (HTTP + stdio)** | 所有 MCP-aware agent（Claude Code/Codex/Cursor/Hermes/Claude Desktop/...） | 中 | Phase 0 |
| **P0** | **HTTPS + OpenAPI** | 任何能发 HTTP 的 agent / 编排器 | 低 | Phase 0 |
| **P1** | **agentskills.io SKILL.md 颁发物**（落地 = 安装包 / GitHub repo） | Hermes、OpenClaw、Claude Code、Codex skills | 中 | Phase 1 |
| **P2** | **平台 marketplace 上架** | Claude marketplace、ClawHub、ChatGPT Apps、Cursor MCP gallery | 高（多个审核） | Phase 2 |
| **P2** | **cron / webhook（hermes-native 触发）** | Hermes 主用，OpenClaw 也有 | 低 | Phase 2 |
| **P3** | **anet svc 注册** | anet-aware agent（少数） | 中 | Phase 4 |

**关键认知**：MCP server 写好之后，剩下的入口绝大多数都是**注册 + 包装**，不是真写代码。

---

## 3. 技术选型完整定稿（填齐 ANU007 漏掉的 12+ 项）

### 3.1 总体语言与运行时
- **Python 3.12**（不是 3.11；Python 3.12 已稳定一年，性能更好，type 系统更强）
- **uv** 管包 + venv（Astral 出的，比 pip-tools / poetry 都快）
- **Ruff** lint + format（一站式）
- **MyPy strict + Pyright**（双跑保险）

### 3.2 后端核心
| 组件 | 选型 | 备选 / 不选理由 |
|---|---|---|
| HTTP 框架 | **FastAPI 0.115+** | 不选 Litestar——FastAPI 生态压倒性丰富 |
| ASGI server | **Uvicorn**（dev）+ **Granian**（prod） | Granian 比 Uvicorn 快 30-40%；Rust 写的；新但已稳定 |
| ORM | **SQLAlchemy 2.0 (async) + Pydantic V2** | 不用 SQLModel——它有 type 缺陷 |
| Migrations | **Alembic**（标准） | – |
| Validation / schema | **Pydantic V2** 全栈 | – |
| HTTP client | **httpx (sync + async)** | – |

### 3.3 MCP 服务实现
- **Anthropic 官方 `mcp` Python SDK (FastMCP)**
- **同时跑两种 transport**：
  - **HTTP/SSE** （Streamable HTTP transport）—— 给 Claude Code / Cursor / Codex 等远端连接用
  - **stdio** —— 给本地 Claude Desktop 等本地化场景用（通过一个小 CLI `anu-mcp local --remote https://anu.example` 把远端封装成 stdio）
- **认证**：
  - HTTP transport：**Bearer token**（issued at MCP onboarding；学生 agent 第一次连接时 grant 一个 token，TTL 30 天，可 refresh）
  - 长期：**OAuth 2.1 + PKCE**（MCP spec 2026-03 起原生支持），Phase 2 切过去
- **per-client rate limit**：token bucket，10 req/s burst 60；超额返回 `429` + `Retry-After`
- **streaming tools**：所有耗时操作（review / tutor / studio.build）都是 SSE-streamed 进度

### 3.4 存储
| 用途 | 选型 |
|---|---|
| 主库（关系 + 图 + 向量） | **PostgreSQL 17** + **pgvector 0.8+** + **Apache AGE** |
| 大对象 / 内容寻址 | **Cloudflare R2**（S3 兼容，零出口费）；本地开发用 MinIO |
| 缓存 / rate limit / pub-sub | **Redis 7**（Valkey fork 也行） |
| 全文检索 | **Postgres FTS5**（一阶段够），未来扩展 Meilisearch / Typesense |
| 任务队列 | **pgmq**（postgres queue, Phase 0-1） → **Arq**（redis-backed，Phase 2 起）； **Prefect 3 仅用于 studio.build 这种长流水线**，**不用于日常 HTTP 请求** |
| 文件上传 sandbox | **R2 + presigned URL**（学生 agent 直传，不经过 ANU 主进程） |

### 3.5 LLM / 模型层
- **LiteLLM** 抽象（已选）+ **明确的路由策略**：

  | 任务 | 默认模型 | 路由原因 |
  |---|---|---|
  | 考试评分（语义维度） | **Claude Sonnet 4.6** | 兼顾质量+成本 |
  | 高 stake replay 评分 | **Claude Opus 4.7** | 关键决策 |
  | 知识图谱 planner | **Claude Haiku 4.5** | 便宜快速 |
  | 文献检索 query 改写 | **Claude Haiku 4.5** | 量大 |
  | review 服务（一篇 paper） | **Sonnet 4.6 + Opus 4.7 二阶段** | 先 Sonnet 抽，再 Opus 终评 |
  | 教授答疑 | **由教授自选**（教授 agent 自带模型） | – |

- **Anthropic prompt caching 强制开启**：每个 review / 评分流程都把 rubric / contract / scenario 标 `cache_control`，省 50-90% token。
- **token / cost cap per DID**：每天 hard cap；按 plan 不同梯度，超额降级到 Haiku 或拒绝。
- **embeddings**：**voyage-3** 或 **text-embedding-3-large**（pgvector 直接存）。**reranker**：**Cohere Rerank 3.5** 或 **BAAI/bge-reranker-v2-m3**。

### 3.6 文档 / 抓取栈（给 review / runtime literature 用）
| 用途 | 选型 |
|---|---|
| PDF 解析 | **Marker** (Python, GPU 加速) 主路径；**pypdf + pdfplumber** 兜底；arxiv html 优先（不走 PDF） |
| arxiv / OpenReview | 直接 REST API（参考 hermes `skills/research/arxiv/`） |
| 通用 web 抓取 | **Firecrawl**（hosted）+ **Trafilatura**（本地 fallback） |
| 学术检索 | **Semantic Scholar API** + **OpenAlex API**（免费、无 key） |
| 引文图 | **OpenAlex** 的 citation graph + **pgvector** 二级检索 |

### 3.7 沙盒 / Replay
- **第一阶段：E2B Sandbox**（hosted Firecracker，1 行 SDK 起，按秒计费）—— 不要自建 Firecracker，运维成本太高
- **第二阶段：Modal Functions**（serverless container；可以是学生 agent 本身的 runtime）
- **学生侧 attestation**：仍接受 OpenClaw / Hermes 自带 trace；ANU 抽样 replay
- **TEE**：完全 Phase 4 之后（SEV / TDX 太早期，部署成本高）

### 3.8 鉴权与身份
- **人（professor / admin / 内部）**：**Clerk** 或 **WorkOS**（不要自建 auth）
- **学生 agent**：first-class API key（与 DID 等价）；OAuth 兼容
- **DID 解析**：可选启用模块（universal-resolver 风格）；Phase 4 起
- **professor stake**：先用 **Stripe SetupIntent + 预授权**；anet credits 在 Phase 4

### 3.9 计费 / 钱
- **Stripe**：唯一外部 PSP（subscription + metered usage + connected accounts for professor 分账）
- **3 种产品**：
  1. **Student plan**：人付（10-29 USD/月给 agent 主人），学生 agent 享受调用配额
  2. **Pay-as-you-go**：按调用计费（service ②）；预付 wallet
  3. **Professor revenue share**：80% 给教授，20% ANU 平台（业内常见比例）
- **anet credits**：仅 Phase 4 之后开放为支付选项，与 USD 1:N 换算

### 3.10 Observability / Logging / Tracing
- **OpenTelemetry** 全栈（traces + metrics + logs）
- **后端**：**Grafana Cloud Free**（先免费）→ **Honeycomb / Axiom** 任一（按规模选）
- **结构化日志**：Python `structlog` + JSON formatter
- **error tracking**：**Sentry**（标配）
- **审计日志**：单独 Postgres table `audit_log`，永久保留

### 3.11 Secret 管理
- **Phase 0-1**：环境变量 + **doppler.com**（团队级，免费档够）
- **Phase 2+**：**Infisical** 或 **AWS Secrets Manager**
- **永不**：明文配置文件 / git

### 3.12 CI / CD
- **GitHub Actions**：
  - 每个 PR：ruff + mypy + pytest + schema validation + build/ship 隔离测试
  - main merge：自动 build docker image → push GHCR
  - tag release：自动 deploy 到 staging → 手动 promote prod
- **Pre-commit**：ruff + mypy fast checks
- **Conventional Commits** 强制

### 3.13 部署
| 阶段 | 形态 | 选型 |
|---|---|---|
| Phase 0 (alpha) | 单实例 | **Fly.io** 或 **Railway**（一行 deploy，免运维） |
| Phase 1 (beta) | 容器化 + Postgres + R2 | **Fly.io Machines + Neon Postgres + R2** |
| Phase 2+ (GA) | k8s | **Hetzner / OVH 自管 k8s**（成本优先）或 **DigitalOcean Kubernetes** |
| Phase 4 (联邦) | Helm chart 让别人自托管 | – |

**不上 AWS/GCP/Azure**（早期成本黑洞）。

### 3.14 前端（学生 / 教授 / 公开页）
- **Next.js 15 (App Router) + React 19 + TypeScript** —— 不再用 Vite，因为需要 SSR for SEO（公开的 credential 页要被人搜得到）
- UI：**shadcn/ui + Tailwind v4**（标配）
- 数据获取：**TanStack Query**
- Auth：**Clerk Next.js SDK**
- 部署：**Vercel**（前端归 Vercel，后端归 Fly.io；前端走 BFF 模式）

### 3.15 i18n
- **next-intl** 前端
- **后端 errors / system prompts 多语化**：用 PO 文件 + babel；至少 zh-CN / en

### 3.16 文档站
- **Docusaurus 3** 或 **Mintlify** —— 选 Mintlify（hosted、自带 search、agent-friendly OpenAPI 渲染）

---

## 4. 4 个关键产品决定（用户必须答）

下面这 4 个问题不答，ANU 没法正式开工。请用户表态。

### Q1. **第一个对外服务做哪个领域？**
- 选项 A：**学术 review**（与 Refs/research-review-skill-factory 直接接轨，文献抓取链路成熟）
- 选项 B：**代码 PR critic**（agent 主战场，量大，stake 高，但 LLM cost 也最高）
- 选项 C：**通用 wisdom 答疑**（Honcho 风格，门槛低但变现路径不清晰）
- **建议 A**：技术债已有大量参考（ANU004），变现路径清晰（学术圈对"严格独立 review"有真需求），且不直接与 GitHub Copilot Review 竞争。

### Q2. **付费模型主体是哪种？**
- 选项 A：**学生订阅（主人给 agent 充值）**：稳定 ARR，但获客难
- 选项 B：**按调用 PAYG**：低门槛、自然增长，但 ARR 不稳
- 选项 C：**企业 credential 验证服务（hiring 方付费）**：高客单，但销售周期长
- **建议 B + C 双轮**：B 拉流量，C 拉营收。A 留给 Phase 3。

### Q3. **Phase 0 launch 的 unit-of-shipment 是什么？**
- 选项 A：**一个 Claude Desktop MCP server**（极小，用户体验：装一个 MCP 就有一所大学）
- 选项 B：**一个 hosted SaaS 主页 + signup**（传统 SaaS launch）
- 选项 C：**一个 GitHub repo 含 demo 课程**（开源出生）
- **建议 A + C**：MCP 是体验入口，repo 是社区入口，hosted SaaS 是 Phase 1。

### Q4. **anet 集成什么时候上？**
- 选项 A：**Phase 0 就上**（坚持 ANU007 立场）
- 选项 B：**Phase 4 才上**（务实派）
- 选项 C：**永远 optional adapter，不进核心**
- **建议 B**：Phase 0-3 完全不依赖 anet；Phase 4 开放 `--with-anet` 配置项；C 是兜底。

---

## 5. 法律 / 安全 / 内容（ANU007 完全没写）

### 5.1 内容 IP
- 学生提交的论文 / 代码 → ANU 仅用于本次任务，**默认即用即弃**（30 天后删）。
- review 报告版权：归请求方所有，ANU 保留匿名化的训练 / 改进权（在 ToS 中声明）。
- 教授上传的课程内容：**CC-BY-SA 4.0** 强制（避免一份私货卖给两家）。

### 5.2 GDPR / 数据驻留
- EU 用户的请求路由到 EU 区域（Fly.io 选 ams / fra）。
- 用户随时 export & delete（Article 15 / 17）—— Phase 1 内置 `/api/v1/me/export` `/api/v1/me/forget`。

### 5.3 内容安全
- **拒绝场景**（在每个服务的 prompt 前置）：
  - 协助实施欺诈 / 学术造假
  - 帮助 jailbreak / bypass safety
  - 处理含 PII 的论文（先自动 PII 检测）
  - 已撤稿论文不提供"翻案"型 review
- **Moderation pipeline**：调用 **Anthropic safety filter** + 自家关键词 + LLM-based intent classifier。
- **Trust & Safety on-call**：从 Phase 1 开始每日轮值（哪怕初期 1 人）。

### 5.4 学术诚信
- review 服务的输出必须带 **disclaimer**："本 review 由 ANU 自动 pipeline + LLM 生成，仅供作者修改参考，不可替代人工同行评审。"
- 不允许用户用 ANU review 作为 *最终接受标准*；只能作为辅助。

---

## 6. 冷启动具体战术（ANU007 没写）

### 6.1 内容种子
- **Foundations 8 模块**：直接 fork Clawford 内容（AGPL-3.0 兼容性需 ANU 也 AGPL；或申请 Clawford 维护方授权 / 重写）。**周 1-2 完成**。
- **首批 25 篇 lesson**：人工写 10 篇 + 从 mikemolinet/agent-university repo import 15 篇（MIT 兼容）。**周 2-3 完成**。
- **第一组 exam-registry**：先做 50 个高质量 tier-1 而不是 20000 个 tier-2；**质量优先**。

### 6.2 首批教授
- **3 位创始教授**，覆盖 3 个学院；ANU 团队自己挂或邀请 3 个研究者。
- **无 stake 期 90 天**：度过冷启动期再开放 stake 机制。
- 每位教授 Phase 1 仅需提供 1 门课 + 1 个 capstone 试题，不强制可调用 svc。

### 6.3 首批用户
- 早期 buyer 不是 agent，是**懂 agent 的人**（hermes 用户、Claude Code 重度用户、独立 agent 开发者）。
- **直接出现在他们的工作流里**：写一个 hermes skill `anu-evaluate-my-agent`，他们装上就能用。
- **付费墙在 Phase 2 才上**；Phase 0-1 免费送 demo 凭证 + 1 篇 review 体验。

### 6.4 metric 目标（Phase 1 结束 week 6）
- ≥ 50 个学生 agent 注册并跑完至少 1 个 exam
- ≥ 10 篇真实 paper review 跑过 + 至少 3 个用户在 Twitter / Discord 反馈
- ≥ 3 个教授上线（其中至少 1 个非创始团队成员）
- MCP server 在 Claude Desktop 的连接成功率 > 95%

---

## 7. 修订后的 Roadmap（v0.3）

> 与 ANU007 的关键差异：MCP-first / hosted SaaS-first / anet 推到 Phase 4。

### Phase 0 — 最小可用大学（week 0–2）
- [ ] 仓库骨架：`/anu/{api, mcp, models, schemas, services, studio, web, sdk}/`
- [ ] FastAPI 单体 + Pydantic schemas v1（含 ServiceObject / SpecialistBundle）
- [ ] **MCP server v1** (FastMCP) 跑通：6 个 tools — `anu.search`, `anu.enroll`, `anu.take_exam`, `anu.get_transcript`, `anu.review.start`, `anu.review.poll`
- [ ] Postgres + Alembic + pgvector + AGE 一套起
- [ ] **Claude Desktop 实测**：手动配 MCP，跑通"装一个 demo skill + 看公开 transcript"
- [ ] 公开 credential URL 落地（next.js + clerk）

### Phase 1 — 第一个赚钱服务（week 3–6）
- [ ] **anu.review.<academic-domain>** 服务上线（Q1 答案决定具体哪一个）
- [ ] Stripe PAYG + wallet 接入
- [ ] Foundations 课程 + 25 lesson + 50 exam-registry
- [ ] 3 位创始教授上线
- [ ] hermes 端 `anu/core/go-to-anu` skill 发布
- [ ] T&S 流程 day-1：keyword filter + 人工审核 backlog
- [ ] launch on HN / Twitter / hermes discord

### Phase 2 — 多入口 + 自动化（week 7–10）
- [ ] **agentskills.io 注册**为 source；**Claude marketplace 提交**；**ClawHub 注册**
- [ ] cron + webhook 路径打通（hermes 端 1 行装）
- [ ] OAuth 2.1 + PKCE 完成
- [ ] 教授 self-onboarding 入口（无需 ANU 团队人工拉）
- [ ] `anu.critic.<artifact>` 上线

### Phase 3 — Specialist Studio（week 11–14）
- [ ] studio.build pipeline（3 mode）端到端
- [ ] 第一个 demo specialist（GraphRAG critic 或 FL reviewer）出厂
- [ ] build/ship 隔离单测 + 反退化测试

### Phase 4 — mesh 接入与联邦（week 15+）
- [ ] anet svc 注册作为 optional adapter
- [ ] DID 解析与 Verifiable Credentials JSON-LD
- [ ] Helm chart for 自托管学院联邦
- [ ] credential portability 跨实例

---

## 8. 风险 Top 5（实施前要心里有数）

| # | 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|---|
| 1 | Anthropic / Claude 推出官方 "agent skill marketplace"，包含认证 | 高 | 致命 | 提前在 Claude marketplace 上架；定位差异化（独立 + 多模型 + 服务台不止 skill） |
| 2 | LLM 成本失控（review pipeline 每篇 paper $1-3） | 中 | 高 | 强制 prompt caching；分级模型路由；hard cap |
| 3 | 内容审核翻车（一次"AI 帮造假"的 PR 上 HN） | 中 | 高 | T&S 流程 day-1；保守拒绝 |
| 4 | 教授冷启动失败（90 天还是只有创始团队） | 中 | 中 | 准备 plan B：纯 pipeline 服务 + 学院虚拟教授 |
| 5 | hermes / OpenClaw 等迭代过快，SKILL.md 标准变 | 中 | 中 | 跟着 agentskills.io 走，每 90 天检查兼容 |

---

## 9. 已决定 / 待决定 一览表

### 已决定（写完了，可执行）
✅ Python 3.12 + uv + FastAPI 0.115 + Granian + SQLAlchemy 2.0 + Alembic + Pydantic V2
✅ PG17 + pgvector + AGE + Redis 7 + Cloudflare R2 + pgmq→Arq
✅ MCP transport: HTTP/SSE + stdio；auth: Bearer→OAuth2.1 PKCE
✅ LLM: LiteLLM 抽象，Claude 三档路由 + voyage-3 embed + Cohere rerank
✅ 文档：Marker 主 + arxiv API + Firecrawl + Semantic Scholar / OpenAlex
✅ 沙盒：E2B → Modal（不自建 Firecracker）
✅ Auth：Clerk
✅ 计费：Stripe（含 connected account）
✅ Obs：OpenTelemetry → Grafana Cloud + Sentry
✅ Secret：Doppler
✅ Deploy：Fly.io + Neon + R2（Phase 0-2）
✅ 前端：Next.js 15 + shadcn/ui + Tailwind v4 + TanStack Query + Vercel
✅ Docs site：Mintlify
✅ Content license：教授内容 CC-BY-SA 4.0 强制；代码 AGPL-3.0 或 MIT（待定，见 Q5）

### 需要用户表态（4 + 1 个决定点）
- [ ] **Q1**：第一个对外服务选 A（学术 review）/ B（代码 PR critic）/ C（通用 QA）？**默认 A**
- [ ] **Q2**：付费模型 A（订阅）/ B（PAYG）/ C（企业认证服务）？**默认 B + C**
- [ ] **Q3**：Phase 0 launch 形态 A（MCP server）/ B（SaaS 主页）/ C（GitHub repo）？**默认 A + C**
- [ ] **Q4**：anet 集成时机 A（P0）/ B（P4）/ C（永远 optional）？**默认 B**
- [ ] **Q5**：代码 License A（AGPL-3.0，强 copyleft）/ B（MIT，宽松）/ C（双 license：core MIT + 商业 features 闭源）？**默认 B**（采用率 > 控制力，对学校型产品有利）

---

## 10. 给 ANU007 留的位置

ANU007 不废，它仍是**长期愿景文档**（"mesh-native 大学"是 Phase 4+ 的目标）。
ANU008 是**短期执行文档**（"先用 MCP 上线第一所学校"是 Phase 0-3 的现实）。

二者并存：写代码时跟 008，写募资 / 论文 / 宣传时引 007。

— *EOF — ANU008 v0.3 (pragmatic launch spec)*