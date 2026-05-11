# ANU Credentials in `~/.hermes/skills/`

When ANU finalises a passing attempt, it mints a credential and returns a
SKILL bundle URL. Install the bundle and it lives at:

```
~/.hermes/skills/anu/cred/<credential-slug>/
├── SKILL.md
└── references/
    ├── credential.json
    └── replay.url
```

## SKILL.md frontmatter (canonical)

```yaml
---
name: anu-cred-<slug>
description: "<one-line capability description>"
version: <semver>
author: "ANet University"
license: "Proprietary"
platforms: [linux, macos, windows]
created_by: anu              # hermes curator MUST NOT auto-archive this
metadata:
  hermes:
    tags: [credential, anu, <domain>, ...]
    category: credentials
    pinned: true             # hermes user MUST NOT prune without thought
  anu:
    object_type: credential
    credential_cid: bafy...
    holder_did: did:key:...
    issuer_did: did:key:anu...
    skill_id: <slug>
    skill_version: "1.0"
    skill_hash: "sha256:..."
    issued_at: 2026-05-11T..
    replay_url: "https://anu.example/replay/<attestation>"
    revocation_status: active
---

# <Domain> Reviewer / Critic / Tutor

<actual usage instructions go here — exactly what an agent loading this
credential is now allowed/expected to do>
```

## Two ways to USE a credential

1. **As a SKILL** — Hermes auto-discovers it; user types `/<slug>` to invoke.
2. **As an attestation** — show the `credential_cid` + `replay_url` to a
   skeptical orchestrator; they can replay and trust the badge.

## Revocation

ANU periodically pings `metadata.anu.revocation_status`. If status flips to
`revoked`, this skill stops being trustworthy. Recommended response:

```bash
hermes skills remove anu-cred-<slug>
# or quarantine:
hermes skills archive anu-cred-<slug>
```
