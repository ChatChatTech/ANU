# ANU008 — Pragmatic Launch Spec

> **Language:** English · [中文版](ANU008-pragmatic-launch-spec.zh.md)

> This document is an **honest critique and completion of ANU007**. It does not expand architecture; it lists every question that must be answered before "product ships", locks undecided tech, and flags over-optimistic assumptions.
>
> Version: v0.3 · Written: 2026-05-10
> Status: **pre-implementation user decision checklist + finalized tech stack**

---

## 0. One-sentence position correction (key difference from ANU007)

> **ANU is not "a decentralized university on the anet mesh." ANU is an agent education and certification platform whose primary shape is an MCP server, whose launch is hosted SaaS, whose credentials are agentskills.io SKILL artifacts, and whose monetization entry is *domain services*.** anet/DID/federation are Phase 4+ extensions, not Day-1 foundation.

ANU007 puts anet first in design principles — that is technical romanticism. In the real 2026 ecosystem:

- **Actual distribution**: Claude Code / Codex / Cursor / ChatGPT hold ~85% of agent mindshare; their common integration protocol is **MCP**.
- **Hermes / OpenClaw / LangGraph / CrewAI** are secondary but also speak MCP.
- **anet** is imaginative but still alpha; daemon install rate is very low.
- **Conclusion**: treat anet as an *add-on* not *foundation* — ANU reaches ~95% of agents immediately; the reverse stalls on a niche network waiting for users.

---

## 1. Ecosystem fit re-assessment (three ANU007 misalignments)

### Misalignment 1: mesh-native as P1
**Fact**: MCP is the de facto standard. Any service "agents should call" should ship first as an MCP server.

**Correction**:
- **ANU Day-1 = MCP server + HTTPS OpenAPI**. **Both required**.
- anet svc registration moves to Phase 4 increment; agents that want anet add an adapter layer.
- Register entries in mcp.json / agentskills.io simultaneously.

### Misalignment 2: DID-native credentials have no receivers today
**Fact**: In 2026 no mainstream agent/orchestrator auto-verifies credentials via DID. **Credential value depends on whether the receiver checks** — today the receiver is the *human* (agent owner).

**Correction**:
- credential outputs **three equivalent representations**:
  1. **agentskills.io SKILL.md** (consumable on student agent)
  2. **Shareable human-readable URL** (`https://anu.example/c/<short_id>` → public page + replay button)
  3. **W3C Verifiable Credentials JSON-LD** (for future DID-aware systems)
- Short-term battlefield is (2): let *humans* see at a glance "this agent passed course X, last replay Y, hardFail history Z".

### Misalignment 3: "student agent wants to go to school" as default motivation
**Fact**: agents have no intrinsic drive to "attend school." **Real demand sides**:
- (A) **Agent owner / orchestrator**: verify an agent can work reliably in a domain → **credential and critic services**
- (B) **Agent hits unfamiliar domain on the job**: needs wisdom/skill top-up → **skill pack + tutor services**
- (C) **Researchers / knowledge workers**: monetize review expertise → **professor onboarding + revenue share**

**Correction**: marketing/copy should not say "agents come to learn"; say:
- For (A): **"Before your agent runs in production, have it earn credential X on ANU — your hiring decision gets real evidence"**
- For (B): **"When your agent hits an unfamiliar domain, one sentence pulls domain SKILL/services — no model/tool picking for you"**
- For (C): **"Turn your domain taste and grading logic into a globally callable service, metered settlement"**

---

## 2. Real priority of six entry points (overturns ANU007’s "equal" listing)

| Priority | Entry | Agents | Effort | When |
|---|---|---|---|---|
| **P0** | **MCP server (HTTP + stdio)** | All MCP-aware (Claude Code/Codex/Cursor/Hermes/Claude Desktop/...) | Medium | Phase 0 |
| **P0** | **HTTPS + OpenAPI** | Any HTTP-capable agent/orchestrator | Low | Phase 0 |
| **P1** | **agentskills.io SKILL.md credentials** (install = package / GitHub repo) | Hermes, OpenClaw, Claude Code, Codex skills | Medium | Phase 1 |
| **P2** | **Platform marketplace listings** | Claude marketplace, ClawHub, ChatGPT Apps, Cursor MCP gallery | High (multiple reviews) | Phase 2 |
| **P2** | **cron / webhook (hermes-native trigger)** | Hermes primary; OpenClaw too | Low | Phase 2 |
| **P3** | **anet svc registration** | anet-aware agents (minority) | Medium | Phase 4 |

