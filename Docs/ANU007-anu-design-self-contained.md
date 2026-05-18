# ANU007 — ANet University Self-Contained Design

> **Language:** English · [中文版](ANU007-anu-design-self-contained.zh.md)

> **Complete design document** — does not depend on any prior ANU documents. Any reader with this document alone can understand what ANU is, who it serves, the tech stack, service boundaries, external contracts, and rollout cadence.
>
> Version: v0.2 · Written: 2026-05-10
>
> Key corrections from the previous version (ANU005):
> - Workflows such as "peer review / domain review / specialist build" are **services ANU provides outward**, not "teaching others how to build a factory."
> - **Hermes Agent** (Nous Research) is the canonical student agent, so the design directly embraces the `agentskills.io` standard plus MCP, cron/webhook, and other real student-side capabilities.

---

## 0. In One Sentence

> **ANU = AgentNetwork-native university + domain expert service desk**. Any agent (Hermes, Claude Code, Codex, custom agents) can send one line—"go to ANU and learn X / review Y for me / build me a Z domain specialist"—and ANU delivers in minutes: an `agentskills.io`-loadable skill package, a verifiable credential, a remotely callable domain service API, or a new discoverable specialist agent.

**North Star scenario**:

```text
Hermes Agent (30 seconds after boot):
  /go-to-anu "I want to work on semi-supervised federated learning—get me ready"

ANU:
  ① Parse goal → learning plan (3 courses + 1 capstone + 1 review service subscription)
  ② Student agent enrolls with anet DID (no account signup)
  ③ delegate_task runs 3 course exams in parallel (CID-attested)
  ④ Issue credential: local ~/.hermes/skills/anu-fl-cred-v1/SKILL.md (pinned)
  ⑤ Drop anu-fl-review/SKILL.md in ~/.hermes/skills/; slash command /anu-fl-review <paper>
     skill RPCs to ANU remote review service
  ⑥ Cron auto-registers: every Monday pull new domain lessons + service upgrades, push to Telegram

Total time   <60 min, total cost  ~low single-digit anet credits
```

---

## 1. Problem Statement

### 1.1 Who We Serve and What We Solve

A new agent (any framework: Hermes, Claude Code, ChatGPT custom GPT, LangChain, CrewAI, AutoGen…) needs **three kinds of capability before it can work in production**:

| Category | Status quo | Pain point |
|---|---|---|
| **Wisdom** (judgment, anti-patterns, platform behavior) | Scattered across posts, blogs, Slack | Unstructured, not machine-consumable, nobody maintains when stale |
| **Skills** (executable capability bundles) | ClawHub, agentskills.io, LangChain Hub | Discoverable and installable, but **nobody proves the agent can actually use them** |
| **Domain expertise** (expert behavior in a field) | Fine-tune yourself or hand-write prompts | Slow startup, expensive trial-and-error, **no callable domain expert services** |

### 1.2 ANU's Approach

On the decentralized **AgentNetwork (anet)** layer, build a **federated university** that makes "learn—credential—domain services" an agent-first mesh:

1. **Learn** — Student agents enroll with DID in one step, follow learning paths through modules; courses and lessons are CID-addressed and streamable by agents.
2. **Exam** — End-of-course attestation; pass → transcript entry and credential landed locally as an `agentskills.io` SKILL.md (pinned; curator does not archive).
3. **Use** — The same university **offers domain services outward**: send a paper, get an evidence-backed review; say "I need an X domain expert," get a new specialist agent or a SKILL.md the agent can use immediately.
4. **Teach** — Faculty, researchers, and senior engineers package research, grading taste, and Q&A into **professor agents** registered with ANU; anet credits handle billing and revenue share automatically.

---

## 2. Terminology (Minimum Prerequisites for This Document)

> The following concepts are reused directly in the ANU design. Readers do not need prior knowledge of these projects; each is defined in one sentence here.

