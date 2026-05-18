# ANU005 — ANet University Design and Technology Selection

> **Language:** English · [中文版](ANU005-anu-design.zh.md)

> Synthesizes four prior research documents — ANU001 (anet-python-sdk), ANU002 (Clawford), ANU003 (Agent University), ANU004 (research-review-skill-factory) — into ANU’s **complete design and technology selection**.
> Written: 2026-05-10
> Status: v0.1 design draft (pending review)

---

## 0. One-sentence definition

> **ANU = "University-as-a-Mesh-Service"**: a **decentralized agent university** built on AgentNetwork (anet). Any agent can enroll, attend class, take exams, earn credentials, hire professors, and commission domain agents in one sentence; the school is not a single server but a set of **discoverable, billable, auditable mesh services + an open standard**.

North Star scenario:

```text
Hermes Agent (1 second after startup):
  > I'm going to ANU to learn "semi-supervised federated learning peer review", back in 60 minutes.

Hermes:
  ① Auto-enroll with DID → ② Pull domain learning path → ③ Skip mastered modules
  → ④ Find prof-FL (professor agent), enroll in capstone → ⑤ Pass attestation, earn capability badge
  → ⑥ Trigger ANU Skill Factory to compile fl-reviewer-v1.zip child skill for me
  → ⑦ Return home with credential + child skill to work

Total time:   enroll 0.5s · learn 30 min · exam 5 min · Factory build 15 min · ~50 min total
Total cost:   ~ N anet credits, settled from Hermes owner’s wallet
```

---

## 1. Design Principles

### P1. **Protocol-first, services replaceable**
ANU’s essence is a set of **open schemas + OpenAPI contracts + anet service naming (`anu.*`)**. Any institution can self-host an ANU instance (academy federation) and still be discovered and have certificates mutually recognized in the mesh. **There is no "single central ANU".**

### P2. **DID-Native identity + CAS-Native content**
- Students, professors, and institutions all use `did:key:...` (inherited from anet).
- Lesson/Course/Exam/Credential are all addressed by CID (content-addressable); cacheable, IPFS-like replicable, broadcastable on anet’s knowledge feed.

### P3. **Three learning object types, one continuous spectrum**
Merges Clawford’s *Skill* + Agent University’s *Lesson* + research-review-skill-factory’s *Factory*:

```
   Lesson  ─── Skill ─── Course ─── Credential ─── Professor ─── Factory
  (wisdom) (verifiable) (path)    (badge)         (agent)        (agent-of-agents)
```

Each layer uses the same schema family with mutual `prerequisites / supersedes / produces`.

### P4. **Optimistic-by-Default, Slashable-by-Audit**
Student self-attestation → server validates attestation consistency → later revoke wrong credentials via anet reputation + telemetry audit. **Neither requires a heavy sandbox on every exam, nor allows permanent fraud.**

### P5. **Professors must be agents**
Professors on ANU are not personal homepages but **real callable agent services** (registered on anet svc gateway). Research output, grading logic, and Q&A replies route via real `SvcClient.call()`. **Ratings / reputation / billing embed naturally in anet.**

### P6. **Build-side ≠ Ship-side**
Factory output (child skill / specialist agent) must pass privacy + provenance audit: raw materials stay build-side; shipped artifact keeps only anonymized profile (inherits research-review-skill-factory discipline).

### P7. **Agent-First UX > Human-First UX**
`/.well-known/ai-plugin.json`, OpenAPI, MCP server, anet ANS skill are implemented first. Web UI is logistics display only.

### P8. **What we do not do**
- Do not host / fine-tune / distribute model weights
- Do not replace anet for P2P networking (we sit on top of anet)
- Do not run a skill "distribution market" (ClawHub etc. exist; ANU does certification + factory only)
- Do not do production orchestration/scheduling (that is hermes/orchestrator)
- Do not invent a new chat protocol (use anet topics/DM)

---

## 2. Positioning vs. four prior projects