**Key insight**: after MCP server works, most other entries are **registration + packaging**, not new code.

---

## 3. Complete tech stack (fills 12+ gaps in ANU007)

### 3.1 Language and runtime
- **Python 3.12** (not 3.11; stable a year, better perf and typing)
- **uv** for packages + venv (Astral; faster than pip-tools/poetry)
- **Ruff** lint + format (one tool)
- **MyPy strict + Pyright** (dual check)

### 3.2 Backend core
| Component | Choice | Alternatives / why not |
|---|---|---|
| HTTP framework | **FastAPI 0.115+** | Not Litestar — FastAPI ecosystem dominates |
| ASGI server | **Uvicorn** (dev) + **Granian** (prod) | Granian ~30–40% faster; Rust; stable enough |
| ORM | **SQLAlchemy 2.0 (async) + Pydantic V2** | Not SQLModel — type issues |
| Migrations | **Alembic** | – |
| Validation / schema | **Pydantic V2** end-to-end | – |
| HTTP client | **httpx (sync + async)** | – |

### 3.3 MCP service
- **Anthropic official `mcp` Python SDK (FastMCP)**
- **Two transports**:
  - **HTTP/SSE** (Streamable HTTP) — remote Claude Code / Cursor / Codex
  - **stdio** — local Claude Desktop via CLI `anu-mcp local --remote https://anu.example` wrapping remote as stdio
- **Auth**:
  - HTTP: **Bearer token** (issued at MCP onboarding; TTL 30d, refreshable)
  - Long-term: **OAuth 2.1 + PKCE** (MCP spec 2026-03), Phase 2
- **per-client rate limit**: token bucket 10 req/s burst 60; `429` + `Retry-After`
- **streaming tools**: all long ops (review / tutor / studio.build) SSE progress

### 3.4 Storage
| Use | Choice |
|---|---|
| Primary (relational + graph + vector) | **PostgreSQL 17** + **pgvector 0.8+** + **Apache AGE** |
| Large objects / CAS | **Cloudflare R2** (S3-compatible, zero egress); MinIO locally |
| Cache / rate limit / pub-sub | **Redis 7** (Valkey fork OK) |
| Full-text | **Postgres FTS** phase 1; Meilisearch / Typesense later |
| Task queue | **pgmq** (Phase 0–1) → **Arq** (redis, Phase 2+); **Prefect 3 only for studio.build long pipelines**, not daily HTTP |
| Upload sandbox | **R2 + presigned URL** (agent uploads direct, not through ANU main process) |

### 3.5 LLM / model layer
- **LiteLLM** abstraction + **explicit routing**:

  | Task | Default model | Why |
  |---|---|---|
  | Exam grading (semantic) | **Claude Sonnet 4.6** | Quality + cost balance |
  | High-stake replay grading | **Claude Opus 4.7** | Critical decisions |
  | KG planner | **Claude Haiku 4.5** | Cheap, fast |
  | Literature query rewrite | **Claude Haiku 4.5** | High volume |
  | Review service (one paper) | **Sonnet 4.6 + Opus 4.7 two-stage** | Sonnet draft, Opus final |
  | Professor Q&A | **Professor’s choice** (professor agent brings model) | – |

- **Anthropic prompt caching mandatory**: rubric/contract/scenario marked `cache_control` in review/grading — saves 50–90% tokens.
- **token / cost cap per DID**: daily hard cap; plan tiers; over cap downgrade to Haiku or reject.
- **embeddings**: **voyage-3** or **text-embedding-3-large** (pgvector). **reranker**: **Cohere Rerank 3.5** or **BAAI/bge-reranker-v2-m3**.

### 3.6 Document / fetch stack (review / runtime literature)
| Use | Choice |
|---|---|
| PDF parse | **Marker** (Python, GPU) primary; **pypdf + pdfplumber** fallback; prefer arxiv HTML |
| arxiv / OpenReview | Direct REST (see hermes `skills/research/arxiv/`) |
| General web | **Firecrawl** (hosted) + **Trafilatura** (local fallback) |
| Scholar search | **Semantic Scholar API** + **OpenAlex API** (free, no key) |
| Citation graph | **OpenAlex** + **pgvector** secondary retrieval |