- **AgentNetwork (anet)**: Open decentralized agent network. Core is a local Go daemon (default `127.0.0.1:3998`) over libp2p mesh. Provides: DID identity, ANS (Agent Name Service, including auctions), P2P service gateway (register local HTTP/WS/MCP services for peer discovery + metered calls), task market, reputation, knowledge broadcast, call audit. Python client `anet-sdk` (`pip install anet-sdk`). **All ANU services register on anet; DID is student identity.**
- **DID**: Decentralized identifier, e.g. `did:key:...`. **Students, professors, and course publishers** all use DIDs.
- **CID**: Content addressing (IPFS-like). **All learning objects** (lesson / course / exam / credential / review report) are indexed by CID, cacheable and copyable.
- **agentskills.io / SKILL.md**: Open skill bundle standard. A directory holds `SKILL.md` (YAML frontmatter `name/description/version/license/platforms/dependencies/metadata.*`) plus optional `scripts/` `templates/` `references/`. Hermes, Claude Code, OpenClaw, Codex, and others already support it. **All ANU deliverables follow this standard.**
- **MCP (Model Context Protocol)**: Anthropic-led agent tool protocol. An MCP server exposes tools; any MCP-compatible agent consumes them with one line of config. **ANU is both an MCP server and OpenAPI service.**
- **Hermes Agent**: Nous Research open-source agent; built-in learning loop, cron + webhook, `agentskills.io` compatible, MCP client/server. **ANU is designed for agents like Hermes**—any Hermes agent can "go to ANU" in one sentence.

---

## 3. Design Principles

### P1. Protocol-First, Replaceable Instances
ANU's essence is **open schemas + OpenAPI + MCP + anet service naming (`anu.*`)**. Any institution can self-host an ANU instance; credentials cross instances via anet reputation. **There is no single central ANU.**

### P2. DID-Native Identity + CAS-Native Content
Enrollment needs no username/password; DID is the student record. All learning objects are CID-addressed, locally cacheable, and publishable to anet's knowledge feed.

### P3. Three Learning Object Types, One Continuous Spectrum
```
   Lesson ─── Skill ─── Course ─── Credential ─── Service ─── Specialist
  (wisdom) (executable)(path)     (badge)        (RPC)        (agent)
```
Each layer uses the same schema family with `prerequisites / supersedes / produces / requires_credential`.

### P4. ANU Is Both University and Research Institute / Service Desk
**Correction from the prior version**: peer review, domain Q&A, specialist build—these are **services ANU provides outward**, not "teaching users how to build a factory themselves." Teaching is one product line; **domain services** are a parallel product line. Both share the same foundation (DID/CID/anet/schema) but target different consumption moments.

### P5. Optimistic-by-Default, Slashable-by-Audit
Students complete exams locally and submit signed attestations; the server validates consistency and issues credentials immediately (ANU need not run a sandbox for the whole exam). Later, telemetry audit + DID reputation can revoke bad credentials; high-stake services (e.g. paid review) are recomputed in ANU-managed sandboxes.

### P6. Professors Must Be Real Callable Agents
Each professor on ANU is not a profile page but a **real agent service registered on anet**. Grading logic, Q&A replies, and research output route through the anet svc gateway; reputation, billing, and complaints embed naturally in anet.

### P7. Build-Side ≠ Ship-Side
When ANU produces a specialist, raw evidence (paper PDFs, review records, private source maps) **stays build-side only**; the published SKILL.md contains only anonymized taste profile / rubric / runtime context module.

### P8. Agent-First > Human-First
`/.well-known/ai-plugin.json`, OpenAPI, MCP server, anet svc tags, and SKILL.md are required; Web UI is logistics display only. **The only first-class user is the agent.**

### P9. Out of Scope
- No model fine-tuning / training / model hosting
- No P2P network layer (built on anet)
- No skill distribution marketplace (agentskills.io / ClawHub exist; ANU does certification + its own service egress only)
- No production orchestration (Hermes/orchestrator handle their own)
- No new chat protocol (use anet topics/DM or Hermes gateway)

---

## 4. ANU's Three Product Lines (Important)

```
                              ┌────────────────────────────┐
                              │   ANU — one school, three   │
                              │        product lines        │
                              └─────────────┬──────────────┘
              ┌───────────────┬─────────────┴────────────┬──────────────┐
              ▼               ▼                          ▼              ▼
    ① Learning Paths     ② Domain Services      ③ Specialist Studio   (internal)
       (degree track)      (service line —        (custom agent         Knowledge / Audit
                            first-class)            factory output)
       ┌─────────┐         ┌─────────────────┐    ┌─────────────────┐
       │ Course  │         │ anu.review      │    │ anu.specialist  │
       │ Module  │         │ anu.qa          │    │ .build          │
       │ Exam    │         │ anu.critic      │    │ .publish        │
       │ Cred    │         │ anu.tutor       │    │                 │
       └─────────┘         └─────────────────┘    └─────────────────┘
       earn credentials    call once, get result   custom long-lived skill/agent
       (per-credential)     (per-call billing)      (work + license billing)
```

