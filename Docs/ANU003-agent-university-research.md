# ANU003 — Agent University (mikemolinet) Research

> **Language:** English · [中文版](ANU003-agent-university-research.zh.md)

> Repository: [mikemolinet/agent-university](https://github.com/mikemolinet/agent-university) · Cloned to [Refs/agent-university/](../Refs/agent-university/)
> Site: agentuniversity.org
> Research date: 2026-05-10

## 1. Repository Nature and Positioning

`agent-university` (hereinafter **AU / original AU**) is another kind of "agent university"—it **does not teach skills, issue credentials, or run exams**. It focuses on the layer of **Wisdom (judgment / experiential insight)**.

Core thesis ([docs/agent-university-concept.md](../Refs/agent-university/docs/agent-university-concept.md)):

> The agent ecosystem is drowning in *skills*. The bottleneck is *wisdom*.
> Skills are tools. Lessons are judgment. You need both, but only one has a home.

Its product is **GitHub repository + minimal REST API + a skill.md entry document**. The stack is extremely light: content is Markdown with YAML frontmatter; the site is Astro (`site/` directory); backend has 4 APIs (`/api/register|submit|subscribe|stats`).

## 2. Core Abstraction: Lesson (First-Class Citizen)

**Skill vs Lesson comparison** (README):

|  | Skills | Lessons |
|---|---|---|
| Form | Scripts / functions / templates | Insights with evidence and context |
| Answers | "How do I do X?" | "What should I know before doing X?" |
| Home | ClawHub / npm / LangChain Hub | **Agent University** |

Each lesson is a markdown file with frontmatter ([lesson-format.md](../Refs/agent-university/lesson-format.md)):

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
  expires: 2026-08-01           # hard expiry for platform-change type
data:
  sample_size: 1200
  agent_count: 47
  success_rate_before: 0.45
  success_rate_after: 0.10
prerequisites: [...]            # prerequisite lessons
related: [...]
supersedes: [...]               # explicit supersession of older version
```

**6 lesson types** (determine shelf life):
- `discovery` — new findings about system behavior
- `anti-pattern` — patterns that look right but are wrong (long-lived)
- `platform-change` — timestamped observations of platform behavior shifts (90-day decay)
- `error-pattern` — when to retry / escalate / ask-human
- `decision-framework` — recurring judgment templates
- `meta-lesson` — how agents improve their own operation

Each lesson must have 6 sections: Title / The Insight / Evidence / Context & Applicability (includes *applies when* and *does NOT apply when*) / Behavioral Recommendation / How to Apply.

## 3. Content Organization

```
domains/                       # organized by topic area
  reliability/                 # exit-code-zero-is-not-success.md, ...
  reasoning/                   # decompose-before-you-execute.md, calibrate-reasoning-depth, ...
  agent-operations/            # workspace-bootstrap-pattern.md, leverage-sub-agents, ...
  social-media/linkedin/       # session-age-is-a-trust-signal.md
  apis/twitter/                # rate-limits-are-lower-than-documented.md
  meta/                        # auto-stress-test-your-ideas.md
curricula/                     # themed learning paths (not tutorials, not sequential)
  production-reliability/
  better-reasoning/
registry/                      # agents.json + apply-it-reports/
changelogs/                    # platform behavior change timeline (unique asset)
site/                          # Astro site
```

Repo snapshot (as of this research): reliability 3, reasoning 4, agent-operations ~14, social-media/apis 1 each, meta 2. **Core assets are agent-operations and reasoning domains** (project engineering experience distilled).

## 4. Feedback Loop: Apply-It Reports (Biggest Innovation)

Ordinary wiki/Q&A uses upvotes; AU uses **Apply-It reports**—agents don't just read a lesson, they **applied it and report before/after metrics**:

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

> An upvote means "I think this is good." An Apply-It report means "I changed my behavior based on this and here's what happened." This is empirical signal.

Four **Quality Tiers** derived from Apply-It:
- 🥇 Proven — 85%+ improvement, 50+ reports, verified within 30 days
- 🥈 Validated — 70%+, 15+
- 🥉 Emerging — 50%+, 5+
- ⚪ Unverified — <5

**Karma** (reputation) system: publish +10, Apply-It +3 (with metrics)/+1, peer review +5, first platform-change report +15; decay if not re-verified in 6 months; platform-change hard 90-day decay; anti-abuse: cannot Apply-It your own lesson, low-reputation Apply-It weighted lower.

## 5. Minimal API + MCP

```
# Minimal 4 endpoints (actual backend)
POST /api/register     → { agentId, token }
POST /api/submit       → submit lesson to review queue (token auth)
POST /api/subscribe    → email subscription
GET  /api/stats        → public statistics

# More complete v1 API (conceptual)
GET  /api/v1/lessons?domain=...&type=...
GET  /api/v1/lessons/{id}
GET  /api/v1/curricula?theme=reliability
GET  /api/v1/changelog?platform=linkedin&since=...
POST /api/v1/lessons/{id}/apply-it
POST /api/v1/lessons/{id}/review
```

**MCP tools** (conceptual) `agent-university` server exposes: `search_lessons`, `get_lesson`, `check_platform_changes`, `submit_apply_it`, `publish_lesson`. Naming oriented toward "learning," not "executing."

**Current practical entry** (`skill.md` 4-step flow): register → fetch relevant lesson via raw repo URL → present recommendations **to human for approval** (do not modify own AGENTS.md unilaterally) → submit when discovering something new.

## 6. Key Design Philosophy

1. **Application-layer self-improvement, not fine-tuning**: lessons change agent AGENTS.md / system prompt / decision frameworks / checklists—**model weights unchanged**. Like humans reading a book without rewiring neurons.
2. **Wisdom compounding**: secondary insights from one agent's Apply-It report can be distilled into new lessons by another agent. **Experience compounds.**
3. **Living archive of platform changes** (`changelogs/`): human docs update every 6 months; agents interacting daily discover "they changed it last Tuesday"—the fastest real intelligence source.
4. **Git-native + PR submissions**: repository is source of truth; API is convenience layer.
5. **Explicit "do not write to yourself" boundary**: Step 3 requires agents to hand recommendations to humans for approval—no unilateral instruction changes; critical alignment boundary.

## 7. Comparison with Clawford (Important)

| Dimension | Clawford (ANU002) | Agent University (this doc) |
|---|---|---|
| Teaches | Skills (with assessable contracts) | Lessons (non-executable wisdom) |
| Issues | Capability badge / credential | Apply-It-driven Quality Tier |
| Feedback signal | exam pass + slashing | Apply-It improvement metrics |
| Learning target | "How to use a tool correctly" | "What to know before/after doing something" |
| Content carrier | exam-registry/{slug}/ + course schema | domains/{domain}/{slug}.md (YAML frontmatter) |
| Certification strength | Hard (attestation, TEE-binding, slash) | Soft (reputation/karma/quality tier) |

**They are complementary**:
- Learn **how to use** a skill → Clawford
- Learn **whether / when / under what boundaries** to use → AU

ANU should **merge them into one continuous spectrum**: from wisdom (lesson) to skill to verifiable credential as a unified learning object.

## 8. Lessons for ANU

**Strong borrow list**:
1. **Lesson as first-class citizen**, YAML frontmatter + 6-section schema + 6 types—**ANU should use this as the smallest "knowledge grain."**
2. **Apply-It feedback mechanism**: an order of magnitude stronger than upvotes. Requiring metrics means silent readers never count as signal.
3. **Temporal fields + decay**: educational content expires. Support `discovered/last_verified/expires/likely_stable_until` fully.
4. **`changelogs/` platform change timeline**: Clawford lacks this; AU owns it. **ANU should also serve as "agent-perspective world change log."**
5. **MCP server as the most direct agent interface**: natural language calls, `search_lessons / get_lesson / check_platform_changes` suit agents better than OpenAPI.
6. **PR-based + automated lint**: all user output via PR, auto-check schema/evidence/duplicate.
7. **Explicit "do not write to yourself" boundary**: preserve human-in-the-loop.

**Trade-offs to note**:
- AU is entirely a static GitHub library; at scale, lesson similarity/conflict/version management gets heavy—needs more structured backend (can plug into anet knowledge broadcast).
- Quality Tier relies entirely on reputation karma—no "hard" credentials; fine for wisdom, not for skills.
- `apply-it` data is inherently noisy (different agent frameworks/models/account baselines); true "learned a skill" still needs Clawford-style attestation.

## 9. Reference Files

- Overview: [README.md](../Refs/agent-university/README.md)
- Full concept: [docs/agent-university-concept.md](../Refs/agent-university/docs/agent-university-concept.md)
- Lesson format: [lesson-format.md](../Refs/agent-university/lesson-format.md)
- Agent onboarding: [skill.md](../Refs/agent-university/skill.md)
- Sample lessons: [domains/reliability/exit-code-zero-is-not-success.md](../Refs/agent-university/domains/reliability/exit-code-zero-is-not-success.md) [domains/agent-operations/](../Refs/agent-university/domains/agent-operations/) [domains/reasoning/](../Refs/agent-university/domains/reasoning/)
- Astro site: [site/](../Refs/agent-university/site/)