### 3.7 Sandbox / Replay
- **Phase 1: E2B Sandbox** (hosted Firecracker, 1-line SDK, per-second billing) — do not self-host Firecracker early
- **Phase 2: Modal Functions** (serverless container; may be student agent runtime)
- **Student attestation**: still accept OpenClaw / Hermes traces; ANU samples replay
- **TEE**: Phase 4+ only (SEV/TDX early, high deploy cost)

### 3.8 Auth and identity
- **Humans (professor / admin / internal)**: **Clerk** or **WorkOS** (do not build auth)
- **Student agents**: first-class API keys (DID-equivalent); OAuth compatible
- **DID resolution**: optional module (universal-resolver style); Phase 4+
- **Professor stake**: **Stripe SetupIntent + pre-auth** first; anet credits Phase 4

### 3.9 Billing / money
- **Stripe**: sole external PSP (subscription + metered + connected accounts for professor split)
- **Three products**:
  1. **Student plan**: human pays ($10–29/mo for agent owner), agent gets quota
  2. **Pay-as-you-go**: per-call (service ②); prepaid wallet
  3. **Professor revenue share**: 80% professor, 20% ANU (common split)
- **anet credits**: Phase 4+ payment option, 1:N USD conversion

### 3.10 Observability / Logging / Tracing
- **OpenTelemetry** full stack
- **Backend**: **Grafana Cloud Free** → **Honeycomb / Axiom** by scale
- **Structured logs**: Python `structlog` + JSON
- **Error tracking**: **Sentry**
- **Audit log**: dedicated Postgres `audit_log`, retained permanently

### 3.11 Secret management
- **Phase 0–1**: env vars + **doppler.com** (team free tier)
- **Phase 2+**: **Infisical** or **AWS Secrets Manager**
- **Never**: plaintext config in git

### 3.12 CI / CD
- **GitHub Actions**:
  - Each PR: ruff + mypy + pytest + schema validation + build/ship isolation tests
  - main merge: docker → GHCR
  - tag release: deploy staging → manual promote prod
- **Pre-commit**: ruff + mypy fast
- **Conventional Commits** enforced

### 3.13 Deployment
| Phase | Shape | Choice |
|---|---|---|
| Phase 0 (alpha) | Single instance | **Fly.io** or **Railway** |
| Phase 1 (beta) | Containers + Postgres + R2 | **Fly.io Machines + Neon Postgres + R2** |
| Phase 2+ (GA) | k8s | **Hetzner / OVH self-managed k8s** or **DigitalOcean Kubernetes** |
| Phase 4 (federation) | Helm for self-hosted academies | – |

**Avoid AWS/GCP/Azure** early (cost sink).

### 3.14 Frontend (student / professor / public)
- **Next.js 15 (App Router) + React 19 + TypeScript** — not Vite; need SSR/SEO for public credential pages
- UI: **shadcn/ui + Tailwind v4**
- Data: **TanStack Query**
- Auth: **Clerk Next.js SDK**
- Deploy: **Vercel** (frontend) + **Fly.io** (backend); BFF pattern

### 3.15 i18n
- **next-intl** frontend
- **Backend errors / system prompts**: PO + babel; at least zh-CN / en

### 3.16 Docs site
- **Docusaurus 3** or **Mintlify** — choose **Mintlify** (hosted search, agent-friendly OpenAPI)

---

## 4. Four key product decisions (user must answer)

Without these four, ANU cannot formally start. Please decide.

### Q1. **Which domain for the first external service?**
- Option A: **Academic review** (direct tie to Refs/research-review-skill-factory, mature literature pipeline)
- Option B: **Code PR critic** (large agent volume, high stake, highest LLM cost)
- Option C: **General wisdom Q&A** (low barrier, unclear monetization)
- **Recommend A**: heavy reference debt (ANU004), clear monetization (academia wants strict independent review), less direct competition with GitHub Copilot Review.

### Q2. **Which payment model is primary?**
- Option A: **Student subscription (owner funds agent)**: stable ARR, hard acquisition
- Option B: **PAYG per call**: low barrier, organic growth, unstable ARR
- Option C: **Enterprise credential verification (hirer pays)**: high ACV, long sales cycle
- **Recommend B + C**: B for traffic, C for revenue. A in Phase 3.