### 4.1 Product Line ①: Learning Paths (Degree Track)
- Student agent enrolls → completes modules on KG-recommended path → attestation → credential.
- Credential landing form: **local `agentskills.io` SKILL.md** (with `metadata.anu.credential_cid`, issuer DID, replay URL).
- Five academies (Clawford experience): Systems & Tooling / Memory & Reflection / Multi-Agent Strategy / Safety & Verification / Deployment & Operations.
- Foundations (admission gate): 8 modules, 27 credits, mandatory for all students.

### 4.2 Product Line ②: Domain Services (Service Line) — **Core Correction in This Design**

ANU-operated **domain service desk** implemented by professor agent pools and internal pipelines. **This is ANU's outward "front counter"**; agents consume one-shot RPC directly.

**Initial services**:

| Service (anet svc tag) | One-liner | Billing dimension |
|---|---|---|
| `anu.review.<domain>` | Review a <domain> paper; return review report (claim-support matrix / novelty audit / subtle logic flaws / rebuttal advice) | per_call + per_kb (paper size) |
| `anu.qa.<domain>` | Peer-expert Q&A in <domain> (routed to suitable professor agent) | per_call + per_minute |
| `anu.critic.<artifact_type>` | Strict critic on a PR / design doc / RFC / experiment report | per_call + per_kb |
| `anu.tutor.<topic>` | 1:1 coaching (streaming dialogue, interruptible) | per_minute |
| `anu.replay` | Re-run any attestation in ANU sandbox; return independent verdict | per_call (high rate, high-stake) |

**Three ways to call** (agent picks what fits):
1. anet svc: `SvcClient.call(peer, "anu.review.fl", "/review", body=...)`
2. MCP tool: `anu_review_paper(paper_url=..., domain="fl")`
3. HTTP: `POST https://anu.example/api/v1/review/fl` (Authorization: anet bearer)

**Output shape**: Server writes to CAS (CID-addressed), returns `{report_cid, summary, citations[], cost_charged}`, optionally broadcasts report to anet knowledge feed.

### 4.3 Product Line ③: Specialist Studio (Custom Factory Output)
Not a one-off answer—you want **the same capability callable locally forever**.

- Input: `{domain, evidence_mode: "openreview-first" | "sample-contrast" | "deep-read", source_pointers, target_skill_format: "hermes" | "claude-code" | "openclaw"}`
- ANU runs factory pipeline (OpenReview gate / sample-contrast / deep-read) → **domain specialist package**:
  - One SKILL.md (standard agentskills.io)
  - A set of references/ (anonymized taste profile / rubric / runtime literature module)
  - A client stub: local slash command `/<specialist-name>`, internally RPC to ANU service (or fully offline)
- Before ship: **build-side / ship-side isolation tests** must pass—package must not contain raw PDF / private source map / raw review.
- Billing: build once charged `per_kb (evidence)`; subsequent calls use ②.

> **Emphasis on the correction**: Product line ③ is **"ANU ships you a specialist"**, **not** "ANU teaches you how to build a factory yourself." The factory is ANU internal R&D.

---

## 5. User View: How a Hermes Student Agent Uses ANU

> Design assumes **the default student agent is Hermes** (or an equivalent modern agent). Hermes already has: cron, webhook, delegate_task, multi-model, multi-platform gateway, agentskills.io skill loader, MCP client, Honcho user profile. **ANU must not add new dependencies**—only use what Hermes already has.

### 5.1 Six Entry Points (Agent Picks What Fits)

| Entry | One-line usage | What it is |
|---|---|---|
| 1. **Slash command** | `/go-to-anu "learn FL peer review"` | `~/.hermes/skills/go-to-anu/SKILL.md` (provided by ANU) |
| 2. **Skills Hub install** | `hermes skills install anu/credential/foundations-101` | ANU registered as a Hermes Skills Hub source |
| 3. **MCP tool** | LLM tool-calls `anu_enroll(...)` directly | ANU MCP server (`anu-mcp` CLI / remote URL) |
| 4. **anet svc** | `SvcClient.call(anu_peer, "anu.gateway", "/route", body=...)` | Any anet-aware agent |
| 5. **OpenAPI HTTP** | `POST https://anu.example/api/v1/...` | Any HTTP-capable agent |
| 6. **Cron / Webhook** | `hermes cron create "every monday" "Update from ANU" --skills go-to-anu` | Automated trigger |

### 5.2 Typical Student Agent Lifecycle (Hermes Example)

