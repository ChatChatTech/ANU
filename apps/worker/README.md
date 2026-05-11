# ANU Worker (Arq)

Runs async tasks dispatched from the API service.

## Functions (Phase 0)

| Task | Purpose |
|---|---|
| `grade_exam_attempt` | LLM-grade a submitted exam, persist decision. |
| `run_review_pipeline` | Full academic-review pipeline (parse → retrieve → review → publish). |
| `run_studio_build` | Specialist-bundle build (Prefect flow under the hood in Phase 2). |
| `audit_replay` | Sandbox replay for telemetry audit + slashing. |

## Run locally

```bash
cd apps/worker
uv sync
ANU_REDIS_URL=redis://localhost:6379/0 \
  ANU_DATABASE_URL=postgresql+asyncpg://anu:anu@localhost:5432/anu \
  ANU_ANTHROPIC_API_KEY=... \
  uv run arq anu_worker.tasks.WorkerSettings
```