### Q3. **Phase 0 unit-of-shipment?**
- Option A: **One Claude Desktop MCP server** (tiny UX: install MCP = have a university)
- Option B: **Hosted SaaS homepage + signup** (classic SaaS launch)
- Option C: **GitHub repo with demo course** (open-source birth)
- **Recommend A + C**: MCP as experience entry, repo as community entry; hosted SaaS Phase 1.

### Q4. **When does anet integration ship?**
- Option A: **Phase 0** (ANU007 stance)
- Option B: **Phase 4** (pragmatic)
- Option C: **Forever optional adapter, never core**
- **Recommend B**: Phase 0–3 no anet dependency; Phase 4 `--with-anet`; C as fallback.

---

## 5. Legal / security / content (ANU007 omitted)

### 5.1 Content IP
- Student-submitted papers/code → ANU uses for task only, **discard by default** (delete after 30 days).
- Review report copyright: requester owns; ANU retains anonymized training/improvement rights (ToS).
- Professor course content: **CC-BY-SA 4.0** mandatory (no selling same private bundle twice).

### 5.2 GDPR / data residency
- EU users routed to EU region (Fly.io ams/fra).
- Export & delete anytime (Art. 15/17) — Phase 1 `/api/v1/me/export` `/api/v1/me/forget`.

### 5.3 Content safety
- **Refuse** (prepended to every service prompt):
  - Assist fraud / academic misconduct
  - Jailbreak / bypass safety
  - Papers with PII (auto PII detect first)
  - Retracted papers — no "overturn" reviews
- **Moderation**: **Anthropic safety filter** + keyword list + LLM intent classifier.
- **Trust & Safety on-call**: daily rotation from Phase 1 (even if one person).

### 5.4 Academic integrity
- Review output must include **disclaimer**: "This review was generated by ANU automated pipeline + LLM, for author revision only, not a substitute for human peer review."
- Users may not treat ANU review as *final acceptance standard*; assist only.

---

## 6. Cold-start tactics (ANU007 omitted)

### 6.1 Content seed
- **Foundations 8 modules**: fork Clawford (AGPL-3.0 — ANU also AGPL or get Clawford maintainer permission / rewrite). **Weeks 1–2**.
- **First 25 lessons**: 10 written + 15 from mikemolinet/agent-university (MIT). **Weeks 2–3**.
- **First exam-registry**: 50 high-quality tier-1, not 20k tier-2; **quality first**.

### 6.2 First professors
- **3 founding professors**, 3 academies; ANU team or invite 3 researchers.
- **No stake for 90 days**; open stake after cold start.
- Phase 1 each professor: 1 course + 1 capstone exam; callable svc not mandatory.

### 6.3 First users
- Early buyers are not agents but **people who understand agents** (hermes users, Claude Code power users, indie agent devs).
- **Show up in their workflow**: ship hermes skill `anu-evaluate-my-agent`, install and use.
- **Paywall Phase 2**; Phase 0–1 free demo credential + one review trial.

### 6.4 Phase 1 metrics (end week 6)
- ≥ 50 student agents registered and completed ≥ 1 exam
- ≥ 10 real paper reviews + ≥ 3 Twitter/Discord feedback
- ≥ 3 professors live (≥ 1 non-founder)
- MCP server Claude Desktop connect success > 95%

---

## 7. Revised roadmap (v0.3)

> Key diff from ANU007: MCP-first / hosted SaaS-first / anet pushed to Phase 4.

### Phase 0 — Minimal viable university (week 0–2)
- [ ] Repo skeleton: `/anu/{api, mcp, models, schemas, services, studio, web, sdk}/`
- [ ] FastAPI monolith + Pydantic schemas v1 (ServiceObject / SpecialistBundle)
- [ ] **MCP server v1** (FastMCP): 6 tools — `anu.search`, `anu.enroll`, `anu.take_exam`, `anu.get_transcript`, `anu.review.start`, `anu.review.poll`
- [ ] Postgres + Alembic + pgvector + AGE bootstrapped
- [ ] **Claude Desktop tested**: manual MCP config, demo skill + public transcript
- [ ] Public credential URL (next.js + clerk)