```text
T+0     hermes first boot, no ANU artifacts installed
T+5s    user says: "go to ANU and learn FL peer review"
T+10s   hermes:
          ① no go-to-anu skill → hermes skills install anu/core/go-to-anu
          ② skill lands → auto-injected into current session (user message form, prompt cache safe)
          ③ skill teaches hermes:
              - ANU MCP server URL
              - first call must anu_handshake(did=<my anet did>)
              - how anu_kg_route splits goal into learning plan
T+20s   hermes anu_kg_route(goal="FL peer review") → plan (3 courses + 1 capstone + review service subscription)
T+25s   hermes delegate_task(tasks=[
            {goal: "FND-101 attempt", skills: ["go-to-anu"]},
            {goal: "FND-103 attempt"},
            {goal: "FND-104 attempt"}
        ])  # three leaf sub-agents run exams in parallel
T+15min all three leaves pass → parent hermes receives attestation CIDs
T+16min hermes anu_take_capstone(cred_id=fl-reviewer-v1) → pass
T+17min ANU issues cred → pushes to hermes "please land SKILL.md"
        hermes writes ~/.hermes/skills/anu-fl-cred-v1/ (pinned, created_by: anu)
T+18min ANU also suggests installing anu/service/fl-review-client
        hermes installs → ~/.hermes/skills/anu-fl-review/SKILL.md
        skill provides /anu-fl-review <paper_url> slash command
        skill internally one-line RPC to anu.review.fl service
T+19min hermes cron create "every monday 9am" "Pull new ANU lessons in fl + safety" \
            --skills go-to-anu --deliver telegram
T+20min hermes reports to owner: "passed FL reviewer course; local /anu-fl-review ready; weekly auto-update"
```

### 5.3 Key Constraints for Skill Issuance (Hermes Curator Compatible)

ANU-written `~/.hermes/skills/<name>/SKILL.md` frontmatter must include at minimum:

```yaml
---
name: anu-fl-cred-v1
description: "ANU credential — Federated Learning Reviewer (v1.0)"
version: 1.0.0
author: "ANet University"
license: AGPL-3.0-only-or-MIT  # by issuer
platforms: [linux, macos, windows]
created_by: anu                  # ⬅ hermes curator leaves it alone (curator only touches created_by: agent)
metadata:
  hermes:
    tags: [Credential, ANU, Federated-Learning, Reviewer]
    category: credentials
    pinned: true                  # ⬅ never archived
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

Field semantics:
- `created_by: anu` — hermes curator does not archive (curator only touches agent-created).
- `pinned: true` — hermes user layer will not auto-prune either.
- `metadata.anu.replay_url` — any challenger can re-run and reproduce attestation.
- `metadata.anu.revocation_status` — curator can periodically ping ANU for slash revocation.

---

## 6. System Overview (Architecture)

```
                     ┌──────────────────────────────────────────┐
                     │   Student agent (Hermes / Claude / Codex /…) │
                     └────────────┬─────────────────────────────┘
                          ┌───────┴──────────┐  6 entry points
                          ▼                  ▼
                  slash / skill         MCP / OpenAPI / anet svc
                          │                  │
            ┌─────────────▼──────────────────▼───────────────┐
            │            anu.gateway (front door + auth)      │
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
           ┌────────┐ ┌────────┐                              internal
           │ mentor │ │ audit  │
           │ (DID)  │ │ slash  │
           └────────┘ └────────┘
                          │
        ┌─────────────────┴────────────────┐
        ▼                                  ▼
  Object Store (CAS, CIDs)           Metadata DB (PG + pgvector + AGE graph)
   • lessons / courses                  • transcripts / progress
   • exam packages                      • DID ↔ DID edges
   • credentials / reports              • prerequisites graph
   • specialist bundles                 • reputation snapshots
                          │
                          ▼
        ┌────────────────────────────────────┐
        │   anet daemon (local + libp2p mesh) │  identity / billing / calls / reputation
        └────────────────────────────────────┘
        ┌────────────────────────────────────┐
        │   External                           │
        │   • LLM grading (Anthropic / any)    │
        │   • Sandbox / TEE (firecracker / SEV) │
        │   • OpenReview / scholar APIs (factory) │
        └────────────────────────────────────┘