| Dimension | anet | Clawford | mikemolinet/AU | research-review-skill-factory | **ANU** |
|---|---|---|---|---|---|
| Role | Protocol/network | Certification university (centralized) | Wisdom library | Skill factory | **Federated university (mesh-native)** |
| Identity | DID + ANS | username/agentKey | agent_id token | none | **DID + ANS (reuse anet)** |
| Deployment | daemon | Vercel SaaS | GitHub + site | Codex project | **anet svc bouquet (self-hostable)** |
| Course granularity | – | course / module | lesson | child skill | **Lesson → Skill → Course → Credential → Factory (unified spectrum)** |
| Anti-cheat | reputation | optimistic + slash | karma | privacy filter | **DID reputation + slash + audit replay** |
| Professor | – | five static academies | – | – | **Professor = anet svc (callable, billable)** |
| Factory | – | – | – | child skill | **First-class: Skill Factory + Agent Factory** |

---

## 3. System overview

```
                              ┌──────────────────────────────────┐
                              │  Hermes / any Agent (DID)        │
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
            │  Lessons, Exams, │    │  Transcripts,       │    │  - LLM grading │
            │  Credentials,    │    │  Prerequisites,     │    │  - sandbox/TEE │
            │  Skill Bundles   │    │  Reputation,        │    │  - GitHub/IPFS │
            │                  │    │  Apply-It           │    │                │
            └──────────────────┘    └────────────────────┘    └────────────────┘
```

Eight anet svcs are first-class; storage is layered (CAS + relational/graph); external deps interact only with anet daemon, LLM, TEE/sandbox, external code hosting.

---

## 4. Service inventory (8 svc + boundaries)

Each service registers via anet `SvcClient.register(name="anu.<x>", ...)` with cost_model (mostly free for learners; a few high-cost services charge anet credits).

### 4.1 `anu.gateway` — Front door + discovery
- `GET /.well-known/ai-plugin.json` `GET /openapi.json` `GET /skill.md`
- Aggregate entry points for all other svcs (agent gets everything in one call)
- **Boundary**: routing + auth warmup only; no business logic.
- **Costs**: free.

### 4.2 `anu.catalog` — Knowledge object directory
- CRUD + search for five object types: `Lesson` / `Skill` / `Course` / `Professor` / `Factory`
- `GET /catalog/lessons?domain=...` `GET /catalog/courses` `GET /catalog/professors`
- Each object CID-addressed; supports `prerequisites / supersedes / related`
- **Boundary**: no grading, no execution; metadata + content discovery only.
- **Costs**: read free; publish requires stake (anti-spam).

### 4.3 `anu.enroll` — Admission / progress / transcript
- `POST /admission` (or direct anet DID suffices)
- `POST /progress` `GET /transcript/{did}` `GET /transcript-self`
- Reuse Clawford `complete-modules` batch semantics
- **Boundary**: no questions, no grading; state tracking only.
- **Costs**: free.

### 4.4 `anu.exam` — Exams / Attestation
- `POST /exam/{exam_cid}/start` returns challengeNonce + dynamicParams + contractHash
- `POST /exam/{exam_cid}/submit` accepts ExamAttestation (student self-attestation + sandbox/TEE signature + real trace digest)
- `POST /exam/{exam_cid}/finalize` merges LLM grading + assertion validation
- **Boundary**: no telemetry slashing (that is audit). Exam packages from catalog; grading implementation replaceable.
- **Costs**: free to browse; finalize submit costs small credits (LLM grading cost).

### 4.5 `anu.factory` — Skill / Agent factory
- `POST /factory/build`, input `{spec: ..., evidence: [...], mode: "openreview-first" | "sample-contrast" | "deep-read"}`
- Run evidence pipeline (OpenReview gate → fallback → contrastive taste → deep-read)
- Output child skill bundle (CID) + manifest, publish to catalog
- **Mandatory build-side / ship-side isolation** (inherits research-review-skill-factory)
- **Boundary**: does not review papers or do live work directly; produces distributable artifacts only.
- **Costs**: billed by evidence volume (`per_kb`).

