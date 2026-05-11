"""Domain Services — product line ② (the monetised one).

First service: anu.review.<domain> (academic review).

Pattern: caller submits a job, gets a request_id, polls /poll or subscribes to SSE.
Heavy work is offloaded to the Arq worker.
"""

from __future__ import annotations

import ulid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from anu.db import get_db
from anu.models.service import ServiceRequest

router = APIRouter()


# ─── Inputs ──────────────────────────────────────────────────────────────


class ReviewIn(BaseModel):
    paper_url: str | None = Field(default=None, description="arxiv abs/pdf URL preferred")
    paper_cid: str | None = Field(default=None, description="if pre-uploaded to ANU object store")
    domain: str = Field(default="general", description="federated-learning | nlp | cv | ...")
    depth: str = Field(default="standard", pattern="^(quick|standard|deep)$")


class ServiceRequestOut(BaseModel):
    request_id: str
    state: str
    poll_url: str
    sse_url: str


# ─── Endpoints ───────────────────────────────────────────────────────────


@router.post("/review", response_model=ServiceRequestOut, status_code=status.HTTP_202_ACCEPTED)
async def review_paper(
    body: ReviewIn,
    db: AsyncSession = Depends(get_db),
) -> ServiceRequestOut:
    if body.paper_url is None and body.paper_cid is None:
        raise HTTPException(status_code=400, detail="must provide paper_url or paper_cid")

    req_id = str(ulid.new())
    req = ServiceRequest(
        id=req_id,
        agent_id=None,  # TODO Phase 1: from auth dep
        service_id=f"anu.review.{body.domain}",
        state="queued",
        request_payload=body.model_dump(),
    )
    db.add(req)
    await db.flush()
    # TODO Phase 1: enqueue Arq job here -> worker pipeline (parse → retrieve → review)

    return ServiceRequestOut(
        request_id=req_id,
        state="queued",
        poll_url=f"/api/v1/services/{req_id}",
        sse_url=f"/api/v1/services/{req_id}/stream",
    )


@router.get("/{request_id}")
async def poll(request_id: str, db: AsyncSession = Depends(get_db)) -> dict:
    req = await db.get(ServiceRequest, request_id)
    if req is None:
        raise HTTPException(404)
    return {
        "request_id": req.id,
        "state": req.state,
        "service_id": req.service_id,
        "cost_cents": req.cost_charged_cents,
        # report_cid filled once finished
    }


@router.get("/{request_id}/stream")
async def stream(request_id: str) -> dict[str, str]:
    # TODO Phase 1: SSE pipe from Redis pub/sub keyed by request_id.
    return {"state": "stub", "request_id": request_id, "todo": "implement SSE"}