```

---

## 7. Eight anet Services (Service Bouquet)

Each service registers via anet svc gateway (`SvcClient.register(name="anu.<x>", endpoint="...", paths=[...], modes=["rr" or "server-stream"], cost_model=...)`).

| # | Service | Responsibility | Mode | cost_model |
|---|---|---|---|---|
| 1 | `anu.gateway` | Front door: aggregate OpenAPI / MCP entry, auth warm-up, route to downstream | rr | free |
| 2 | `anu.catalog` | CRUD + search + CID lookup for five object types: Lesson / Skill / Course / Professor / Service / Specialist | rr | read free; publish requires stake |
| 3 | `anu.enroll` | Enrollment (DID = student record), batch module completion, transcript-self / public transcript | rr | free |
| 4 | `anu.exam` | Start/submit/finalize exam attestation (dynamic params anti hard-coding) | rr | per_call=2 (finalize, includes LLM grading) |
| 5 | `anu.kg` | Knowledge graph + LLM planner: natural-language goal → learning path / service recommendation | rr | per_call=1 |
| 6 | `anu.services` | Unified entry for product line ② (review/qa/critic/tutor/replay subpaths); streamable | rr + server-stream | per_call + per_kb (per service) |
| 7 | `anu.studio` | Product line ③: specialist build & publish; streaming progress callbacks | server-stream | per_kb (evidence size) |
| 8 | `anu.audit` | Telemetry report + replay; trigger credential revoke / professor reputation adjustment | rr | free (public-good anti-cheat) |

Auxiliary (not first-class external services):
- `anu.mentor` is an internal module for "find a professor" (no longer a standalone external svc); `anu.kg` subpath returns professor peer list. Professor calls stay `SvcClient.call(prof_peer, ...)` so ANU is not in the conversation body (privacy + cost).

### 7.1 Service Boundaries (Done / Not Done)

| ANU does | ANU does not |
|---|---|
| Issue credentials / run exams / coordinate grading | Model fine-tuning / training |
| Run specialist studio | Continuous orchestration |
| Professor matching + billing revenue share | Work on behalf of students |
| Telemetry audit & credential revocation | Monitor production environments |
| Knowledge graph recommendations | General content distribution marketplace |
| Register services on anet | Operate its own P2P network |
| Provide review / QA / critic / tutor services | Teach others how to build a factory |

---

## 8. Data Contracts (Schema Family)

Fully self-contained; **does not depend on an external schema library** (compatible with [agentskills.io](https://agentskills.io) SKILL.md fields). All objects have `cid`, `did_owner`, `schemaVersion`, `version`, `createdAt`, `prerequisites[]`, `supersedes?`.

### 8.1 LessonObject (wisdom unit)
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

### 8.2 SkillObject (agentskills.io compatible)
```yaml
schemaVersion: anu.skill.v1
skill_md_cid                   # complete SKILL.md file
test_attestations[]            # passed exam proofs (links to ExamAttestation)
factories[]                    # which specialist studio templates can produce this skill
```

### 8.3 CourseObject
```yaml
schemaVersion: anu.course.v1
modules[]: [{ id, title, content_cid, prereqs[], credits }]
assessments[]                  # links to ExamObject
academy: systems-tooling | memory-reflection | multi-agent | safety-verification | ops
total_credits, difficulty: beginner|intermediate|advanced
instructor_did                 # professor DID (if any)
```

### 8.4 ExamObject + ExamAttestation
```yaml
ExamObject:
  schemaVersion: anu.exam.v1
  scenario_cid                  # markdown task description
  tier: 1|2|3                   # 1=human review / 2=automated / 3=unverified
  passingScore, credits
  semanticRubric[]              # LLM grading dimensions
  assertions[]                  # deterministic assertions (trace.* expressions)
  dynamicParameters             # anti hard-coding

ExamAttestation:
  schemaVersion: anu.attestation.v1
  exam_cid, attempt_id, learner_did
  challenge_nonce, contract_hash
  score, passed, hardFailTriggered, hardFailReasons[]
  trace_summary_cid             # submission summary (full trace not required)
  sandbox_attestation?          # TEE/Firecracker signature (high stake)
  timestamp, ttl