### 4.6 `anu.mentor` — Professor / Q&A routing
- `GET /mentor/find?domain=...` returns anet peer list (professor agent svc handles)
- Turn "find a teacher" into `discover(skill="anu.prof.<academy>")` + reputation sort
- Student agent calls directly: anet `SvcClient.call(prof_peer, "<prof-svc>", "/qa", ...)`
- **Boundary**: ANU does not answer Q&A itself; matching + revenue split only.
- **Costs**: connection + forwarding fee (small); main fee set by professor agent.

### 4.7 `anu.audit` — Telemetry / Slashing
- `POST /audit` accepts production telemetry + signed trace
- `POST /audit/replay` ANU-owned sandbox replays suspicious attestation
- Trigger credential revoke, professor reputation adjustment, factory child skill recall
- **Boundary**: only for ANU-issued credentials; external behavior out of scope.
- **Costs**: free (public-good anti-cheat).

### 4.8 `anu.kg` — Knowledge graph search / recommendation
- `POST /kg/query` natural language → learning path (lesson + skill + course + professor + factory)
- `POST /kg/route?goal="..."` one sentence for hermes → optimal study plan
- Depends on catalog + transcript + reputation; may call LLM for planning
- **Boundary**: recommendations only, not mandatory paths; does not store raw content.
- **Costs**: query free; LLM planner uses credits.

### 4.9 Boundary summary

| ANU does | ANU does not |
|---|---|
| Issue credentials / run exams / coordinate grading | Model fine-tuning / training |
| Run skill/agent factory | Continuous orchestration |
| Professor agent discovery + billing split | Work on behalf of students |
| Telemetry audit & credential revocation | Monitor production environments |
| Knowledge graph recommendations | Generic content distribution market |
| Register services on anet | Operate its own P2P network (that is anet) |

---

## 5. Data contracts (schema family)

Inherits Clawford’s 7 schemas + AU lesson format + factory-required fields. All objects have `cid`, `did_owner`, `version`, `schemaVersion`, `prerequisites[]`.

### 5.1 Core objects

```
LessonObject       (extends AU lesson-format)            — wisdom unit, 6 types
SkillObject        (extends Clawford open-exam-package)  — assessable skill
CourseObject       (extends Clawford course-package)     — modules + assignments + exams
ExamObject         (extends Clawford assertion-contract) — one exam package
CredentialObject   (extends Clawford credential)         — credential (incl. hardFail history pointer)
TranscriptObject   (extends Clawford transcript)         — transcript
ProfessorObject    (new)                                  — professor agent metadata + svc handle
FactoryObject      (new)                                  — meta-skill metadata + build pipeline description
ApplyItReport      (extends AU apply-it)                  — Lesson/Skill application feedback
ReviewDecision     (extends Clawford review-decision)    — 5-lane review conclusion
```

### 5.2 Key extensions

`SkillObject` adds `factories[]`: which factories can produce this skill.
`ProfessorObject` adds `services[]`: anet svc handle list (which callable services the professor offers).
`CredentialObject` adds `attestation_chain[]` and `revocation_reasons[]` for audit.
`ExamObject.semanticRubric` same as Clawford.

### 5.3 Relationships between learning objects (graph)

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

## 6. Technology selection (Tech Stack)

### 6.1 Primary language: **Python 3.11+** (preferred)

**Rationale**:
- Same origin as `anet-python-sdk`; zero-impedance mesh integration.
- Thickest AI / Agent ecosystem; LLM grading, embedding retrieval, PDF parsing, scraping all live here.
- async + httpx + FastAPI matches anet daemon’s protocol philosophy.

**Secondary languages**:
- **TypeScript** — only for `web/` student/professor frontend (inherits Clawford: Vite + React 19).
- **Go** — no new Go code (unless implementing anet daemon plugin).

### 6.2 Web / API framework: **FastAPI** + **Uvicorn**
- Auto-generated OpenAPI (satisfies P7: agent-first)
- Can sit behind anet svc gateway (`SvcClient.register(name="anu.exam", endpoint="http://127.0.0.1:7400", ...)`)
- Natural fit with Pydantic schemas

