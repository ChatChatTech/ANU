# ANU006 — Hermes Agent (Nous Research) Research Report

> **Language:** English · [中文版](ANU006-hermes-agent-research.zh.md)

> Repository: [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) · Cloned to [Refs/hermes-agent/](../Refs/hermes-agent/)
> Site: hermes-agent.nousresearch.com · License: MIT
> Research date: 2026-05-10

## 1. Repository nature — "self-improving agent"

Hermes defines itself as:

> **The self-improving AI agent** with a **built-in learning loop** — it creates skills from experience, improves them during use, nudges itself to persist knowledge, searches its own past conversations, and builds a deepening model of who you are across sessions.

This differs from prior "education / certification / wisdom library" projects surveyed: **Hermes is itself a learning student agent** — both the target user of ANU services and the paradigm for ANU’s "student agent" design.

Positioning keywords: **student agent · skill-native · multi-platform gateway · cron + webhook · model-agnostic · multi-terminal environments · MCP client + server**.

Scale: 3279 files, ~17k tests; key files `run_agent.py` ~12k LOC, `cli.py` ~11k LOC. Stack: Python 3.11 + uv + FastAPI/Ink TUI + SQLite (FTS5); optional RL training (Atropos) and trajectory compression.

## 2. Hermes’s seven pillars (from README)

