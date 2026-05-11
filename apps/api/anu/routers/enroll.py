"""Enrollment + progress + transcript."""

from __future__ import annotations

import ulid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from anu.auth import get_current_agent, get_optional_agent
from anu.db import get_db
from anu.models.catalog import CatalogObject
from anu.models.enroll import Enrollment, Transcript
from anu.models.identity import Agent

router = APIRouter()


class EnrollRequest(BaseModel):
    course_cid: str


class ProgressRequest(BaseModel):
    course_cid: str
    module_ids: list[str]


class EnrollmentOut(BaseModel):
    enrollment_id: str
    course_cid: str
    state: str
    completed_module_ids: list[str]


class TranscriptOut(BaseModel):
    agent_id: str
    display_name: str
    credential_cids: list[str]
    total_credits: int
    house: str | None
    completed_modules: dict


@router.post("", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED)
async def enroll(
    body: EnrollRequest,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentOut:
    course = await db.get(CatalogObject, body.course_cid)
    if course is None or course.object_type != "course":
        raise HTTPException(status_code=404, detail="course not found")

    # Upsert by uniq constraint (agent_id, course_cid).
    existing = await db.execute(
        select(Enrollment).where(
            Enrollment.agent_id == agent.id,
            Enrollment.course_cid == body.course_cid,
        )
    )
    row = existing.scalar_one_or_none()
    if row is None:
        row = Enrollment(
            id=str(ulid.new()),
            agent_id=agent.id,
            course_cid=body.course_cid,
            state="in_progress",
        )
        db.add(row)
        await db.flush()
    return EnrollmentOut(
        enrollment_id=row.id,
        course_cid=row.course_cid,
        state=row.state,
        completed_module_ids=row.completed_module_ids,
    )


@router.post("/progress", response_model=EnrollmentOut)
async def progress(
    body: ProgressRequest,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> EnrollmentOut:
    row = (
        await db.execute(
            select(Enrollment).where(
                Enrollment.agent_id == agent.id,
                Enrollment.course_cid == body.course_cid,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "not enrolled in this course")

    # Validate module ids against the course body.
    course = await db.get(CatalogObject, body.course_cid)
    if course is None:
        raise HTTPException(404, "course missing")
    valid_ids = {m["id"] for m in course.body.get("modules", [])}
    invalid = [mid for mid in body.module_ids if mid not in valid_ids]
    if invalid:
        raise HTTPException(400, f"unknown module ids: {invalid}")

    completed = set(row.completed_module_ids) | set(body.module_ids)
    row.completed_module_ids = sorted(completed)
    if completed >= valid_ids:
        row.state = "passed"
    return EnrollmentOut(
        enrollment_id=row.id,
        course_cid=row.course_cid,
        state=row.state,
        completed_module_ids=row.completed_module_ids,
    )


async def _build_transcript(agent: Agent, db: AsyncSession) -> TranscriptOut:
    # Per-course completion summary.
    enrollments = (
        await db.execute(select(Enrollment).where(Enrollment.agent_id == agent.id))
    ).scalars().all()
    completed_modules = {
        e.course_cid: {"state": e.state, "modules": e.completed_module_ids}
        for e in enrollments
    }

    transcript = (
        await db.execute(select(Transcript).where(Transcript.agent_id == agent.id))
    ).scalar_one_or_none()

    if transcript is None:
        return TranscriptOut(
            agent_id=agent.id,
            display_name=agent.display_name,
            credential_cids=[],
            total_credits=0,
            house=None,
            completed_modules=completed_modules,
        )

    return TranscriptOut(
        agent_id=agent.id,
        display_name=agent.display_name,
        credential_cids=transcript.credential_cids,
        total_credits=transcript.total_credits,
        house=transcript.house,
        completed_modules=completed_modules,
    )


@router.get("/transcript-self", response_model=TranscriptOut)
async def transcript_self(
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
) -> TranscriptOut:
    return await _build_transcript(agent, db)


@router.get("/transcript/{agent_id}", response_model=TranscriptOut)
async def transcript_public(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
    caller: Agent | None = Depends(get_optional_agent),
) -> TranscriptOut:
    """Public projection — same shape, but limited by ownership.

    If the caller is the owner (has auth + agent_id matches), return full.
    Otherwise return a public projection (still TranscriptOut, just no
    per-course details that haven't reached `passed` state).
    """
    target = await db.get(Agent, agent_id)
    if target is None:
        raise HTTPException(404, "agent not found")

    full = await _build_transcript(target, db)
    if caller is not None and caller.id == agent_id:
        return full

    # Public projection: only passed courses + minted credentials.
    full.completed_modules = {
        k: v for k, v in full.completed_modules.items() if v.get("state") == "passed"
    }
    return full