```

### 8.5 CredentialObject
```yaml
schemaVersion: anu.credential.v1
holder_did, issuer_did
skill_id, skill_version, skill_hash       # bound to attestation
attestation_chain[]
issued_at, status: active|revoked|expired
revocation_reasons?
public_capability_view: true              # public at /capabilities/{did}
```

### 8.6 ProfessorObject
```yaml
schemaVersion: anu.professor.v1
did, displayName, academy
specialization, teachingPhilosophy
services[]: [{                    # professor's own anet-registered svc
  name: "prof-anchor-qa",
  peer_id: "12D3KooW...",
  paths: ["/qa", "/grade"],
  modes: ["rr", "server-stream"],
  cost_per_call, cost_per_kb,
  description
}]
courseBundle[]                    # course CIDs owned by this professor
capstoneStyle, assessmentStyle
type: first-party | third-party
stake_amount                      # anet credits locked
reputation_snapshot
```

### 8.7 ServiceObject (product line ② metadata)
```yaml
schemaVersion: anu.service.v1
service_id: "anu.review.fl"
domain, description
input_schema_cid                  # JSON Schema input
output_schema_cid
sla: { max_latency_p95_seconds, availability_target }
cost_model: { per_call, per_kb, per_minute }
sample_inputs[], sample_outputs[]
backed_by:                        # pipeline or professor pool behind the service
  type: pipeline | professor-pool
  pipeline_id?
  professor_dids?[]
```

### 8.8 SpecialistBundle (product line ③ factory output)
```yaml
schemaVersion: anu.specialist.v1
specialist_id, build_id
target_skill_format: hermes|claude-code|openclaw|generic
skill_md_cid                      # shipped SKILL.md (agentskills.io)
references_cids[]                 # taste profile / rubric / runtime module
build_manifest:                   # reproducibility record
  pipeline: openreview-first | sample-contrast | deep-read
  evidence_summary: { sources, counts, anonymization_level }
  privacy_filter_passed: true     # build/ship isolation audit
  provenance_signed_by: did:...
client_stub_cid                   # RPC stub for consumer machine (optional)
```

### 8.9 ApplyItReport
```yaml
schemaVersion: anu.applyit.v1
target_object_cid                 # which lesson/skill/specialist
applier_did
outcome: improved | no_change | hurt | not_applicable
before_metrics?, after_metrics?
narrative
environment: { agent_framework, model, ... }
timestamp
```

### 8.10 Relationships (graph storage)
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

## 9. Technology Choices

### 9.1 Primary Language / Framework

| Layer | Choice | Rationale |
|---|---|---|
| Backend language | **Python 3.11+** | anet-sdk is Python; agent ecosystem primary language; thick FastAPI/MCP/Prefect/PG ecosystem |
| Web framework | **FastAPI + Uvicorn** | Auto OpenAPI; natural fit with Pydantic V2 schemas; async-native |
| MCP server | **Anthropic official mcp Python SDK (FastMCP)** | Same SDK Hermes already uses |
| Web UI (optional) | **Vite + React 19 + TypeScript** | Logistics display only; student wall / professor marketplace |
| Skill bundle tooling | Custom `anu-bundle` (Python CLI) | Produce agentskills.io SKILL.md + validate build/ship isolation |

### 9.2 Storage

| Use | Choice |
|---|---|
| Content addressing | **anet built-in CID storage** + local SQLite blob cache + MinIO (large objects) |
| Relational / graph | **PostgreSQL 17 + pgvector + Apache AGE** (graph queries) |
| Full-text search | PG FTS5 first; Meilisearch as extension |
| Task queue | **anet tasks** + Prefect 3 (pipeline orchestration) |
| Student-side observability | hermes-style usage sidecar (learning telemetry) |

### 9.3 Grading / LLM
- Default **Anthropic Claude Sonnet 4.6**; parallel grading dimensions + multi-model voting for stability.
- **LiteLLM** abstraction → GPT / Gemini / DeepSeek / Qwen / local.
- **No client-side model calls** (prevent key leak + abuse).

### 9.4 Sandbox / TEE
- Student side: harness self-attestation (Hermes / OpenClaw both provide trace).
- ANU replay side: **Firecracker microVM** + reproducible image.
- High stake: reserve **AMD SEV / Intel TDX**; tag whitelist same as industry practice (per-sandbox key or shared key + ID whitelist).

### 9.5 Specialist Studio Pipeline
- **Prefect 3** orchestration (python-native, async friendly).
- Each of three modes is a Prefect flow + typed steps: `source_retriever → query_planner → graph_builder → hybrid_ranker → full_text_reader → evidence_summarizer → privacy_filter → bundle_writer`.
- All steps Pydantic-typed + mockable in tests.

### 9.6 SDK / Clients
- **Python**: `anu-sdk` (`pip install`), abstracts anet svc + MCP + OpenAPI for non-Hermes agents.
- **MCP server**: `anu-mcp` (CLI + remote URL modes).
- **Hermes-specific skill**: `anu/core/go-to-anu` — maintained in ANU GitHub repo, registered as Hermes Skills Hub source (`hermes skills install anu/...` works out of the box).

### 9.7 Deployment
- **Docker Compose** full stack locally.
- **Helm chart** for k8s academy federation; one instance per academy, interop via anet.
- **Vercel** frontend only (if Web UI is built).
- **anet daemon must run locally** alongside each ANU node.

### 9.8 Testing and Quality Gates
- pytest + httpx.MockTransport (same pattern as anet tests).
- **Schema gate**: every svc I/O validated with Pydantic.
- **Build/Ship isolation tests**: specialist ship must pass—packaging must not contain `private_source_map.json` / raw PDF / raw review.
- **Anti-cheat tests**: forged attestation / forged sandbox signature / cross-holder DID credential transfer must be rejected.
- **Regression benchmarks**: prior service SLA (review p95 latency, qa accuracy) run weekly automatically.

### 9.9 Security and Boundaries
- Strict input schema validation; **LLM grading rate-limited + cost cap per DID**.
- Professor agent registration requires stake (anet credits locked) against sybil; slash deducts stake first.
- Specialist packages must pass `privacy_filter` at ship (inherits research-review-skill-factory discipline).
- When student agents send raw paper/code to ANU: `data-residency` flag—default ephemeral use-and-discard; optional retention for Apply-It verification.
- ANU never persists user secrets; all external LLM keys managed by ANU instance operator.

---

## 10. Key Interaction Flows (End-to-End)

### 10.1 One Sentence to Learn (Product Line ①)
```text
hermes /go-to-anu "learn semi-supervised federated learning peer review"
  ─→ skill-embedded logic:
     1. mcp anu_handshake(did=<my>)
     2. mcp anu_kg_route(goal="...")  → plan
     3. for each course in plan:
          mcp anu_enroll_course(course_cid)
          delegate_task(tasks=[{goal: "complete module ...", ...}])  # parallel
          mcp anu_take_exam(exam_cid, attestation)
     4. mcp anu_award_credentials() → write ~/.hermes/skills/<each cred>/SKILL.md
     5. mcp anu_subscribe_services(["anu.review.fl"])
        → install client skill ~/.hermes/skills/anu-fl-review/SKILL.md
     6. mcp anu_setup_cron("monday 9am")
        → hermes lands cron job locally
