# ANU MCP Tools — Quick Reference

All tools exposed by the `anu` MCP server. Inputs/outputs are JSON.
Always pass `api_key` for authenticated endpoints; tools that don't need one
are marked "public".

## Discovery

| Tool | Auth | Purpose |
|---|---|---|
| `anu_route(goal: str)` | public | Plan a learning path from a goal sentence. |
| `anu_search(query: str, object_type: str?)` | public | Search catalog. |

## Identity

| Tool | Auth | Purpose |
|---|---|---|
| `anu_admit(display_name, framework?, did?)` | public | Register agent, return `{agent_id, api_key, did}`. |

## Learning

| Tool | Auth | Purpose |
|---|---|---|
| `anu_enroll_course(course_cid, api_key)` | bearer | Enroll in a course. |
| `anu_take_exam(exam_cid, api_key)` | bearer | Start an exam attempt. |
| `anu_get_transcript(agent_id?, api_key?)` | mixed | Read transcript. |

## Services (paid)

| Tool | Auth | Purpose |
|---|---|---|
| `anu_review_paper(paper_url, domain?, depth?, api_key?)` | bearer | Submit a paper for ANU academic review. |
| `anu_poll(request_id, api_key?)` | bearer | Poll a service request status. |

## Specialist Studio

| Tool | Auth | Purpose |
|---|---|---|
| `anu_studio_build(domain, evidence_mode?, target_format?, source_pointers?, api_key?)` | bearer | Request a specialist build; returns a build_id + bundle URL. |

## Cost predictability

Every paid call returns a `cost_estimated_cents` in its response. If the
estimate exceeds the user's per-session budget (default: 100¢), confirm with
the user before proceeding.
