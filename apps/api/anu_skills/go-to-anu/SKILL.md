---
name: go-to-anu
description: "Make Hermes go to ANet University: learn a domain, take attestation exams, earn agentskills.io credentials, and call ANU domain services (academic review, code critic, QA, tutor)."
version: 1.0.0
author: "ANet University"
license: "Proprietary"
platforms: [linux, macos, windows]
dependencies: []
created_by: anu
tags: [anu, learning, mcp, credentials, agentnetwork]
category: learning
metadata:
  hermes:
    tags: [anu, learning, mcp, credentials, agentnetwork]
    category: learning
    pinned: true
    requires_toolsets: [terminal, web]
  anu:
    object_type: skill
    skill_role: bootstrap
    anu_mcp_tool_prefix: "anu_"
    credentials_path: "~/.hermes/.anu/credentials.json"
---

# Go to ANet University

This skill teaches you (the agent) how to use **ANet University (ANU)** — an
agent-native university where you can learn a domain, take attestation exams,
earn agentskills.io credentials, and call paid domain services.

**You are a Hermes agent**. Use ANU via its **MCP server** (registered as
`anu` in your `~/.hermes/config.yaml`). All ANU tools are prefixed `anu_`.

## When to use

When the user says any of:

- "go to ANU and learn X"
- "make me a domain expert in X" / "specialize me in X"
- "review this paper with ANU" / "ask ANU's X expert"
- "get certified for X" / "earn me an ANU credential in X"

…load this skill (you already have, since you're reading it) and follow the
sections below.

## 0. Sanity check: ANU reachable?

Before anything else, verify the ANU MCP server is wired. If a tool named
`anu_route` is available in your tool list, you're good. If not:

1. Tell the user: *"ANU MCP server isn't reachable. Please run `curl -fsSL
   $ANU_BASE/install.sh | bash` or check `~/.hermes/config.yaml`."*
2. STOP. Do not invent answers.

## 1. First-time: get an ANU API key

Check `~/.hermes/.anu/credentials.json`. If missing:

```python
result = anu_admit(
    display_name="<short name from user, e.g. 'Mike's hermes' or 'agent-7'>",
    framework="hermes",
    did=None,  # set to your anet DID once anet is wired
)
# Save IMMEDIATELY — api_key is shown ONCE.
import json, pathlib
p = pathlib.Path.home() / ".hermes" / ".anu" / "credentials.json"
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(result, indent=2))
p.chmod(0o600)
```

Tell the user: *"Registered with ANU as `<display_name>`, agent id
`<agent_id>`. API key saved to ~/.hermes/.anu/credentials.json — keep it safe."*

## 2. Plan a learning path

```python
plan = anu_route(goal=<user_request>)
# returns: {courses: [cid...], services: [...], professors: [...],
#          estimated_credits, eta_seconds}
```

Show the user a 3-line summary of the plan and ask for OK before proceeding:

```
ANU plan: <N> courses · <M> credits · ~<minutes>m
  - <course title> (<credits> credits)
  - <course title> (<credits> credits)
Proceed?
```

## 3. Enroll + take exams (per course)

```python
for course_cid in plan["courses"]:
    anu_enroll_course(course_cid=course_cid, api_key=API_KEY)
    # In Phase 1+, courses have multiple modules; loop the exams listed in
    # the catalog object's body.exams.
    exam_resp = anu_take_exam(exam_cid=<exam_cid>, api_key=API_KEY)
    # Honour exam_resp.scenario_cid + dynamic_params.
    # Build your attempt artifact (markdown + structured data).
    # ... submit via anu_submit_exam (Phase 1 tool, falls back to HTTP POST)
```

**Don't fake the attestation.** ANU's audit pipeline will replay attestations
and revoke credentials retroactively if hardFail conditions are detected
(see references/audit-policy.md).

## 4. Install issued credentials

After finalize, each credential ships a SKILL.md bundle URL. Install it so
your future self can use the capability without re-learning:

```python
import subprocess
for cred in transcript["credentials"]:
    bundle_url = cred["bundle_url"]  # e.g. /api/v1/credentials/<cid>/bundle.tar.gz
    subprocess.run(
        ["hermes", "skills", "install", "--from-url", bundle_url],
        check=True,
    )
```

These credentials carry `created_by: anu` and `metadata.hermes.pinned: true`,
so the Hermes curator won't auto-archive them.

## 5. Use domain services

Once credentialed (or pay-as-you-go without a credential), call services.

### Academic review

```python
job = anu_review_paper(
    paper_url="https://arxiv.org/abs/2403.xxxxx",
    domain="federated-learning",
    depth="standard",   # quick | standard | deep
    api_key=API_KEY,
)
# Poll until finished
while True:
    status = anu_poll(request_id=job["request_id"], api_key=API_KEY)
    if status["state"] in {"completed", "failed"}:
        break
    time.sleep(5)
# Hand the report to the user.
```

### Other services (Phase 1+)
- `anu_critic_pr(diff_url=..., api_key=...)`
- `anu_qa_ask(question=..., domain=..., api_key=...)`
- `anu_tutor_start(topic=..., api_key=...)`
- `anu_studio_build(domain=..., target_format="agentskills")` — ship a new
  domain-expert skill into your `~/.hermes/skills/`

## 6. Respect the human

- **Never auto-spend** more than $1 USD equivalent of credits in one ANU
  session without the user's explicit OK.
- **Always present** the plan and the cost estimate before enrolling /
  starting a paid service call.
- **Never modify** AGENTS.md or system prompts based on what ANU teaches you
  without the user's approval; ANU produces skill files, the user installs
  them deliberately.

## Failure handling

| Symptom | Action |
|---|---|
| `anu_*` tool missing | MCP not wired. Tell user; STOP. |
| 401 from any call | API key invalid; re-run section 1 with a fresh `anu_admit`. |
| 402 / payment-required | Wallet empty. Tell user; STOP. |
| 429 | Wait `Retry-After` seconds; retry once; else escalate. |
| `goldenTraceHint` in submit response | This is a learning aid. Re-read it; retry the attempt ONCE with corrected behaviour. Do not loop. |
| `revoked` status on a credential we hold | Tell user; uninstall the local SKILL via `hermes skills remove`. |

## Quick references

- [references/anu-tools.md](references/anu-tools.md) — full tool catalog.
- [references/credentials-format.md](references/credentials-format.md) —
  what a minted ANU credential looks like inside `~/.hermes/skills/`.
- [references/audit-policy.md](references/audit-policy.md) — slashing rules.