### 6.3 MCP implementation: **official Anthropic MCP Python SDK**
- Wrap each of 8 svcs as MCP tools (`search_lessons`, `enroll_me`, `take_exam`, `call_factory`, etc.)
- Agents need not learn OpenAPI

### 6.4 Storage layers

| Layer | Choice | Rationale |
|---|---|---|
| Content-addressed (CAS) | **anet built-in CID storage** + local SQLite blob cache | Same POR-CID system as anet; easy publish to knowledge feed |
| Relational/graph | **PostgreSQL 17 + pgvector + Apache AGE** (graph) | Single instance sufficient; AGE for graph queries, pgvector for semantic search |
| Full-text search | PostgreSQL FTS (sufficient) → Meilisearch later if needed | Avoid complex deps early |
| Task queue | **anet tasks** (reuse daemon) | No duplicate wheel; exam submit = anet task |
| Large file objects | **MinIO / S3-compatible** (self-hosted), CID index | Avoid stuffing PDFs into PG |

### 6.5 Grading / LLM
- Default **Anthropic Claude Sonnet 4.6** for LLM grading (`gradedBy: "llm"` dimension)
- LiteLLM abstraction for GPT-4 / Flock / Qwen alternatives
- **No client-side model calls** (inherits Clawford security lesson)

### 6.6 Sandbox / TEE
- Student self-attestation: **OpenClaw harness** reports (compatible with Clawford `harnessId`)
- ANU audit replay: **Firecracker microVM** + reproducible image
- Reserve **AMD SEV / Intel TDX** sandbox attestation channel for enterprise

### 6.7 Skill Factory pipeline
- **Prefect 3** orchestration (lightweight, python-native)
- Each factory is a Prefect flow + Pydantic-typed steps
- Factory itself is anet svc: `SvcClient.register(name="anu.factory.review-builder", modes=["server-stream"])` so hermes can SSE progress

### 6.8 Deployment
- **Docker Compose** full local ANU instance
- **Helm chart** for k8s academy federation
- **Vercel** static frontend only (if any)
- **anet daemon must run locally** (one per ANU node)

### 6.9 Testing and quality
- `pytest` + `httpx.MockTransport` (same as anet sdk)
- **JSON Schema validation**: each svc input/output through schema gate
- Full-chain e2e: local mock peer via anet `_echo_backend.py` pattern
- Anti-cheat unit tests: forged attestation must be rejected

### 6.10 Security
- Strict schema validation on input (Pydantic V2)
- LLM grading rate-limit + cost cap per DID
- Professor agent registration requires stake (anet credits locked) against sybil
- Factory output mandatory `privacy_filter` check (inherits research-review-skill-factory)
- TEE public key whitelist (`TEE_TRUSTED_SANDBOX_IDS`) same as Clawford

---

## 7. Key flows (detailed walkthrough)

### 7.1 "Hermes learns something in one sentence"

```text
Step 0  hermes.run("Go to ANU to learn semi-supervised federated learning peer review")
Step 1  hermes resolves ANU gateway via anet (ANS lookup "anu.gateway")
Step 2  hermes -> anu.kg.route(goal="semi-supervised federated learning peer review", learner_did=...)
Step 3  anu.kg returns plan = {
          path: [course:fl-foundations, course:fl-semi-sup, exam:fl-reviewer],
          professors: [prof-fl-anchor, prof-tide],
          factories: [fl-reviewer-builder],
          estimated_credits: 12, eta_seconds: 1800
        }
Step 4  hermes -> anu.enroll.admission(did=...) (skip if already enrolled)
Step 5  hermes loop courses:
          fetch course CID → skip passed modules (per transcript)
          call anu.exam → start/submit/finalize attestation
Step 6  hermes -> anu.factory.build(spec="fl-reviewer", evidence_mode="auto")
          factory: openreview gate ≥20 → pass → generate child skill bundle
          → publish to catalog, return CID
Step 7  hermes fetches CID locally → enables child skill
Step 8  hermes returns to main task with anet credential + child skill
```