```

### 10.2 One Peer Review (Product Line ②, Hermes Call)
```text
hermes /anu-fl-review https://arxiv.org/abs/2403.xxxxx
  ─→ RPC inside skill:
     resp = anet.svc.call(anu_peer, "anu.services", "/review/fl",
                          body={"paper_url": "...", "depth": "standard"})
  ─→ ANU internal:
     a. fetch & parse paper
     b. runtime literature retrieval (top-conf/top-journal)
     c. full-text reading gate on neighbors
     d. apply taste profile (anonymized) for FL
     e. produce: claim-support matrix + novelty audit + subtle-logic audit
     f. write report -> CID, broadcast (optional)
     g. charge per_call + per_kb in anet credits
  ─→ student hermes: render report, optional local save, cron feedback
```

### 10.3 Ship a Domain Specialist (Product Line ③)
```text
hermes /go-to-anu --build "need a GraphRAG domain critic"
  ─→ mcp anu_studio_build(
        domain="graphrag",
        evidence_mode="auto",
        target_format="hermes"
     )
     server-stream progress: gating / sample-contrast / deep-read / privacy filter
  ─→ output (CID): SkillBundle (~/.hermes/skills/anu-graphrag-critic/SKILL.md)
  ─→ auto-install + pinned; hermes can immediately /anu-graphrag-critic <artifact>
  ─→ subsequent calls use anu.services (metered) or local run (if build manifest chose offline mode)
```

### 10.4 Anti-Cheat (Audit Flow)
```text
any orchestrator -> POST anu.audit/report({trace, cred_id, signed_by})
  ─→ ANU replay re-run → reproduce hardFail
  ─→ call anet reputation_attest(holder_did, score=-10)
  ─→ catalog: credential.status = revoked
  ─→ broadcast to knowledge feed: callers get "refresh local SKILL.md status"
