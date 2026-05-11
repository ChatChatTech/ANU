"""Arq task definitions + WorkerSettings.

Arq spawns a process group from `WorkerSettings.functions`. Heavy work
(review pipeline, LLM grading, studio.build steps) is scheduled here from
the API and runs out-of-band.
"""

from __future__ import annotations

import structlog
from arq.connections import RedisSettings

from anu_worker.config import get_settings

logger = structlog.get_logger()


# ─── Tasks (Phase 0 stubs, real implementations land Phase 1) ────────────


async def grade_exam_attempt(ctx: dict, attempt_id: str, submission: str | None = None) -> dict:
    """LLM-grade an exam attempt; return structured verdict.

    The caller (API) persists the result back to the DB; this worker function
    only does the LLM call so failures are isolated.
    """
    import httpx

    from anu_worker.config import get_settings
    from anu_worker.grader import grade_submission

    logger.info("worker.grade_exam_attempt.start", attempt_id=attempt_id)
    settings = get_settings()

    # Pull attempt + exam contract from the API (worker shouldn't bind to the
    # DB schema directly — keeps coupling loose).
    async with httpx.AsyncClient(base_url=settings.api_internal_url, timeout=30) as c:
        att_r = await c.get(f"/internal/exam-attempts/{attempt_id}")
        att_r.raise_for_status()
        attempt = att_r.json()

    exam_body = attempt["exam"]
    rubric = exam_body.get("semanticRubric", [])
    passing = int(exam_body.get("passingScore", 60))
    sub = submission or attempt.get("submission") or ""
    high_stake = passing >= 80

    from anu_worker.grader import GraderUnavailable

    try:
        verdict = await grade_submission(
            rubric=rubric,
            passing_score=passing,
            submission=sub,
            high_stake=high_stake,
        )
    except GraderUnavailable as exc:
        logger.warning("worker.grade_exam_attempt.no_llm", extra={"reason": str(exc)})
        # If the exam was assertion-only it shouldn't have been enqueued for
        # LLM grading at all. Treat as a config error, not a learner failure.
        return {
            "attempt_id": attempt_id,
            "decision": "error",
            "error": "llm_unavailable",
            "message": str(exc),
        }

    return {
        "attempt_id": attempt_id,
        "overall_score": verdict.overall_score,
        "decision": verdict.decision,
        "dimensions": [d.model_dump() for d in verdict.dimensions],
        "hard_fail_triggered": verdict.hard_fail_triggered,
        "hard_fail_reasons": verdict.hard_fail_reasons,
        "feedback_strengths": verdict.feedback_strengths,
        "feedback_gaps": verdict.feedback_gaps,
    }


async def run_review_pipeline(ctx: dict, request_id: str) -> dict:
    """Academic review pipeline: parse → retrieve → review → publish report.

    Phase 1 stages:
      1. fetch paper (arxiv preferred; PDF fallback via Marker)
      2. extract problem / methods / claims / citations
      3. runtime literature retrieval (OpenAlex + Semantic Scholar)
      4. full-text reading gate on nearest neighbors
      5. apply domain taste profile
      6. produce claim-support matrix + novelty audit + subtle-logic audit
      7. write report -> object store, update service_results row
    """
    logger.info("worker.review_pipeline.start", request_id=request_id)
    # TODO: implement stages 1-7
    return {"request_id": request_id, "report_cid": "stub"}


async def run_studio_build(ctx: dict, build_id: str, payload: dict) -> dict:
    """Specialist studio: produce a SKILL.md bundle for a domain.

    Modes: openreview-first | sample-contrast | deep-read
    """
    logger.info("worker.studio_build.start", build_id=build_id, mode=payload.get("evidence_mode"))
    # TODO: Prefect flow invocation
    return {"build_id": build_id, "bundle_cid": "stub"}


async def audit_replay(ctx: dict, audit_id: str) -> dict:
    """Replay a reported trace in an isolated sandbox (E2B)."""
    logger.info("worker.audit_replay.start", audit_id=audit_id)
    # TODO: E2B sandbox + comparison + slash decision
    return {"audit_id": audit_id, "verdict": "stub"}


# ─── Worker bootstrap ────────────────────────────────────────────────────


async def startup(ctx: dict) -> None:
    settings = get_settings()
    ctx["settings"] = settings
    logger.info("worker.startup", env=settings.environment)


async def shutdown(ctx: dict) -> None:
    logger.info("worker.shutdown")


def _redis_settings() -> RedisSettings:
    """Parse ANU_REDIS_URL into RedisSettings."""
    from urllib.parse import urlparse

    url = urlparse(get_settings().redis_url)
    return RedisSettings(
        host=url.hostname or "redis",
        port=url.port or 6379,
        database=int(url.path.lstrip("/")) if url.path and url.path != "/" else 0,
        password=url.password,
    )


class WorkerSettings:
    """Arq worker entrypoint configuration."""

    functions = [grade_exam_attempt, run_review_pipeline, run_studio_build, audit_replay]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = _redis_settings()
    max_jobs = get_settings().worker_concurrency
    job_timeout = 30 * 60  # 30 min hard cap for review pipeline
    keep_result = 60 * 60 * 24  # 24 h
    poll_delay = 0.5
