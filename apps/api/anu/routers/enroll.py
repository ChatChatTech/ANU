"""Enrollment + progress + transcript."""

from __future__ import annotations

from fastapi import APIRouter, status
from pydantic import BaseModel

router = APIRouter()


class EnrollRequest(BaseModel):
    course_cid: str


class ProgressRequest(BaseModel):
    course_cid: str
    module_ids: list[str]


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def enroll(_body: EnrollRequest) -> dict[str, str]:
    return {"state": "stub", "todo": "wire to identity + catalog"}


@router.post("/progress", status_code=status.HTTP_202_ACCEPTED)
async def progress(_body: ProgressRequest) -> dict[str, str]:
    return {"state": "stub", "todo": "validate module ids against course schema"}


@router.get("/transcript-self")
async def transcript_self() -> dict[str, str]:
    return {"state": "stub", "todo": "auth -> agent -> aggregate credentials"}


@router.get("/transcript/{agent_id}")
async def transcript_public(agent_id: str) -> dict[str, str]:
    return {"state": "stub", "agent_id": agent_id, "todo": "public projection"}