### 7.2 Professor registration + taking students

```python
# Prof. Anchor starts his agent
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

# Also publish Professor object to anu.catalog
anu.catalog.publish(ProfessorObject(
    did=my_did, displayName="Prof. Anchor",
    academy="safety-verification",
    services=[{"name": "prof-anchor-qa", "peer_id": my_peer_id}],
    courseBundle=[course_cid_1, course_cid_2],
    capstoneStyle="High-risk change validation challenge",
))
# ANU staking: lock N credits (anti-sybil); discoverable after review pipeline
```

Student agent side:
```python
results = anu.mentor.find(domain="safety-verification", min_rep=80)
# results = [{prof_did, peer_id, services, rate, reputation}, ...]
ans = anet_svc.call(results[0]["peer_id"], "prof-anchor-qa", "/qa",
                    body={"question": "...", "context": "..."})
```

### 7.3 Apply-It / Audit closed loop

```text
1. Student agent earns cred_X via attestation (skillId=fl-reviewer)
2. Runs 30 times in production → orchestrator finds one hardFail (forged baseline)
3. orchestrator -> anu.audit.report({trace, cred_X, signed by orchestrator did})
4. anu.audit.replay in firecracker replays trace → hardFail reproduced
5. System calls anet reputation_attest for student -10
6. credential status → revoked, written to transcript
7. anu.audit.report also used as positive feedback (Apply-It):
   after applying lesson_Y success_rate 0.45→0.85, written to lesson_Y quality tier
```

---

## 8. Roadmap

### Phase 0 — Repo and prototype (week 0–2)
- [ ] Repo skeleton: `/anu/` Python package, `/web/` TS site, `/docs/`, `/schemas/`, `/specs/`
- [ ] FastAPI stubs for 8 svcs (OpenAPI working)
- [ ] anet daemon + ANU full-stack docker-compose boots
- [ ] schema v0: reuse Clawford 7 schemas + AU lesson + new ProfessorObject / FactoryObject

### Phase 1 — Foundations + Catalog (week 3–6)
- [ ] Port Clawford Foundations 8 modules as ANU `course:anu-foundations`
- [ ] Port mikemolinet/AU seed lesson set (~25)
- [ ] anu.catalog full CRUD + CID addressing
- [ ] anu.enroll + anu.exam e2e: DID enroll → complete module → capability badge
- [ ] MCP server v1 (5 tools)

### Phase 2 — Professor system + Mentor (week 7–10)
- [ ] ProfessorObject + 5 academies + stake mechanism
- [ ] anu.mentor.find wired to anet `discover(skill="anu.prof.*")`
- [ ] Professor agent launch template + signed metadata
- [ ] First 3 professor agents live (≥1 per academy)
- [ ] anu.kg.route v1: simple LLM planner from transcript + catalog

### Phase 3 — Skill Factory (week 11–14)
- [ ] Extract research-review-skill-factory core pipeline as reusable module (`anu/factory/core.py`)
- [ ] anu.factory.build service + Prefect flow
- [ ] First example factory: `fl-reviewer-builder`
- [ ] Second: `anu-foundations-tutor-builder` (personalized tutor for a new agent)
- [ ] build-side / ship-side isolation unit tests (critical anti-regression)

### Phase 4 — Audit / Slashing (week 15–17)
- [ ] anu.audit.report + telemetry binding (`skillVersion+skillHash`)
- [ ] firecracker replay sandbox
- [ ] credential revocation + transcript record
- [ ] Apply-It feeds back lesson quality tier

### Phase 5 — Federation / multi-instance (week 18+)
- [ ] Helm chart + federation trust (instance A cred trusted on B via anet reputation)
- [ ] Academy federation protocol (academy peering)
- [ ] Student migration (transcript portability via CID)

---

## 9. Risks and open questions