1. **Real terminal UI (TUI)** — Ink/React; multi-line input, slash command completion, conversation history, streaming tool output.
2. **Multi-platform presence (Gateway)** — Telegram, Discord, Slack, WhatsApp, Signal, Email, CLI in one gateway process; voice memo transcription, cross-platform coherent conversation.
3. **Closed-loop learning** — Periodic self-prompt to persist memory; auto-create skills after tasks; skills self-improve in use; FTS5 + LLM summary for cross-session recall; [Honcho](https://github.com/plastic-labs/honcho) dialectic user modeling; **compatible with [agentskills.io](https://agentskills.io) open standard**.
4. **Scheduled automation (Cron)** — Built-in cron + webhook, natural-language tasks, delivery to any platform.
5. **Delegation and parallelism** — `delegate_task` spawns child agents synchronously; `role=orchestrator` can cascade further (default depth 2, concurrency 3); `tasks: [...]` batch starts multiple leaves at once.
6. **Seven terminal backends** — local, Docker, SSH, Singularity, Modal, Daytona, Vercel Sandbox. Daytona/Modal are serverless: sleep when idle, nearly free.
7. **Research-friendly** — Atropos RL environment, batch trajectory generation, trajectory_compressor for training next-gen tool-calling models.

## 3. **Core: Skill system (highly relevant to ANU)**

### 3.1 Skill file format (**agentskills.io open standard**)

Each skill is a directory with `SKILL.md` and YAML frontmatter:

```yaml
---
name: research-paper-writing
title: Research Paper Writing Pipeline                 # optional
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
    config:                                            # config.yaml keys this skill needs
      api_key: { prompt: "Semantic Scholar API key", password: true }
---

# Research Paper Writing Pipeline

End-to-end pipeline for producing publication-ready ML/AI research papers ...
```

Top-level `tags:` and `category:` can mirror; loader syncs from `metadata.hermes.*`. Besides `SKILL.md`, may include `scripts/`, `templates/`, `references/`.

### 3.2 Two skill supply chains

```
skills/                    ← bundled (loaded by default) — 26 category dirs
optional-skills/           ← bundled (not loaded by default) — 17 category dirs, install on demand
~/.hermes/skills/          ← user active space (where loader actually scans)
~/.hermes/skills/.archive/ ← Curator archives (agent-created skills past expiry)
~/.hermes/skills/.hub/     ← Skills Hub state (lock.json, quarantine, audit log)
```

`hermes skills install official/<category>/<skill>` copies optional-skill into `~/.hermes/skills/` to activate.

### 3.3 Skills Hub (multi-source loader)

[`tools/skills_hub.py`](../Refs/hermes-agent/tools/skills_hub.py) defines **`SkillSource` ABC** + multiple source adapters:

| Source | Meaning | trust_level |
|---|---|---|
| `official` | Repo-bundled optional-skills | builtin |
| `github` | Any GitHub repo (Contents API) | trusted/community |
| `clawhub` | ClawHub registry | community |
| `claude-marketplace` | Claude official skill marketplace | trusted |
| `lobehub` | LobeHub | community |

> **Key insight**: Skills Hub is open; **ANU should join as a sixth source** so `hermes skills install anu/<...>` works directly.

### 3.4 Loading and context injection (**important!**)
[`agent/skill_commands.py`](../Refs/hermes-agent/agent/skill_commands.py) scans `~/.hermes/skills/`, recognizes **slash commands** `/<skill-name>`. **Skill content is injected as a user message**, **not system prompt** — to **preserve prompt cache**.

Implication: when ANU issues a skill to Hermes, **landing in `~/.hermes/skills/`** lets the agent trigger `/<skill>` immediately without restart and without polluting system prompt.

### 3.5 Curator — Skill lifecycle management
[`agent/curator.py`](../Refs/hermes-agent/agent/curator.py) maintains in background:
- **Telemetry**: `~/.hermes/skills/.usage.json` records `use_count / view_count / patch_count / last_activity_at / state / pinned`.
- **State machine**: `active → stale (>N days) → archived (after M more days)`, reversible.
- **Iron rule**: only touch skills with `created_by: agent`; bundled + hub-installed + pinned never moved.
- **CLI**: `hermes curator status / pin / unpin / archive / restore / prune / backup / rollback`.

> ANU hint: if ANU credential lands as a SKILL.md, set `created_by: anu, pinned: true` so curator never "expires" it.

## 4. Agent Loop (core loop of student agent)

`AIAgent.run_conversation()` (`run_agent.py`):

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

Characteristics:
- **Synchronous** loop, but `terminal(background=True)` and `cronjob` are truly persistent.
- **Budget + grace call**: one wrap-up round allowed at limit.
- **Interrupt**: Ctrl+C / new message can interrupt current turn.
- **40+ built-in tools**: file, terminal, browser, search, image_gen, tts, cron, kanban, todo, memory, delegate_task, execute_code, … (see 30+ toolset keys in `toolsets.py`).

## 5. Cron + Webhook (carriers for automated learning)

```bash
# Monthly: pull new ANU courses and self-improve
hermes cron create "0 3 1 * *" \
  "Visit ANU, fetch new lessons in agent-operations and reasoning, summarize, propose updates to my AGENTS.md, send to my human for approval." \
  --skills "go-to-anu" \
  --deliver telegram

# On each new PR: trigger ANU grading service
hermes webhook subscribe pr-anu-review \
  --events "pull_request" \
  --prompt "Send PR diff to anu.review service and post grade." \
  --skills "anu-review-client" \
  --deliver github_comment
```

Each cron job includes: `skills` (extra loaded skills), `model/provider` override, `script` (pre-run Python data collection), `context_from` (chained input), `workdir` (run in directory loading that dir’s `AGENTS.md/CLAUDE.md`), multi-platform delivery.

**3-minute hard interrupt**: cron cannot be hogged by runaway agent.
**Catchup window**: half period, clamped to [120s, 2h].
**`skip_memory=True`** default: cron runs do not write memory provider, avoid pollution.

## 6. Delegation — child agents as first-class

```python
# Single
delegate_task(goal="Take ANU FND-101 exam", toolsets=["terminal", "search"])

# Parallel batch
delegate_task(tasks=[
    {"goal": "FND-101 attempt", ...},
    {"goal": "FND-103 attempt", ...},
    {"goal": "FND-105 attempt", ...},
])
```

- `role="leaf"` (default): no `delegate_task / clarify / memory / send_message / execute_code`; focused.
- `role="orchestrator"`: can cascade (depth 2, concurrency 3, tunable).
- Child failure → parent gets summary, continues its loop.
- **Not durable**: for work beyond current turn use `cronjob` or `terminal(background=True)`.

> Implication: ANU "exam agent" maps naturally to Hermes child agent; after ANU recommends a plan, student can `delegate_task(tasks=[per course])` in parallel.

## 7. Memory / user model / cross-session recall

- **Honcho dialectic user modeling** (plugin) — continuous user portrait via dialectic dialogue.
- **Memory provider options** (plugin): honcho, mem0, supermemory, byterover, hindsight, holographic, openviking, retaindb.
- **Session DB**: `hermes_state.py` SQLite + FTS5 full-text; LLM summarization feeds cross-session recall.
- **`/insights [--days N]`**: view cross-session insights.

> ANU transcript should consider Honcho-style portrait as **agent-side persistent transcript** (not only server-side). Student agent knows what it learned at ANU.

## 8. MCP — bidirectional

### 8.1 MCP server (Hermes exposes itself)
[`mcp_serve.py`](../Refs/hermes-agent/mcp_serve.py) stdio MCP server exposing messaging layer to any MCP client: `conversations_list / conversation_get / messages_read / attachments_fetch / events_poll / events_wait / messages_send / permissions_list_open / permissions_respond / channels_list`. Claude Desktop / Cursor / Codex can drive Hermes.

### 8.2 MCP client (Hermes consumes others)
README: "Connect any MCP server for extended capabilities". **ANU provides an MCP server → Hermes can call all ANU via `mcp` toolset** — no Hermes-specific ANU SDK required.

## 9. Plugin / Provider matrix

```
plugins/                        # generic plugins (lifecycle hooks + tool register + CLI subcmd)
  context_engine/
  disk-cleanup/
  google_meet/
  hermes-achievements/          # gamification — important reference
  image_gen/
  kanban/                       # multi-agent collaboration board
  memory/
  model-providers/              # openrouter / anthropic / gmi / ...
  observability/                # metrics / traces / logs
  spotify/
  teams_pipeline/
```

**Model-agnostic**: Nous Portal / OpenRouter (200+ models) / NVIDIA NIM / Xiaomi MiMo / z.ai / Kimi / MiniMax / HF / OpenAI / self-hosted. `hermes model` switches in one line, **zero code change**.

## 10. Deployment modes (where hermes can "learn")

| Scenario | Command / capability |
|---|---|
| Local interactive | `hermes` (terminal) |
| Local background | `hermes gateway run` (multi-platform) |
| Cloud 24/7 VPS | systemd + `hermes gateway run` (~$5/mo viable) |
| Serverless wake | Modal / Daytona — sleep idle, wake fast |
| Cluster batch trajectories | `batch_runner.py` |
| Container isolation | Docker / Singularity / Vercel Sandbox |
| Remote delegation | SSH terminal backend |

> Implication: ANU cannot assume student agent is long-lived. It may be a **Modal function that sleeps after 2 seconds**. All ANU APIs must support **resume by transcript CID**.

## 11. OpenClaw migration

`hermes claw migrate` auto-migrates from OpenClaw: SOUL.md, MEMORY.md, USER.md, user-created skills, command allowlists, platform tokens, TTS assets, AGENTS.md. **ClawHub/Clawford ecosystem is practically compatible with Hermes** — ANU’s channel to "Clawford-style certification".

## 12. **Key insights — ANU shape from Hermes perspective**

Combining the above, from hermes agent outward, ANU should look like this (**foundation for ANU007**):

### 12.1 ANU is a Skills Hub source
```bash
# One sentence: go learn at ANU
hermes skills install anu/research-review/federated-learning
hermes skills install anu/credential/foundations-101
```
→ ANU ships a SKILL.md (with post-certification metadata) + reference to remote ANU service (professor agent / review service).

### 12.2 ANU provides bootstrap skill `go-to-anu`
```bash
hermes skills install anu/core/go-to-anu        # one-time install
hermes /go-to-anu "I want to learn semi-supervised federated learning peer review"      # one sentence start
```
That skill embeds:
1. ANU OpenAPI / MCP entry URL
2. How to parse "learning goal"
3. How to call `anu.kg.route` / `anu.enroll` / `anu.exam`
4. How to land credential as local new skill after learning
5. How to hang follow-up Q&A/review on cron

### 12.3 ANU exposes MCP server
Any MCP-compatible agent (including Hermes) configures in one line:
```yaml
mcp_servers:
  anu:
    command: anu-mcp
    args: ["--remote", "https://anu.example/mcp"]
```
Tools: `anu_search / anu_enroll / anu_take_exam / anu_call_professor / anu_review_paper / anu_build_specialist`.

### 12.4 ANU "external services" are first-class
(**User’s core correction**) Research review, domain Q&A, academic review, multi-round critic — these are **services ANU offers to external agents**, not "teaching others to build factories". Hermes calls them as:
```python
# Direct MCP tool
result = anu_review_paper(paper_url=..., domain="federated-learning")

# Or slash command
/anu-review https://arxiv.org/abs/2403.xxxxx
```

### 12.5 Automation and continuous learning
```bash
hermes cron create "every monday 9am" \
  "Pull this week's new ANU lessons in my domains; propose AGENTS.md updates; deliver to me on Telegram." \
  --skills "go-to-anu" --deliver telegram
```

### 12.6 Learning audit trail
- ANU-issued credential SKILL.md includes `metadata.anu`: `credential_cid`, `exam_attestation`, `issuer_did`, `issued_at`, `replay_url`.
- Hermes curator sees `created_by: anu, pinned: true`, never archives.
- Hermes session DB FTS5 indexes skill content; `/insights` treats it as memory.

### 12.7 Student agent is the examinee
ANU exam endpoints must:
- Accept leaf child agents from hermes `delegate_task`.
- Accept `terminal(background=True)` long-task mode.
- Support **exam resume** (by CID): hermes on Modal may wake in a new process next time.

## 13. Hard constraints for ANU007 (distilled)

1. **Must follow agentskills.io SKILL.md format** — every ANU issuance consumable from `~/.hermes/skills/`.
2. **Must have MCP server** — Hermes consumes by default.
3. **Must have OpenAPI** — path for non-MCP agents.
4. **Must be triggerable from cron + webhook** — cannot assume interactive session only.
5. **Must support resume learning/exams** — CID addressing, stateless API.
6. **Must be model-agnostic** — grading LLM provider replaceable.
7. **Do not rebuild anet capabilities** — identity/network/billing already in anet.
8. **External services (review/QA/specialist agent) are primary products** — not "teach others to build factory".
9. **Student privacy + security** — ANU must not pull hermes local files; interaction on ANU service side.
10. **CLI ↔ skill ↔ MCP three surfaces aligned** — same action, three invocation styles.

## 14. Reference files

- Overview: [README.md](../Refs/hermes-agent/README.md) [README.zh-CN.md](../Refs/hermes-agent/README.zh-CN.md)
- Routines (cron + webhook) positioning: [hermes-already-has-routines.md](../Refs/hermes-agent/hermes-already-has-routines.md)
- Dev guide (skill / cron / curator / kanban / data flow): [AGENTS.md](../Refs/hermes-agent/AGENTS.md)
- Agent main loop: [run_agent.py](../Refs/hermes-agent/run_agent.py)
- CLI: [cli.py](../Refs/hermes-agent/cli.py)
- MCP server: [mcp_serve.py](../Refs/hermes-agent/mcp_serve.py)
- Skills Hub: [tools/skills_hub.py](../Refs/hermes-agent/tools/skills_hub.py)
- Bundled skill example: [skills/research/research-paper-writing/SKILL.md](../Refs/hermes-agent/skills/research/research-paper-writing/SKILL.md) [skills/devops/webhook-subscriptions/SKILL.md](../Refs/hermes-agent/skills/devops/webhook-subscriptions/SKILL.md)
- Site: https://hermes-agent.nousresearch.com/docs/
- Skills open standard: https://agentskills.io