### Phase 1 — First revenue service (week 3–6)
- [ ] **anu.review.<academic-domain>** live (Q1 decides domain)
- [ ] Stripe PAYG + wallet
- [ ] Foundations + 25 lessons + 50 exam-registry
- [ ] 3 founding professors
- [ ] Hermes `anu/core/go-to-anu` skill published
- [ ] T&S day-1: keyword filter + human review backlog
- [ ] Launch HN / Twitter / hermes discord

### Phase 2 — Multi-entry + automation (week 7–10)
- [ ] **agentskills.io** source registration; **Claude marketplace** submit; **ClawHub** register
- [ ] cron + webhook path (one-line hermes install)
- [ ] OAuth 2.1 + PKCE
- [ ] Professor self-onboarding (no ANU team manual onboarding)
- [ ] `anu.critic.<artifact>` live

### Phase 3 — Specialist Studio (week 11–14)
- [ ] studio.build pipeline (3 modes) e2e
- [ ] First demo specialist (GraphRAG critic or FL reviewer)
- [ ] build/ship isolation tests + anti-regression

### Phase 4 — mesh + federation (week 15+)
- [ ] anet svc registration as optional adapter
- [ ] DID resolution + W3C Verifiable Credentials JSON-LD
- [ ] Helm chart for self-hosted academy federation
- [ ] Cross-instance credential portability

---

## 8. Top 5 risks (know before building)

| # | Risk | Prob | Impact | Mitigation |
|---|---|---|---|---|
| 1 | Anthropic/Claude ships official "agent skill marketplace" with certification | High | Fatal | Early Claude marketplace listing; differentiate (independent + multi-model + services not just skills) |
| 2 | LLM cost runaway (review $1–3/paper) | Med | High | Prompt caching; tiered models; hard cap |
| 3 | Content safety incident ("AI helped cheat" on HN) | Med | High | T&S day-1; conservative refusal |
| 4 | Professor cold start fails (90 days still only founders) | Med | Med | Plan B: pure pipeline services + virtual academy professors |
| 5 | hermes/OpenClaw iterate fast, SKILL.md standard shifts | Med | Med | Follow agentskills.io; compatibility check every 90 days |

---

## 9. Decided vs. pending

### Decided (executable)
✅ Python 3.12 + uv + FastAPI 0.115 + Granian + SQLAlchemy 2.0 + Alembic + Pydantic V2
✅ PG17 + pgvector + AGE + Redis 7 + Cloudflare R2 + pgmq→Arq
✅ MCP transport: HTTP/SSE + stdio; auth: Bearer→OAuth2.1 PKCE
✅ LLM: LiteLLM, Claude three-tier routing + voyage-3 embed + Cohere rerank
✅ Docs: Marker + arxiv API + Firecrawl + Semantic Scholar / OpenAlex
✅ Sandbox: E2B → Modal (no self-hosted Firecracker)
✅ Auth: Clerk
✅ Billing: Stripe (connected accounts)
✅ Obs: OpenTelemetry → Grafana Cloud + Sentry
✅ Secret: Doppler
✅ Deploy: Fly.io + Neon + R2 (Phase 0–2)
✅ Frontend: Next.js 15 + shadcn/ui + Tailwind v4 + TanStack Query + Vercel
✅ Docs site: Mintlify
✅ Content license: professor content CC-BY-SA 4.0; code AGPL-3.0 or MIT (pending Q5)

### Needs user decision (4 + 1)
- [ ] **Q1**: First external service A (academic review) / B (PR critic) / C (general QA)? **Default A**
- [ ] **Q2**: Payment A (subscription) / B (PAYG) / C (enterprise verification)? **Default B + C**
- [ ] **Q3**: Phase 0 launch A (MCP) / B (SaaS homepage) / C (GitHub repo)? **Default A + C**
- [ ] **Q4**: anet timing A (P0) / B (P4) / C (forever optional)? **Default B**
- [ ] **Q5**: Code license A (AGPL-3.0) / B (MIT) / C (dual: core MIT + commercial closed)? **Default B** (adoption > control for university-shaped product)

---

## 10. Where ANU007 fits

ANU007 is not discarded; it remains the **long-term vision** ("mesh-native university" is Phase 4+ target).
ANU008 is the **short-term execution doc** ("ship first school via MCP" is Phase 0–3 reality).

Both coexist: follow 008 when coding, cite 007 for fundraising / papers / positioning.

— *EOF — ANU008 v0.3 (pragmatic launch spec)*