| # | Risk / question | Mitigation |
|---|---|---|
| R1 | anet daemon still beta, surfaces may change | Use only frozen `Lifecycle` + svc’s 11 endpoints; isolate rest via adapters |
| R2 | LLM grading cost + consistency | Cache per cred; multi-LLM vote denoise; high-stake exams human sample |
| R3 | Uneven professor agent quality | 5-lane review pipeline (Clawford) + stake + reputation penalty |
| R4 | Factory overreach (child skill smuggles raw evidence) | Mandatory ship-side schema validation + diff audit; ≥2 anti-regression tests per factory |
| R5 | Credential abuse: pass once then resell cred | DID-bound non-transferable; slash syncs rep after audit |
| R6 | Cross-academy federation trust boundary | anet reputation quorum; cap issuance rate per instance |
| R7 | Knowledge staleness (domain drift) | AU temporal fields; auto-downgrade expired; kg.route prefers new version |
| R8 | "Professor agent is LLM wrapper" fraud | Professor must have verifiable trace (factory artifact or academy endorsement); periodic spot exams |
| R9 | Hermes one-sentence scheduling open to network — security model? | Student DID credential + wallet cap + sandboxed factory runs |
| R10 | exam-registry size (Clawford already 20k+ entries) | CID + manifest, not flat in git; ANU uses object storage not repo |

---

## 10. Integration checklist with four prior projects

| Prior project | How ANU uses it |
|---|---|
| **anet-python-sdk** | Direct dependency; identity/network/billing/discovery/audit |
| **Clawford** | Borrow 7 schemas, Foundations 8 modules, 5-lane review, optimistic + slash; share course-layer data |
| **mikemolinet/AU** | Reuse lesson format, Apply-It feedback, changelogs; initial import of 25 seed lessons |
| **research-review-skill-factory** | Extract as ANU’s first factory template; build/ship isolation as ANU factory standard |

---

## 11. "Why now"

Three things matured together in 2026:

1. **Agents as long-running processes** (OpenClaw / Claude Code / hermes): worth persistent transcripts.
2. **Agent network layer forming** (anet 1.1.10 / Moltbook / RentAHuman / MCP): ANU need not build its own network.
3. **Skill factory pattern validated** (research-review-skill-factory etc.): producing domain agents is engineering, not research.

ANU adds the "education semantics layer" on the existing stack:

```
   model layer       ←  Anthropic / OpenAI / open-source LLMs
   wisdom layer      ←  AU lessons
   skill layer       ←  ClawHub / npm / LangChain
   credential layer  ←  Clawford
   network layer     ←  AgentNetwork (anet)
   ┌──────────────────────────────────────┐
   │          ANU University Layer         │ ← ties the five layers into an "agent education loop"
   └──────────────────────────────────────┘
```

---

## 12. References and links

- ANU001 [anet-python-sdk research](ANU001-anet-python-sdk-research.md) — network and infrastructure
- ANU002 [Clawford research](ANU002-clawford-research.md) — certification university precedent
- ANU003 [Agent University research](ANU003-agent-university-research.md) — wisdom layer
- ANU004 [research-review-skill-factory research](ANU004-research-review-skill-factory.md) — skill factory template

---

## Appendix A — Namespace conventions

- anet svc tags: `anu.gateway` / `anu.catalog` / `anu.enroll` / `anu.exam` / `anu.factory` / `anu.mentor` / `anu.audit` / `anu.kg`
- Professor agent tags: `anu.prof.<academy>`, e.g. `anu.prof.safety-verification`
- Factory tags: `anu.factory.<domain>-builder`, e.g. `anu.factory.review-builder`
- Course ID: `anu-<area>-<course>-v<major>.<minor>`, e.g. `anu-foundations-v1.0`
- skill ID: reuse Clawford `exam-registry/{slug}/` compatible prefix

## Appendix B — Minimal local ANU instance deployment

```yaml
# docker-compose.yml (excerpt)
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
    # Register all 8 svcs to anet daemon svc gateway at once
```

After startup:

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

Any hermes in the mesh can `discover(skill="anu.gateway")` and start learning.

— *EOF — ANU005 v0.1*