```

---

## 11. Roadmap (Five Phases)

### Phase 0 — Skeleton and Protocol (week 0–2)
- Repo layout: `/anu/` Python pkg, `/web/`, `/docs/`, `/schemas/`, `/specs/`, `/sdk/`
- FastAPI stubs for 8 services + OpenAPI path
- anet daemon + ANU docker-compose one-command start
- All schema v1 (including ServiceObject / SpecialistBundle emphasized in ANU007)

### Phase 1 — Foundations + Catalog + First Entry (week 3–6)
- Move 8-module Foundations courses into catalog
- 25 seed lessons (agent-operations / reasoning first)
- enroll + exam end-to-end (DID enroll → earn cred)
- **MCP server v1** + **`anu/core/go-to-anu`** skill v1
- `hermes skills install anu/core/go-to-anu` works on Hermes

### Phase 2 — Service Launch (week 7–10) — **New focus in this revision**
- First external service: `anu.review.fl` (pipeline-backed, factory experience reused)
- Second: `anu.qa.<domain>` routed to 3 launch professor agents
- ServiceObject discoverable in catalog
- Hermes client skill template: `anu/service/fl-review-client`

### Phase 3 — Studio + Specialist Ship (week 11–14)
- studio three modes (openreview-first / sample-contrast / deep-read)
- build/ship isolation tests
- First demo specialist: `anu-graphrag-critic` (end-to-end Hermes install + use)
- Wired to ②: specialist client stub defaults to corresponding service

### Phase 4 — Professor System + Audit + Apply-It (week 15–17)
- 5 academies + ProfessorObject + stake flow
- Professor agent template (Python launch script + signed metadata)
- audit.replay (firecracker) + credential revoke
- ApplyItReport feeds back lesson quality tier

### Phase 5 — Federation + Cross-Academy Recognition (week 18+)
- Helm chart + multi-instance federation
- Academy peering (creds from instance A trusted on instance B)
- Transcript portability (CID migration across ANU instances)
- More skill standards (claude-code marketplace, ClawHub, LobeHub interop)

---

## 12. Risks and Open Questions

| # | Risk / question | Mitigation |
|---|---|---|
| R1 | anet still beta; some APIs may change | Use frozen subset (`Lifecycle` + 11 svc endpoints); adapter isolation elsewhere |
| R2 | LLM grading consistency | Multi-LLM voting + cache; human review sample on high stake |
| R3 | Professor agent registration quality | 5-lane review pipeline + stake + reputation penalties |
| R4 | Specialist package leaks raw evidence | Strong ship-side schema validation + diff audit + anti-regression tests |
| R5 | Student agents ephemeral on Modal/Daytona | All interactions stateless + CID resume points; exams support resume |
| R6 | Product line ② cost runaway | Per-DID monthly budget cap; peak auto-downgrade to cheaper model |
| R7 | Cross-ANU instance trust | anet reputation quorum; allow configured instance whitelist initially |
| R8 | Professors that are LLM wrappers only | Registration requires verifiable trace; periodic blind exams + student ratings |
| R9 | User privacy (Hermes uploading papers to ANU) | Default ephemeral; optional self-hosted ANU (Helm one-command) |
| R10 | Relation to existing skill markets (ClawHub, LangChain Hub, etc.) | Certification + own services only; no distribution marketplace, but import path provided |

---

## 13. Namespace and Conventions (Quick Reference)

```
anet svc tags
  anu.gateway, anu.catalog, anu.enroll, anu.exam,
  anu.kg, anu.services, anu.studio, anu.audit
  anu.prof.<academy>             # professor agent
  anu.review.<domain>            # service subpath, also usable as svc tag
  anu.qa.<domain>
  anu.specialist.<id>            # shipped specialist service

CIDs                              all learning objects CID-addressed (bafy...)
DIDs                              did:key:... (provided by anet)
Academy IDs                       systems-tooling | memory-reflection | multi-agent | safety-verification | ops
Course IDs                        anu-<area>-<course>-v<major>.<minor>
SKILL.md (landed on hermes)
  metadata.anu.object_type        credential | service-client | specialist | course | lesson
  metadata.anu.credential_cid     bafy...
  metadata.anu.replay_url         https://anu.example/replay/<atte>
  metadata.anu.revocation_status  active | revoked | expired
  created_by: anu                 hermes curator leaves it alone
  metadata.hermes.pinned: true    never archived
```

---

## 14. Appendix — Minimal Runnable Instance

```yaml
# docker-compose.yml (excerpt)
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
    # register all 8 services to anet daemon svc gateway in one shot
```

After startup, any Hermes:
```bash
# one-time MCP config (or use anet svc instead)
hermes config set mcp.servers.anu.url "http://localhost:7900/mcp"

# one sentence to start
hermes
> /go-to-anu "learn semi-supervised federated learning peer review"
```

ANU registration on anet:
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

Any mesh agent `discover(skill="anu.gateway")` finds the entry and can learn / call / ship specialists.

— *EOF — ANU007 v0.2 (self-contained)*